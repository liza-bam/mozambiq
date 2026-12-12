"""The validation-tier checks run on what the regression runs read (plan §4).

One function per source reads the cached files, puts the values in the units it states, and
calls the pure checks of ``checks``. Nothing is downloaded. Each says what it reads: crc-sdk's
own output where the cache holds what a user receives, and otherwise the publisher's files
through this project's reference readers, where the regression runs found crc-sdk's output
identical to them.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..assessments.ghcnh import SAMPLE as GHCNH_STATIONS
from ..assessments.jrc_flood import REGRESSION_AREAS
from ..reference import ghcnh as ghcnh_ref
from ..reference import ibtracs as ibtracs_ref
from ..reference import jrc_flood as jrc_ref
from ..reference import nex as nex_ref
from . import checks as c

Log = Callable[[str], None]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verified(path: Path, sidecar: Path) -> dict[str, Any]:
    """The sidecar's provenance after the bytes on disk were hashed and found the same."""
    record = json.loads(sidecar.read_text(encoding="utf-8"))
    found = _sha256(path)
    if record.get("sha256") and found != record["sha256"]:
        raise RuntimeError(f"{path} has changed on disk since it was fetched")
    return {"url": record.get("url", ""), "sha256": found, "bytes": path.stat().st_size,
            "retrieved_at": record.get("retrieved_at", "")}  # fmt: skip


def _group(role: str, files: list[dict[str, Any]]) -> dict[str, Any]:
    """Many files as one input: count, bytes and a checksum of their names and checksums."""
    digest = hashlib.sha256()
    for f in sorted(files, key=lambda f: f["url"]):
        digest.update(f"{f['url']}\0{f['sha256']}\n".encode())
    return {"role": role, "files": len(files), "bytes": sum(f["bytes"] for f in files),
            "sha256": digest.hexdigest(), "sha256_of": "the sorted list of addresses and sha256",
            "retrieved_at": max((f["retrieved_at"] for f in files), default="")}  # fmt: skip


def versions(folder: Path) -> dict[str, str]:
    return json.loads((folder / "versions.json").read_text(encoding="utf-8"))


# =============================================================================== JRC flood maps
def jrc(cache: Path, evidence_record: Path, log: Log = print) -> dict[str, Any]:
    folder = cache / "jrc-flood"
    out: dict[str, Any] = {"versions": versions(folder), "inputs": [], "checks": [], "areas": []}
    rules = jrc_ref.Rules()
    for area in REGRESSION_AREAS:
        log(f"jrc-flood {area.id}")
        copy = jrc_ref.Copy(area.dataset, folder, live=False)
        periods = jrc_ref.periods(copy.index(), copy.layout)
        if copy.layout == "tiled":
            tiles = jrc_ref.tiles_for(json.loads(copy.text("tile_extents.geojson")), area.bounds)
        else:
            tiles = [""]
        frames = []
        for tile in tiles:
            names = [jrc_ref.depth_name(copy.layout, p, tile) for p in periods]
            first = jrc_ref.Tiff(copy.file(names[0]))
            window = first.window(area.bounds, rules)
            if window is None:
                first.close()
                continue
            layers = []
            for name in names:
                with jrc_ref.Tiff(copy.file(name)) as tiff:
                    raw = tiff.read(window)
                    layers.append(jrc_ref.depths(raw[None], tiff.nodata, rules)[0].astype(
                        np.float32))  # fmt: skip
            label = tile or "continental"
            grid = c.Grid(label, first.left, first.top, first.dx, first.dy, window[0], window[1])
            first.close()
            frames.append((grid, np.stack(layers)))
        if not frames:
            raise RuntimeError(f"{area.id}: no tile meets the box")
        per_tile: list[list[c.Result]] = []
        pixels = 0
        for grid, stack in frames:
            wet, falls = c.jrc_masks(stack)
            deliverable = wet & ~falls
            pixels += int(wet.size)
            per_tile.append([
                c.jrc_monotone_publisher(stack, periods, grid),
                c.jrc_ceiling(stack, periods, grid, deliverable),
                c.jrc_spike(stack, periods, grid, deliverable),
            ])  # fmt: skip
        frames.clear()
        rows = folder / "framework" / area.id / "rows.parquet"
        run = json.loads((rows.parent / "run.json").read_text(encoding="utf-8"))
        import pyarrow.compute as pc
        import pyarrow.parquet as pq

        table = pq.read_table(rows, columns=["support_id", "probabilities", "values"])
        knots = table["values"].combine_chunks()
        values = knots.flatten().to_numpy(zero_copy_only=False).astype(float)
        lengths = pc.list_value_length(knots).to_numpy(zero_copy_only=False).astype(np.int64)
        probs = table["probabilities"].combine_chunks().flatten().to_numpy(zero_copy_only=False)
        ends = np.cumsum(lengths)
        inner = np.ones(max(len(probs) - 1, 0), bool)
        inner[(ends - 1)[(ends - 1) < len(inner)]] = False
        if (np.diff(probs)[inner] <= 0).any():
            raise RuntimeError(f"{area.id}: crc-sdk's knots are not in rising probability")
        if (lengths < 1).any():
            raise RuntimeError(f"{area.id}: a row of crc-sdk's output has no knot")
        peak_rows = np.maximum.reduceat(values, ends - lengths) if len(values) else np.zeros(0)
        ids = table["support_id"].to_pylist()
        monotone, ceiling, spike = (c.merge([t[i] for t in per_tile]) for i in range(3))
        results = [
            monotone,
            c.jrc_monotone_delivered(values, lengths, ids),
            ceiling,
            spike,
        ]
        if len(per_tile) > 1:
            spike.note = (f"The box meets {len(per_tile)} of the publisher's tiles; each tile's "
                          "window is screened on its own, so pixels on the seam are border "
                          "pixels and are not examined.")  # fmt: skip
        results[2].numbers["delivered_rows_above_ceiling"] = int(
            (peak_rows > c.JRC_CEILING_M).sum()
        )
        results[0].numbers["crc_sdk_reports_skipped"] = run.get("counts", {}).get("skipped")
        for r in results:
            r.check = f"{r.check}[{area.id}]"
        results.append(_stream_not_checked(area.id))
        fema = _fema(area.id, evidence_record)
        if fema is not None:
            results.append(fema)
        out["checks"] += results
        out["areas"].append({"area": area.id, "title": area.title, "bounds": list(area.bounds),
                             "dataset": area.dataset, "pixels": pixels,
                             "return_periods": periods,
                             "crc_sdk_rows": int(len(lengths)),
                             "crc_sdk_run_retrieved": _first_retrieved(run)})  # fmt: skip
        out["inputs"].append(copy.provenance() | {"role": f"publisher files, {area.id}"})
        out["inputs"].append({"role": f"crc-sdk output, {area.id}", "url": str(rows.name),
                              "sha256": _sha256(rows), "bytes": rows.stat().st_size})  # fmt: skip
        del table, values
    return out


def _first_retrieved(run: dict[str, Any]) -> str:
    times = [r.get("retrieved_at") or "" for i in run.get("identities", [])
             for r in i.get("resources", [])]  # fmt: skip
    return max(times, default="")


def _stream_not_checked(area: str) -> c.Result:
    return c.not_checked(
        f"stream-distance[{area}]",
        "screen",
        "validation",
        "A wet pixel far from any mapped stream, or high above it.",
        "distance and height to be set with a stream layer",
        "P",
        "Not checked: the cache holds no stream layer (plan §4 sets the threshold with one).",
    )


def _fema(area: str, record_path: Path) -> c.Result | None:
    if not record_path.exists():
        return None
    record = json.loads(record_path.read_text(encoding="utf-8"))
    for comp in record.get("comparisons", ()):
        if comp.get("id") == f"fema[{area}]":
            source = (f"{record_path.name} of the V8.3 run ({record.get('run_at', '')}, "
                      f"crc-sdk {record.get('versions', {}).get('crc-sdk', '?')}); FEMA NFHL "
                      f"retrieved {comp.get('evidence', {}).get('retrieved_at', '')}")  # fmt: skip
            r = c.fema_overlap(area, comp.get("numbers", []), source)
            r.check = f"fema-overlap[{area}]"
            r.note = (
                "Carried from the V8.3 comparison record, not recomputed; it describes the "
                "publisher's 100-year map. Limits: " + " ".join(comp.get("limits", []))
            )
            return r
    return None


# =============================================================================== NEX-GDDP-CMIP6
NEX_MODEL, NEX_MEMBER = "ACCESS-CM2", "r1i1p1f1"
NEX_PERIODS = (("historical", 2014), ("ssp585", 2050))
TEXAS = (-106.645646, 25.837377, -93.508292, 36.500704)
KELVIN = 273.15
SECONDS_PER_DAY = 86400.0


def _nex_block(
    folder: Path, variable: str, scenario: str, year: int
) -> tuple[np.ndarray, c.Cells, dict[str, Any]]:
    name = f"{variable}_day_{NEX_MODEL}_{scenario}_{NEX_MEMBER}_gn_{year}_v2.0"
    path = folder / "reference" / f"{name}.nc"
    box = nex_ref.read_box(path, variable, TEXAS, year)
    values = np.asarray(box["values"], float)
    for fill in box["fills"]:
        values[values == fill] = np.nan
    unit = box["variable_attrs"].get("units", "")
    start = date(year, 1, 1)
    dates = [(start + timedelta(days=int(o))).isoformat() for o in box["day_offsets"]]
    cells = c.Cells(dates, box["lat"], box["lon"])
    return values, cells, {"unit": unit, "input": _verified(path, path.with_suffix(".json"))}


def nex(cache: Path, log: Log = print) -> dict[str, Any]:
    folder = cache / "nex-gddp-cmip6"
    out: dict[str, Any] = {"versions": versions(folder), "inputs": [], "checks": [], "units": {}}
    for scenario, year in NEX_PERIODS:
        log(f"nex {scenario} {year}")
        tx, cells, mx = _nex_block(folder, "tasmax", scenario, year)
        tn, _, mn = _nex_block(folder, "tasmin", scenario, year)
        pr, _, mp = _nex_block(folder, "pr", scenario, year)
        for m, want in ((mx, "K"), (mn, "K"), (mp, "kg m-2 s-1")):
            if m["unit"] != want:
                raise RuntimeError(f"NEX unit {m['unit']!r}, expected {want!r}")
            out["inputs"].append({"role": "publisher file"} | m["input"])
        out["units"] = {"tasmax": "K -> °C (minus 273.15)", "tasmin": "K -> °C (minus 273.15)",
                        "pr": "kg m-2 s-1 -> mm/day (times 86400)"}  # fmt: skip
        tx_c, tn_c, pr_mm = tx - KELVIN, tn - KELVIN, pr * SECONDS_PER_DAY
        results = [
            c.nex_tmax_ge_tmin(tx_c, tn_c, cells),
            c.nex_pr_nonnegative(pr_mm, cells),
            c.in_range("tasmax", tx_c, c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", cells),
            c.in_range("tasmin", tn_c, c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", cells),
            c.in_range("pr", pr_mm, 0.0, c.WMO_RAIN_24H_MM, "mm/day", cells),
            c.nex_pr_extreme(pr_mm, cells),
            c.nex_tasmax_jump(tx_c, cells),
        ]
        results[0].note = (
            "NASA's technical note for v2.0 says tasmax and tasmin values were swapped in grid "
            "cells where tx<tn (sections 4.3.8 and 4.3.9; docs/validation/references/"
            "nex-gddp-cmip6-v2/), so in v2.0 files this invariant likely holds by construction."
        )
        for r in results:
            r.check = f"{r.check}[{scenario}-{year}]"
            r.numbers["cells"] = len(cells.lats) * len(cells.lons)
            r.numbers["days"] = len(cells.dates)
        out["checks"] += results
        del tx, tn, pr, tx_c, tn_c, pr_mm
    out["checks"] += _nex_delivered(folder)
    out["checks"].append(_nex_ensemble(folder))
    return out


DELIVERED = {
    "txx": ("annual_maximum_daily_maximum_temperature", c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C"),
    "tnn": ("annual_minimum_daily_minimum_temperature", c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C"),
    "rx1day": ("annual_maximum_daily_precipitation", 0.0, c.WMO_RAIN_24H_MM, "mm"),
}


def _answers(folder: Path, stem: str) -> pd.DataFrame | None:
    path = folder / "framework" / "installed" / "answers" / f"{stem}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    frame = pd.DataFrame(data["rows"])
    frame["model"] = data["request"]["model"]
    return frame


def _nex_delivered(folder: Path) -> list[c.Result]:
    """The ranges on what crc-sdk delivers: its annual indicators over Texas (°C, mm)."""
    results = []
    for scenario, year in NEX_PERIODS:
        for recipe, (_, low, high, unit) in DELIVERED.items():
            frame = _answers(folder, f"{recipe}-{scenario}-{year}")
            if frame is None:
                continue
            v = pd.to_numeric(frame["value"], errors="coerce").to_numpy(float)[None, :, None]
            cells = c.Cells([str(year)], frame["support_id"].tolist(), [0.0])
            r = c.in_range(recipe, v, low, high, unit, cells, what="cells delivered by crc-sdk")
            for item in r.flagged_items:
                item["support_id"] = item.pop("lat")
                item.pop("lon", None)
            r.check = f"range[delivered-{recipe}-{scenario}-{year}]"
            results.append(r)
    return results


def _nex_ensemble(folder: Path) -> c.Result:
    stems = ("rx1day-historical-2014", "bcc-csm2-mr-rx1day-historical-2014")
    frames = [f for f in (_answers(folder, stem) for stem in stems) if f is not None]
    models = sorted({m for f in frames for m in f["model"]})
    rule = ("One model's annual maximum at a cell and year far from the other models' (robust "
            "z-score of rx1day, leave one out).")  # fmt: skip
    if not frames:
        why = "No crc-sdk answers in the cache."
        return c.not_checked(
            "ensemble-outlier", "screen", "uncertainty", rule, f"|z| > {c.ROBUST_Z:g}", "P", why
        )
    table = pd.concat(frames, ignore_index=True)
    table = table.rename(columns={"support_id": "cell", "time": "year"})
    table["value"] = pd.to_numeric(table["value"], errors="coerce")
    r = c.nex_ensemble_outlier(table[["model", "cell", "year", "value"]])
    r.numbers["models_in_cache"] = models
    if r.examined == 0:
        r.checked = False
        r.note = (
            f"Not checked: the cache holds crc-sdk's rx1day for {len(models)} models "
            f"({', '.join(models)}), 2014 only; the robust z needs at least "
            f"{c.MIN_MODELS} other models. The check ran and examined nothing."
        )
    return r


# =============================================================================== GHCNh
GHCNH_ELEMENTS = {
    # element: (low, high, unit, source of the bound)
    "temperature": (c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", c.WMO_SOURCE),
    "dew_point_temperature": (c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", c.WMO_SOURCE),
    "sea_level_pressure": (c.WMO_SLP_LOWEST_HPA, c.WMO_SLP_HIGHEST_HPA, "hPa", c.WMO_SOURCE),
    "wind_speed": (0.0, c.WMO_GUST_MS, "m/s", c.WMO_SOURCE + " (maximum gust as the ceiling)"),
    "wind_gust": (0.0, c.WMO_GUST_MS, "m/s", c.WMO_SOURCE),
    "precipitation": (0.0, c.WMO_RAIN_60MIN_MM, "mm",
                      c.WMO_SOURCE + " (greatest 60-min rainfall; GHCNh totals are nominally "
                      "for the hour)"),
}  # fmt: skip
GHCNH_UNITS_SOURCE = ("NOAA, GHCNh documentation v1.1.0 (10 March 2026), section IV, Table 1 "
                      "(docs/validation/references/ghcnh-documentation/)")  # fmt: skip


#: quality codes kept as categories (memory); any other code is written "?"
QUALITY_CODES = ["", "?", *"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"]


def _ghcnh_files(folder: Path) -> list[Path]:
    wanted = set(GHCNH_STATIONS)
    return sorted(p for p in (folder / "reference" / "parquet").glob("GHCNh_*.parquet")
                  if p.name.split("_")[1] in wanted)  # fmt: skip


def ghcnh(cache: Path, log: Log = print) -> dict[str, Any]:
    import duckdb

    folder = cache / "ghcnh"
    out: dict[str, Any] = {"versions": versions(folder), "inputs": [], "checks": []}
    files = _ghcnh_files(folder)
    rules = ghcnh_ref.Rules1()
    parts: dict[str, list[pd.DataFrame]] = {e: [] for e in GHCNH_ELEMENTS}
    annual, provenance = [], []
    cols = ", ".join(f'"{e}", "{e}_Quality_Code"' for e in GHCNH_ELEMENTS)
    with duckdb.connect() as con:
        for n, path in enumerate(files):
            if n % 100 == 0:
                log(f"ghcnh {n}/{len(files)}")
            provenance.append(_verified(path, path.with_suffix(".json")))
            station, year = path.stem.split("_")[1], int(path.stem.split("_")[2])
            frame = con.execute(
                f'SELECT "STATION", "DATE", "LATITUDE", "LONGITUDE", "temperature_Source_Code", '
                f"{cols} FROM read_parquet(?)", [str(path)]).df()  # fmt: skip
            time = pd.to_datetime(frame["DATE"], errors="coerce", utc=True)
            for element in GHCNH_ELEMENTS:
                part = pd.DataFrame({
                    "station": station, "time": time,
                    "value": pd.to_numeric(frame[element], errors="coerce"),
                    "quality": frame[f"{element}_Quality_Code"].fillna("").astype(str),
                })  # fmt: skip
                if element == "temperature":
                    part["accepted"] = [
                        ghcnh_ref.accepted(v if v == v else None, q, s, rules)[0]
                        for v, q, s in zip(frame["temperature"], frame["temperature_Quality_Code"],
                                           frame["temperature_Source_Code"], strict=True)
                    ]  # fmt: skip
                part = part.dropna(subset=["value", "time"])
                part["station"] = pd.Categorical(part["station"], categories=GHCNH_STATIONS)
                quality = part["quality"].where(part["quality"].isin(QUALITY_CODES), "?")
                part["quality"] = pd.Categorical(quality, categories=QUALITY_CODES)
                parts[element].append(part)
            reports = ghcnh_ref.read_parquet(path)
            got = ghcnh_ref.annual_rows(reports, station, year, rules, fraction=ANNUAL_FRACTION)
            for row in got["rows"]:
                annual.append({"station": station, "year": year, "lat": row["latitude"],
                               "lon": row["longitude"], "value": row["value_max"],
                               "complete": row["complete"]})  # fmt: skip
    out["inputs"].append(_group("publisher files (NOAA GHCNh Parquet, by year)", provenance))
    for element, (low, high, unit, source) in GHCNH_ELEMENTS.items():
        frame = pd.concat(parts[element], ignore_index=True)
        out["checks"].append(c.station_range(frame, element, low, high, unit, source))
        if element in c.GHCNH_STEP:
            out["checks"].append(c.station_step(frame, element, c.GHCNH_STEP[element], unit))
        if element == "temperature":
            out["checks"].append(c.station_stuck(frame))
        parts[element] = []
    table = pd.DataFrame(annual)
    r = c.station_neighbour_outlier(table)
    r.numbers |= {"station_years": int(len(table)),
                  "with_an_annual_value": int(table["value"].notna().sum()) if len(table) else 0,
                  "coverage": f"Coverage.minimum_fraction({ANNUAL_FRACTION})"}  # fmt: skip
    out["checks"].append(r)
    out["station_files"] = len(files)
    return out


#: the annual maximum is crc-sdk's ``annual_maximum_daily_maximum_temperature`` under
#: ``Coverage.minimum_fraction(0.9)``, recomputed by the reference reader (V9: identical)
ANNUAL_FRACTION = 0.9


# =============================================================================== IBTrACS
IBTRACS_AGENCIES = tuple(a for a in ibtracs_ref.AGENCIES if a != "WMO")


def ibtracs(cache: Path, log: Log = print) -> dict[str, Any]:
    folder = cache / "ibtracs"
    path = folder / "reference" / "ALL.csv"
    out: dict[str, Any] = {"versions": versions(folder), "inputs": [], "checks": []}
    out["inputs"].append({"role": "publisher file (NOAA ALL CSV)"}
                         | _verified(path, path.with_suffix(".json")))  # fmt: skip
    cols = ["SID", "NAME", "ISO_TIME"] + [f"{a}_{x}" for a in IBTRACS_AGENCIES
                                          for x in ("LAT", "LON")]  # fmt: skip
    log("ibtracs: reading the CSV")
    frame = pd.read_csv(path, usecols=cols, skiprows=[1], dtype=str, keep_default_na=False)
    time = pd.to_datetime(frame["ISO_TIME"], format="%Y-%m-%d %H:%M:%S")
    long = []
    for agency in IBTRACS_AGENCIES:
        lat = pd.to_numeric(frame[f"{agency}_LAT"].str.strip(), errors="coerce")
        lon = pd.to_numeric(frame[f"{agency}_LON"].str.strip(), errors="coerce")
        keep = lat.notna() & lon.notna()
        long.append(pd.DataFrame({"sid": frame["SID"][keep], "name": frame["NAME"][keep],
                                  "agency": agency, "time": time[keep], "lat": lat[keep],
                                  "lon": lon[keep]}))  # fmt: skip
    points = pd.concat(long, ignore_index=True)
    del frame, long
    log(f"ibtracs: {len(points)} agency positions")
    speed = c.track_speed(points)
    spread = c.agency_spread(points)
    for r in (speed, spread):
        r.numbers["agencies"] = list(IBTRACS_AGENCIES)
    out["checks"] += [speed, spread, c.not_checked(
        "wind-pressure", "screen", "consistency",
        "Wind against pressure, far from a published wind-pressure relation.",
        "relation to be cited", "S",
        "Not checked: no wind-pressure relation is filed under docs/validation/references/ "
        "with its passage; the plan asks for a cited one.",
    )]  # fmt: skip
    out["positions"] = int(len(points))
    return out
