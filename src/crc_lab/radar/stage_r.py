# ruff: noqa: E501
"""``python -m crc_lab.radar.stage_r``: Stage R (radar hail) in the core box, steps R.1-R.7.

The core box is the pilot box by default and the northern-Texas study area with
``CRC_RADAR_AREA=north`` (``area.py``); the study area writes to ``data/assets/radar_r_north/``,
``docs/reports/8-radar-hail-north.data.json`` and ``docs/data-cards/radar-north/``. With
``CRC_RADAR_AREA=texas`` (Stage S) the plants are the whole state's, calibrated as the north
(``area.CAL_CORE``); the north's three bands keep their plants and the others get the southern bands
(``SOUTH_BANDS``); outputs go to ``data/assets/radar_r_texas/``,
``docs/reports/8-radar-hail-texas.data.json`` and ``docs/data-cards/radar-texas/``.

Reads the caches pulled by ``myrorss``, ``mrms`` / ``mrms_isu``, ``daytime`` and ``envfilter``,
the population tiles, the Storm Events table and the plant table; writes

* ``data/assets/radar_r/``: pairs, swath catalogue, event set, event-loss table, per-plant loss
  (git-ignored, rebuilt by this command);
* ``docs/reports/7-radar-hail.data.json``: every number the report quotes (committed);
* ``docs/data-cards/radar/*.md``: one data card per dataset (committed).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import time
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.impacts import pv_hail_v1_loss
from crc_lab.radar import (
    analysis,
    area,
    cards,
    convert,
    envfilter,
    events,
    gridrad,
    lightning,
    pairs,
    popmask,
    swaths,
)
from crc_lab.radar.daytime import FOCUS
from lab_common.texas import write_json_atomic

OUT = Path(f"data/assets/radar_r{area.SUFFIX}")
SUMMARY = Path(
    "docs/reports/7-radar-hail.data.json"
    if area.NAME == "focus"
    else f"docs/reports/8-radar-hail-{area.NAME}.data.json"
)
YEARS = 10000  # synthetic years [P]
SEED = 1
THRESHOLDS_MESH = (25.0, 38.0, 51.0)
THRESHOLDS_SIZE = (25.4, 50.8)
RETURN_PERIODS = (10, 25, 50, 100)
DALLAS_CELL = (
    -97.0,
    32.75,
    -96.75,
    33.0,
)  # the 0.25 degree cell holding Dallas [P: cell edges assumed on quarter degrees]
VALIDATION_UNITS = 30
NIGHT_MIN_PAIRS = 30  # [P] fewest night pairs for a quantile fit


def units_for(cache: Path, res: int, min_area: float) -> np.ndarray:
    import h3

    doc = popmask.build(cache, FOCUS, min_area)
    mask = set(doc["mask_cells_r8"])
    if res == popmask.RES_UNIT:
        return np.array(doc["units_r6"], dtype=np.uint64), doc
    cells = popmask.box_cells(FOCUS, res)
    lat, lon = popmask.cell_centres(cells)
    inside = popmask.units_in_mask(mask, cells) & popmask.in_texas(lat, lon, cache)
    del h3
    return cells[inside], doc


#: pair tables of the comparison variants (lightning source), for the sensitivity runs
COMPARE_PAIRS: dict[str, pd.DataFrame] = {}


def step_pairs(root: Path, results: dict[str, Any]) -> pd.DataFrame:
    """Calibration pairs. Main: NLDN lightning (R3). Comparisons: no lightning rule and, when its
    cache exists, GOES GLM as the lightning source (``glm.py``)."""
    from crc_lab.radar import glm

    cache = root / "data/cache"
    events_path = root / "data/storm-events/events.parquet"
    out = {}
    main = None
    nldn = root / lightning.CACHE
    glm_cache = root / glm.CACHE
    use_lightning = (nldn / "days").exists()
    have_glm = (glm_cache / "days").exists()
    # [D] 2026-12-14 (Yuri): GOES GLM (open NODD terms) is the main lightning source where its cache
    # exists; NLDN is kept as a comparison (report 8 §2b). The pilot box has no GLM pull: NLDN.
    main_source = "glm" if have_glm else "nldn"
    results["lightning_main"] = main_source
    variants = [
        (6, popmask.MIN_AREA_KM2, main_source),
        (6, 50.0, main_source),
        (7, popmask.MIN_AREA_KM2, main_source),
    ]
    if use_lightning or have_glm:
        variants.append((6, popmask.MIN_AREA_KM2, None))
    if have_glm and use_lightning:
        variants.append((6, popmask.MIN_AREA_KM2, "nldn"))
    for res, min_area, source in variants:
        units, doc = units_for(cache, res, min_area)
        reader = None
        if source == "nldn" and use_lightning:
            reader = lightning.Lightning(nldn)
        elif source == "glm":
            reader = lightning.Lightning(glm_cache)
        p, info = pairs.build(
            root / "data/cache/mrms-daytime", events_path, units, FOCUS, res, lightning=reader
        )
        suffix = (
            ""
            if source == main_source
            else {None: "_no_lightning", "nldn": "_nldn", "glm": "_glm"}[source]
        )
        key = f"r{res}_min{int(min_area)}" + suffix
        out[key] = {
            "info": info,
            "mask_area_km2": doc["area_mask_km2"],
            "units_area_km2": round(
                len(units) * __import__("h3").average_hexagon_area(res, "km^2"), 1
            ),
            "counts": pairs.counts_by_class(p),
        }
        if source != main_source:
            out[key]["skill"] = convert.skill(p, pairs.SIZE_CLASSES_MM)
            out[key]["conversion"] = conversion_summary(p)
            COMPARE_PAIRS[source or "none"] = p
        elif res == 6 and min_area == popmask.MIN_AREA_KM2:
            main = p
            results["mask"] = {
                k: v for k, v in doc.items() if not isinstance(v, list) or k == "box"
            } | {"units_r6": len(doc["units_r6"])}
            mask_doc = doc
        else:
            out[key]["skill"] = convert.skill(p, pairs.SIZE_CLASSES_MM)
    results["pairs"] = out
    if (glm_cache / "days").exists() and use_lightning:
        units, _ = units_for(cache, 6, popmask.MIN_AREA_KM2)
        results["lightning_agreement"] = lightning_agreement(root, units, nldn, glm_cache)
        man = glm_cache / "manifest.json"
        if man.exists():
            m = json.loads(man.read_text())
            results["glm_pull"] = {k: v for k, v in m.items() if k not in ("source", "errors")} | {
                "errors": len(m.get("errors", []))
            }
    main.to_parquet(OUT / "pairs.parquet", index=False)
    write_json_atomic(OUT / "popmask.json", mask_doc)
    return main


def lightning_agreement(root: Path, units: np.ndarray, nldn: Path, glm_cache: Path) -> dict:
    """Masked daytime MESH pixels >= 19 mm: confirmed by NLDN, by GLM, by both, by neither."""
    a, b = lightning.Lightning(nldn), lightning.Lightning(glm_cache)
    files = analysis.day_files(root / "data/cache/mrms-daytime")
    grid = analysis.grid_of(files[0])
    rows, cols, cells = pairs.pixel_units(grid, FOCUS, popmask.RES_UNIT)
    unit_set = {int(u) for u in units}
    masked = np.zeros(grid["shape"], bool)
    masked[rows, cols] = [int(c) in unit_set for c in cells]
    n = {"both": 0, "nldn_only": 0, "glm_only": 0, "neither": 0}
    by_year: dict[int, dict[str, int]] = {}
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (pairs.FIRST_DAY <= day <= pairs.LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
            h = z["hour_index"]
        k = masked[r, c] & (v <= swaths.CAP_MM)
        if not k.any():
            continue
        x = a.confirmed(day, grid, r[k], c[k], h[k])
        y = b.confirmed(day, grid, r[k], c[k], h[k])
        y_counts = by_year.setdefault(day.year, {"pixels": 0, "nldn": 0, "glm": 0})
        y_counts["pixels"] += int(k.sum())
        y_counts["nldn"] += int(x.sum())
        y_counts["glm"] += int(y.sum())
        n["both"] += int((x & y).sum())
        n["nldn_only"] += int((x & ~y).sum())
        n["glm_only"] += int((~x & y).sum())
        n["neither"] += int((~x & ~y).sum())
    total = sum(n.values())
    return n | {
        "pixels": total,
        "agreement": round((n["both"] + n["neither"]) / total, 4) if total else None,
        "by_year": by_year,
        "nldn_days_missing": len(set(a.missing_days)),
        "glm_days_missing": len(set(b.missing_days)),
        "radius_km": lightning.RADIUS_KM,
    }


def conversion_summary(p: pd.DataFrame) -> dict[str, Any]:
    """Pairs used and fitted quantiles at reference MESH values (for comparisons)."""
    hits = p[(p["mesh_mm"] >= 19) & (p["report_mm"] > 0)]
    conv = convert.Conversion.fit(hits["mesh_mm"].to_numpy(), hits["report_mm"].to_numpy())
    return {
        "pairs": len(hits),
        "size_at_mesh": {
            f"{m:g}": [round(float(x), 1) for x in conv.quantiles(np.array([m]))[0]]
            for m in (25, 38, 51, 64, 76, 102, 127)
        },
    }


# Measured 2026-12-13 for the statewide pull estimates (report 7 §13.4):
HOURLY_FILE_BYTES = (
    44_651,
    121_539,
)  # mean size of MESH_Max_60min files, S3 listing of 2024-01-16 and 2023-06-24
FOCUS_DAYTIME_PULL_HOURS = (
    1.5  # wall time of the focus-box daytime pull (579 days, one restart after a stall)
)


def step_pull_facts(root: Path, results: dict[str, Any]) -> None:
    """Lightning pull summary and the bases of the statewide pull estimates (from the caches)."""
    from crc_lab.radar import daytime, mrms

    cache = root / "data/cache"
    man = root / lightning.CACHE / "manifest.json"
    if man.exists():
        m = json.loads(man.read_text())
        kept = sum(p.stat().st_size for p in (root / lightning.CACHE / "days").rglob("*.npz"))
        results["lightning_pull"] = {
            k: v for k, v in m.items() if k not in ("source", "errors")
        } | {
            "errors": len(m.get("errors", [])),
            "kept_mb": round(kept / 1e6, 1),
        }
    focus = daytime.candidate_days(cache / "mrms", daytime.FOCUS)
    texas = daytime.candidate_days(cache / "mrms", mrms.BOX)

    def area(b: tuple[float, float, float, float]) -> float:
        return (b[2] - b[0]) * (b[3] - b[1]) * np.cos(np.radians(0.5 * (b[1] + b[3])))

    done = sorted((cache / "gridrad-severe").glob("*.done"))
    results["statewide_pulls"] = {
        "focus_days": len(focus),
        "texas_days": len(texas),
        "new_days": len(set(texas) - set(focus)),
        "hourly_file_bytes_low": HOURLY_FILE_BYTES[0],
        "hourly_file_bytes_high": HOURLY_FILE_BYTES[1],
        "focus_pull_hours": FOCUS_DAYTIME_PULL_HOURS,
        "daytime_cache_mb": round(
            sum(p.stat().st_size for p in (cache / "mrms-daytime/days").rglob("*.npz")) / 1e6, 1
        ),
        "gridrad_focus_pull": [json.loads(p.read_text()) for p in done],
        "gridrad_cache_mb": round(
            sum(p.stat().st_size for p in (cache / "gridrad-severe/days").rglob("*.npz")) / 1e6, 1
        ),
        "texas_area_ratio": round(area(mrms.BOX) / area(swaths.WINDOW), 3),
    }


def step_night(root: Path, results: dict[str, Any]) -> None:
    """R13 night check: conversion fitted on night pairs, beside the daytime fit."""
    units, _ = units_for(root / "data/cache", 6, popmask.MIN_AREA_KM2)
    both, info = pairs.night_pairs(
        root / "data/cache/mrms",
        root / "data/cache/mrms-daytime",
        root / "data/storm-events/events.parquet",
        units,
        FOCUS,
        6,
    )
    info["min_pairs_for_a_fit"] = NIGHT_MIN_PAIRS
    if len(both) >= NIGHT_MIN_PAIRS:
        info |= conversion_summary(both.assign(mesh_mm=both["mesh_mm"]))
        info["median_ratio_report_to_mesh"] = round(
            float(np.median(both["report_mm"] / both["mesh_mm"])), 3
        )
    results["night_check"] = info


def step_convert(p: pd.DataFrame, results: dict[str, Any]) -> convert.Conversion:
    hits = p[(p["mesh_mm"] >= 19) & (p["report_mm"] > 0)]
    conv = convert.Conversion.fit(hits["mesh_mm"].to_numpy(), hits["report_mm"].to_numpy())
    results["conversion"] = conv.to_dict() | {
        "table": convert.binned_table(p, conv),
        "mesh_for_median": {f"{t:g}": conv.mesh_for_median(t) for t in pairs.SIZE_CLASSES_MM},
        "size_at_mesh": {
            f"{m:g}": [round(float(x), 1) for x in conv.quantiles(np.array([m]))[0]]
            for m in (25, 38, 51, 64, 76, 102, 127)
        },
    }
    results["skill"] = convert.skill(p, pairs.SIZE_CLASSES_MM)
    write_json_atomic(OUT / "conversion.json", results["conversion"])
    return conv


def step_catalogue(root: Path, results: dict[str, Any]) -> swaths.Catalogue:
    sites = swaths.nexrad_sites(swaths.fetch_sites(root / "data/cache/nexrad/nexrad-stations.txt"))
    cat = swaths.build(root, sites)
    results["eras"] = swaths.era_table(cat, "D1")
    results["era_map"] = swaths.era_map(cat, "D1")
    table = results["era_map"]
    probs = np.asarray(table["probabilities"])
    results["era_map_summary"] = (
        [
            {
                "probability": float(q),
                "myrorss_mm": round(float(np.interp(q, probs, table["myrorss_mm"])), 1),
                "mrms_mm": round(float(np.interp(q, probs, table["mrms_mm"])), 1),
            }
            for q in (0.25, 0.5, 0.75, 0.9, 0.99)
        ]
        if table["myrorss_mm"]
        else []
    )
    rng = cat.range_km
    results["r11"] = {
        "pixels": int(len(rng)),
        "range_km_p50": round(float(np.median(rng)), 1),
        "range_km_p90": round(float(np.quantile(rng, 0.9)), 1),
        "beam_m_p50": round(float(np.median(cat.beam_m)), 0),
        "beam_m_p90": round(float(np.quantile(cat.beam_m, 0.9)), 0),
        "radars": int(len(sites)),
    }
    if (root / "data/cache/gridrad-severe/days").exists():
        results["era_offsets"] = gridrad.era_offsets(root, swaths.DOMAINS["D1"])
    # domain homogeneity: MRMS swath-pixel area >= 29 mm per km² per year in the focus box and in the rings
    results["domains"] = domain_check(cat)
    return cat


def domain_check(cat: swaths.Catalogue) -> list[dict[str, Any]]:
    sw = cat.swaths
    years = sum(len(cat.days[e]) for e in swaths.MRMS_ERAS) / 365.25
    out = []
    prev = None
    for name, box in swaths.DOMAINS.items():
        area = (
            (box[3] - box[1])
            * 110.57
            * (box[2] - box[0])
            * 111.32
            * math.cos(math.radians((box[1] + box[3]) / 2))
        )
        m = sw[f"in_{name}"] & sw["era"].isin(swaths.MRMS_ERAS)
        idx = np.repeat(np.arange(len(sw)), np.diff(cat.start))
        px = cat.mesh[m.to_numpy()[idx]]
        n = int(m.sum())
        row = {
            "domain": name,
            "box": list(box),
            "area_km2": round(area, 0),
            "mrms_swaths": n,
            "swaths_per_1000km2_year": round(1000 * n / (years * area), 3),
            "pixels_ge29_per_km2_year": round(float((px >= 29).sum()) / (years * area), 4),
        }
        if prev is not None:
            ring_n = n - prev["n"]
            ring_area = area - prev["area"]
            ring_px = float((px >= 29).sum()) - prev["px"]
            row["ring_swaths_per_1000km2_year"] = round(1000 * ring_n / (years * ring_area), 3)
            row["ring_pixels_ge29_per_km2_year"] = round(ring_px / (years * ring_area), 4)
        prev = {"n": n, "area": area, "px": float((px >= 29).sum())}
        out.append(row)
    return out


def step_env(
    root: Path, cat: swaths.Catalogue, units: np.ndarray, results: dict[str, Any]
) -> np.ndarray:
    """Environment per swath, confirmation in the mask, filter fit, skill and weights."""
    import h3

    env = envfilter.Environment(root / "data/cache/narr")
    sw = cat.swaths
    vals = np.array(
        [env.at(d, la, lo) for d, la, lo in zip(sw["day"], sw["lat"], sw["lon"], strict=True)]
    )
    sw["pw_mm"], sw["shear_ms"] = vals[:, 0], vals[:, 1]
    # confirmation: MRMS swaths with pixels in masked units; a report (any hour) that day in one of them
    grid = analysis.grid_of(analysis.day_files(root / "data/cache/mrms")[0])
    rows, cols, cells = pairs.pixel_units(grid, FOCUS, popmask.RES_UNIT)
    index = {int(u): i for i, u in enumerate(units)}
    lut = np.full(grid["shape"], -1, dtype=np.int64)
    lut[rows, cols] = [index.get(int(c), -1) for c in cells]
    rep = pairs.reports_by_unit(root / "data/storm-events/events.parquet", units, popmask.RES_UNIT)
    rep_days = set(zip(rep["day"], rep["unit"], strict=True))
    in_mask = np.zeros(len(sw), bool)
    confirmed = np.zeros(len(sw), bool)
    mrms = sw["era"].isin(swaths.MRMS_ERAS).to_numpy()
    # only swaths centred in the calibration area's D2 (every swath of the catalogue for the pilot box and
    # the study area; for the statewide run the fit stays on the north's swaths, S-a)
    for i in np.flatnonzero(mrms & sw["in_D2"].to_numpy()):
        a, b = cat.start[i], cat.start[i + 1]
        r = sw.at[i, "anchor_row"] + cat.drow[a:b]
        c = sw.at[i, "anchor_col"] + cat.dcol[a:b]
        ok = (r >= 0) & (r < grid["shape"][0]) & (c >= 0) & (c < grid["shape"][1])
        u = np.unique(lut[r[ok], c[ok]])
        u = u[u >= 0]
        if len(u):
            in_mask[i] = True
            confirmed[i] = any((sw.at[i, "day"], int(k)) in rep_days for k in u)
    sw["in_mask"], sw["confirmed"] = in_mask, confirmed
    fit_rows = (
        in_mask & np.isfinite(sw["pw_mm"].to_numpy()) & np.isfinite(sw["shear_ms"].to_numpy())
    )
    f = sw[fit_rows]
    y = f["confirmed"].to_numpy().astype(float)
    years = np.array([d.year for d in f["day"]])
    results["env_filter"] = {
        "source": "NARR (NOAA PSL OPeNDAP), 21 UTC of the convective day's first date, nearest point to the swath centroid",
        "skill_leave_one_year_out": envfilter.skill(
            f["pw_mm"].to_numpy(), f["shear_ms"].to_numpy(), y, years
        ),
    }
    beta = envfilter.fit_logistic(f["pw_mm"].to_numpy(), f["shear_ms"].to_numpy(), y)
    results["env_filter"]["coefficients"] = {
        "intercept": float(beta[0]),
        "per_10mm_pw_from_30": float(beta[1]),
        "per_10ms_shear_from_15": float(beta[2]),
    }
    p = envfilter.predict(
        beta,
        np.nan_to_num(sw["pw_mm"].to_numpy(), nan=30.0),
        np.nan_to_num(sw["shear_ms"].to_numpy(), nan=15.0),
    )
    ref = p[mrms & sw["in_D1"].to_numpy()].mean()
    w = p / ref
    sw["env_weight"] = w
    results["env_filter"]["weights"] = {
        era: {
            "p10": round(float(np.quantile(w[sw["era"] == era], 0.1)), 3),
            "p50": round(float(np.median(w[sw["era"] == era])), 3),
            "p90": round(float(np.quantile(w[sw["era"] == era], 0.9)), 3),
            "missing_environment": int((~np.isfinite(sw.loc[sw["era"] == era, "pw_mm"])).sum()),
        }
        for era in swaths.ERAS
        if (sw["era"] == era).any()
    }
    results["env_filter"]["confirmed_share_in_mask"] = round(float(y.mean()), 3) if len(y) else None
    del h3
    return w


def plant_table(root: Path) -> tuple[pd.DataFrame, dict]:
    import pyarrow.parquet as pq

    from crc_lab.impacts import crc_adapter
    from crc_lab.impacts.build import curve_arguments, plant_parameters

    rows = pq.read_table(root / "data/assets/solar_tx.parquet").to_pylist()
    core = area.CORE  # the loss area (the calibration box FOCUS except for the statewide run)
    rows = [
        r
        for r in rows
        if core[1] <= r["latitude"] <= core[3] and core[0] <= r["longitude"] <= core[2]
    ]
    out = []
    impacts = {}
    for r in rows:
        params = plant_parameters(r)
        args = curve_arguments(params)
        name = f"pv_plant_hail_v0[{args['glass_class']}, tilt {args['stow_tilt_deg']:g}, p_stow {args['p_stow']:g}]"
        if name not in impacts:
            impacts[name] = crc_adapter.tabulated(crc_adapter.pv_plant_knots(**args))
        out.append(
            {
                "asset_id": r["asset_id"],
                "name": r["name"],
                "latitude": r["latitude"],
                "longitude": r["longitude"],
                "area_km2": (r["area_m2"] or 0) / 1e6,
                "value_usd": r["value_usd"],
                "impact": name,
                "glass_class": args["glass_class"],
                "tracker": bool(params["tracker"]),
                "stow_tilt_deg": float(args["stow_tilt_deg"]),
            }
        )
    return pd.DataFrame(out), impacts


def build_targets(
    root: Path, plants: pd.DataFrame, units: np.ndarray, grid: dict
) -> events.Targets:
    parts = []
    for r in plants.itertuples():
        rr, cc = events.disc_pixels(r.latitude, r.longitude, r.area_km2, grid)
        parts.append((r.asset_id, "plant", rr, cc))
    rng = np.random.default_rng(0)
    pick = rng.choice(len(units), size=min(VALIDATION_UNITS, len(units)), replace=False)
    for u in sorted(units[pick]):
        rr, cc = events.h3_pixels(int(u), grid)
        parts.append((f"unit:{int(u):x}", "unit", rr, cc))
    rr, cc = events.box_pixels(DALLAS_CELL, grid)
    parts.append(("dallas_cell", "cell", rr, cc))
    return events.make_targets(parts)


def empirical_mrms(root: Path, targets: events.Targets, grid: dict) -> tuple[pd.DataFrame, float]:
    """Days per year with raw MESH >= t at each target, MRMS 2019-09-28 to 2025-12-31."""
    prow, pcol, pstart, pentries = targets.positions()
    lut = np.full(grid["shape"], -1, dtype=np.int64)
    lut[prow, pcol] = np.arange(len(prow))
    entry_pos = np.empty(len(pentries), dtype=np.int64)
    entry_pos[pentries] = np.repeat(np.arange(len(prow)), np.diff(pstart))
    n_t = len(targets.names)
    counts = {t: np.zeros(n_t) for t in THRESHOLDS_MESH + THRESHOLDS_SIZE}
    n_days = 0
    for folder in ("data/cache/mrms-isu", "data/cache/mrms"):
        for path in analysis.day_files(root / folder):
            day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
            if folder.endswith("mrms") and day < dt.date(2020, 10, 14):
                continue
            n_days += 1
            with np.load(path) as z:
                r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
            t = lut[r, c]
            ok = (t >= 0) & (v <= swaths.CAP_MM)
            if not ok.any():
                continue
            at_pos = np.zeros(len(prow))
            np.maximum.at(at_pos, t[ok], v[ok])
            best = np.zeros(n_t)
            np.maximum.at(best, targets.target, at_pos[entry_pos])
            for th in counts:
                counts[th] += best >= th
    years = n_days / 365.25
    df = pd.DataFrame(
        {"target": targets.names, "kind": targets.kinds}
        | {f"days_ge_{t:g}": counts[t] for t in counts}
    )
    return df, years


def report_rates(root: Path, targets: events.Targets, units: np.ndarray) -> pd.DataFrame:
    """Report days per year with a report >= T in each validation unit (all hours)."""
    import h3
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    t = pq.read_table(
        root / "data/storm-events/events.parquet",
        columns=["event_type", "year", "begin_utc", "begin_lat", "begin_lon", "hail_size_mm"],
    )
    t = (
        t.filter(pc.equal(t["event_type"], "Hail"))
        .to_pandas()
        .dropna(subset=["begin_lat", "begin_lon", "hail_size_mm", "begin_utc"])
    )
    t["cell"] = [
        h3.str_to_int(h3.latlng_to_cell(a, o, popmask.RES_UNIT))
        for a, o in zip(t.begin_lat, t.begin_lon, strict=True)
    ]
    t["day"] = pairs.convective_day(t["begin_utc"])
    rows = []
    for name, kind in zip(targets.names, targets.kinds, strict=True):
        if kind != "unit":
            continue
        u = int(name.split(":")[1], 16)
        part = t[t["cell"] == u]
        row = {"target": name}
        for T in THRESHOLDS_SIZE:
            p = part[part["hail_size_mm"] >= T]
            row[f"reports_1996_2025_ge_{T:g}"] = (
                p[(p.year >= 1996) & (p.year <= 2025)]["day"].nunique() / 30.0
            )
            recent = p[(p["day"] >= dt.date(2019, 9, 28)) & (p["day"] <= dt.date(2025, 12, 31))]
            row[f"reports_2019_2025_ge_{T:g}"] = recent["day"].nunique() / (
                (dt.date(2025, 12, 31) - dt.date(2019, 9, 28)).days / 365.25
            )
        rows.append(row)
    return pd.DataFrame(rows)


def run_sim(
    cat,
    era_tab,
    weights,
    targets,
    grid,
    conv,
    mrms_years,
    *,
    domain="D1",
    core="D0",
    use_myrorss=True,
    use_weights=True,
    u_fixed=None,
    seed=SEED,
    years=YEARS,
    sigmas=(events.SIGMA_SWATH, events.SIGMA_PIXEL),
):
    lib = events.library(
        cat,
        domain,
        era_tab,
        weights if use_weights else None,
        use_myrorss=use_myrorss,
        mrms_years=mrms_years,
    )
    t0 = time.time()
    sim = events.simulate(
        lib,
        targets,
        grid,
        years=years,
        seed=seed,
        conv=conv,
        u_fixed=u_fixed,
        sigmas=sigmas,
        core=core,
    )
    return lib, sim, time.time() - t0


#: [P] band edges (longitude, west to east) for the study area: from the MRMS profile of pixels
#: >= 29 mm per km² per year by 1 degree of longitude in 31-36.5 N (``hail_profile``, 2026-12-14):
#: about 0.22-0.28 west of 99 W, 0.19-0.24 from 99 to 96 W, about 0.10 east of 96 W
BAND_EDGES = (-103.1, -99.0, -96.0, -93.5)
BAND_BUFFER_DEG = 1.0  # as D1 around the core box (R9)
NORTH_BANDS = ("B1", "B2", "B3")
#: [P] Stage S (2026-12-16, decision S-b): core boxes (lon_min, lat_min, lon_max, lat_max) of the bands for
#: the plants outside the study area, from the MRMS profile of pixels >= 29 mm per km² per year by 1 degree
#: of longitude (``hail_profile``, box means): south of 31 N about 0.01 west of 104 W, 0.07-0.25 from 104
#: to 99 W, 0.10-0.12 from 99 to 97 W and about 0.05 east of 97 W; at 31-32.5 N about 0.01-0.08 west of
#: 104 W. W takes the far west (El Paso to Reeves County, 29-32 N, Texas's border with New Mexico at 32 N);
#: S1 reaches 32 N so that it holds the two plants west of the study area at 103.1-104 W, north of 31 N.
SOUTH_BANDS: dict[str, tuple[float, float, float, float]] = {
    "W": (-106.65, 29.0, -104.0, 32.0),
    "S1": (-104.0, 25.8, -99.0, 32.0),
    "S2": (-99.0, 25.8, -97.0, 31.0),
    "S3": (-97.0, 25.8, -93.5, 31.0),
}


def bands() -> dict[str, tuple[float, float, float, float]]:
    """Core box of each band (the study area's three; with the statewide run also ``SOUTH_BANDS``; the
    pilot box is one domain). The north's bands span the study area's latitudes in every run."""
    if area.NAME == "focus":
        return {}
    north = area.AREAS["north"]
    lat0, lat1 = north[1], north[3]
    out = {
        f"B{i + 1}": (BAND_EDGES[i], lat0, BAND_EDGES[i + 1], lat1)
        for i in range(len(BAND_EDGES) - 1)
    }
    if area.NAME == "texas":
        out |= SOUTH_BANDS
    return out


def assign_bands(
    plants: pd.DataFrame, cores: dict[str, tuple[float, float, float, float]] | None = None
) -> pd.Series:
    """Band of each plant (index of ``plants``). A plant inside the study area takes its north band by
    longitude, as before Stage S (west edge included, east edge excluded except the last); any other plant
    the band whose core holds it (west and south edges included, east edge excluded, north edge included).
    Raises if a plant has no band or, outside the study area, more than one."""
    cores = bands() if cores is None else cores
    north = area.AREAS["north"]
    lat, lon = plants["latitude"].to_numpy(float), plants["longitude"].to_numpy(float)
    inside = (lat >= north[1]) & (lat <= north[3]) & (lon >= north[0]) & (lon <= north[2])
    out = pd.Series(np.full(len(plants), None, dtype=object), index=plants.index)
    for name in NORTH_BANDS:
        if name not in cores:
            continue
        c = cores[name]
        last = c[2] == BAND_EDGES[-1]
        sel = inside & (lon >= c[0]) & ((lon <= c[2]) if last else (lon < c[2]))
        out[sel] = name
    others = {k: v for k, v in cores.items() if k not in NORTH_BANDS}
    hits = np.zeros(len(plants), int)
    for name, c in others.items():
        sel = ~inside & (lon >= c[0]) & (lon < c[2]) & (lat >= c[1]) & (lat <= c[3])
        hits += sel
        out[sel] = name
    bad = out.isna().to_numpy() | (hits > 1)
    if bad.any():
        ids = (
            plants.loc[bad, "asset_id"].tolist()
            if "asset_id" in plants
            else list(np.flatnonzero(bad))
        )
        raise ValueError(f"{int(bad.sum())} plants without exactly one band: {ids[:5]}")
    return out


def hail_profile(root: Path) -> dict[str, Any]:
    """MRMS pixels >= 29 mm per km² per year, by 1 degree of longitude (core latitudes) and by
    half a degree of latitude (core longitudes); the basis of the homogeneity check and the bands."""
    files = [
        p
        for folder in ("data/cache/mrms-isu", "data/cache/mrms")
        for p in analysis.day_files(root / folder)
        if folder.endswith("isu")
        or dt.datetime.strptime(p.stem, "%Y%m%d").date() >= dt.date(2020, 10, 14)
    ]
    g = analysis.grid_of(files[0])
    count = np.zeros(g["shape"], np.int32)
    for path in files:
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        k = (v >= 29) & (v <= swaths.CAP_MM)
        count[r[k], c[k]] += 1
    years = len(files) / 365.25
    lat = g["lat0"] + g["dlat"] * np.arange(g["shape"][0])
    lon = g["lon0"] + g["dlon"] * np.arange(g["shape"][1])
    px_km2 = 110.57 * abs(g["dlat"]) * 111.32 * abs(g["dlon"]) * np.cos(np.radians(lat))
    rate = count / years / px_km2[:, None]
    b = area.CORE
    in_lat = (lat >= b[1]) & (lat <= b[3])
    in_lon = (lon >= b[0]) & (lon <= b[2])
    by_lon = []
    for w in np.arange(math.floor(b[0]), math.ceil(b[2]), 1.0):
        cols = in_lon & (lon >= w) & (lon < w + 1)
        if cols.any():
            by_lon.append(
                {
                    "lon_from": float(w),
                    "lon_to": float(w + 1),
                    "rate": round(float(rate[np.ix_(in_lat, cols)].mean()), 4),
                }
            )
    by_lat = []
    for s in np.arange(b[1], b[3], 0.5):
        rows = (lat >= s) & (lat < s + 0.5)
        by_lat.append(
            {
                "lat_from": float(s),
                "lat_to": float(s + 0.5),
                "rate": round(float(rate[np.ix_(rows, in_lon)].mean()), 4),
            }
        )
    out = {
        "measure": "MRMS pixels with daily MESH >= 29 mm (<= 127 mm) per km² per year, MRMS eras",
        "years": round(years, 3),
        "by_longitude": by_lon,
        "by_latitude": by_lat,
    }
    if area.NAME == "texas":

        def box_rate(box: tuple[float, float, float, float]) -> float:
            rr = (lat >= box[1]) & (lat <= box[3])
            cc = (lon >= box[0]) & (lon <= box[2])
            return round(float(rate[np.ix_(rr, cc)].mean()), 4)

        def by_degree(lat0: float, lat1: float, w0: float, w1: float) -> list[dict[str, float]]:
            return [
                {"lon_from": float(w), "lon_to": float(w + 1), "rate": box_rate((w, lat0, min(w + 1, w1), lat1))}
                for w in np.arange(w0, w1, 1.0)
            ]  # fmt: skip

        # Stage S: the profiles the southern band edges were read from, and each band's mean rate
        out["by_longitude_south"] = {
            "lat": [b[1], 31.0],
            "rows": by_degree(b[1], 31.0, -107.0, -93.0),
        }
        out["by_longitude_far_west"] = {
            "lat": [31.0, 32.0],
            "rows": by_degree(31.0, 32.0, -107.0, -102.0),
        }
        out["by_band"] = {name: box_rate(core) for name, core in bands().items()}
    return out


def run_bands(
    cat,
    era_tab,
    weights,
    grid,
    conv,
    mrms_years,
    plants,
    impacts,
    years,
    base: pd.DataFrame,
    alternatives: dict[str, tuple[pd.DataFrame, dict]] | None = None,
    only: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Each plant's swaths transposed within its own band (band + ``BAND_BUFFER_DEG``).

    ``alternatives``: other impact sets (name -> plants with their impact names, impacts), computed on the
    same band event sets (V.2: ``pv_plant_hail_v1`` cases beside v0). ``only``: run these bands alone
    (R13's reproduction check; None, the default, runs every band)."""  # fmt: skip
    sw = cat.swaths
    out: dict[str, Any] = {
        "edges_lon": list(BAND_EDGES),
        "buffer_deg": BAND_BUFFER_DEG,
        "basis": "[P] edges from hail_profile (MRMS pixels >= 29 mm per km² per year by 1 degree of longitude)",
        "bands": [],
    }
    per_plant = []
    alt_rows: dict[str, list[dict[str, Any]]] = {k: [] for k in (alternatives or {})}
    # Stage CA: each plant's capped loss per simulated year, "v0" and every alternative
    year_losses: dict[str, dict[str, np.ndarray]] = {"v0": {}} | {
        k: {} for k in (alternatives or {})
    }
    band_of = assign_bands(plants)
    for name, core in bands().items():
        if only is not None and name not in only:
            continue
        dom = area.grown(core, BAND_BUFFER_DEG)
        swaths.DOMAINS[f"{name}_D0"] = core
        swaths.DOMAINS[f"{name}_D1"] = dom
        sw[f"in_{name}_D1"] = sw["lon"].between(dom[0], dom[2]) & sw["lat"].between(dom[1], dom[3])
        sub = plants[(band_of == name).to_numpy()]
        row: dict[str, Any] = {
            "band": name,
            "core": list(core),
            "domain": list(dom),
            "plants": len(sub),
        }
        if len(sub):
            parts = [
                (
                    r.asset_id,
                    "plant",
                    *events.disc_pixels(r.latitude, r.longitude, r.area_km2, grid),
                )
                for r in sub.itertuples()
            ]
            tg = events.make_targets(parts)
            t = time.time()
            lib, sim, _ = run_sim(
                cat, era_tab, weights, tg, grid, conv, mrms_years,
                domain=f"{name}_D1", core=f"{name}_D0", years=years,
            )  # fmt: skip
            _, _, _, pp = events.loss(
                sim, tg, sub, impacts, label=f"bands-{name}", description=f"band {name}",
                provenance={"band": name},
            )  # fmt: skip
            eal = {a: pp[a]["eal_usd"] for a in sub["asset_id"]}
            year_losses["v0"].update({a: pp[a]["year_loss_usd"] for a in sub["asset_id"]})
            for alt, (alt_plants, alt_impacts) in (alternatives or {}).items():
                alt_sub = alt_plants.set_index("asset_id").loc[list(sub["asset_id"])].reset_index()
                _, _, _, pa_ = events.loss(
                    sim, tg, alt_sub, alt_impacts, label=f"bands-{name}-{alt}",
                    description=f"band {name}, {alt}", provenance={"band": name, "impact": alt},
                )  # fmt: skip
                year_losses[alt].update({x: pa_[x]["year_loss_usd"] for x in sub["asset_id"]})
                alt_rows[alt].extend(
                    {"asset_id": x, "band": name, "eal_usd": pa_[x]["eal_usd"], "loss_1_in_100_usd": pa_[x]["loss_1_in_100_usd"]}
                    for x in sub["asset_id"]
                )  # fmt: skip
            one = base.set_index("asset_id").loc[list(sub["asset_id"]), "radar_eal_usd"]
            row |= {
                "library_swaths": int(len(lib.anchor)),
                "rho_per_1000km2_year": round(lib.rho * 1000, 4),
                "value_usd": float(sub["value_usd"].sum()),
                "radar_eal_usd": float(sum(eal.values())),
                "one_domain_eal_usd": float(one.sum()),
                "ratio_to_one_domain": round(float(sum(eal.values()) / one.sum()), 3)
                if one.sum()
                else None,
                "seconds": round(time.time() - t, 1),
            }
            for a in sub["asset_id"]:
                per_plant.append(
                    {
                        "asset_id": a,
                        "band": name,
                        "radar_eal_usd": eal[a],
                        "radar_loss_1_in_100_usd": pp[a]["loss_1_in_100_usd"],
                    }
                )
        out["bands"].append(row)
    out["radar_eal_usd"] = float(sum(r.get("radar_eal_usd", 0.0) for r in out["bands"]))
    out["per_plant"] = per_plant
    if alternatives:
        out["alternatives"] = alt_rows
    out["year_losses"] = year_losses
    return out


# --- Stage S (statewide run, CRC_RADAR_AREA=texas) -------------------------------------------


def calibration_check(root: Path, results: dict[str, Any]) -> dict[str, Any]:
    """S-a, S-d: the calibration of the statewide run is the north's. The pairs, conversion and filter are
    computed again from the north's caches (``area.CAL_CORE``, the north's lightning) and must equal the
    north's files, written by ``CRC_RADAR_AREA=north``; any difference is recorded and printed."""
    cal = area.CALIBRATION
    conv_path = root / f"data/assets/radar_r_{cal}/conversion.json"
    data_path = root / f"docs/reports/8-radar-hail-{cal}.data.json"
    out: dict[str, Any] = {
        "area": cal,
        "label": area.LABELS[cal],
        "conversion_file": str(conv_path),
        "data_file": str(data_path),
    }
    if conv_path.exists():
        theirs = json.loads(conv_path.read_text())
        mine = results["conversion"]
        out["conversion_equal"] = all(mine[k] == theirs[k] for k in ("levels", "a", "b", "pairs"))
    if data_path.exists():
        theirs = json.loads(data_path.read_text())
        out["env_filter_equal"] = (
            results["env_filter"]["coefficients"] == theirs["env_filter"]["coefficients"]
        )
        out["lightning_main"] = theirs.get("lightning_main")
    for k in ("conversion_equal", "env_filter_equal"):
        if out.get(k) is False:
            print(f"WARNING: the statewide calibration differs from the {cal}'s ({k})")
    return out


def pair_stats(p: pd.DataFrame, conv: convert.Conversion) -> dict[str, Any]:
    """Counts and quantiles of a pair table, and how its hits (MESH >= 19 mm with a report) fall against
    ``conv``'s quantile lines: the share of reports at or below each fitted quantile at their MESH (equal
    to the level if the conversion describes these pairs)."""
    hits = p[(p["mesh_mm"] >= 19) & (p["report_mm"] > 0)]
    qs = (0.1, 0.25, 0.5, 0.75, 0.9)
    m, r = hits["mesh_mm"].to_numpy(float), hits["report_mm"].to_numpy(float)
    below = conv.quantiles(m) if len(m) else np.zeros((0, len(convert.LEVELS)))
    return {
        "pairs": int(len(p)),
        "hits": int(len(hits)),
        "mesh_without_report": int(((p["mesh_mm"] >= 19) & (p["report_mm"] <= 0)).sum()),
        "report_without_mesh": int(((p["mesh_mm"] < 19) & (p["report_mm"] > 0)).sum()),
        "counts_by_class": pairs.counts_by_class(p),
        "report_mm_quantiles": {f"{q:g}": round(float(np.quantile(r, q)), 1) for q in qs} if len(r) else {},
        "mesh_mm_quantiles": {f"{q:g}": round(float(np.quantile(m, q)), 1) for q in qs} if len(m) else {},
        "median_ratio_report_to_mesh": round(float(np.median(r / m)), 3) if len(m) else None,
        "share_at_or_below_conversion": {
            f"{lv:g}": round(float((r <= below[:, j]).mean()), 3) if len(r) else None
            for j, lv in enumerate(convert.LEVELS)
        },
        "own_fit_for_comparison": conversion_summary(p) if len(hits) >= NIGHT_MIN_PAIRS else None,
    }  # fmt: skip


def step_south_check(root: Path, conv: convert.Conversion) -> dict[str, Any]:
    """S-a check (not a refit): Storm Events hail-report pairs in the masked units of the rest of Texas
    (outside the study area), built as the north's but without the lightning rule (no lightning is pulled
    there, S-d), set against the north's conversion beside the north's pairs with and without lightning."""
    cache = root / "data/cache"
    doc = popmask.build(cache, area.CORE, popmask.MIN_AREA_KM2)
    north = area.AREAS["north"]
    units = np.array(doc["units_r6"], dtype=np.uint64)
    lat, lon = popmask.cell_centres(units)
    rest = ~((lat >= north[1]) & (lat <= north[3]) & (lon >= north[0]) & (lon <= north[2]))
    units = units[rest]
    p, info = pairs.build(
        root / "data/cache/mrms-daytime",
        root / "data/storm-events/events.parquet",
        units,
        area.CORE,
        popmask.RES_UNIT,
    )
    p.to_parquet(root / OUT / "pairs_south_no_lightning.parquet", index=False)
    out: dict[str, Any] = {
        "what": "masked pairing units (H3 r6) of Texas whose centre lies outside the study area; daytime MRMS and Storm Events hail reports, 2020-10-15 to 2025-12-31; no lightning rule",
        "units": int(len(units)),
        "units_area_km2": round(len(units) * __import__("h3").average_hexagon_area(popmask.RES_UNIT, "km^2"), 1),
        "info": info,
        "conversion_used": "the north's (lightning-confirmed pairs), S-a; nothing refitted",
        "south_no_lightning": pair_stats(p, conv),
    }  # fmt: skip
    north_none = COMPARE_PAIRS.get("none")
    if north_none is not None:
        out["north_no_lightning"] = pair_stats(north_none, conv)
    main_pairs = root / OUT / "pairs.parquet"
    if main_pairs.exists():
        out["north_main"] = pair_stats(pd.read_parquet(main_pairs), conv)
    return out


def band_table(root: Path, results: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per band: edges, buffer domain, MRMS rate, plants, value, v0 and v1 EAL."""
    rates = results.get("hail_profile", {}).get("by_band", {})
    v1_by = {}
    v1_path = root / OUT / "v1_loss.json"
    if v1_path.exists():
        v1_by = (
            json.loads(v1_path.read_text())["cases"]
            .get(pv_hail_v1_loss.MAIN, {})
            .get("by_band", {})
        )
    rows = []
    for b in results["bands"]["bands"]:
        name = b["band"]
        rows.append({
            "band": name,
            "region": "north study area" if name in NORTH_BANDS else "rest of Texas",
            "core": b["core"],
            "domain": b["domain"],
            "edges_tag": "[P] report 8 §5" if name in NORTH_BANDS else "[P] Stage S, hail_profile",
            "rate_ge29_per_km2_year": rates.get(name),
            "plants": b["plants"],
            "value_usd": b.get("value_usd", 0.0),
            "library_swaths": b.get("library_swaths"),
            "v0_eal_usd": b.get("radar_eal_usd", 0.0),
            "v1_eal_usd": v1_by.get(name),
        })  # fmt: skip
    return rows


def print_band_table(rows: list[dict[str, Any]]) -> None:
    print(
        "band  region            core (W, S, E, N)                 rate   plants  value $B  v0 $M    v1 $M"
    )
    for r in rows:
        c = ", ".join(f"{x:g}" for x in r["core"])
        v1 = f"{r['v1_eal_usd'] / 1e6:8.1f}" if r["v1_eal_usd"] is not None else "       -"
        print(
            f"{r['band']:<5} {r['region']:<17} {c:<33} {r['rate_ge29_per_km2_year'] or 0:6.3f} {r['plants']:6d} "
            f"{r['value_usd'] / 1e9:9.2f} {r['v0_eal_usd'] / 1e6:7.1f} {v1}"
        )
    print(f"total plants {sum(r['plants'] for r in rows)}")


def north_reproduction(root: Path, results: dict[str, Any], alt_rows: dict) -> dict[str, Any]:
    """The study area's plants in the statewide run against the study area's own run (written by
    ``CRC_RADAR_AREA=north``): per-plant EAL of v0 (band event sets) and of every v1 case."""
    north_dir = root / "data/assets/radar_r_north"
    out: dict[str, Any] = {"reference": str(north_dir)}
    bands_path = north_dir / "plant_loss_bands.parquet"
    v1_path = north_dir / "v1_loss.json"
    if not bands_path.exists():
        out["skipped"] = "no plant_loss_bands.parquet of the study area"
        return out
    ref = pd.read_parquet(bands_path).set_index("asset_id")
    mine = pd.DataFrame(results["bands"]["per_plant"]).set_index("asset_id")
    mine = mine[mine["band"].isin(NORTH_BANDS)]

    def rel(a: pd.Series, b: pd.Series) -> float:
        a, b = a.align(b, join="outer")
        if a.isna().any() or b.isna().any():
            return math.inf
        return float(((a - b).abs() / b.abs().clip(lower=1.0)).max())

    out["plants"] = int(len(mine))
    out["plants_reference"] = int(len(ref))
    out["same_bands"] = bool(mine["band"].sort_index().equals(ref["band"].sort_index()))
    out["v0_max_relative_difference"] = rel(mine["radar_eal_usd"], ref["radar_eal_usd"])
    if v1_path.exists() and alt_rows:
        ref_cases = json.loads(v1_path.read_text())["cases"]
        diffs = {}
        for name, rows_ in alt_rows.items():
            col = "v1" if name == pv_hail_v1_loss.MAIN else name
            df = pd.DataFrame(rows_)
            got = float(df.loc[df["band"].isin(NORTH_BANDS), "eal_usd"].sum())
            want = ref_cases.get(col, {}).get("eal_usd")
            diffs[col] = abs(got / want - 1) if want else None
        out["cases_max_relative_difference"] = max(v for v in diffs.values() if v is not None)
        out["cases_compared"] = len(diffs)
        ref_v1 = pd.read_parquet(north_dir / "plant_loss_v1.parquet").set_index("asset_id")
        main_rows = pd.DataFrame(alt_rows[pv_hail_v1_loss.MAIN]).set_index("asset_id")
        main_rows = main_rows[main_rows["band"].isin(NORTH_BANDS)]
        out["v1_plant_max_relative_difference"] = rel(main_rows["eal_usd"], ref_v1["v1_eal_usd"])
    out["within_1e-9"] = all(
        out.get(k, 0.0) <= 1e-9
        for k in ("v0_max_relative_difference", "cases_max_relative_difference", "v1_plant_max_relative_difference")
    )  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--years", type=int, default=YEARS)
    parser.add_argument("--quick", action="store_true", help="skip the sensitivity runs")
    a = parser.parse_args(argv)
    root = a.root
    (root / OUT).mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "focus_box": list(FOCUS),
        "area": area.NAME,
        "area_label": area.LABEL,
        "domain_boxes": {k: list(v) for k, v in swaths.DOMAINS.items()},
        "crc_framework": version("crc-framework"),
        "crc_sdk": version("crc-sdk"),
    }
    timings: dict[str, float] = {}

    t = time.time()
    p = step_pairs(root, results)
    timings["pairs"] = time.time() - t
    t = time.time()
    conv = step_convert(p, results)
    timings["conversion_and_skill"] = time.time() - t
    t = time.time()
    step_night(root, results)
    step_pull_facts(root, results)
    timings["night_check"] = time.time() - t
    t = time.time()
    cat = step_catalogue(root, results)
    timings["catalogue"] = time.time() - t
    units, _ = units_for(root / "data/cache", popmask.RES_UNIT, popmask.MIN_AREA_KM2)
    t = time.time()
    weights = step_env(root, cat, units, results)
    timings["environment"] = time.time() - t
    main_domain, main_core = "D1", "D0"
    if area.NAME != area.CALIBRATION:
        # Stage S: the one-domain comparison run covers the loss area (the state), while D0-D2 stay the
        # calibration area's (era map, weight reference); the plants' main loss is their band's
        main_domain, main_core = "L_D1", "L_D0"
        for key, box in ((main_core, area.CORE), (main_domain, area.grown(area.CORE, 1.0))):
            swaths.DOMAINS[key] = box
            cat.swaths[f"in_{key}"] = cat.swaths["lon"].between(box[0], box[2]) & cat.swaths[
                "lat"
            ].between(box[1], box[3])
        results["loss_domain_boxes"] = {
            k: list(swaths.DOMAINS[k]) for k in (main_core, main_domain)
        }
        results["calibration"] = calibration_check(root, results)
        t = time.time()
        results["s_a_check"] = step_south_check(root, conv)
        timings["s_a_check"] = time.time() - t
    swaths.write(cat, root / OUT)

    grid = analysis.grid_of(analysis.day_files(root / "data/cache/mrms")[0])
    plants, impacts = plant_table(root)
    targets = build_targets(root, plants, units, grid)
    mrms_years = sum(len(cat.days[e]) for e in swaths.MRMS_ERAS) / 365.25
    t = time.time()
    bridged = results.get("era_offsets", {}).get("bridged_map")
    era_main = bridged or results["era_map"]
    results["era_map_used"] = (
        "bridged through GridRad-Severe (decision of 2026-12-13)" if bridged else "climatological"
    )
    lib, sim, sim_s = run_sim(
        cat, era_main, weights, targets, grid, conv, mrms_years, years=a.years,
        domain=main_domain, core=main_core,
    )  # fmt: skip
    timings["simulation"] = sim_s
    results["event_set"] = {
        "domain": main_domain,
        "synthetic_years": a.years,
        "library_swaths": int(len(lib.anchor)),
        "library_by_era": lib.anchor["era"].value_counts().to_dict(),
        "rho_per_1000km2_year": round(lib.rho * 1000, 4),
        "placements_per_year": round(sim.rate_per_year, 1),
        "placements": sim.placements,
        "events_reaching_a_target": int(len(sim.events)),
        "mrms_years": round(mrms_years, 3),
        "target_pixels": int(len(targets.rows)),
        "plant_pixels": int(sum(1 for k in targets.target if targets.kinds[k] == "plant")),
    }
    t = time.time()
    description = f"Transposed radar hail swaths, {area.LABEL}, domain {main_domain}, {a.years} synthetic years (Stage R)"
    ev, elt, annual, per_plant = events.loss(
        sim,
        targets,
        plants,
        impacts,
        label="stage-r-radar-v0",
        description=description,
        provenance={
            "generator": "crc_lab.radar.events",
            "domain": main_domain,
            "years": str(a.years),
            "seed": str(SEED),
            "impact": "pv_plant_hail_v0",
        },
    )
    timings["loss"] = time.time() - t
    (root / OUT / "event_set.json").write_text(ev.to_json())
    elt.write(root / OUT / "event_loss_table.parquet", overwrite=True)
    results["event_set"]["events_reaching_a_plant"] = len(ev.event_ids)
    results["event_set"]["loss_rows"] = int(elt.to_arrow().num_rows)

    # per-plant comparison with the report-based loss
    import pyarrow.parquet as pq

    rep = (
        pq.read_table(root / "data/assets/solar_tx_hail_loss.parquet")
        .to_pandas()
        .set_index("asset_id")
    )
    rows = []
    for r in plants.itertuples():
        x = per_plant[r.asset_id]
        rr = rep.loc[r.asset_id]
        rows.append(
            {
                "asset_id": r.asset_id, "name": r.name, "value_usd": r.value_usd, "pixels": int((targets.target == targets.names.index(r.asset_id)).sum()),
                "radar_eal_usd": x["eal_usd"], "radar_loss_1_in_100_usd": x["loss_1_in_100_usd"], "radar_years_with_loss": x["years_with_loss_share"],
                "reports_eal_usd": float(rr["expected_annual_loss_usd"]), "reports_corrected_eal_usd": float(rr["expected_annual_loss_usd_corrected"] or 0.0),
                "reports_regional_eal_usd": float(rr["expected_annual_loss_usd_regional"] or 0.0),
            }
        )  # fmt: skip
    pp = pd.DataFrame(rows)
    pp.to_parquet(root / OUT / "plant_loss.parquet", index=False)
    results["loss"] = {
        "portfolio_value_usd": float(pp["value_usd"].sum()),
        "radar_eal_usd": float(pp["radar_eal_usd"].sum()),
        "reports_eal_usd": float(pp["reports_eal_usd"].sum()),
        "reports_corrected_eal_usd": float(pp["reports_corrected_eal_usd"].sum()),
        "reports_regional_eal_usd": float(pp["reports_regional_eal_usd"].sum()),
        "per_plant": pp.round(6).to_dict(orient="records"),
    }

    # R10 validation
    emp, emp_years = empirical_mrms(root, targets, grid)
    sim_mesh = events.exceedance_rates(sim, targets, "mesh_mm", THRESHOLDS_MESH)
    sim_size = events.exceedance_rates(sim, targets, "size_mm", THRESHOLDS_SIZE)
    va = emp.merge(sim_mesh, on=["target", "kind"]).merge(
        sim_size.rename(columns={f"ge_{t:g}": f"size_ge_{t:g}" for t in THRESHOLDS_SIZE}),
        on=["target", "kind"],
    )
    for th in THRESHOLDS_MESH + THRESHOLDS_SIZE:
        va[f"mrms_rate_ge_{th:g}"] = va[f"days_ge_{th:g}"] / emp_years
    rr_units = report_rates(root, targets, units)
    vu = va[va["kind"] == "unit"].merge(rr_units, on="target")
    va.to_parquet(root / OUT / "validation_targets.parquet", index=False)
    plants_va = va[va["kind"] == "plant"]
    dallas_i = targets.names.index("dallas_cell")
    results["validation"] = {
        "mrms_years": round(emp_years, 3),
        "a_plants": {
            f"{th:g}": {
                "mrms_days_total": int(plants_va[f"days_ge_{th:g}"].sum()),
                "mrms_rate_sum": round(float(plants_va[f"mrms_rate_ge_{th:g}"].sum()), 3),
                "event_set_rate_sum": round(float(plants_va[f"ge_{th:g}"].sum()), 3),
                "plants_with_no_mrms_day": int((plants_va[f"days_ge_{th:g}"] == 0).sum()),
                "rank_correlation": round(
                    float(
                        plants_va[f"mrms_rate_ge_{th:g}"]
                        .rank()
                        .corr(plants_va[f"ge_{th:g}"].rank())
                    ),
                    3,
                ),
            }
            for th in THRESHOLDS_MESH
        },
        "b_dallas_cell": {
            "return_levels_mm": {
                str(k): round(v, 1) for k, v in annual_levels(sim, dallas_i, RETURN_PERIODS).items()
            },
            "mrms_rate_ge_50.8": round(
                float(va.loc[va["target"] == "dallas_cell", "mrms_rate_ge_50.8"].iloc[0]), 3
            ),
            "event_set_size_rate_ge_50.8": round(
                float(va.loc[va["target"] == "dallas_cell", "size_ge_50.8"].iloc[0]), 3
            ),
        },
        "c_units": {
            "units": int(len(vu)),
            **{
                f"{T:g}": {
                    "event_set_rate_median": round(float(vu[f"size_ge_{T:g}"].median()), 3),
                    "event_set_rate_range": [
                        round(float(vu[f"size_ge_{T:g}"].min()), 3),
                        round(float(vu[f"size_ge_{T:g}"].max()), 3),
                    ],
                    "mrms_raw_rate_median": round(float(vu[f"mrms_rate_ge_{T:g}"].median()), 3),
                    "reports_1996_2025_median": round(
                        float(vu[f"reports_1996_2025_ge_{T:g}"].median()), 3
                    ),
                    "reports_1996_2025_mean": round(
                        float(vu[f"reports_1996_2025_ge_{T:g}"].mean()), 3
                    ),
                    "reports_2019_2025_mean": round(
                        float(vu[f"reports_2019_2025_ge_{T:g}"].mean()), 3
                    ),
                }
                for T in THRESHOLDS_SIZE
            },
        },
    }

    if bands():
        t = time.time()
        results["hail_profile"] = hail_profile(root)
        alts = {}
        if (root / pv_hail_v1_loss.JOINT).exists():
            alts = pv_hail_v1_loss.alternatives(root, plants)
        else:
            print(f"no {pv_hail_v1_loss.JOINT}: v1 cases skipped (run just joint first)")
        results["bands"] = run_bands(
            cat, era_main, weights, grid, conv, mrms_years, plants, impacts, a.years, pp, alts
        )
        alt_rows = results["bands"].pop("alternatives", {})
        write_year_losses(root, results["bands"].pop("year_losses"), a.years)
        if alt_rows:
            write_v1(root, results, plants, alt_rows)
        if area.NAME == "texas":
            results["band_table"] = band_table(root, results)
            print_band_table(results["band_table"])
            results["north_reproduction"] = north_reproduction(root, results, alt_rows)
            print(json.dumps(results["north_reproduction"], indent=1, default=_plain))
        pd.DataFrame(results["bands"]["per_plant"]).to_parquet(
            root / OUT / "plant_loss_bands.parquet", index=False
        )
        timings["bands"] = time.time() - t
        # [D] 2026-12-14 (Yuri): in the study area each plant's loss is its band's (R9 homogeneity);
        # the one-domain event set stays as the comparison and as the basis of R10 and the sensitivities
        results["loss_main"] = "bands"

    # sensitivity
    if not a.quick:
        sens = []
        cases = [
            ("D0 (core box only)", {"domain": "D0"}),
            ("D2 (core box + 2 degrees)", {"domain": "D2"}),
            ("MRMS swaths only (no MYRORSS)", {"use_myrorss": False}),
            ("No environmental weight", {"use_weights": False}),
            ("Conversion at the median (u = 0.5)", {"u_fixed": 0.5}),
            ("Conversion at u = 0.9", {"u_fixed": 0.9}),
            ("Another seed", {"seed": SEED + 1}),
            ("No within-swath perturbation", {"sigmas": (0.0, 0.0)}),
        ]
        for name_, key_ in (
            ("none", "Conversion without the lightning rule"),
            ("glm", "Conversion with GOES GLM lightning"),
            ("nldn", "Conversion with NLDN lightning"),
        ):
            q = COMPARE_PAIRS.get(name_)
            if q is not None:
                hits = q[(q["mesh_mm"] >= 19) & (q["report_mm"] > 0)]
                cases.append(
                    (
                        key_,
                        {
                            "conv": convert.Conversion.fit(
                                hits["mesh_mm"].to_numpy(), hits["report_mm"].to_numpy()
                            )
                        },
                    )
                )
        if bridged:
            cases.append(
                (
                    "Era map climatological (quantiles, same climate)",
                    {"era_tab": results["era_map"]},
                )
            )
        if main_domain != "D1":
            # statewide run: the domain cases (D0, D2) are the calibration area's, not the plants'
            cases = [(n, k) for n, k in cases if "domain" not in k]
        for name, kw in cases:
            t = time.time()
            kw = {"domain": main_domain, "core": main_core} | dict(kw)
            lib2, sim2, _ = run_sim(
                cat,
                kw.pop("era_tab", era_main),
                weights,
                targets,
                grid,
                kw.pop("conv", conv),
                mrms_years,
                years=a.years,
                **kw,
            )
            _, _, _, pp2 = events.loss(
                sim2,
                targets,
                plants,
                impacts,
                label="sens",
                description=name,
                provenance={"case": name},
            )
            eal = np.array([pp2[x]["eal_usd"] for x in plants["asset_id"]])
            base = pp["radar_eal_usd"].to_numpy()
            sens.append({
                "case": name, "rho_per_1000km2_year": round(lib2.rho * 1000, 4), "library_swaths": int(len(lib2.anchor)),
                "radar_eal_usd": float(eal.sum()), "ratio_to_main": round(float(eal.sum() / base.sum()), 3) if base.sum() else None,
                "plant_ratio_p10_p50_p90": [round(float(x), 3) for x in np.nanquantile(np.where(base > 0, eal / np.where(base > 0, base, 1), np.nan), [0.1, 0.5, 0.9])],
                "seconds": round(time.time() - t, 1),
            })  # fmt: skip
        results["sensitivity"] = sens
    results["timings_s"] = {k: round(v, 1) for k, v in timings.items()}
    write_json_atomic(root / SUMMARY, results, default=_plain)
    cards.write_all(root, results)
    print(json.dumps({k: results[k] for k in ("event_set", "timings_s")}, default=str))
    return 0


def write_year_losses(
    root: Path, year_losses: dict[str, dict[str, np.ndarray]], years: int, out: Path | None = None
) -> None:
    """Stage CA input: each plant's loss per simulated year, capped at its value, for v0 and every v1
    case on the band event sets (``plant_year_loss.parquet``: asset_id, case, year, loss_usd; the
    mean over years of a plant's rows is its ``eal_usd``)."""
    import os

    frames = [
        pd.DataFrame(
            {"asset_id": asset, "case": case, "year": np.arange(years, dtype=np.int32), "loss_usd": np.asarray(loss, float)}
        )
        for case, per in year_losses.items()
        for asset, loss in per.items()
    ]  # fmt: skip
    if not frames:
        return
    df = pd.concat(frames, ignore_index=True)
    df["case"] = df["case"].astype("category")
    path = (root / OUT if out is None else out) / "plant_year_loss.parquet"
    tmp = path.with_suffix(".parquet.part")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def write_v1(
    root: Path, results: dict, plants: pd.DataFrame, alt_rows: dict, out: Path | None = None
) -> None:
    """V.2: v0 and the v1 cases per plant on the band event sets (``v1_loss.json``, ``plant_loss_v1.parquet``),
    in ``root / OUT`` or ``out`` (R13's night run)."""
    folder = root / OUT if out is None else out
    v0 = pd.DataFrame(results["bands"]["per_plant"]).set_index("asset_id")
    meta = plants.set_index("asset_id")[
        ["name", "value_usd", "glass_class", "tracker", "stow_tilt_deg"]
    ]
    table = meta.join(v0[["band", "radar_eal_usd", "radar_loss_1_in_100_usd"]]).rename(
        columns={"radar_eal_usd": "v0_eal_usd", "radar_loss_1_in_100_usd": "v0_loss_1_in_100_usd"}
    )
    cases = {}
    for name, rows in alt_rows.items():
        df = pd.DataFrame(rows).set_index("asset_id")
        col = "v1" if name == pv_hail_v1_loss.MAIN else name
        if name == pv_hail_v1_loss.MAIN:
            table["v1_eal_usd"] = df["eal_usd"]
            table["v1_loss_1_in_100_usd"] = df["loss_1_in_100_usd"]
        cases[col] = {
            "eal_usd": float(df["eal_usd"].sum()),
            "loss_1_in_100_usd_sum": float(df["loss_1_in_100_usd"].sum()),
            "by_band": {b: float(g["eal_usd"].sum()) for b, g in df.groupby("band")},
            "by_glass": {k: float(df.loc[g.index, "eal_usd"].sum()) for k, g in meta.groupby("glass_class")},
            "by_mounting": {("tracker" if k else "fixed"): float(df.loc[g.index, "eal_usd"].sum()) for k, g in meta.groupby("tracker")},
        }  # fmt: skip
    table.reset_index().to_parquet(folder / "plant_loss_v1.parquet", index=False)
    v0_by = {
        "eal_usd": float(v0["radar_eal_usd"].sum()),
        "loss_1_in_100_usd_sum": float(v0["radar_loss_1_in_100_usd"].sum()),
        "by_band": {b: float(g["radar_eal_usd"].sum()) for b, g in v0.groupby("band")},
        "by_glass": {k: float(v0.loc[g.index, "radar_eal_usd"].sum()) for k, g in meta.groupby("glass_class")},
        "by_mounting": {("tracker" if k else "fixed"): float(v0.loc[g.index, "radar_eal_usd"].sum()) for k, g in meta.groupby("tracker")},
    }  # fmt: skip
    write_json_atomic(
        folder / "v1_loss.json",
        {
            "built": results["built"],
            "area": results["area_label"],
            "event_set": results["event_set"],
            "bands": [{k: b[k] for k in ("band", "core", "plants") if k in b} for b in results["bands"]["bands"]],
            "portfolio_value_usd": float(meta["value_usd"].sum()),
            "plants": int(len(meta)),
            "plants_by_glass": meta["glass_class"].value_counts().to_dict(),
            "plants_by_mounting": {("tracker" if k else "fixed"): int(v) for k, v in meta["tracker"].value_counts().items()},
            "v0": v0_by,
            "cases": cases,
            "inputs": pv_hail_v1_loss.describe(root),
            "versions": {"crc-framework": results["crc_framework"], "crc-sdk": results["crc_sdk"]},
        },
        indent=1,
        default=_plain,
    )  # fmt: skip


def _plain(o: object) -> object:
    return o.item() if hasattr(o, "item") else str(o)


def annual_levels(sim: events.Simulation, target: int, rps: tuple[int, ...]) -> dict[int, float]:
    m = sim.hits[sim.hits["target"] == target].groupby("year")["size_mm"].max()
    annual = np.zeros(sim.years)
    annual[m.index.to_numpy()] = m.to_numpy()
    srt = np.sort(annual)[::-1]
    return {rp: float(srt[int(round(sim.years / rp)) - 1]) for rp in rps}


if __name__ == "__main__":
    raise SystemExit(main())
