# ruff: noqa: E501
"""R3 with a second lightning source: GOES-East GLM flashes, beside MRMS NLDN (``lightning.py``).

Why: the NLDN density in MRMS comes from Vaisala's network, whose raw data are restricted to NOAA
(``docs/data-sources-licences.md``); GLM is a NOAA instrument published under the open NODD terms.

What: GOES-16 GLM Level-2 LCFA files (AWS ``noaa-goes16``, ``GLM-L2-LCFA/YYYY/DDD/HH/``, 20-s files of
the full disk; GOES-19 from its takeover as GOES-East in April 2025, ``noaa-goes19``: for each hour the
GOES-16 folder is tried first and GOES-19 when it is empty). Flashes with quality flag 0 inside
``lightning.CROP`` are put on the same 0.01 degree crop grid as the NLDN cache and stored in the same
day files (``rows``, ``cols``, ``hour_index``, ``crop_lat0``, ``crop_lon0``), so ``lightning.Lightning``
reads either cache. The hour of index ``k`` is the hour ending at ``daytime.valid_times(day)[k]``: the
folder of the hour before it.

Only the hours the pairs test are fetched: the hours in which a pixel of a masked pairing unit
(``popmask``, resolution 6, 200 km²) has its daytime maximum >= 19 mm. Files are streamed and
dropped; only the flashed cells are kept.

GLM sees total lightning (in-cloud and ground) from orbit, with lower and storm-dependent detection
efficiency; NLDN sees cloud-to-ground strokes from the ground. "A flash within 40 km in the hour" is
the test in both; how often the two agree is reported by ``stage_r``.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from crc_lab.radar import analysis, area, daytime, lightning, pairs, popmask

BUCKETS = ("noaa-goes16", "noaa-goes19")
PRODUCT = "GLM-L2-LCFA"
CACHE = f"data/cache/glm{area.CAL_SUFFIX.replace('_', '-')}"
SOURCE = {
    "buckets": list(BUCKETS),
    "product": PRODUCT,
    "licence": "NOAA open data (NODD): open to the public and can be used as desired; NOAA requests attribution",
    "citation": "GOES-R Algorithm Working Group and GOES-R Series Program (2018): NOAA GOES-R Series Geostationary Lightning Mapper (GLM) Level 2 Lightning Detection: Events, Groups, and Flashes. NOAA NCEI",
    "caveat": "total lightning seen from orbit; detection efficiency lower than NLDN's and storm-dependent",
}


def pair_hours(daytime_cache: Path, cache: Path = Path("data/cache")) -> dict[dt.date, list[int]]:
    """Per day, the hour indices in which a pixel of a masked pairing unit has its daytime max >= 19 mm."""
    doc = popmask.build(cache, area.CAL_CORE, popmask.MIN_AREA_KM2)
    units = {int(u) for u in doc["units_r6"]}
    files = analysis.day_files(daytime_cache)
    grid = analysis.grid_of(files[0])
    rows, cols, cells = pairs.pixel_units(grid, area.CAL_CORE, popmask.RES_UNIT)
    masked = np.zeros(grid["shape"], bool)
    masked[rows, cols] = [int(c) in units for c in cells]
    out: dict[dt.date, list[int]] = {}
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (pairs.FIRST_DAY <= day <= pairs.LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, h = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["hour_index"]
        k = masked[r, c]
        if k.any():
            out[day] = sorted({int(x) for x in h[k]})
    return out


def _get(url: str, tries: int = 5) -> bytes:
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except (TimeoutError, urllib.error.URLError, ConnectionError, OSError):
            time.sleep(2 * (k + 1))
    raise OSError(f"failed after {tries} tries: {url}")


def list_hour(start: dt.datetime) -> tuple[str, list[str]]:
    """(bucket, keys) of the LCFA files starting in the UTC hour ``start``; GOES-16 first."""
    prefix = f"{PRODUCT}/{start:%Y}/{start.timetuple().tm_yday:03d}/{start:%H}/"
    for bucket in BUCKETS:
        body = _get(f"https://{bucket}.s3.amazonaws.com/?list-type=2&prefix={prefix}").decode()
        keys = re.findall(r"<Key>([^<]+\.nc)</Key>", body)
        if keys:
            return bucket, keys
    return "", []


def flashes(raw: bytes) -> tuple[np.ndarray, np.ndarray]:
    """(lat, lon) of the quality-0 flashes of one LCFA file."""
    import h5py

    with h5py.File(io.BytesIO(raw), "r") as f:
        lat = f["flash_lat"][:].astype(np.float64)
        lon = f["flash_lon"][:].astype(np.float64)
        q = f["flash_quality_flag"][:].astype(np.int64)
    ok = q == 0
    return lat[ok], lon[ok]


def fetch_day(day: dt.date, hours: list[int], cache: Path, pool: ThreadPoolExecutor) -> dict:
    out = cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
    if out.exists():
        return {"day": day.isoformat(), "status": "cached"}
    out.parent.mkdir(parents=True, exist_ok=True)
    rs, cs = lightning._crop_slices()
    shape = (rs.stop - rs.start, cs.stop - cs.start)
    lat0 = lightning.CONUS_LAT0 - lightning.CONUS_D * rs.start
    lon0 = lightning.CONUS_LON0 + lightning.CONUS_D * cs.start
    valid = daytime.valid_times(day)
    rr, cc, hh, sats = [], [], [], []
    n_files = n_bytes = n_flashes = 0
    empty_hours = 0
    for k in hours:
        bucket, keys = list_hour(valid[k] - dt.timedelta(hours=1))
        sats.append(bucket.removeprefix("noaa-") or "none")
        if not keys:
            empty_hours += 1
            continue
        raws = list(
            pool.map(lambda key, b=bucket: _get(f"https://{b}.s3.amazonaws.com/{key}"), keys)
        )
        flashed = np.zeros(shape, bool)
        for raw in raws:
            n_files += 1
            n_bytes += len(raw)
            la, lo = flashes(raw)
            ci = np.rint((lat0 - la) / lightning.CONUS_D).astype(np.int64)
            cj = np.rint((lo - lon0) / lightning.CONUS_D).astype(np.int64)
            ok = (ci >= 0) & (ci < shape[0]) & (cj >= 0) & (cj < shape[1])
            n_flashes += int(ok.sum())
            flashed[ci[ok], cj[ok]] = True
        r, c = np.nonzero(flashed)
        rr.append(r)
        cc.append(c)
        hh.append(np.full(len(r), k, dtype=np.uint8))
    fd, part = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
    os.close(fd)
    np.savez_compressed(
        part,
        rows=np.concatenate(rr).astype(np.uint16) if rr else np.zeros(0, np.uint16),
        cols=np.concatenate(cc).astype(np.uint16) if cc else np.zeros(0, np.uint16),
        hour_index=np.concatenate(hh) if hh else np.zeros(0, np.uint8),
        hours_fetched=np.array(hours, dtype=np.uint8),
        satellites=np.array(sats),
        crop_lat0=lat0,
        crop_lon0=lon0,
        n_files=n_files,
        n_flashes=n_flashes,
    )
    os.replace(part, out)
    return {
        "day": day.isoformat(),
        "status": "ok",
        "files": n_files,
        "bytes": n_bytes,
        "flashes_in_crop": n_flashes,
        "hours_without_files": empty_hours,
        "satellites": sorted(set(sats)),
    }


def fetch(root: Path, *, days_parallel: int = 4, files_parallel: int = 32) -> dict:
    cache = root / CACHE
    need = pair_hours(root / "data/cache/mrms-daytime", root / "data/cache")
    t0 = time.time()
    results = []
    with (
        ThreadPoolExecutor(max_workers=files_parallel) as files_pool,
        ThreadPoolExecutor(max_workers=days_parallel) as days_pool,
        (cache.mkdir(parents=True, exist_ok=True) or (cache / "log.jsonl")).open("a") as log,
    ):

        def one(day: dt.date) -> dict:
            try:
                r = fetch_day(day, need[day], cache, files_pool)
            except Exception as error:  # noqa: BLE001
                r = {"day": day.isoformat(), "status": "error", "error": str(error)[:200]}
            log.write(json.dumps(r) + "\n")
            log.flush()
            return r

        results = list(days_pool.map(one, sorted(need)))
    summary = {
        "days": len(need),
        "hours": int(sum(len(v) for v in need.values())),
        "ok": sum(r["status"] in ("ok", "cached") for r in results),
        "errors": [r for r in results if r["status"] == "error"],
        "files": int(sum(r.get("files", 0) for r in results)),
        "bytes": int(sum(r.get("bytes", 0) for r in results)),
        "hours_without_files": int(sum(r.get("hours_without_files", 0) for r in results)),
        "satellites": sorted({s for r in results for s in r.get("satellites", [])}),
        "seconds": round(time.time() - t0, 1),
        "fetched": dt.date.today().isoformat(),
    }
    (cache / "manifest.json").write_text(
        json.dumps(summary | {"source": SOURCE}, indent=1, default=str)
    )
    return summary


if __name__ == "__main__":
    import argparse
    import socket

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--days", type=int, default=4, help="days fetched at once")
    ap.add_argument("--files", type=int, default=32, help="files fetched at once")
    ap.add_argument("--count", action="store_true", help="only count the hours")
    a = ap.parse_args()
    socket.setdefaulttimeout(60)
    if a.count:
        need = pair_hours(a.root / "data/cache/mrms-daytime", a.root / "data/cache")
        print(json.dumps({"days": len(need), "hours": sum(len(v) for v in need.values())}))
    else:
        print(
            json.dumps(fetch(a.root, days_parallel=a.days, files_parallel=a.files), default=str)[
                :3000
            ]
        )
