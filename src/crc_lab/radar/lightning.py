# ruff: noqa: E501
"""R3 lightning confirmation (decision R-d of 2026-12-13): MRMS NLDN cloud-to-ground density on AWS.

Rule [S] (Wendt & Jirak 2021, checked #2 and run 3 #28): "Those MESH pixels that fall within 40 km of
a detected flash during the same hour are included". Here a daytime MESH pixel (``daytime.py``) keeps
its value only if the NLDN CG density is positive somewhere within ``RADIUS_KM`` of it during the hour
in which that pixel reached its daytime maximum (the hour ending at the valid time of the hourly
``MESH_Max_60min`` file that holds the maximum). Other pixels are set below 19 mm; reports are not
touched.

Source: ``noaa-mrms-pds`` ``CONUS/NLDN_CG_005min_AvgDensity_00.00`` (flashes per min per km², gridded
from Vaisala NLDN by MRMS; files every minute from 2020-10-14 21:14 UTC; CONUS 0.01 degree grid, the same
grid as MESH; -1 where missing). File names carry seconds (e.g. ``-200701``), so each date folder is listed
and the file stamped within the wanted minute is taken. This is MRMS's real-time NLDN ingest, not Vaisala's quality-controlled
archive. Window convention, measured (2024-05-16 22:00 UTC, the whole CONUS grid): the 5-min field at
time t equals the mean of the 1-min fields at t-4 ... t (correlation 0.996; t-5 ... t-1 gives 0.80,
t-2 ... t+2 0.61): a trailing window. The grib message itself says only "instant" (template 4.0).
So the 12 files at :05, :10, ..., :00 cover the hour ending at :00, and that hour is taken as flashed
when any of them is positive.

Only what the pairs need is fetched: on each day of the daytime cache from ``pairs.FIRST_DAY`` to
``pairs.LAST_DAY``, the hours in which a pixel of the focus box has its daytime maximum >= 19 mm.
Each file is cut to ``CROP`` (the focus box plus 0.6 degree, more than 40 km on every side) and only
the positive cells are kept: ``data/cache/nldn/days/YYYY/YYYYMMDD.npz`` (rows and columns on the
MESH cache grid, hour index into ``daytime.HOURS``).
"""

from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from crc_lab.radar import analysis, area, daytime, pairs

BASE = "https://noaa-mrms-pds.s3.amazonaws.com/CONUS"
PRODUCT = "NLDN_CG_005min_AvgDensity_00.00"
RADIUS_KM = 40.0  # [S] Wendt & Jirak 2021
MINUTES = tuple(range(5, 61, 5))  # the 12 trailing 5-min windows of an hour
PRODUCT_START = dt.datetime(2020, 10, 14, 21, 14)  # first file of the product (listing)
MARGIN_DEG = 0.6
CROP = (
    daytime.FOCUS[0] - MARGIN_DEG,
    daytime.FOCUS[1] - MARGIN_DEG,
    daytime.FOCUS[2] + MARGIN_DEG,
    daytime.FOCUS[3] + MARGIN_DEG,
)
# MRMS CONUS grid (from the files): 7000 x 3500 cells, first centre 54.995 N, 129.995 W, 0.01 degree
CONUS_LAT0, CONUS_LON0, CONUS_D = 54.995, -129.995, 0.01
#: files are cut to ``CROP``, so each area keeps its own cache
CACHE = f"data/cache/nldn{area.CAL_SUFFIX.replace('_', '-')}"

SOURCE = {
    "bucket": "noaa-mrms-pds",
    "product": f"CONUS/{PRODUCT}",
    "licence": "NOAA open data (NODD): open to the public and can be used as desired; cite NLDN (Vaisala) and MRMS",
    "caveat": "MRMS real-time NLDN ingest, not Vaisala's quality-controlled archive",
}


def url_for(t: dt.datetime) -> str:
    return f"{BASE}/{PRODUCT}/{t:%Y%m%d}/MRMS_{PRODUCT}_{t:%Y%m%d-%H%M%S}.grib2.gz"


def list_day(day: dt.date) -> dict[dt.datetime, dt.datetime]:
    """Files of one UTC date folder, keyed by their minute (file names carry seconds 00-59)."""
    import re

    out: dict[dt.datetime, dt.datetime] = {}
    token = None
    while True:
        q = f"?list-type=2&prefix=CONUS/{PRODUCT}/{day:%Y%m%d}/"
        if token:
            q += "&continuation-token=" + urllib.request.quote(token, safe="")
        body = _get("https://noaa-mrms-pds.s3.amazonaws.com/" + q).decode()
        for stamp in re.findall(r"_(\d{8}-\d{6})\.grib2\.gz</Key>", body):
            t = dt.datetime.strptime(stamp, "%Y%m%d-%H%M%S")
            out.setdefault(t.replace(second=0), t)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", body)
        if not m:
            return out
        token = m.group(1)


def needed_hours(
    daytime_cache: Path, box: tuple[float, float, float, float] = daytime.FOCUS
) -> dict[dt.date, list[int]]:
    """Per day, the hour indices in which a pixel of ``box`` has its daytime maximum >= 19 mm."""
    files = analysis.day_files(daytime_cache)
    grid = analysis.grid_of(files[0])
    r0, r1, c0, c1 = daytime.window_rows_cols(grid, box)
    out = {}
    for path in files:
        day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
        if not (pairs.FIRST_DAY <= day <= pairs.LAST_DAY):
            continue
        with np.load(path) as z:
            r, c, h = z["rows"], z["cols"], z["hour_index"]
        inside = (r >= r0) & (r <= r1) & (c >= c0) & (c <= c1)
        if inside.any():
            out[day] = sorted({int(x) for x in h[inside]})
    return out


def _crop_slices() -> tuple[slice, slice]:
    r0 = int(round((CONUS_LAT0 - CROP[3]) / CONUS_D))
    r1 = int(round((CONUS_LAT0 - CROP[1]) / CONUS_D))
    c0 = int(round((CROP[0] - CONUS_LON0) / CONUS_D))
    c1 = int(round((CROP[2] - CONUS_LON0) / CONUS_D))
    return slice(r0, r1 + 1), slice(c0, c1 + 1)


def decode(raw_gz: bytes) -> np.ndarray:
    """The crop of one CONUS NLDN field (rows north to south), float32."""
    import eccodes

    data = gzip.decompress(raw_gz)
    h = eccodes.codes_new_from_message(data)
    try:
        ni, nj = eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")
        lat1 = eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees")
        lon1 = eccodes.codes_get(h, "longitudeOfFirstGridPointInDegrees")
        if (
            (ni, nj) != (7000, 3500)
            or abs(lat1 - CONUS_LAT0) > 1e-3
            or abs(((lon1 + 180) % 360 - 180) - CONUS_LON0) > 1e-3
        ):
            raise ValueError(f"unexpected grid {ni}x{nj} from {lat1},{lon1}")
        v = eccodes.codes_get_values(h).reshape(nj, ni)
    finally:
        eccodes.codes_release(h)
    rs, cs = _crop_slices()
    return v[rs, cs].astype(np.float32)


def _get(url: str, tries: int = 4) -> bytes | None:
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (k + 1))
        except (TimeoutError, urllib.error.URLError, ConnectionError):
            time.sleep(2 * (k + 1))
    raise OSError(f"failed after {tries} tries: {url}")


def fetch_day(day: dt.date, hours: list[int], cache: Path) -> dict[str, object]:
    """Fetch, crop and keep the flashed cells of ``hours`` (indices into ``daytime.HOURS``) of ``day``."""
    out = cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
    if out.exists():
        return {"day": day.isoformat(), "status": "cached"}
    out.parent.mkdir(parents=True, exist_ok=True)
    valid = daytime.valid_times(day)
    listing: dict[dt.datetime, dt.datetime] = {}
    for d in sorted(
        {(valid[k] - dt.timedelta(minutes=55)).date() for k in hours}
        | {valid[k].date() for k in hours}
    ):
        listing |= list_day(d)
    rr, cc, hh = [], [], []
    n_files = n_missing = n_bytes = 0
    for k in hours:
        end = valid[k]
        flashed = None
        for m in MINUTES:
            t = listing.get(end - dt.timedelta(minutes=60 - m))
            raw = _get(url_for(t)) if t is not None else None
            if raw is None:
                n_missing += 1
                continue
            n_files += 1
            n_bytes += len(raw)
            v = decode(raw) > 0
            flashed = v if flashed is None else (flashed | v)
        if flashed is None:
            continue
        r, c = np.nonzero(flashed)
        rr.append(r)
        cc.append(c)
        hh.append(np.full(len(r), k, dtype=np.uint8))
    rs, cs = _crop_slices()
    fd, part = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
    os.close(fd)
    np.savez_compressed(
        part,
        rows=np.concatenate(rr).astype(np.uint16) if rr else np.zeros(0, np.uint16),
        cols=np.concatenate(cc).astype(np.uint16) if cc else np.zeros(0, np.uint16),
        hour_index=np.concatenate(hh) if hh else np.zeros(0, np.uint8),
        hours_fetched=np.array(hours, dtype=np.uint8),
        crop_lat0=CONUS_LAT0 - CONUS_D * rs.start,
        crop_lon0=CONUS_LON0 + CONUS_D * cs.start,
        n_files=n_files,
        n_missing=n_missing,
    )
    os.replace(part, out)
    return {
        "day": day.isoformat(),
        "status": "ok",
        "files": n_files,
        "missing": n_missing,
        "bytes": n_bytes,
    }


def fetch(
    daytime_cache: Path, cache: Path, *, workers: int = 8, days: list[dt.date] | None = None
) -> dict[str, object]:
    """Fetch every needed (day, hour); resumable (a finished day is skipped)."""
    from concurrent.futures import ThreadPoolExecutor

    need = needed_hours(daytime_cache)
    if days is not None:
        need = {d: need[d] for d in days if d in need}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda d: _safe(d, need[d], cache), sorted(need)))
    summary = {
        "days": len(need),
        "hours": int(sum(len(v) for v in need.values())),
        "ok": sum(r["status"] in ("ok", "cached") for r in results),
        "errors": [r for r in results if r["status"] == "error"],
        "files": int(sum(r.get("files", 0) for r in results)),
        "missing_files": int(sum(r.get("missing", 0) for r in results)),
        "bytes": int(sum(r.get("bytes", 0) for r in results)),
        "seconds": round(time.time() - t0, 1),
    }
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "manifest.json").write_text(
        json.dumps(summary | {"source": SOURCE}, indent=1, default=str)
    )
    return summary


def _safe(day: dt.date, hours: list[int], cache: Path) -> dict[str, object]:
    try:
        return fetch_day(day, hours, cache)
    except Exception as error:  # noqa: BLE001
        return {"day": day.isoformat(), "status": "error", "error": str(error)[:200]}


class Lightning:
    """Per-pixel confirmation from the cached NLDN crops (40 km, same hour)."""

    def __init__(self, cache: Path, radius_km: float = RADIUS_KM) -> None:
        self.cache = cache
        self.radius_km = radius_km
        self.missing_days: list[str] = []
        self.kept_without_data = 0

    def confirmed(
        self, day: dt.date, grid: dict, rows: np.ndarray, cols: np.ndarray, hours: np.ndarray
    ) -> np.ndarray:
        """True where a CG flash fell within ``radius_km`` of the pixel in its hour; False if no data."""
        from scipy import ndimage

        path = self.cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
        ok = np.zeros(len(rows), dtype=bool)
        if not path.exists():
            self.missing_days.append(day.isoformat())
            return ok
        with np.load(path) as z:
            fr, fc, fh = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["hour_index"]
            lat0, lon0 = float(z["crop_lat0"]), float(z["crop_lon0"])
        rs, cs = _crop_slices()
        shape = (rs.stop - rs.start, cs.stop - cs.start)
        # MESH pixel -> crop index (both grids are 0.01 degree with centres on .xx5)
        lat = grid["lat0"] + grid["dlat"] * rows
        lon = grid["lon0"] + grid["dlon"] * cols
        ci = np.rint((lat0 - lat) / CONUS_D).astype(np.int64)
        cj = np.rint((lon - lon0) / CONUS_D).astype(np.int64)
        inside = (ci >= 0) & (ci < shape[0]) & (cj >= 0) & (cj < shape[1])
        km_lat = 111.2 * CONUS_D
        km_lon = 111.2 * CONUS_D * np.cos(np.radians(0.5 * (CROP[1] + CROP[3])))
        valid = daytime.valid_times(day)
        for k in np.unique(hours):
            sel = (hours == k) & inside
            if valid[int(k)] - dt.timedelta(minutes=60) < PRODUCT_START:
                ok[sel] = True  # before the NLDN grids start: no data, the pixel is kept
                self.kept_without_data += int(sel.sum())
                continue
            if not sel.any():
                continue
            f = fh == k
            if not f.any():
                continue
            flashed = np.zeros(shape, dtype=bool)
            flashed[fr[f], fc[f]] = True
            dist = ndimage.distance_transform_edt(~flashed, sampling=(km_lat, km_lon))
            ok[sel] = dist[ci[sel], cj[sel]] <= self.radius_km
        return ok


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument(
        "--first", type=int, default=0, help="only the first N needed days (a timing test)"
    )
    a = ap.parse_args()
    dc = a.root / "data/cache/mrms-daytime"
    days = sorted(needed_hours(dc))[: a.first] if a.first else None
    print(json.dumps(fetch(dc, a.root / CACHE, workers=a.workers, days=days), default=str)[:2000])
