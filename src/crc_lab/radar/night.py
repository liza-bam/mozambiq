# ruff: noqa: E501
"""R13: the night-conversion sensitivity of the statewide v1 loss (decision of 2026-12-16).

``CRC_RADAR_AREA=texas python -m crc_lab.radar.night`` (``just r13-night``) runs Stage R's band event sets
again with one change: every simulated event takes the size conversion fitted on the night pairs
(``pairs.night_pairs``, R13 check of report 7 §13.3) instead of the daytime fit (R-e). The catalogue,
the era map, the environmental weights, the libraries, the seed, the placements, the MESH perturbations
and the probability levels u are the main run's (``events.simulate`` draws them before the conversion
is applied), so the night run is the lower bound "all hail at night" on the same events. Only the cases
the composite and the measures read are computed (v0, v1 and every case of ``measures.json``).

Before the night run the daytime conversion is run again on ``CHECK_BANDS``; their year losses must
equal the main run's ``plant_year_loss.parquet`` exactly, or the build stops (the inputs rebuilt here
are the main run's).

R13-b: the night share f, measured in the MRMS years with daytime files (2020-10-15 to 2025): a pixel is a
night pixel when its 24-hour MESH (12-12 UTC) exceeds its daytime MESH (12:00-03:00 UTC) by more than
0.05 mm, as ``pairs.night_pairs`` defines it; a swath (8-connected MESH >= 19 mm, at least
``swaths.MIN_PIXELS`` pixels, cut to the box) is a night swath when its largest pixel is. The realistic
case is ``mix(day, night, f) = (1 - f) day + f night``: exact in expectation, since each event would
take one conversion or the other.

Writes ``data/assets/radar_r_texas/night/`` (git-ignored): ``plant_year_loss.parquet``, ``v1_loss.json``,
``plant_loss_v1.parquet`` (as Stage R's, for ``composite --night`` and ``measures --night``) and
``r13.json`` (f, both fits, the reproduction check, timings). The main outputs are not touched.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.radar import analysis, area, convert, pairs, popmask, swaths

NIGHT_DIR = "night"  # as composite.NIGHT_DIR
#: [P] bands run again with the daytime conversion as the reproduction check (one per kind: north, far
#: west, coast); small enough to take about a minute
CHECK_BANDS = ("B3", "W", "S3")
#: [P] the share used for the mix: swaths statewide (each event is one swath; the plants are statewide)
F_BASIS = ("texas", "swaths")
REFERENCE_MESH = (25, 38, 51, 64, 76, 102, 127)
MARGIN_MM = 0.05  # as pairs.night_pairs: a 24-hour value above the daytime value by more than this


def mix(day: float, night: float, f: float) -> float:
    """The realistic case: a share f of events at night, the rest by day (exact in expectation)."""
    if not 0.0 <= f <= 1.0:
        raise ValueError(f"f must lie in [0, 1], not {f}")
    return (1.0 - f) * day + f * night


def swath_night_flags(
    rows: np.ndarray, cols: np.ndarray, mesh: np.ndarray, night: np.ndarray, min_pixels: int
) -> tuple[int, int]:
    """Swaths (8-connected pixels, at least ``min_pixels``) among the given pixels, and how many have their
    largest pixel at night. Returns (swaths, night swaths)."""
    from scipy import ndimage

    if len(rows) == 0:
        return 0, 0
    r0, c0 = int(rows.min()), int(cols.min())
    shape = (int(rows.max()) - r0 + 1, int(cols.max()) - c0 + 1)
    dense = np.zeros(shape, bool)
    dense[rows - r0, cols - c0] = True
    labels, k = ndimage.label(dense, structure=np.ones((3, 3), bool))
    lab = labels[rows - r0, cols - c0]
    n = np.bincount(lab, minlength=k + 1)
    order = np.lexsort((-mesh, lab))  # by label, largest MESH first
    first = order[np.r_[True, lab[order][1:] != lab[order][:-1]]]
    keep = n[lab[first]] >= min_pixels
    return int(keep.sum()), int(night[first][keep].sum())


def night_share(root: Path, boxes: dict[str, tuple[float, float, float, float]]) -> dict[str, Any]:
    """R13-b: share of MESH >= 19 mm pixel-days and swaths whose maximum fell outside 12:00-03:00 UTC, per box."""
    from crc_lab.radar.daytime import window_rows_cols

    files = analysis.day_files(root / "data/cache/mrms")
    dfiles = {p.stem: p for p in analysis.day_files(root / "data/cache/mrms-daytime")}
    grid = analysis.grid_of(files[0])
    win = {k: window_rows_cols(grid, b) for k, b in boxes.items()}
    zero = {"days": 0, "days_without_daytime_file": 0, "days_with_missing_hours": 0, "pixels": 0, "night_pixels": 0,
            "pixels_ge29": 0, "night_pixels_ge29": 0, "pixels_ge51": 0, "night_pixels_ge51": 0, "swaths": 0, "night_swaths": 0}  # fmt: skip
    acc = {k: dict(zero) for k in boxes}
    day_v = np.zeros(grid["shape"], np.float32)
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (pairs.FIRST_DAY <= day <= pairs.LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        sig = (v >= swaths.KEEP_MM) & (v <= swaths.CAP_MM)
        r, c, v = r[sig], c[sig], v[sig]
        inside = {k: (r >= w[0]) & (r <= w[1]) & (c >= w[2]) & (c <= w[3]) for k, w in win.items()}
        busy = [k for k in boxes if inside[k].any()]
        if not busy:
            continue
        dpath = dfiles.get(path.stem)
        if dpath is None:
            for k in busy:
                acc[k]["days_without_daytime_file"] += 1
            continue
        with np.load(dpath) as z:
            missing = int(z["missing_hours"]) if "missing_hours" in z.files else 0
            dr, dc, dv = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        if missing:
            for k in busy:
                acc[k]["days_with_missing_hours"] += 1
            continue
        day_v.fill(0)
        day_v[dr, dc] = dv
        night = v > day_v[r, c] + MARGIN_MM
        for k in busy:
            s = inside[k]
            a = acc[k]
            a["days"] += 1
            a["pixels"] += int(s.sum())
            a["night_pixels"] += int((s & night).sum())
            for t in (29, 51):
                a[f"pixels_ge{t}"] += int((s & (v >= t)).sum())
                a[f"night_pixels_ge{t}"] += int((s & night & (v >= t)).sum())
            n, nn = swath_night_flags(r[s], c[s], v[s], night[s], swaths.MIN_PIXELS)
            a["swaths"] += n
            a["night_swaths"] += nn
    out = {}
    for k, a in acc.items():
        out[k] = a | {
            "box": list(boxes[k]),
            "share_pixels": a["night_pixels"] / a["pixels"] if a["pixels"] else None,
            "share_pixels_ge29": a["night_pixels_ge29"] / a["pixels_ge29"] if a["pixels_ge29"] else None,
            "share_pixels_ge51": a["night_pixels_ge51"] / a["pixels_ge51"] if a["pixels_ge51"] else None,
            "share_swaths": a["night_swaths"] / a["swaths"] if a["swaths"] else None,
        }  # fmt: skip
    return {
        "what": "MESH >= 19 mm (<= 127 mm) pixel-days and swaths (8-connected, >= 4 pixels, cut to the box) whose 24-hour maximum (12-12 UTC) exceeds the daytime maximum (12:00-03:00 UTC) by more than 0.05 mm; a swath by its largest pixel",
        "period": [pairs.FIRST_DAY.isoformat(), pairs.LAST_DAY.isoformat()],
        "excluded": "days with MESH >= 19 mm in the box but no daytime file, and days whose daytime file misses hours (the daytime maximum would be too low)",
        "boxes": out,
    }


def fit_summary(conv: convert.Conversion) -> dict[str, Any]:
    return conv.to_dict() | {
        "size_at_mesh": {
            f"{m:g}": [round(float(x), 1) for x in conv.quantiles(np.array([m]))[0]]
            for m in REFERENCE_MESH
        }
    }


def day_conversion(path: Path) -> convert.Conversion:
    """The main run's conversion, read back from its ``conversion.json`` (floats round-trip exactly)."""
    d = json.loads(path.read_text())
    return convert.Conversion(
        {
            float(q): (float(a), float(b))
            for q, a, b in zip(d["levels"], d["a"], d["b"], strict=True)
        },
        int(d["pairs"]),
    )


def night_conversion(root: Path) -> tuple[convert.Conversion, dict[str, Any]]:
    """The night fit of Stage R's R13 check (``stage_r.step_night``): night pairs in the calibration area."""
    from crc_lab.radar import stage_r

    units, _ = stage_r.units_for(root / "data/cache", 6, popmask.MIN_AREA_KM2)
    both, info = pairs.night_pairs(
        root / "data/cache/mrms",
        root / "data/cache/mrms-daytime",
        root / "data/storm-events/events.parquet",
        units,
        stage_r.FOCUS,
        6,
    )
    hits = both[(both["mesh_mm"] >= 19) & (both["report_mm"] > 0)]
    if len(hits) < stage_r.NIGHT_MIN_PAIRS:
        raise SystemExit(
            f"{len(hits)} night pairs, fewer than {stage_r.NIGHT_MIN_PAIRS}: no night fit"
        )
    return convert.Conversion.fit(hits["mesh_mm"].to_numpy(), hits["report_mm"].to_numpy()), info


def needed_cases() -> list[str]:
    """v1 and every hail case the measures read (the composite reads v1 and v0)."""
    from crc_lab.impacts import measures, pv_hail_v1_loss

    doc = measures.load()
    want = (
        {pv_hail_v1_loss.MAIN}
        | {m["case"] for m in doc["measures"]}
        | {m.get("base", pv_hail_v1_loss.MAIN) for m in doc["measures"]}
    )
    return [n for n, _, _ in pv_hail_v1_loss.CASES if n in want]


def reproduction(
    root: Path, out_dir: Path, year_losses: dict[str, dict[str, np.ndarray]]
) -> dict[str, Any]:
    """The daytime rerun of CHECK_BANDS against the main run's year losses: must be equal."""
    ids = sorted(year_losses["v0"])
    ref = pd.read_parquet(
        root / out_dir / "plant_year_loss.parquet", filters=[("asset_id", "in", ids)]
    )
    ref = ref.sort_values(["case", "asset_id", "year"])
    by = {k: g["loss_usd"].to_numpy() for k, g in ref.groupby(["case", "asset_id"], observed=True)}
    worst, compared, equal = 0.0, 0, True
    for case, per in year_losses.items():
        for a, mine in per.items():
            theirs = by.get((case, a), np.zeros(0))
            mine = np.asarray(mine, float)
            if len(theirs) != len(mine):
                equal = False
                continue
            compared += 1
            equal &= bool(np.array_equal(mine, theirs))
            den = max(float(theirs.mean()), 1.0)
            worst = max(worst, abs(float(mine.mean()) - float(theirs.mean())) / den)
    return {"bands": list(CHECK_BANDS), "plants": len(ids), "plant_cases_compared": compared,
            "year_losses_equal": equal, "max_relative_eal_difference": worst}  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    from importlib.metadata import version

    from crc_lab.impacts import pv_hail_v1_loss
    from crc_lab.radar import stage_r
    from lab_common.texas import write_json_atomic

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--years", type=int, default=stage_r.YEARS)
    ap.add_argument("--share-only", action="store_true", help="measure f only (R13-b), no loss run")
    a = ap.parse_args(argv)
    if area.NAME != "texas":
        raise SystemExit("run with CRC_RADAR_AREA=texas (the statewide band event sets)")
    root = a.root
    out = root / stage_r.OUT / NIGHT_DIR
    out.mkdir(parents=True, exist_ok=True)
    timings: dict[str, float] = {}
    t = time.time()
    share = night_share(root, {"north": area.AREAS["north"], "texas": area.AREAS["texas"]})
    timings["night_share"] = time.time() - t
    f = share["boxes"][F_BASIS[0]][f"share_{F_BASIS[1]}"]
    doc: dict[str, Any] = {
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "night_share": share,
        "f": {"value": f, "basis": list(F_BASIS), "tag": "[I] measured from the MRMS caches"},
        "comparison_wendt_jirak": "about 40% of significant MESH at night (report 7 §13.3) [S]",
    }
    if a.share_only:
        write_json_atomic(out / "r13.json", doc | {"timings_s": timings}, indent=1)
        print(json.dumps(share, indent=1))
        return 0

    t = time.time()
    day = day_conversion(root / stage_r.OUT / "conversion.json")
    night, night_info = night_conversion(root)
    timings["night_fit"] = time.time() - t
    results: dict[str, Any] = {}
    t = time.time()
    cat = stage_r.step_catalogue(root, results)
    timings["catalogue"] = time.time() - t
    units, _ = stage_r.units_for(root / "data/cache", popmask.RES_UNIT, popmask.MIN_AREA_KM2)
    t = time.time()
    weights = stage_r.step_env(root, cat, units, results)
    timings["environment"] = time.time() - t
    grid = analysis.grid_of(analysis.day_files(root / "data/cache/mrms")[0])
    plants, impacts = stage_r.plant_table(root)
    mrms_years = sum(len(cat.days[e]) for e in swaths.MRMS_ERAS) / 365.25
    era_main = results.get("era_offsets", {}).get("bridged_map") or results["era_map"]
    base = pd.read_parquet(root / stage_r.OUT / "plant_loss.parquet")
    cases = needed_cases()
    alts = {k: v for k, v in pv_hail_v1_loss.alternatives(root, plants).items() if k in cases}
    run = lambda conv, only=None: stage_r.run_bands(  # noqa: E731
        cat,
        era_main,
        weights,
        grid,
        conv,
        mrms_years,
        plants,
        impacts,
        a.years,
        base,
        alts,
        only=only,
    )

    t = time.time()
    check = run(day, CHECK_BANDS)
    rep = reproduction(root, stage_r.OUT, check["year_losses"])
    timings["day_check"] = time.time() - t
    print(json.dumps(rep))
    if not rep["year_losses_equal"]:
        raise SystemExit(
            f"FAILED: the daytime rerun of {CHECK_BANDS} differs from the main run: {rep}"
        )

    t = time.time()
    res = run(night)
    timings["night_bands"] = time.time() - t
    alt_rows = res.pop("alternatives", {})
    stage_r.write_year_losses(root, res.pop("year_losses"), a.years, out=out)
    main_data = json.loads((root / stage_r.SUMMARY).read_text())
    results_v1 = {
        "built": doc["built"],
        "area_label": area.LABEL + ", night conversion for every event (R13)",
        "event_set": {"synthetic_years": a.years, "bands": "the main run's band event sets", "conversion": "night fit (R13)"},
        "bands": res,
        "crc_framework": version("crc-framework"),
        "crc_sdk": version("crc-sdk"),
    }  # fmt: skip
    stage_r.write_v1(root, results_v1, plants, alt_rows, out=out)
    doc |= {
        "conversion_day": fit_summary(day) | {"source": str(stage_r.OUT / "conversion.json")},
        "conversion_night": fit_summary(night) | {"night_pairs": night_info},
        "night_check_in_stage_r": main_data.get("night_check"),
        "day_check": rep,
        "cases": ["v0", *cases],
        "bands": [{k: b.get(k) for k in ("band", "plants", "library_swaths", "rho_per_1000km2_year", "radar_eal_usd", "seconds")} for b in res["bands"]],
        "main_bands": [{k: b.get(k) for k in ("band", "library_swaths", "rho_per_1000km2_year")} for b in main_data["bands"]["bands"]],
        "synthetic_years": a.years,
        "timings_s": {k: round(v, 1) for k, v in timings.items()},
    }  # fmt: skip
    if [(b["band"], b["library_swaths"]) for b in doc["bands"]] != [
        (b["band"], b["library_swaths"]) for b in doc["main_bands"]
    ]:
        raise SystemExit("FAILED: the night run's band libraries differ from the main run's")
    write_json_atomic(out / "r13.json", doc, indent=1, default=str)
    print(json.dumps({"f": doc["f"], "timings_s": doc["timings_s"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
