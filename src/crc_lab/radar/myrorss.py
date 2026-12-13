# ruff: noqa: E501
"""MYRORSS MESH 1998-2011 (NOAA open data, AWS ``noaa-oar-myrorss-pds``): stream, cut, keep the daily maximum.

MYRORSS (Multi-Year Reanalysis of Remotely Sensed Storms, NSSL / NCEI) reprocessed the WSR-88D
archive with the WDSS-II algorithms of its time: single-polarisation radars and RUC model
environments. Its MESH is assumed to be the Witt et al. (1998) formula, like operational MRMS: no
source read states it (run 3 check #55; open item in report 7). One sparse netCDF (gzipped) per
volume on the 0.01 degree CONUS grid, about every 5 minutes, ~296 files a day.

A day folder ``YYYY/MM/DD`` holds the volumes from about 11:35 UTC on that date to about 12:08 UTC
on the next: a convective day. Only files with a time in [D 12:00, D+1 12:00) UTC are read (the
files just before 12:00 are also in the previous folder), and the day is labelled with its end
date D+1, the convention of the MRMS ``MESH_Max_1440min`` file valid at 12 UTC (``mrms.py``).

Nothing is stored but the cut: every file is read in memory, the pixels inside ``mrms.BOX`` at or
above ``mrms.KEEP_MM`` are kept, the day's maximum per pixel (and the UTC hour of that maximum) is
written to one small ``.npz`` on the same grid as the MRMS cache (row 0 at 36.995 N, column 0 at
-106.995), and the raw bytes are dropped. The ``.npz`` is the done marker, so a pull resumes.

Grid note: the files state ``Latitude`` 55.005 and ``Longitude`` -130.005 with 0.01 degree spacing;
``pixel_x`` is the latitude index (row) and ``pixel_y`` the longitude index (checked on
2008-05-02, the reverse of the guess in report 7a). Pixel centres are taken as 55.005 - 0.01 x and
-130.005 + 0.01 y, which puts them on the MRMS pixel centres exactly; if the stated corner were the
outer edge, the true centres would be 0.005 degree (about 0.5 km) off. Values above the cap are
kept in the cut; the 127 mm cap is applied where the data are used.
"""

from __future__ import annotations

import datetime as dt
import gzip
import io
import json
import os
import re
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from crc_lab.radar import mrms

BUCKET = "https://noaa-oar-myrorss-pds.s3.amazonaws.com"
PRODUCT = "MESH/00.25"
FIRST_FOLDER = dt.date(1998, 1, 1)
LAST_FOLDER = dt.date(2011, 12, 31)
#: MYRORSS row/column of the MRMS cache's pixel (0, 0): row = pixel_x - ROW0, col = pixel_y - COL0
ROW0 = 1801
COL0 = 2301
SHAPE = (1150, 1400)  # the MRMS cache's Texas box grid
LAT0, LON0, DLAT, DLON = 36.995, -106.995, -0.01, 0.01
_KEY = re.compile(r"<Key>([^<]+)</Key>")
_TRUNC = re.compile(r"<IsTruncated>true</IsTruncated>")
_NEXT = re.compile(r"<NextContinuationToken>([^<]+)</NextContinuationToken>")
_STAMP = re.compile(r"(\d{8})-(\d{6})\.netcdf")


def _get(url: str, *, tries: int = 5, timeout: float = 60.0) -> bytes:
    """GET with retries and back-off; a 404 is raised at once."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404 or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            if attempt == tries - 1:
                raise
        time.sleep(min(30.0, 1.5 * 2**attempt))
    raise RuntimeError("unreachable")


def list_folder(folder: dt.date) -> list[str]:
    """Keys of the MESH files in one day folder (S3 list API, anonymous)."""
    prefix = f"{folder:%Y/%m/%d}/{PRODUCT}/"
    keys: list[str] = []
    token = None
    while True:
        url = f"{BUCKET}/?list-type=2&prefix={prefix}"
        if token:
            url += "&continuation-token=" + urllib.request.quote(token, safe="")
        text = _get(url).decode()
        keys += _KEY.findall(text)
        if not _TRUNC.search(text):
            return keys
        token = _NEXT.search(text).group(1)


def stamp_of(key: str) -> dt.datetime:
    m = _STAMP.search(key)
    if not m:
        raise ValueError(f"no time stamp in {key!r}")
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")


def in_window(keys: list[str], folder: dt.date) -> list[str]:
    """Keys whose time is in [folder 12:00, folder + 1 day 12:00) UTC."""
    start = dt.datetime.combine(folder, dt.time(12))
    end = start + dt.timedelta(days=1)
    return [k for k in keys if start <= stamp_of(k) < end]


def decode(raw: bytes) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(row, col, mm) on the cache grid of the pixels inside the box at or above ``KEEP_MM``.

    Runs (``pixel_count`` > 1) are expanded along the longitude index.
    """
    from scipy.io import netcdf_file

    data = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    with netcdf_file(io.BytesIO(data), "r", mmap=False) as f:
        if f.dimensions.get("pixel", 1) == 0 or "MESH" not in f.variables:
            return (np.zeros(0, np.int32),) * 2 + (np.zeros(0, np.float32),)
        mm = np.asarray(f.variables["MESH"].data, dtype=np.float32)
        x = np.asarray(f.variables["pixel_x"].data, dtype=np.int32)
        y = np.asarray(f.variables["pixel_y"].data, dtype=np.int32)
        n = np.asarray(f.variables["pixel_count"].data, dtype=np.int32)
    keep = (
        np.isfinite(mm) & (mm >= mrms.KEEP_MM) & (mm < 6000.0)
    )  # inf and absurd values are not hail
    mm, x, y, n = mm[keep], x[keep], y[keep], n[keep]
    if (n > 1).any():
        rep = np.maximum(n, 1)
        offsets = np.arange(rep.sum()) - np.repeat(np.cumsum(rep) - rep, rep)
        x, y, mm = np.repeat(x, rep), np.repeat(y, rep) + offsets, np.repeat(mm, rep)
    row, col = x - ROW0, y - COL0
    inside = (row >= 0) & (row < SHAPE[0]) & (col >= 0) & (col < SHAPE[1])
    return row[inside], col[inside], mm[inside]


def out_path(cache: Path, day: dt.date) -> Path:
    return cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"


def reduce_folder(folder: dt.date, cache: Path, pool: ThreadPoolExecutor) -> dict[str, object]:
    """Fetch one day folder's MESH files (in ``pool``), keep the day's maximum in the box."""
    day = folder + dt.timedelta(days=1)  # label: the convective day's end date (MRMS convention)
    out = out_path(cache, day)
    if out.exists():
        return {"day": day.isoformat(), "status": "cached"}
    started = time.time()
    try:
        keys = in_window(list_folder(folder), folder)
    except Exception as error:  # noqa: BLE001
        return {"day": day.isoformat(), "status": "error", "error": f"list: {error}"[:200]}
    peak = np.zeros(SHAPE, dtype=np.float32)
    hour = np.zeros(SHAPE, dtype=np.uint8)
    t0 = dt.datetime.combine(folder, dt.time(12))
    failed: list[str] = []
    nbytes = 0

    def one(key: str) -> tuple[str, bytes | None]:
        try:
            return key, _get(f"{BUCKET}/{key}")
        except Exception:  # noqa: BLE001 - counted, the day is marked incomplete
            return key, None

    for key, raw in pool.map(one, keys):
        if raw is None:
            failed.append(key)
            continue
        nbytes += len(raw)
        try:
            r, c, v = decode(raw)
        except Exception:  # noqa: BLE001
            failed.append(key)
            continue
        if not len(r):
            continue
        h = int((stamp_of(key) - t0).total_seconds() // 3600)
        better = v > peak[r, c]
        r, c, v = r[better], c[better], v[better]
        # several values for one pixel in one file cannot happen (a sparse grid lists a pixel once)
        peak[r, c] = v
        hour[r, c] = h
    if failed and len(failed) > max(3, len(keys) // 20):
        return {
            "day": day.isoformat(),
            "status": "error",
            "error": f"{len(failed)} of {len(keys)} files failed",
        }
    rows, cols = np.nonzero(peak >= mrms.KEEP_MM)
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
    os.close(fd)
    np.savez_compressed(
        tmp,
        rows=rows.astype(np.uint16),
        cols=cols.astype(np.uint16),
        tenths=np.round(peak[rows, cols] * 10).astype(np.uint16),
        hour_from_12utc=hour[rows, cols],
        shape=np.array(SHAPE),
        lat0=LAT0,
        lon0=LON0,
        dlat=DLAT,
        dlon=DLON,
        n_files=len(keys) - len(failed),
        n_failed=len(failed),
    )
    os.replace(tmp, out)
    return {
        "day": day.isoformat(),
        "status": "ok" if keys else "empty",
        "files": len(keys),
        "failed": len(failed),
        "bytes": nbytes,
        "cells": int(len(rows)),
        "max_mm": float(peak.max()),
        "seconds": round(time.time() - started, 1),
    }


def fetch_range(
    start: dt.date, end: dt.date, cache: Path, *, files_in_flight: int = 32, days_in_flight: int = 4
) -> dict[str, object]:
    """Pull every day folder in [start, end] (folder dates); append to ``manifest.jsonl``."""
    cache.mkdir(parents=True, exist_ok=True)
    folders = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    counts: dict[str, int] = {}
    nbytes = 0
    lock = threading.Lock()
    started = time.time()
    with (
        ThreadPoolExecutor(max_workers=files_in_flight) as files,
        ThreadPoolExecutor(max_workers=days_in_flight) as days,
        (cache / "manifest.jsonl").open("a") as log,
    ):
        for entry in days.map(lambda f: reduce_folder(f, cache, files), folders):
            with lock:
                counts[entry["status"]] = counts.get(entry["status"], 0) + 1
                nbytes += int(entry.get("bytes", 0))
                if entry["status"] != "cached":
                    log.write(json.dumps(entry) + "\n")
                    log.flush()
    return {
        "folders": len(folders),
        "counts": counts,
        "bytes": nbytes,
        "seconds": round(time.time() - started, 1),
        "source": BUCKET,
        "product": PRODUCT,
        "box": mrms.BOX,
        "keep_mm": mrms.KEEP_MM,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=FIRST_FOLDER.isoformat(), help="first day folder")
    parser.add_argument("--end", default=LAST_FOLDER.isoformat(), help="last day folder")
    parser.add_argument("--cache", type=Path, default=Path("data/cache/myrorss"))
    parser.add_argument("--files", type=int, default=32, help="concurrent file GETs")
    parser.add_argument("--days", type=int, default=4, help="day folders in flight")
    a = parser.parse_args()
    print(
        json.dumps(
            fetch_range(
                dt.date.fromisoformat(a.start),
                dt.date.fromisoformat(a.end),
                a.cache,
                files_in_flight=a.files,
                days_in_flight=a.days,
            )
        )
    )
