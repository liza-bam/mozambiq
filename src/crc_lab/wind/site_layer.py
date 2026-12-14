# ruff: noqa: E501
"""Hail page layers for convective wind: Storm Events gust reports per cell and the qualifying gust stations.

Reads the outputs of ``python -m crc_lab.wind.build`` (``data/wind/summary.json`` and
``data/wind/storm_events_gusts_layer.json``) and writes, under ``site/data/wind/``:

- ``cells.json``: measured (MG) and estimated (EG) thunderstorm gust reports per year per H3 r5 cell, in
  the two-series comparison format of ``site/data/hail_compare/cells.json``;
- ``stations.geojson``: the qualifying stations with their thunderstorm gust curve (GEV) and, in the panel,
  the Gumbel levels and the regional pooled levels;
- ``card.json``: the data card for both.

Run: ``python -m crc_lab.wind.site_layer`` (``just wind-site``).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lab_common.io import write_json_atomic

RPS = (2, 5, 10, 20, 50)


def _r(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(float(value), digits)


def _lv(fit: dict, rp: str, digits: int = 1) -> float | None:
    """A return level of a fit, or None when crc-framework's fit failed (the summary keeps why)."""
    return _r(fit.get("levels", {}).get(rp), digits)


def _station_curve(fits: dict) -> tuple[str, dict]:
    """The family drawn as a station's own curve: GEV, or Gumbel where the GEV fit failed."""
    return ("gev", fits["gev"]) if "levels" in fits["gev"] else ("gumbel", fits["gumbel"])


def cells_payload(layer: dict) -> dict:
    first, last = layer["years"]
    cells = sorted(layer["cells"], key=lambda c: c["cell"])
    period = f"{first}–{last}"
    return {
        "unit": "reports per year",
        "title": "Thunderstorm gust reports per year in this cell",
        "subtitle": "Measured and estimated gusts, NOAA Storm Events",
        "h3_resolution": layer["resolution"],
        "cells": [c["cell"] for c in cells],
        "sources": {
            "MG": {
                "title": "Measured gusts (MG)",
                "period": period,
                "values": [_r(c["MG_per_year"], 3) for c in cells],
            },
            "EG": {
                "title": "Estimated gusts (EG), occurrence only",
                "period": period,
                "values": [_r(c["EG_per_year"], 3) for c in cells],
            },
        },
        "extra": {
            "label": "Largest measured gust",
            "unit": "m/s",
            "values": [_r(c.get("MG_max"), 1) for c in cells],
        },
        "notes": (
            "Regional screening: a cell is about 253 km². Reports need a person or an instrument nearby, "
            "so an empty cell may be unobserved, not calm. Measured gusts in this area are mostly the same "
            "airport anemometers as the stations. Estimated gusts give occurrence only: their speeds are "
            "human estimates and are not used as values."
        ),
    }


def stations_payload(summary: dict) -> dict:
    regional = summary["regional_pooled_T"]
    qualifying = set(summary["qualifying"])
    names = [s["name"] for s in summary["stations"] if s["id"] in qualifying]
    features = []
    for s in summary["stations"]:
        if s["id"] not in qualifying:
            continue
        gev = s["fits_T"]["gev"]
        gum = s["fits_T"]["gumbel"]
        family, own = _station_curve(s["fits_T"])
        props = {
            # two GHCNh ids carry the name ALTUS AFB (USAF 723528 and 723520, about 40 km apart, different records)
            "label": s["name"].title() + (f" ({s['id']})" if names.count(s["name"]) > 1 else ""),
            "station": s["id"],
            "usaf": s.get("usaf"),
            "complete_years": s.get("complete_years"),
            "years": f"{s.get('complete_first')}–{s.get('complete_last')}",
            "fit_years": gev["n"],
            "gev_rp50": _lv(gev, "rp50"),
            "gev_rp100": _lv(gev, "rp100"),
            "gumbel_rp50": _lv(gum, "rp50"),
            "gumbel_rp100": _lv(gum, "rp100"),
            "gev_xi": _r(gev.get("xi"), 3),
            "regional_gev_rp50": _r(regional["gev"]["levels"]["rp50"], 1),
            "regional_gev_rp100": _r(regional["gev"]["levels"]["rp100"], 1),
            "regional_gumbel_rp50": _r(regional["gumbel"]["levels"]["rp50"], 1),
            "regional_gumbel_rp100": _r(regional["gumbel"]["levels"]["rp100"], 1),
            "nist_file": bool(s.get("nist_file")),
            "standardisation": s.get("standardisation"),
            "curve": {
                "return_periods": list(RPS),
                "values": [_lv(own, f"rp{t}", 2) for t in RPS],
                "unit": "m/s",
                "note": (
                    f"{family.upper() if family == 'gev' else 'Gumbel (the GEV fit failed)'} fitted to "
                    f"{own['n']} thunderstorm annual maxima (3-s gust, 10 m, open terrain), "
                    "crc-framework; the panel also gives Gumbel and the regional pooled curve."
                ),
            },
        }
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [s["longitude"], s["latitude"]]},
                "properties": props,
            }
        )
    features.sort(key=lambda f: f["properties"]["label"])
    return {"type": "FeatureCollection", "features": features}


def card(summary: dict, layer: dict) -> dict:
    regional = summary["regional_pooled_T"]
    return {
        "name": "Convective wind on the hail page: Storm Events gust reports per cell and gust stations",
        "built_at": layer["built_at"],
        "files": [
            "cells.json",
            "stations.geojson",
            "gust_regions.geojson",
            "gust_region_stations.geojson",
            "gust_region_plants.geojson",
        ],
        "sources": [
            {
                "what": "Thunderstorm wind reports (MG, EG), NOAA NCEI Storm Events Database",
                "url": "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/",
                "card": "data/wind/storm_events_gusts_layer.card.json",
            },
            {
                "what": "Climate divisions (nClimDiv boundaries), NOAA NCEI",
                "url": "https://www.ncei.noaa.gov/pub/data/cirs/climdiv/CONUS_CLIMATE_DIVISIONS.shp.zip",
                "card": "data/cache/climdiv/CONUS_CLIMATE_DIVISIONS.shp.json",
            },
            {
                "what": "Hourly station records (METAR peak wind remarks), NOAA GHCNh",
                "url": "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year/",
                "card": "data/wind/station_gusts.card.json",
            },
        ],
        "licence": "U.S. government works; NOAA asks for attribution",
        "attribution": "NOAA National Centers for Environmental Information",
        "coverage": {
            "box": summary["box"],
            "report_years": layer["years"],
            "cells": len(layer["cells"]),
            "stations": len(summary["qualifying"]),
            "station_years_pooled": regional["gev"]["n"],
        },
        "known_biases": [
            "Regional screening: a cell is about 253 km².",
            "Report-based: an empty cell may be unobserved, not calm. Reports follow people and roads.",
            "Estimated gusts (EG) give occurrence only; their speeds are human estimates and are not shown "
            "as values.",
            "Measured gusts (MG) here are mostly the airport anemometers that also make the station curves.",
            "Station gusts are 3-s gusts at 10 m in open terrain after the standardisation in "
            "docs/algorithms.md §38 (Durst ×1.03 before the sonic sensor, height factor from the NIST files); "
            "stations without a NIST file assume 10 m [P].",
            f"A station curve stands for its own site; the single regional curve pools all {len(summary['qualifying'])} "
            "stations (report 7w §10 compares the two at every plant).",
            *(
                f"Excluded from the fits and pools: {sid}: {why}"
                for sid, why in summary.get("excluded", {}).items()
            ),
            "Gust regions: NOAA climate divisions merged until each holds 3 or more qualifying stations and "
            "60 or more station-years [P], the neighbour chosen by the lowest Hosking-Wallis H1 [P]; a region's "
            "curve is the index flood (growth curve of x / station mean times the region's index, the record-length-"
            "weighted mean of the station means) [D] 2026-12-13; the raw pool is the sensitivity (docs/algorithms.md §38).",
        ],
        "versions": summary["versions"],
    }


#: one colour per region, in region order (R1 holds the most station-years)
REGION_COLOURS = (
    [42, 120, 214],
    [235, 104, 52],
    [27, 160, 110],
    [190, 80, 160],
    [150, 120, 30],
    [90, 90, 200],
    [200, 60, 60],
    [40, 150, 170],
)


def _levels(fits: dict) -> dict:
    return {
        f"{family}_{rp}": _r(fits[family]["levels"][rp], 1)
        for family in ("gev", "gumbel")
        for rp in ("rp50", "rp100")
    }


def _spread(region: dict, level: str) -> str:
    s = region["station_spread"].get(level)
    return f"{s['min']:.1f} to {s['max']:.1f} (median {s['median']:.1f})" if s else "–"


def regions_payloads(summary: dict) -> dict[str, dict]:
    """The Gust regions layer: region outlines, stations coloured by region, plants linked to their region."""
    result = summary["regions"]
    names = {s["station"]: s["name"].title() for s in summary["stations"]}
    by_station = {s["station"]: s for s in summary["stations"]}
    colour = {
        r["id"]: REGION_COLOURS[i % len(REGION_COLOURS)] for i, r in enumerate(result["regions"])
    }
    plants_in = {
        r["id"]: sum(1 for v in result["plant_region"].values() if v == r["id"])
        for r in result["regions"]
    }
    from shapely.geometry import shape

    bounds = {
        r["id"]: [round(v, 3) for v in shape(r["geometry"]).bounds] for r in result["regions"]
    }
    regions, stations, plants = [], [], []
    for r in result["regions"]:
        geom = shape(r["geometry"])
        centre = geom.representative_point()
        het = r["heterogeneity"]
        lv = _levels(r["curve_T"])
        props = {
            "label": f"{r['id']} {r['name']}",
            "region": r["id"],
            "color": colour[r["id"]],
            "centre": [round(centre.x, 4), round(centre.y, 4)],
            "bounds": bounds[r["id"]],
            "divisions": ", ".join(r["divisions"]),
            "attached_divisions": ", ".join(r["attached_divisions"]) or None,
            "stations_in_region": ", ".join(names[s] for s in r["stations"]),
            "station_count": len(r["stations"]),
            "station_years": r["station_years"],
            "plants_in_region": plants_in[r["id"]],
            "H1": None if het.get("H1") is None else round(het["H1"], 2),
            "homogeneity": het.get("verdict"),
            "flags": "; ".join(r["flags"]) or None,
            **{f"region_{k}": v for k, v in lv.items()},
            "index_ms": _r(r["index_flood"]["index_ms"], 1),
            "raw_gev_rp50": _r(r["raw_pooled_T"]["gev"]["levels"]["rp50"], 1),
            "raw_gumbel_rp50": _r(r["raw_pooled_T"]["gumbel"]["levels"]["rp50"], 1),
            "spread_gev_rp50": _spread(r, "gev_rp50"),
            "spread_gev_rp100": _spread(r, "gev_rp100"),
            "spread_gumbel_rp50": _spread(r, "gumbel_rp50"),
            "spread_gumbel_rp100": _spread(r, "gumbel_rp100"),
            "curve": {
                "return_periods": list(RPS),
                "values": [_r(r["curve_T"]["gev"]["levels"][f"rp{t}"], 2) for t in RPS],
                "unit": "m/s",
                "note": f"Index flood: GEV (crc-framework) fitted to the {r['station_years']} pooled thunderstorm annual maxima of the region's {len(r['stations'])} stations, each divided by its station's mean, times the region's index {r['index_flood']['index_ms']:.1f} m/s.",
            },
        }
        regions.append({"type": "Feature", "geometry": r["geometry"], "properties": props})
        for sid in r["stations"]:
            st = by_station[sid]
            d = r["discordancy"].get(sid)
            own = st.get("fits_T")  # none for a station in its region's pool only (W-e)
            stations.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [st["longitude"], st["latitude"]]},
                    "properties": {
                        "label": f"{names[sid]} ({sid})",
                        "region": f"{r['id']} {r['name']}",
                        "color": colour[r["id"]],
                        "fit": bounds[r["id"]],
                        "division": st.get("division"),
                        "fit_years": own["gev"]["n"] if own else st.get("T_sample_years"),
                        "pool_only": None if own else st.get("region_only"),
                        "station_gev_rp50": _lv(own["gev"], "rp50") if own else None,
                        "station_gev_rp100": _lv(own["gev"], "rp100") if own else None,
                        "station_gumbel_rp50": _lv(own["gumbel"], "rp50") if own else None,
                        "station_gumbel_rp100": _lv(own["gumbel"], "rp100") if own else None,
                        **{f"region_{k}": v for k, v in lv.items()},
                        "discordancy": None if d is None else round(d, 2),
                        "curve": {
                            "return_periods": list(RPS),
                            "values": [_lv(_station_curve(own)[1], f"rp{t}", 2) for t in RPS],
                            "unit": "m/s",
                            "note": "This station's own GEV (Gumbel where the GEV fit failed); the "
                            "region's curve is in the panel beside it.",
                        }
                        if own
                        else None,
                    },
                }
            )
    for pl in summary["plants"]:
        r = next(x for x in result["regions"] if x["id"] == pl["region"])
        lv = _levels(r["curve_T"])
        plants.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [pl["longitude"], pl["latitude"]]},
                "properties": {
                    "label": pl["name"],
                    "asset_id": pl["asset_id"],
                    "region": f"{r['id']} {r['name']}",
                    "color": colour[r["id"]],
                    "fit": bounds[r["id"]],
                    "how": (
                        f"The plant takes its region's index-flood curve: GEV and Gumbel fitted to the {r['station_years']} "
                        f"thunderstorm annual maxima of the {len(r['stations'])} stations in {r['id']}, each divided by its "
                        f"station's mean, times the region's index {r['index_flood']['index_ms']:.1f} m/s (the plant has no "
                        "station, so it takes the region's index: the record-length-weighted mean of the station means). "
                        "The stations' own values give the spread beside it; the raw pool and the 3-station "
                        "distance-weighted value are for comparison only."
                    ),
                    **{f"region_{k}": v for k, v in lv.items()},
                    "spread_gev_rp50": _spread(r, "gev_rp50"),
                    "spread_gumbel_rp50": _spread(r, "gumbel_rp50"),
                    "raw_gev_rp50": _r(r["raw_pooled_T"]["gev"]["levels"]["rp50"], 1),
                    "raw_gumbel_rp50": _r(r["raw_pooled_T"]["gumbel"]["levels"]["rp50"], 1),
                    "idw_gev_rp50": _r(pl.get("T_gev_rp50"), 1),
                    "idw_gumbel_rp50": _r(pl.get("T_gumbel_rp50"), 1),
                    "curve": {
                        "return_periods": list(RPS),
                        "values": [_r(r["curve_T"]["gev"]["levels"][f"rp{t}"], 2) for t in RPS],
                        "unit": "m/s",
                        "note": f"The region's index-flood GEV ({r['id']}).",
                    },
                },
            }
        )
    plants.sort(key=lambda f: f["properties"]["label"])
    stations.sort(key=lambda f: f["properties"]["label"])
    fc = lambda features: {"type": "FeatureCollection", "features": features}  # noqa: E731
    return {
        "gust_regions.geojson": fc(regions),
        "gust_region_stations.geojson": fc(stations),
        "gust_region_plants.geojson": fc(plants),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wind", type=Path, default=Path("data/wind"))
    parser.add_argument("--site", type=Path, default=Path("site/data/wind"))
    args = parser.parse_args(argv)
    summary = json.loads((args.wind / "summary.json").read_text())
    layer = json.loads((args.wind / "storm_events_gusts_layer.json").read_text())
    args.site.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.site / "cells.json", cells_payload(layer))
    write_json_atomic(args.site / "stations.geojson", stations_payload(summary))
    write_json_atomic(args.site / "card.json", card(summary, layer))
    if "regions" in summary:
        for name, payload in regions_payloads(summary).items():
            write_json_atomic(args.site / name, payload)
    print(f"wrote {args.site}: {len(layer['cells'])} cells, {len(summary['qualifying'])} stations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
