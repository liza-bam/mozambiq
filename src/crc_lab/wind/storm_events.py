# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""W.3: Storm Events thunderstorm wind reports in the focus box, measured (MG) against estimated (EG).

Since 2006 Storm Data marks each convective gust as measured (MG, MS) or estimated (EG, ES)
(Edwards, Allen & Carbin 2018, checked note #4). Rule W3: MG reports check the spatial pattern;
EG reports give occurrence only, and where an EG magnitude is used it is divided by 1.25 [S].

Outputs: counts and magnitude quantiles by kind, a cell layer (H3 r5: MG and EG reports per
year, largest MG), and matches between station thunderstorm peaks and reports (25 km, 1 h).
"""

from __future__ import annotations

import bisect
import datetime as dt
from collections import defaultdict
from pathlib import Path
from typing import Any

import h3
import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

from crc_lab.wind.box import FOCUS, Box, haversine_km

FIRST_YEAR = 2006
EG_FACTOR = 1 / 1.25
SEVERE_MS = 50 * 0.514444
MATCH_KM = 25.0
MATCH_TIME = dt.timedelta(hours=1)


def reports(events: Path, last_year: int, box: Box = FOCUS) -> list[dict[str, Any]]:
    """Thunderstorm wind reports with a point in ``box`` (the focus box), 2006 to ``last_year``."""
    table = pq.read_table(
        events,
        columns=[
            "event_id",
            "event_type",
            "year",
            "begin_utc",
            "begin_lat",
            "begin_lon",
            "magnitude_type",
            "wind_ms",
            "cells",
            "geometry_kind",
        ],
    )
    table = table.filter(
        (pc.field("event_type") == "Thunderstorm Wind")
        & (pc.field("year") >= FIRST_YEAR)
        & (pc.field("year") <= last_year)
    )
    out = []
    for row in table.to_pylist():
        lat, lon = row["begin_lat"], row["begin_lon"]
        if lat is None or lon is None or not box.contains(lat, lon):
            continue
        row["kind"] = row["magnitude_type"] or "none"
        out.append(row)
    return out


def _quantiles(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"n": 0}
    arr = np.asarray(values)
    return {
        "n": len(values),
        "p50": float(np.percentile(arr, 50)),
        "p90": float(np.percentile(arr, 90)),
        "p99": float(np.percentile(arr, 99)),
        "max": float(arr.max()),
        "share_ge_50kt": float(np.mean(arr >= SEVERE_MS - 1e-9)),
    }


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_kind: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["wind_ms"] is not None and r["wind_ms"] > 0:
            by_kind[r["kind"]].append(r["wind_ms"])
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        counts[r["kind"]] += 1
    return {
        "counts": dict(counts),
        "magnitudes_ms": {k: _quantiles(v) for k, v in sorted(by_kind.items())},
        "EG_divided_by_1.25_ms": _quantiles([v * EG_FACTOR for v in by_kind.get("EG", [])]),
    }


def cell_layer(rows: list[dict[str, Any]], years: int) -> list[dict[str, Any]]:
    """Per H3 r5 cell of the report point: MG and EG reports per year, largest MG (m/s)."""
    cells: dict[str, dict[str, Any]] = {}
    for r in rows:
        cell = h3.latlng_to_cell(r["begin_lat"], r["begin_lon"], 5)
        entry = cells.setdefault(cell, {"cell": cell, "MG": 0, "EG": 0, "other": 0, "MG_max": None})
        key = r["kind"] if r["kind"] in ("MG", "EG") else "other"
        entry[key] += 1
        if key == "MG" and r["wind_ms"]:
            entry["MG_max"] = max(entry["MG_max"] or 0.0, r["wind_ms"])
    for entry in cells.values():
        entry["MG_per_year"] = entry["MG"] / years
        entry["EG_per_year"] = entry["EG"] / years
    return sorted(cells.values(), key=lambda e: e["cell"])


def match_station_peaks(
    rows: list[dict[str, Any]], stations: list[dict[str, Any]], peaks: list[dict[str, Any]]
) -> dict[str, Any]:
    """Station thunderstorm peaks of 50 kt or more (2006 on) against reports within 25 km, 1 h.

    ``peaks`` carry ``station``, ``time`` (naive UTC), ``gust_3s_ms`` and ``speed_kt``.
    """
    where = {s["station"]: (s["latitude"], s["longitude"]) for s in stations}
    timed = sorted(
        ((r["begin_utc"].replace(tzinfo=None), r) for r in rows if r["begin_utc"] is not None),
        key=lambda pair: pair[0],
    )
    times = [t for t, _ in timed]
    found = {"peaks": 0, "any": 0, "MG": 0, "EG": 0, "MG_within_5kt": 0}
    for p in peaks:
        if p["time"].year < FIRST_YEAR or p["speed_kt"] < 50 or p["station"] not in where:
            continue
        lat, lon = where[p["station"]]
        found["peaks"] += 1
        lo = bisect.bisect_left(times, p["time"] - MATCH_TIME)
        hi = bisect.bisect_right(times, p["time"] + MATCH_TIME)
        near = [
            r
            for _, r in timed[lo:hi]
            if haversine_km(lat, lon, r["begin_lat"], r["begin_lon"]) <= MATCH_KM
        ]
        if near:
            found["any"] += 1
        if any(r["kind"] == "MG" for r in near):
            found["MG"] += 1
        if any(r["kind"] == "EG" for r in near):
            found["EG"] += 1
        if any(
            r["kind"] == "MG" and abs(r["wind_ms"] / 0.514444 - p["speed_kt"]) <= 5 for r in near
        ):
            found["MG_within_5kt"] += 1
    return found
