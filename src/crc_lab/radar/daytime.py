# ruff: noqa: E501
"""Daytime MESH maxima (12-03 UTC) for the calibration pairs, from MRMS ``MESH_Max_60min`` on AWS.

Kopp et al. (2024, AMT 17, §2.3, checked #3) pair radar and reports by day using the radar maximum
between 06:00 and 21:00 UTC (daylight in Switzerland, UTC+1/+2) and reports sent between 06:00 and
21:15 UTC. Texas is on UTC-6/-5; the same local hours are about 12:00-03:00 UTC. The daily file used
for the hazard (``mrms.py``, 12 UTC to 12 UTC) also holds the night, so the daytime maximum is built
here from the hourly maxima valid at 13:00, 14:00, ..., 03:00 UTC (15 files, each the maximum of
the 2-minute MESH over the hour before it): the window 12:00-03:00 UTC of the convective day that
ends at 12 UTC on the labelled date (decision R-e: daytime-only calibration pairs, all hours for
the hazard).

Only days whose daily file has MESH >= 19 mm somewhere in ``window`` are fetched: if the 24-hour
maximum is below 19 mm, so is the daytime maximum, and the pair's radar value is "below 19 mm"
without a download. AWS only (from 2020-10-14): Iowa State keeps no ``MESH_Max_60min`` (checked
2026-12-13: its ``mrms/ncep`` folder has ``MESH`` and ``MESH_Max_1440min``), so the Iowa State year
2019-09-28 to 2020-10-13 enters the hazard but not the pairs.

A missing hourly file is replaced by the next one up to 4 minutes later; hours still missing are
counted per day in the manifest.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from crc_lab.radar import analysis, area, mrms

PRODUCT = "MESH_Max_60min_00.50"
HOURS = (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 0, 1, 2, 3)  # valid times, UTC
FOCUS = area.CAL_CORE  # lon_min, lat_min, lon_max, lat_max: the pilot box (decision R-c) or, with
# CRC_RADAR_AREA=north or texas, the northern-Texas study area (the calibration area, ``area.py``)


def valid_times(day: dt.date) -> list[dt.datetime]:
    """The 15 hourly valid times of the daytime window of the convective day ending ``day`` 12 UTC."""
    prev = day - dt.timedelta(days=1)
    return [dt.datetime.combine(prev if h >= 12 else day, dt.time(h)) for h in HOURS]


def url_for(when: dt.datetime) -> str:
    return (
        f"{mrms.BUCKET}/CONUS/{PRODUCT}/{when:%Y%m%d}/MRMS_{PRODUCT}_{when:%Y%m%d-%H%M%S}.grib2.gz"
    )


def window_rows_cols(
    grid: dict, box: tuple[float, float, float, float]
) -> tuple[int, int, int, int]:
    """Row and column ranges (inclusive) of a lon/lat box on the cache grid."""
    r0 = int(round((box[3] - grid["lat0"]) / grid["dlat"]))
    r1 = int(round((box[1] - grid["lat0"]) / grid["dlat"]))
    c0 = int(round((box[0] - grid["lon0"]) / grid["dlon"]))
    c1 = int(round((box[2] - grid["lon0"]) / grid["dlon"]))
    return min(r0, r1), max(r0, r1), min(c0, c1), max(c0, c1)


def candidate_days(
    daily_cache: Path, box: tuple[float, float, float, float] = FOCUS
) -> list[dt.date]:
    files = analysis.day_files(daily_cache)
    if not files:
        return []
    r0, r1, c0, c1 = window_rows_cols(analysis.grid_of(files[0]), box)
    out = []
    for path in files:
        with np.load(path) as z:
            r, c = z["rows"], z["cols"]
        if ((r >= r0) & (r <= r1) & (c >= c0) & (c <= c1)).any():
            out.append(dt.datetime.strptime(path.stem, "%Y%m%d").date())
    return out


def _retrieve(url: str, path: str, tries: int = 4) -> None:
    """``urlretrieve`` with retries on connection errors (a 404 is raised at once)."""
    import time

    for attempt in range(tries):
        try:
            urllib.request.urlretrieve(url, path)
            return
        except urllib.error.HTTPError:
            raise
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(3 * 2**attempt)


def fetch_day(day: dt.date, cache: Path) -> dict[str, object]:
    out = cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
    if out.exists():
        return {"day": day.isoformat(), "status": "cached"}
    out.parent.mkdir(parents=True, exist_ok=True)
    peak = None
    hour = None
    grid = None
    used, missing = [], []
    for k, when in enumerate(valid_times(day)):
        fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".grib2.gz")
        os.close(fd)
        try:
            got = None
            for minutes in (0, 2, 4):
                t = when + dt.timedelta(minutes=minutes)
                try:
                    _retrieve(url_for(t), tmp)
                    got = t
                    break
                except urllib.error.HTTPError:
                    continue
            if got is None:
                missing.append(when.isoformat())
                continue
            lat, lon, values = mrms.decode(Path(tmp))
            values = np.nan_to_num(values, nan=0.0).astype(np.float32)
            if peak is None:
                peak = np.zeros_like(values)
                hour = np.zeros(values.shape, dtype=np.uint8)
                grid = (lat[0], lon[0], lat[1] - lat[0], lon[1] - lon[0], values.shape)
            better = values > peak
            peak[better] = values[better]
            hour[better] = k  # index into HOURS: the hour ending at HOURS[k]
            used.append(got.isoformat())
        except Exception as error:  # noqa: BLE001
            return {"day": day.isoformat(), "status": "error", "error": str(error)[:200]}
        finally:
            Path(tmp).unlink(missing_ok=True)
    if peak is None:
        return {"day": day.isoformat(), "status": "missing", "missing_hours": len(missing)}
    rows, cols = np.nonzero(peak >= mrms.KEEP_MM)
    fd, part = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
    os.close(fd)
    np.savez_compressed(
        part,
        rows=rows.astype(np.uint16),
        cols=cols.astype(np.uint16),
        tenths=np.round(peak[rows, cols] * 10).astype(np.uint16),
        hour_index=hour[rows, cols],
        shape=np.array(grid[4]),
        lat0=grid[0],
        lon0=grid[1],
        dlat=grid[2],
        dlon=grid[3],
        missing_hours=len(missing),
    )
    os.replace(part, out)
    return {
        "day": day.isoformat(),
        "status": "ok",
        "hours": len(used),
        "missing_hours": missing,
        "cells": int(len(rows)),
        "max_mm": float(peak.max()),
    }


def fetch_days(days: list[dt.date], cache: Path, *, workers: int = 6) -> dict[str, object]:
    from concurrent.futures import ProcessPoolExecutor

    cache.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        (cache / "manifest.jsonl").open("a") as log,
    ):
        for entry in pool.map(fetch_day, days, [cache] * len(days), chunksize=2):
            counts[entry["status"]] = counts.get(entry["status"], 0) + 1
            if entry["status"] != "cached":
                log.write(json.dumps(entry) + "\n")
                log.flush()
    return {"days": len(days), "counts": counts, "product": PRODUCT, "hours_utc": HOURS}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daily", type=Path, default=Path("data/cache/mrms"))
    parser.add_argument("--cache", type=Path, default=Path("data/cache/mrms-daytime"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument(
        "--box",
        choices=("focus", "texas"),
        default="focus",
        help="days with MESH >= 19 mm in the focus box (default) or anywhere in the Texas box mrms.BOX",
    )
    a = parser.parse_args()
    import socket

    socket.setdefaulttimeout(60)  # a stalled connection must fail, not hang a worker
    days = candidate_days(a.daily, FOCUS if a.box == "focus" else mrms.BOX)
    if a.limit:
        days = days[: a.limit]
    print(json.dumps(fetch_days(days, a.cache, workers=a.workers)))
