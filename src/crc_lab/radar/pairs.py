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
* Lightning (R3, decision R-d): no processed lightning source yet. ``lightning_ok`` takes an
  optional mask of (day, unit) pairs with lightning within 40 km and 1 hour; ``None`` keeps all.
* Days: every day from 2020-10-15 to 2025-12-31 on which the focus box has daytime MESH >= 19 mm or a
  daytime report in a masked unit (the "active days"); correct negatives are counted on those days
  only [P].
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
    daytime_cache: Path, units: np.ndarray, box: tuple[float, float, float, float], res: int
) -> pd.DataFrame:
    """Daytime MESH maximum per (day, unit) for units in ``units`` (>= 19 mm only)."""
    files = analysis.day_files(daytime_cache)
    grid = analysis.grid_of(files[0])
    rows, cols, cells = pixel_units(grid, box, res)
    index = {int(u): i for i, u in enumerate(units)}
    pix_unit = np.array([index.get(int(c), -1) for c in cells])
    lookup = np.full(grid["shape"], -1, dtype=np.int64)
    lookup[rows, cols] = pix_unit
    out = []
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (FIRST_DAY <= day <= LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        u = lookup[r, c]
        keep = (u >= 0) & (v <= CAP_MM)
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


def lightning_ok(pairs: pd.DataFrame, lightning: set[tuple[dt.date, int]] | None) -> pd.Series:
    """R3 hook: True where lightning confirms the pair (or when no lightning mask is given)."""
    if lightning is None:
        return pd.Series(True, index=pairs.index)
    return pd.Series(
        [(d, int(u)) in lightning for d, u in zip(pairs["day"], pairs["unit_id"], strict=True)],
        index=pairs.index,
    )


def build(
    daytime_cache: Path,
    events: Path,
    units: np.ndarray,
    box: tuple[float, float, float, float],
    res: int,
    *,
    lightning: set[tuple[dt.date, int]] | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """The pair table over active days x masked units: radar (0 if < 19 mm) and report maximum."""
    radar = radar_by_unit(daytime_cache, units, box, res)
    rep = reports_by_unit(events, units, res)
    day_rep = rep[rep["daytime"]]
    agg = (
        day_rep.groupby(["day", "unit"])
        .agg(report_mm=("hail_size_mm", "max"), n_reports=("hail_size_mm", "size"))
        .reset_index()
    )
    active = sorted(set(radar.loc[radar["unit"] >= 0, "day"]) | set(agg["day"]))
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
    pairs = pairs[lightning_ok(pairs, lightning)]
    info = {
        "active_days": len(active),
        "units": len(units),
        "pairs": len(pairs),
        "reports_in_mask_all_hours": int(len(rep)),
        "reports_in_mask_daytime": int(len(day_rep)),
        "reports_in_mask_night": int((~rep["daytime"]).sum()),
        "lightning": "not applied (no processed lightning source; decision R-d)"
        if lightning is None
        else "applied",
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
