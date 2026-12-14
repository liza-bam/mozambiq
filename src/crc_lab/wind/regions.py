# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""Gust regions: NOAA climate divisions, merged until each holds enough stations (Hosking–Wallis H1 as the check).

Rule (docs/algorithms.md §38, "Gust regions"):

1. Start from the NOAA NCEI climate divisions (nClimDiv, 344 in the conterminous U.S.) [S]. A
   qualifying station belongs to the division it stands in (any state); a plant to the division it
   stands in.
2. A division with fewer than ``MIN_STATIONS`` qualifying stations or ``MIN_YEARS`` station-years [P]
   is merged, smallest first, into a neighbouring group (sharing a boundary; else the nearest one),
   choosing the neighbour whose union has the lowest Hosking–Wallis H1 [P]. Repeat until none is small.
3. A plant whose division holds no group joins the nearest group, and its division is added to that
   region's outline [P].
4. A region's curve is the index flood (Hosking–Wallis) [D] decided 2026-12-13: GEV and Gumbel fitted
   to the pooled growth values x / (station mean annual maximum), times the region's index. A plant has
   no station of its own, so its index is the region's: the record-length-weighted mean of the station
   means, which equals the mean of all pooled values [D] 2026-12-13. A plant takes its region's curve;
   the stations' own 50- and 100-year values give the spread beside it. The raw pool (GEV and Gumbel on
   the raw values, the main curve before 2026-12-13) is kept as the sensitivity.

H1 and the discordancy D_i are reported per region; H1 >= 2 or D_i > 3 is flagged, not acted on.

``python -m crc_lab.wind.regions`` re-applies the regions to an existing ``data/wind/summary.json``
(the full build calls :func:`apply` itself).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import statistics
import tempfile
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

import geopandas as gpd
import pyarrow.parquet as pq
from shapely.geometry import Point, mapping
from shapely.ops import unary_union

from crc_lab.wind import fit
from crc_lab.wind import lmoments as lm
from lab_common.io import write_json_atomic

URL = "https://www.ncei.noaa.gov/pub/data/cirs/climdiv/CONUS_CLIMATE_DIVISIONS.shp.zip"
#: [P] smallest group that stands as a region of its own
MIN_STATIONS = 3
MIN_YEARS = 60
#: [P] flag a station whose mean annual maximum is this far from its region's (share)
OUTLIER_SHARE = 0.2
#: an equal-area projection for distances and touching (CONUS Albers)
EQUAL_AREA = 5070
TOUCH_M = 1000.0
SIMPLIFY_DEG = 0.01
#: [D] 2026-12-13: a plant's index (it has no station of its own) is its region's
INDEX_RULE = (
    "region index = record-length-weighted mean of the station means (= mean of all pooled annual maxima); "
    "a plant takes its region's index [D] 2026-12-13"
)
LEVELS = tuple(f"{family}_{rp}" for family in fit.FAMILIES for rp in ("rp50", "rp100"))


def fetch(cache: Path) -> Path:
    """The division shapefile (zip), cached once with a sidecar (URL, time, size, SHA-256)."""
    path = cache / Path(URL).name
    if path.exists():
        return path
    cache.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part")
    os.close(fd)
    with (
        open(tmp, "wb") as out,
        urlopen(Request(URL, headers={"User-Agent": "crc-lab"}), timeout=600) as response,
    ):
        out.write(response.read())
        modified = response.headers.get("Last-Modified")
    data = Path(tmp).read_bytes()
    os.replace(tmp, path)
    write_json_atomic(
        path.with_suffix(".json"),
        {
            "url": URL,
            "retrieved_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "last_modified": modified,
            "licence": "U.S. government work (NOAA NCEI); attribution requested",
        },
        indent=1,
    )
    return path


def read_divisions(path: Path) -> gpd.GeoDataFrame:
    frame = gpd.read_file(f"zip://{path.resolve()}")
    frame = frame.rename(columns={"FIPS_CD": "division"})
    frame["label"] = frame["ST_ABBRV"] + "-" + frame["CD_2DIG"] + " " + frame["NAME"].str.title()
    return frame[["division", "label", "ST_ABBRV", "geometry"]].to_crs(4326)


def _locate(divisions: gpd.GeoDataFrame, projected: gpd.GeoSeries, lat: float, lon: float) -> str:
    point = gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(EQUAL_AREA).iloc[0]
    inside = projected[projected.contains(point)]
    index = inside.index[0] if len(inside) else projected.distance(point).idxmin()
    return str(divisions.loc[index, "division"])


def build(
    stations: list[dict[str, Any]],
    samples: dict[str, list[float]],
    plants: list[dict[str, Any]],
    divisions: gpd.GeoDataFrame,
    *,
    min_stations: int = MIN_STATIONS,
    min_years: int = MIN_YEARS,
    nsim: int = lm.NSIM,
) -> dict[str, Any]:
    """Regions for qualifying ``stations`` (dicts with ``station``, ``latitude``, ``longitude``)."""
    projected = divisions.geometry.to_crs(EQUAL_AREA)
    shape = dict(zip(divisions["division"], projected, strict=True))
    label = dict(zip(divisions["division"], divisions["label"], strict=True))
    station_division = {
        s["station"]: _locate(divisions, projected, s["latitude"], s["longitude"]) for s in stations
    }
    groups: dict[str, dict[str, Any]] = {}
    for sid, div in station_division.items():
        groups.setdefault(div, {"divisions": [div], "stations": [], "attached": []})[
            "stations"
        ].append(sid)
    merges = []

    def years(g: dict[str, Any]) -> int:
        return sum(len(samples[s]) for s in g["stations"])

    def geometry(g: dict[str, Any]) -> Any:
        return unary_union([shape[d] for d in g["divisions"]])

    def h1(ids: list[str]) -> float:
        return (
            float(lm.heterogeneity([samples[s] for s in ids], nsim=nsim)["H1"])
            if len(ids) > 1
            else 0.0
        )

    while len(groups) > 1:
        small = [
            k
            for k, g in groups.items()
            if len(g["stations"]) < min_stations or years(g) < min_years
        ]
        if not small:
            break
        key = min(small, key=lambda k: (years(groups[k]), k))
        here = geometry(groups[key])
        others = {k: geometry(g) for k, g in groups.items() if k != key}
        touching = [k for k, geo in others.items() if geo.distance(here) <= TOUCH_M]
        candidates = touching or [min(others, key=lambda k: others[k].distance(here))]
        scored = sorted(
            (h1(groups[key]["stations"] + groups[k]["stations"]), k) for k in candidates
        )
        best_h1, into = scored[0]
        merges.append(
            {
                "merged": [label[d] for d in groups[key]["divisions"]],
                "into": [label[d] for d in groups[into]["divisions"]],
                "why": f"{len(groups[key]['stations'])} stations, {years(groups[key])} station-years",
                "neighbours": "touching" if touching else "nearest (none touching)",
                "H1_of_union": round(best_h1, 2),
                "candidates": {
                    ", ".join(label[d] for d in groups[k]["divisions"]): round(v, 2)
                    for v, k in scored
                },
            }
        )
        groups[into]["divisions"] += groups[key]["divisions"]
        groups[into]["stations"] += groups[key]["stations"]
        del groups[key]

    region_of_division = {d: k for k, g in groups.items() for d in g["divisions"]}
    plant_region = {}
    for p in plants:
        div = _locate(divisions, projected, p["latitude"], p["longitude"])
        if div not in region_of_division:
            here = shape[div]
            key = min(groups, key=lambda k: geometry(groups[k]).distance(here))
            groups[key]["attached"].append(div)
            region_of_division[div] = key
        plant_region[p["asset_id"]] = region_of_division[div]

    regions = []
    for n, (key, g) in enumerate(sorted(groups.items(), key=lambda kv: -years(kv[1])), start=1):
        ids = sorted(g["stations"])
        pooled = [v for s in ids for v in samples[s]]
        het = (
            lm.heterogeneity([samples[s] for s in ids], nsim=nsim)
            if len(ids) > 1
            else {"H1": None, "verdict": "one station"}
        )
        # D is bounded by (N - 1) / 3, so it can pass 3 only from 10 stations on; computed from 7 (Hosking-Wallis Table 3.1)
        disc = lm.discordancy([samples[s] for s in ids]) if len(ids) >= 7 else [None] * len(ids)
        by_id = {s["station"]: s for s in stations}
        spread = {}
        for level in LEVELS:
            values = [
                by_id[s].get(f"T_{level}") for s in ids if by_id[s].get(f"T_{level}") is not None
            ]
            spread[level] = (
                {"min": min(values), "median": statistics.median(values), "max": max(values)}
                if values
                else None
            )
        # main curve [D] 2026-12-13: index flood (Hosking-Wallis), the growth curve of x / station mean
        # times the region's index; removes the spread of station means. A plant has no station, so its
        # index is the region's: the record-length-weighted mean of the station means (= mean of the pool)
        means = {sid: statistics.fmean(samples[sid]) for sid in ids}
        index = sum(means[sid] * len(samples[sid]) for sid in ids) / len(pooled)
        # [P] a station whose mean annual maximum is 20% or more from the region's is flagged (not acted on):
        # a sensor or reporting change shows here first (Altus AFB, report 7w §14)
        outliers = {
            sid: means[sid] / index
            for sid in ids
            if len(ids) > 1 and abs(means[sid] / index - 1) >= OUTLIER_SHARE
        }
        growth = fit.fit_both([v / means[sid] for sid in ids for v in samples[sid]])
        curve = {
            family: {
                "family": family,
                "method": "index flood",
                "n": growth[family]["n"],
                "index_ms": index,
                "levels": {rp: g * index for rp, g in growth[family].get("levels", {}).items()},
            }
            | ({"failed": growth[family]["failed"]} if "failed" in growth[family] else {})
            for family in fit.FAMILIES
        }
        raw = fit.fit_both(pooled)
        region_id = f"R{n}"
        outline = unary_union(
            [
                divisions.loc[divisions["division"] == d, "geometry"].iloc[0]
                for d in g["divisions"] + g["attached"]
            ]
        )
        regions.append(
            {
                "id": region_id,
                "name": " + ".join(label[d] for d in g["divisions"]),
                "divisions": [label[d] for d in g["divisions"]],
                "attached_divisions": [label[d] for d in g["attached"]],
                "stations": ids,
                "station_years": len(pooled),
                "pooling": "index flood",
                "curve_T": curve,
                "index_flood": {
                    "index_ms": index,
                    "index_rule": INDEX_RULE,
                    "station_means_ms": means,
                    "growth_T": growth,
                },
                "raw_pooled_T": raw,
                "station_spread": spread,
                "heterogeneity": het,
                "discordancy": dict(zip(ids, disc, strict=True)),
                "flags": (
                    [f"H1 {het['H1']:.2f}: definitely heterogeneous"]
                    if het.get("H1") is not None and het["H1"] >= 2
                    else []
                )
                + [
                    f"{s}: discordant (D {d:.2f})"
                    for s, d in zip(ids, disc, strict=True)
                    if d is not None and d > 3
                ]
                + [
                    f"{s}: mean annual maximum {ratio:.2f} x the region's"
                    for s, ratio in sorted(outliers.items())
                ],
                "geometry": mapping(outline.simplify(SIMPLIFY_DEG, preserve_topology=True)),
                "_key": key,
            }
        )
    rename = {r.pop("_key"): r["id"] for r in regions}
    return {
        "method": "NOAA climate divisions merged until each holds enough stations; Hosking-Wallis H1 picks the neighbour",
        "pooling": "index flood (main, [D] 2026-12-13); raw pooled values as the sensitivity",
        "index_rule": INDEX_RULE,
        "min_stations": min_stations,
        "min_station_years": min_years,
        "nsim": nsim,
        "regions": regions,
        "merges": merges,
        "station_region": {s: rename[region_of_division[d]] for s, d in station_division.items()},
        "station_division": {s: label[d] for s, d in station_division.items()},
        "plant_region": {p: rename[k] for p, k in plant_region.items()},
    }


def plant_fields(plant: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    region = next(
        r for r in result["regions"] if r["id"] == result["plant_region"][plant["asset_id"]]
    )
    out: dict[str, Any] = {"region": region["id"], "region_name": region["name"]}
    for family in fit.FAMILIES:
        for rp in ("rp50", "rp100"):
            out[f"R_{family}_{rp}"] = region["curve_T"][family]["levels"][rp]
            out[f"R_raw_{family}_{rp}"] = region["raw_pooled_T"][family]["levels"][rp]
            spread = region["station_spread"][f"{family}_{rp}"]
            out[f"R_{family}_{rp}_station_min"] = spread["min"] if spread else None
            out[f"R_{family}_{rp}_station_max"] = spread["max"] if spread else None
    return out


def apply(summary: dict[str, Any], samples: dict[str, list[float]], cache: Path) -> dict[str, Any]:
    """Add ``regions`` to a wind summary and the region curve to each plant (in place)."""
    pooled = set(summary.get("pooled_stations", summary["qualifying"]))
    qualifying = [s for s in summary["stations"] if s["station"] in pooled]
    divisions = read_divisions(fetch(cache))
    result = build(qualifying, samples, summary["plants"], divisions)
    summary["regions"] = result
    for plant in summary["plants"]:
        plant.update(plant_fields(plant, result))
    for s in summary["stations"]:
        if s["station"] in result["station_region"]:
            s["region"] = result["station_region"][s["station"]]
            s["division"] = result["station_division"][s["station"]]
    return summary


def samples_from(
    path: Path, stations: list[str], *, at_floor: bool = False
) -> dict[str, list[float]]:
    """Thunderstorm annual maxima per station; censored years left out unless ``at_floor`` (W-e)."""
    table = pq.read_table(path, columns=["station", "T_ms", "T_censored"]).to_pylist()
    out: dict[str, list[float]] = {s: [] for s in stations}
    for row in table:
        if (
            row["station"] in out
            and row["T_ms"] is not None
            and (at_floor or not row["T_censored"])
        ):
            out[row["station"]].append(row["T_ms"])
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wind", type=Path, default=Path("data/wind"))
    parser.add_argument("--cache", type=Path, default=Path("data/cache/climdiv"))
    args = parser.parse_args(argv)
    summary = json.loads((args.wind / "summary.json").read_text())
    samples = samples_from(
        args.wind / "annual_maxima.parquet",
        summary.get("pooled_stations", summary["qualifying"]),
        at_floor=summary["rules"].get("censored_years", "").startswith("at the"),
    )
    apply(summary, samples, args.cache)
    write_json_atomic(args.wind / "summary.json", summary, indent=1, default=str)
    for r in summary["regions"]["regions"]:
        het = r["heterogeneity"]
        print(
            r["id"],
            r["name"],
            len(r["stations"]),
            r["station_years"],
            "H1",
            het.get("H1") and round(het["H1"], 2),
            het.get("verdict"),
            f"GEV50 {r['curve_T']['gev']['levels']['rp50']:.1f} (raw {r['raw_pooled_T']['gev']['levels']['rp50']:.1f})",
            r["flags"],
        )
    for m in summary["regions"]["merges"]:
        print("merge", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
