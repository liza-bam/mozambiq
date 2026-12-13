# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""T.1 input: the SPC tornado database (one row per whole track in the 1950-2025 "actual" file).

Columns (SPC's own names): ``om`` number, ``yr mo dy date time tz``, ``st`` state, ``mag`` F or EF
rating (-9 unknown), ``slat slon elat elon`` start and end, ``len`` miles, ``wid`` yards,
``ns sn sg`` state count, state number, segment code. In this file every row is a whole track
(``sg`` = 1; checked in ``read``). A missing end point is written as 0.0.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

from crc_lab.wind.box import Box
from lab_common.io import write_json_atomic

URL = "https://www.spc.noaa.gov/wcm/data/1950-2025_actual_tornadoes.csv"
SCHEMA_URL = "https://www.spc.noaa.gov/wcm/data/SPC_severe_database_description.pdf"
LICENCE = "NOAA data: public domain (U.S. Government work); NOAA asks for attribution"
ATTRIBUTION = "NOAA/NWS Storm Prediction Center, Severe Weather Database (tornadoes)"
MILE_KM = 1.609344
YARD_M = 0.9144
#: [S] Edwards, Brooks & Cohn 2021 (checked note #5): the EF scale from 2007-02-01
EF_START = dt.date(2007, 2, 1)


@dataclass(frozen=True)
class Track:
    om: str
    date: dt.date
    state: str
    rating: int  # -9 unknown
    slat: float
    slon: float
    elat: float | None
    elon: float | None
    length_km: float
    width_m: float

    @property
    def ef_era(self) -> bool:
        return self.date >= EF_START


def fetch(cache: Path) -> Path:
    """The CSV, cached once in ``cache`` with a sidecar (URL, time, size, SHA-256)."""
    path = cache / Path(URL).name
    if path.exists():
        return path
    cache.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part")
    os.close(fd)
    request = Request(URL, headers={"User-Agent": "crc-lab"})
    with open(tmp, "wb") as out, urlopen(request, timeout=300) as response:
        out.write(response.read())
        etag = response.headers.get("ETag")
        modified = response.headers.get("Last-Modified")
    data = Path(tmp).read_bytes()
    os.replace(tmp, path)
    write_json_atomic(
        path.with_suffix(".json"),
        {
            "url": URL,
            "retrieved_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "etag": etag,
            "last_modified": modified,
        },
        indent=1,
    )
    return path


def _end(value: str) -> float | None:
    number = float(value)
    return None if number == 0.0 else number


def read(path: Path) -> list[Track]:
    tracks = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["sg"] != "1":
                raise ValueError(f"track {row['om']} {row['yr']}: segment row (sg={row['sg']})")
            slat, slon = float(row["slat"]), float(row["slon"])
            if slat == 0.0 or slon == 0.0:
                continue
            tracks.append(
                Track(
                    om=row["om"],
                    date=dt.date.fromisoformat(row["date"]),
                    state=row["st"],
                    rating=int(row["mag"]),
                    slat=slat,
                    slon=slon,
                    elat=_end(row["elat"]),
                    elon=_end(row["elon"]),
                    length_km=float(row["len"]) * MILE_KM,
                    width_m=float(row["wid"]) * YARD_M,
                )
            )
    return tracks


def in_region(tracks: list[Track], box: Box, first: dt.date, last: dt.date) -> list[Track]:
    """Tracks whose start point is in ``box`` and whose date is in [first, last]."""
    return [t for t in tracks if box.contains(t.slat, t.slon) and first <= t.date <= last]


def card(path: Path, counts: dict[str, object]) -> dict[str, object]:
    sidecar = json.loads(path.with_suffix(".json").read_text())
    return {
        "name": "SPC tornado tracks (1950-2025 actual tornadoes), as used by Stage T",
        "source": {"url": URL, "schema": SCHEMA_URL} | sidecar,
        "licence": LICENCE,
        "attribution": ATTRIBUTION,
        "coverage": counts,
        "known_biases": [
            "Ratings come from damage: a tornado over open land with no damage indicators is rated low "
            "or EFU (-9); a solar plant is itself a damage indicator.",
            "Widths jumped 40-68% by rating at the F to EF switch (2007) and kept growing within the EF "
            "era (Edwards, Brooks & Cohn 2021): widths are not stationary.",
            "Width is the maximum damage width along the path, not a mean.",
            "Tracks are straight lines from start to end; curved paths are not represented.",
            "Rating is the maximum along the path; the rating varies along and across it.",
        ],
    }
