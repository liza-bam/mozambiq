# ruff: noqa: E501
"""MRMS ``MESH_Max_1440min`` for 2019-09-28 to 2020-10-13 from the Iowa State mtarchive.

NOAA's AWS archive (``mrms.py``) starts on 2020-10-14 (the day MRMS v12.0 began, report 7a, checked
#9). Iowa State's mtarchive keeps the same product from 2019-09-28. Its file names drop "MESH_"
(``MRMS_Max_1440min_00.50_YYYYMMDD-HHMMSS.grib2.gz``) and its times are irregular (for example
12:26 and 12:58 on 2020-05-01), so the file nearest 12:00 UTC within ``TOLERANCE`` is taken: its
24-hour window is then shifted by that many minutes, stated per day in the manifest. Days with no
such file are "missing". The cut is the one of ``mrms.py`` (Texas box, >= 19 mm, same grid).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from crc_lab.radar import mrms

ROOT = "https://mtarchive.geol.iastate.edu"
FIRST_DAY = dt.date(2019, 9, 28)
LAST_DAY = dt.date(2020, 10, 13)
TOLERANCE = dt.timedelta(minutes=60)
_NAME = re.compile(r'href="(MRMS_(?:MESH_)?Max_1440min_00\.50_(\d{8})-(\d{6})\.grib2\.gz)"')


def folder(day: dt.date) -> str:
    return f"{ROOT}/{day:%Y/%m/%d}/mrms/ncep/MESH_Max_1440min/"


def pick(listing: str, day: dt.date) -> tuple[str, int] | None:
    """The file nearest 12:00 UTC of ``day`` within the tolerance, and its offset in minutes."""
    noon = dt.datetime.combine(day, dt.time(12))
    best = None
    for name, d, t in _NAME.findall(listing):
        when = dt.datetime.strptime(d + t, "%Y%m%d%H%M%S")
        gap = when - noon
        if abs(gap) <= TOLERANCE and (best is None or abs(gap) < abs(best[1])):
            best = (name, gap)
    if best is None:
        return None
    return best[0], int(best[1].total_seconds() // 60)


def fetch_day(day: dt.date, cache: Path) -> dict[str, object]:
    out = cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
    if out.exists():
        return {"day": day.isoformat(), "status": "cached"}
    try:
        with urllib.request.urlopen(folder(day), timeout=60) as r:
            listing = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return {"day": day.isoformat(), "status": "missing", "http": error.code}
    except Exception as error:  # noqa: BLE001
        return {"day": day.isoformat(), "status": "error", "error": str(error)[:200]}
    chosen = pick(listing, day)
    if chosen is None:
        return {
            "day": day.isoformat(),
            "status": "missing",
            "reason": "no file within 60 min of 12 UTC",
        }
    name, offset = chosen
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".grib2.gz")
    os.close(fd)
    try:
        urllib.request.urlretrieve(folder(day) + name, tmp)
        digest = hashlib.sha256(Path(tmp).read_bytes()).hexdigest()
        lat, lon, values = mrms.decode(Path(tmp))
        rows, cols, tenths = mrms.sparse_day(values)
        fd2, part = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
        os.close(fd2)
        np.savez_compressed(
            part,
            rows=rows,
            cols=cols,
            tenths=tenths,
            shape=np.array(values.shape),
            lat0=lat[0],
            lon0=lon[0],
            dlat=lat[1] - lat[0],
            dlon=lon[1] - lon[0],
            minutes_from_12utc=offset,
        )
        os.replace(part, out)
        return {
            "day": day.isoformat(),
            "status": "ok",
            "file": name,
            "minutes_from_12utc": offset,
            "sha256": digest,
            "cells": int(len(rows)),
            "max_mm": float(np.nanmax(values)) if values.size else 0.0,
        }
    except Exception as error:  # noqa: BLE001
        return {"day": day.isoformat(), "status": "error", "error": str(error)[:200]}
    finally:
        Path(tmp).unlink(missing_ok=True)


def fetch_range(
    start: dt.date, end: dt.date, cache: Path, *, workers: int = 6
) -> dict[str, object]:
    from concurrent.futures import ProcessPoolExecutor

    cache.mkdir(parents=True, exist_ok=True)
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    counts: dict[str, int] = {}
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        (cache / "manifest.jsonl").open("a") as log,
    ):
        for entry in pool.map(fetch_day, days, [cache] * len(days), chunksize=4):
            counts[entry["status"]] = counts.get(entry["status"], 0) + 1
            if entry["status"] != "cached":
                log.write(json.dumps(entry) + "\n")
                log.flush()
    return {
        "days": len(days),
        "counts": counts,
        "source": ROOT,
        "box": mrms.BOX,
        "keep_mm": mrms.KEEP_MM,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=FIRST_DAY.isoformat())
    parser.add_argument("--end", default=LAST_DAY.isoformat())
    parser.add_argument("--cache", type=Path, default=Path("data/cache/mrms-isu"))
    parser.add_argument("--workers", type=int, default=6)
    a = parser.parse_args()
    print(
        json.dumps(
            fetch_range(
                dt.date.fromisoformat(a.start),
                dt.date.fromisoformat(a.end),
                a.cache,
                workers=a.workers,
            )
        )
    )
