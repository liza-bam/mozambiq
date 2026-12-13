# ruff: noqa: E501
"""R.2: radar-report pairs in populated units, daytime only (Kopp et al. 2024 mechanics on H3).

A pair is one (convective day, unit). The unit is an H3 resolution-6 cell (about 36 km², ~6 km
across) in the population mask (``popmask.py``). Kopp et al. max-upscale radar and reports to
4 km x 4 km (16 km²); H3 has no cell of that size (resolution 7 is 5.2 km², below the ~4 km wind
drift that their choice rests on; resolution 6 is 36 km²), so resolution 6 is the default [P] and
resolution 7 a sensitivity. Both sides are max-upscaled: the radar value of a unit is the largest
daytime MESH of the 0.01 degree pixels whose centres fall in it, the report value the largest
report size in it.

* Radar: daytime maximum 12:00-03:00 UTC (``daytime.py``). MESH above ``CAP_MM`` = 127 mm is removed
  as spurious [S] (Wendt & Jirak 2021 §3a, checked #2). Days not in the daytime cache had a 24-hour
  maximum below 19 mm in the focus box, so their radar value is "below 19 mm" (0 here).
* Reports: NOAA Storm Events hail (Texas table), point = begin point, time = begin time (UTC),
  daytime when 12:00 <= t < 03:15 UTC (Kopp: reports to 21:15 local) [P adapted]. Convective day:
  the day ending at 12 UTC after the report.
* Lightning (R3, decision R-d): optional. With a ``lightning.Lightning`` reader, ``lightning_ok``
  keeps a daytime MESH pixel only if a CG flash fell within 40 km of it in the hour of its daytime
  maximum [S] (Wendt & Jirak 2021); other pixels drop below 19 mm. Unit-days stay in the table
  (their reports too); a unit whose MESH pixels all fail becomes "below 19 mm". ``None`` keeps all.
* Days: every day from 2020-10-15 to 2025-12-31 on which a masked unit has daytime MESH >= 19 mm or a
  daytime report (the "active days"); correct negatives are counted on those days only [P].
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from crc_lab.radar import analysis, daytime

CAP_MM = 127.0  # [S] Wendt & Jirak 2021 §3a
FIRST_DAY = dt.date(2020, 10, 15)  # first full convective day of the AWS daytime files
LAST_DAY = dt.date(2025, 12, 31)
DAY_START_H, DAY_END_H, DAY_END_MIN = 12, 3, 15  # report daytime window, UTC


def convective_day(t: pd.Series) -> pd.Series:
    """The date on which the convective day (12 UTC to 12 UTC) of a UTC time ends."""
    return (
        t.dt.tz_convert("UTC").dt.tz_localize(None) - pd.Timedelta(hours=12)
    ).dt.date + dt.timedelta(days=1)


def is_daytime(t: pd.Series) -> pd.Series:
    """12:00 <= UTC time < 03:15 (next day)."""
    t = t.dt.tz_convert("UTC")
    minutes = t.dt.hour * 60 + t.dt.minute
    return (minutes >= DAY_START_H * 60) | (minutes < DAY_END_H * 60 + DAY_END_MIN)


def pixel_units(
    grid: dict, box: tuple[float, float, float, float], res: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows, columns and H3 cell (int) at ``res`` of every pixel centre in the box."""
    import h3

    r0, r1, c0, c1 = daytime.window_rows_cols(grid, box)
    rr, cc = np.mgrid[r0 : r1 + 1, c0 : c1 + 1]
    lat = grid["lat0"] + grid["dlat"] * rr.ravel()
    lon = grid["lon0"] + grid["dlon"] * cc.ravel()
    cells = np.array(
        [h3.str_to_int(h3.latlng_to_cell(a, o, res)) for a, o in zip(lat, lon, strict=True)],
        dtype=np.uint64,
    )
    return rr.ravel(), cc.ravel(), cells


def radar_by_unit(
    daytime_cache: Path,
    units: np.ndarray,
    box: tuple[float, float, float, float],
    res: int,
    lightning=None,
) -> pd.DataFrame:
    """Daytime MESH maximum per (day, unit) for units in ``units`` (>= 19 mm only).

    Also returns, in ``df.attrs["lightning"]``, the masked pixels with MESH >= 19 mm before and after
    the lightning rule.
    """
    files = analysis.day_files(daytime_cache)
    grid = analysis.grid_of(files[0])
    rows, cols, cells = pixel_units(grid, box, res)
    index = {int(u): i for i, u in enumerate(units)}
    pix_unit = np.array([index.get(int(c), -1) for c in cells])
    lookup = np.full(grid["shape"], -1, dtype=np.int64)
    lookup[rows, cols] = pix_unit
    out = []
    before = after = 0
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (FIRST_DAY <= day <= LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
            h = z["hour_index"]
        u = lookup[r, c]
        keep = (u >= 0) & (v <= CAP_MM)
        before += int(keep.sum())
        if lightning is not None and keep.any():
            keep[keep] = lightning_ok(lightning, day, grid, r[keep], c[keep], h[keep])
        after += int(keep.sum())
        if not keep.any():
            out.append(
                pd.DataFrame({"day": [day], "unit": [-1], "mesh_mm": [np.nan]})
            )  # active day marker
            continue
        best = np.zeros(len(units))
        np.maximum.at(best, u[keep], v[keep])
        hit = np.flatnonzero(best > 0)
        out.append(pd.DataFrame({"day": day, "unit": hit, "mesh_mm": best[hit]}))
    df = pd.concat(out, ignore_index=True)
    df.attrs["lightning"] = {"pixels_before": before, "pixels_after": after}
    return df


def reports_by_unit(events: Path, units: np.ndarray, res: int) -> pd.DataFrame:
    """Largest daytime hail report per (day, unit), with the report count."""
    import h3
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    t = pq.read_table(
        events, columns=["event_type", "begin_utc", "begin_lat", "begin_lon", "hail_size_mm"]
    )
    t = (
        t.filter(pc.equal(t["event_type"], "Hail"))
        .to_pandas()
        .dropna(subset=["begin_utc", "begin_lat", "begin_lon", "hail_size_mm"])
    )
    t["day"] = convective_day(t["begin_utc"])
    t = t[(t["day"] >= FIRST_DAY) & (t["day"] <= LAST_DAY)]
    t["daytime"] = is_daytime(t["begin_utc"])
    t["cell"] = [
        h3.str_to_int(h3.latlng_to_cell(a, o, res))
        for a, o in zip(t.begin_lat, t.begin_lon, strict=True)
    ]
    index = {int(u): i for i, u in enumerate(units)}
    t["unit"] = [index.get(int(c), -1) for c in t["cell"]]
    t = t[t["unit"] >= 0]
    return t


def lightning_ok(
    lightning, day: dt.date, grid: dict, rows: np.ndarray, cols: np.ndarray, hours: np.ndarray
) -> np.ndarray:
    """R3: True for MESH pixels confirmed by lightning (40 km, same hour); all True without a reader."""
    if lightning is None:
        return np.ones(len(rows), dtype=bool)
    return lightning.confirmed(day, grid, rows, cols, hours)


def build(
    daytime_cache: Path,
    events: Path,
    units: np.ndarray,
    box: tuple[float, float, float, float],
    res: int,
    *,
    lightning=None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """The pair table over active days x masked units: radar (0 if < 19 mm) and report maximum.

    Active days are those of the table without lightning, so that with and without lightning the
    same unit-days are scored."""
    radar = radar_by_unit(daytime_cache, units, box, res, lightning)
    radar_all = radar if lightning is None else radar_by_unit(daytime_cache, units, box, res)
    rep = reports_by_unit(events, units, res)
    day_rep = rep[rep["daytime"]]
    agg = (
        day_rep.groupby(["day", "unit"])
        .agg(report_mm=("hail_size_mm", "max"), n_reports=("hail_size_mm", "size"))
        .reset_index()
    )
    active = sorted(set(radar_all.loc[radar_all["unit"] >= 0, "day"]) | set(agg["day"]))
    grid = pd.MultiIndex.from_product([active, range(len(units))], names=["day", "unit"]).to_frame(
        index=False
    )
    pairs = grid.merge(radar[radar["unit"] >= 0], on=["day", "unit"], how="left").merge(
        agg, on=["day", "unit"], how="left"
    )
    pairs["mesh_mm"] = pairs["mesh_mm"].fillna(0.0)
    pairs["report_mm"] = pairs["report_mm"].fillna(0.0)
    pairs["n_reports"] = pairs["n_reports"].fillna(0).astype(int)
    pairs["unit_id"] = units[pairs["unit"].to_numpy()].astype(np.uint64)
    pairs["year"] = [d.year for d in pairs["day"]]
    info = {
        "active_days": len(active),
        "units": len(units),
        "pairs": len(pairs),
        "reports_in_mask_all_hours": int(len(rep)),
        "reports_in_mask_daytime": int(len(day_rep)),
        "reports_in_mask_night": int((~rep["daytime"]).sum()),
        "lightning": "not applied"
        if lightning is None
        else {
            "rule": "CG flash within 40 km in the hour of the pixel's daytime maximum",
            "mesh_pixels_before": radar.attrs["lightning"]["pixels_before"],
            "mesh_pixels_after": radar.attrs["lightning"]["pixels_after"],
            "days_without_lightning_file": sorted(set(lightning.missing_days)),
            "pixels_kept_before_nldn_start": lightning.kept_without_data,
        },
        "resolution": res,
    }
    return pairs.drop(columns=["unit"]), info


SIZE_CLASSES_MM = (25.4, 38.1, 50.8, 63.5)  # 1, 1.5, 2 and 2.5 inches


def counts_by_class(pairs: pd.DataFrame) -> list[dict[str, object]]:
    """Pairs by report size class and by MESH class (both >= threshold)."""
    out = []
    for t in (19.0, *SIZE_CLASSES_MM):
        out.append(
            {
                "threshold_mm": t,
                "reports_ge": int((pairs["report_mm"] >= t).sum()),
                "mesh_ge": int((pairs["mesh_mm"] >= t).sum()),
                "both_ge": int(((pairs["report_mm"] >= t) & (pairs["mesh_mm"] >= t)).sum()),
                "report_ge_with_mesh_ge19": int(
                    ((pairs["report_mm"] >= t) & (pairs["mesh_mm"] >= 19)).sum()
                ),
            }
        )
    return out


def night_pairs(
    daily_cache: Path,
    daytime_cache: Path,
    events: Path,
    units: np.ndarray,
    box: tuple[float, float, float, float],
    res: int,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """R13 night check: (day, unit) with night MESH >= 19 mm and a night report.

    Night MESH of a unit: the largest 24-hour MESH (``mrms.py``, 12 to 12 UTC) among its pixels whose
    24-hour value exceeds their daytime value (``daytime.py``), i.e. pixels whose maximum fell outside
    12:00-03:00 UTC. It is a lower bound on the unit's night maximum (a pixel whose night peak was
    below its day peak is not seen). Night report: begin time 03:15-12:00 UTC. Same mask, units,
    cap and period as the daytime pairs; days with no daytime file have no pixel >= 19 mm in the
    focus box by day, so every pixel above 19 mm on them is a night pixel.
    """
    files = {p.stem: p for p in analysis.day_files(daily_cache)}
    dfiles = {p.stem: p for p in analysis.day_files(daytime_cache)}
    grid = analysis.grid_of(next(iter(files.values())))
    rows, cols, cells = pixel_units(grid, box, res)
    index = {int(u): i for i, u in enumerate(units)}
    lookup = np.full(grid["shape"], -1, dtype=np.int64)
    lookup[rows, cols] = [index.get(int(c), -1) for c in cells]
    out = []
    for stem, path in sorted(files.items()):
        day = dt.datetime.strptime(stem, "%Y%m%d").date()
        if not (FIRST_DAY <= day <= LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        u = lookup[r, c] if len(r) else np.zeros(0, np.int64)
        keep = (u >= 0) & (v <= CAP_MM)
        if not keep.any():
            continue
        day_v = np.zeros(grid["shape"], dtype=np.float32)
        if stem in dfiles:
            with np.load(dfiles[stem]) as z:
                day_v[z["rows"].astype(np.int64), z["cols"].astype(np.int64)] = z["tenths"] / 10.0
        night = keep & (v > day_v[r, c] + 0.05)
        if not night.any():
            continue
        best = np.zeros(len(units))
        np.maximum.at(best, u[night], v[night])
        hit = np.flatnonzero(best > 0)
        out.append(pd.DataFrame({"day": day, "unit": hit, "mesh_mm": best[hit]}))
    radar = pd.concat(out, ignore_index=True)
    rep = reports_by_unit(events, units, res)
    nrep = (
        rep[~rep["daytime"]]
        .groupby(["day", "unit"])
        .agg(report_mm=("hail_size_mm", "max"))
        .reset_index()
    )
    both = radar.merge(nrep, on=["day", "unit"], how="inner")
    info = {
        "unit_days_with_night_mesh": len(radar),
        "unit_days_with_night_report": len(nrep),
        "night_report_with_night_mesh": len(both),
        "night_report_without_night_mesh_ge19": int(
            len(nrep) - len(nrep.merge(radar, on=["day", "unit"], how="inner"))
        ),
    }
    return both, info
