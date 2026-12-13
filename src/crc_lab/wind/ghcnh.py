# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""W.1 input: hourly station reports with gusts and present weather, read from NOAA's GHCNh files.

crc-sdk 1.2.0's ``GHCNh`` provider offers two annual temperature indicators only
(``GHCNh.Indicator``: annual maximum daily maximum and annual minimum daily minimum temperature);
it reads no wind, gust, present-weather or remark field. So this module reads NOAA's per-station,
per-year Parquet files directly, as the source-validation project's reference reader does
(``data_source_check/reference/ghcnh.py``), and says so in the data card. (Candidate upstream
finding, to be listed, not sent.)

Disk: a station-year file is about 1 MB with some 270 columns. Each file is downloaded to a
temporary file, the columns needed here are kept, and the file is deleted; its URL, size, ETag
and SHA-256 are recorded in the station's manifest. The kept rows are written per station to
``data/cache/ghcnh-gusts/stations/<id>.parquet``. The raw METAR (``REM``) is kept only on
rows that may matter for gusts or thunderstorms (a peak-wind remark, a thunderstorm or
cumulonimbus token, a gust, or a mean wind of 10 m/s or more); every row keeps its time, wind,
gust, present-weather codes and whether the METAR says ``AO1``/``AO2`` (automated station).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import tempfile
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from crc_lab.wind.box import FOCUS, Box
from lab_common.io import write_json_atomic

ROOT = "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year"
STATION_LIST = (
    "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/"
    "ghcnh-station-list.txt"
)
DOCUMENTATION = (
    "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/"
    "ghcnh_DOCUMENTATION.pdf"
)
USER_AGENT = "crc-lab"
LICENCE = "NOAA data: public domain (U.S. Government work); NOAA asks for attribution"
ATTRIBUTION = "NOAA National Centers for Environmental Information, GHCNh (Global Historical Climatology Network hourly)"
#: station ids with hourly wind reports (first-order, ICAO-only, military, army, upper-air);
#: USC (cooperative) stations report daily values only
HOURLY_PREFIXES = ("USW", "USI", "USA", "USM")
#: [P] years read: the ASOS era (commissioning in Texas 1995-1998; peak-wind remarks from 25 kt)
FIRST_YEAR = 1996
LAST_YEAR = 2025
#: [P] the stations considered: within this distance of the focus box
RADIUS_KM = 50.0
ATTEMPTS = 4
WORKERS = 8

KEEP = (
    "STATION",
    "DATE",
    "LATITUDE",
    "LONGITUDE",
    "ELEVATION",
    "wind_direction",
    "wind_speed",
    "wind_speed_Quality_Code",
    "wind_gust",
    "wind_gust_Quality_Code",
    "wind_gust_Report_Type",
    "wind_gust_Source_Code",
    "REM",
    "REM_Report_Type",
    "REM_Source_Code",
)
WX = tuple(f"pres_wx_{kind}{i}" for kind in ("MW", "AU", "AW") for i in (1, 2, 3))
SCHEMA = pa.schema(
    [
        ("station", pa.string()),
        ("time", pa.timestamp("s", tz="UTC")),
        ("latitude", pa.float64()),
        ("longitude", pa.float64()),
        ("elevation_m", pa.float64()),
        ("report_type", pa.string()),
        ("source_code", pa.string()),
        ("wind_dir_deg", pa.float64()),
        ("wind_speed_ms", pa.float64()),
        ("wind_speed_qc", pa.string()),
        ("wind_gust_ms", pa.float64()),
        ("wind_gust_qc", pa.string()),
        ("pres_wx", pa.string()),
        ("automated", pa.string()),
        ("rem", pa.string()),
    ]
)
_RELEVANT = re.compile(r"PK WND|\bTS|VCTS|TSB|TSE|\bCB\b|\+?FC\b")
_AUTOMATED = re.compile(r"\bAO([12])A?\b")


@dataclass(frozen=True)
class Station:
    id: str
    name: str
    state: str
    latitude: float
    longitude: float
    elevation_m: float
    distance_km: float

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def parse_station_list(lines: Iterable[str], box: Box = FOCUS, radius_km: float = RADIUS_KM):
    """Hourly-reporting US stations within ``radius_km`` of the box, from NOAA's fixed-width list."""
    found: list[Station] = []
    for line in lines:
        if len(line) < 40 or not line.startswith(HOURLY_PREFIXES):
            continue
        lat, lon = float(line[12:20]), float(line[21:30])
        distance = box.distance_km(lat, lon)
        if distance <= radius_km:
            found.append(
                Station(
                    id=line[0:11],
                    name=line[41:72].strip(),
                    state=line[38:40].strip(),
                    latitude=lat,
                    longitude=lon,
                    elevation_m=float(line[31:37]),
                    distance_km=round(distance, 2),
                )
            )
    return found


def url(station: str, year: int) -> str:
    return f"{ROOT}/{year}/parquet/GHCNh_{station}_{year}.parquet"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(address: str, target: Path) -> dict[str, Any]:
    """Download to ``target``; a 404 is recorded as missing, other errors retried then raised."""
    record: dict[str, Any] = {
        "url": address,
        "retrieved_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "missing": False,
    }
    request = Request(address, headers={"User-Agent": USER_AGENT})
    for attempt in range(ATTEMPTS):
        try:
            with target.open("wb") as out, urlopen(request, timeout=300) as response:
                while chunk := response.read(1 << 20):
                    out.write(chunk)
                record["etag"] = (response.headers.get("ETag") or "").strip('"')
                record["last_modified"] = response.headers.get("Last-Modified")
            break
        except HTTPError as error:
            if error.code == 404:
                record["missing"] = True
                return record
            if attempt == ATTEMPTS - 1:
                raise
        except OSError:
            if attempt == ATTEMPTS - 1:
                raise
        time.sleep(5 * (attempt + 1))
    record["bytes"] = target.stat().st_size
    record["sha256"] = _sha256(target)
    return record


def _column(table: pa.Table, name: str, kind: pa.DataType) -> pa.Array:
    if name not in table.column_names:
        return pa.nulls(table.num_rows, kind)
    return pc.cast(table[name].combine_chunks(), kind, safe=False)


def compact(table: pa.Table) -> pa.Table:
    """The kept columns of one station-year file, in ``SCHEMA``."""
    n = table.num_rows
    rem = _column(table, "REM", pa.string()).to_pylist()
    gust = _column(table, "wind_gust", pa.float64())
    speed = _column(table, "wind_speed", pa.float64())
    wx_columns = [_column(table, name, pa.string()).to_pylist() for name in WX]
    pres_wx = []
    for i in range(n):
        codes = [f"{name[8:]}:{col[i]}" for name, col in zip(WX, wx_columns, strict=True) if col[i]]
        pres_wx.append(" ".join(codes) if codes else None)
    automated, kept = [], []
    gusts, speeds = gust.to_pylist(), speed.to_pylist()
    for i, text in enumerate(rem):
        match = _AUTOMATED.search(text) if text else None
        automated.append(f"AO{match.group(1)}" if match else None)
        relevant = bool(text) and (
            _RELEVANT.search(text) is not None
            or gusts[i] is not None
            or (speeds[i] is not None and speeds[i] >= 10.0)
            or pres_wx[i] is not None
        )
        kept.append(text if relevant else None)
    times = pc.strptime(
        _column(table, "DATE", pa.string()),
        format="%Y-%m-%dT%H:%M:%S",
        unit="s",
        error_is_null=True,
    )
    report_type = _column(table, "REM_Report_Type", pa.string())
    return pa.table(
        {
            "station": _column(table, "STATION", pa.string()),
            "time": pc.assume_timezone(times, "UTC"),
            "latitude": _column(table, "LATITUDE", pa.float64()),
            "longitude": _column(table, "LONGITUDE", pa.float64()),
            "elevation_m": _column(table, "ELEVATION", pa.float64()),
            "report_type": report_type,
            "source_code": _column(table, "REM_Source_Code", pa.string()),
            "wind_dir_deg": _column(table, "wind_direction", pa.float64()),
            "wind_speed_ms": speed,
            "wind_speed_qc": _column(table, "wind_speed_Quality_Code", pa.string()),
            "wind_gust_ms": gust,
            "wind_gust_qc": _column(table, "wind_gust_Quality_Code", pa.string()),
            "pres_wx": pa.array(pres_wx, pa.string()),
            "automated": pa.array(automated, pa.string()),
            "rem": pa.array(kept, pa.string()),
        },
        schema=SCHEMA,
    )


def _read_kept(path: Path) -> pa.Table:
    names = set(pq.read_schema(path).names)
    return pq.read_table(path, columns=[c for c in (*KEEP, *WX) if c in names])


def station_year(station: str, year: int, scratch: Path) -> tuple[dict[str, Any], pa.Table | None]:
    """Fetch, compact and delete one station-year file."""
    fd, name = tempfile.mkstemp(dir=scratch, prefix=f"{station}-{year}-", suffix=".parquet")
    os.close(fd)
    temp = Path(name)
    try:
        record = fetch(url(station, year), temp)
        if record["missing"]:
            return record, None
        table = compact(_read_kept(temp))
        record["rows"] = table.num_rows
        return record, table
    finally:
        temp.unlink(missing_ok=True)


def station_path(cache: Path, station: str) -> Path:
    return cache / "stations" / f"{station}.parquet"


def fetch_station(
    station: str,
    cache: Path,
    years: range = range(FIRST_YEAR, LAST_YEAR + 1),
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Every year of one station into its compact file and manifest (skipped if both exist)."""
    target = station_path(cache, station)
    manifest_path = target.with_suffix(".manifest.json")
    if target.exists() and manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest.get("years") == [years.start, years.stop - 1]:
            return manifest
    scratch = cache / "scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    files: dict[str, Any] = {}
    tables: list[pa.Table] = []
    for year in years:
        record, table = station_year(station, year, scratch)
        files[str(year)] = record
        if table is not None and table.num_rows:
            tables.append(table)
    merged = pa.concat_tables(tables) if tables else SCHEMA.empty_table()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    os.close(fd)
    pq.write_table(merged.sort_by("time"), tmp, compression="zstd")
    os.chmod(tmp, 0o644)
    os.replace(tmp, target)
    manifest = {
        "station": station,
        "years": [years.start, years.stop - 1],
        "rows": merged.num_rows,
        "years_present": sorted(int(y) for y, r in files.items() if not r["missing"]),
        "files": files,
        "kept_bytes": target.stat().st_size,
    }
    write_json_atomic(manifest_path, manifest, indent=1)
    log(f"{station}: {len(manifest['years_present'])} years, {merged.num_rows} rows")
    return manifest


def station_list(cache: Path) -> Path:
    """NOAA's station list, cached once (3.5 MB)."""
    path = cache / "ghcnh-station-list.txt"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part")
        os.close(fd)
        record = fetch(STATION_LIST, Path(tmp))
        if record["missing"]:
            raise RuntimeError(f"station list not found at {STATION_LIST}")
        os.replace(tmp, path)
        write_json_atomic(path.with_suffix(".json"), record, indent=1)
    return path


def fetch_all(
    cache: Path, stations: list[Station], log: Callable[[str], None] = print
) -> list[dict[str, Any]]:
    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(lambda s: fetch_station(s.id, cache, log=log), stations))


def read_station(cache: Path, station: str) -> pa.Table:
    return pq.read_table(station_path(cache, station))
