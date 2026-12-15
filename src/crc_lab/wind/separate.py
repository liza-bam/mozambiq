"""W.1: peak gusts per station, separated into thunderstorm and non-thunderstorm, standardised.

Steps (docs/algorithms.md, "Station gusts: separation and standardisation"):

1. Peaks are the ``PK WND`` remarks (5-second peak since the last routine report, from 25 kt),
   one per peak time and speed (the same remark is repeated in later specials). Speeds above
   110 kt are dropped and those above 60 kt listed for checking, as the NIST database did [S].
   METAR gust groups (``G``) alone are not used: the NIST database dropped gust reports not
   tied to a peak-wind remark [S]. In place of NIST's manual check, a peak above 50 kt is kept
   only when it is corroborated [P]: a
   sustained wind (2-minute mean, not the gust group) of at least 0.4 of the peak is reported
   within 1 h of it.
2. Thunderstorm marks: report times whose body or present-weather codes name a thunderstorm
   (``TS``, ``VCTS`` [P: vicinity included]), and the TSB/TSE times of the remarks. A peak is a
   thunderstorm peak when a mark lies within 1.5 h of it (NIST database page [S]; Lombardo et al.
   2009 used 1 h for New York and call the windows examples).
3. Independent peaks: within a class, peaks closer than 0.5 day (thunderstorm) or 4 days
   (non-thunderstorm) form one cluster that keeps its largest peak (NIST page [S]).
4. A station-year is complete when at least 90% of its days have a routine report (FM-15) [P] and
   most routine reports are automated (``AO1``/``AO2``) [P], and it has at least one peak-wind
   remark [P] (stations that never report ``PK WND``, mostly AWOS, drop out).
5. Standardisation to a 3-second gust at 10 m in open terrain: ``x 1.03`` (Durst curve, open
   terrain, NIST page [S]). The NIST database applies it only between ASOS commissioning and the
   sonic-anemometer switch. Where the station has a NIST file, its sonic date and anemometer
   heights are used (height factor ``(10/h)^(1/9.5)``, NIST eq. 1 [S]); elsewhere 1.03 is applied
   to every year [P] (at most 3% high after the switch) and a 10 m anemometer is assumed [P].
   Open exposure is assumed everywhere [P].
"""

from __future__ import annotations

import bisect
import datetime as dt
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pyarrow as pa

from crc_lab.wind import metar

WINDOW = dt.timedelta(hours=1.5)
INDEPENDENCE = {"T": dt.timedelta(days=0.5), "NT": dt.timedelta(days=4)}
DURST_5S_TO_3S = 1.03
DROP_ABOVE_KT = 110
CHECK_ABOVE_KT = 60
#: [P] peaks above this need corroboration (see step 1)
CORROBORATE_ABOVE_KT = 50
CORROBORATE_SHARE = 0.4
CORROBORATE_WINDOW = dt.timedelta(hours=1)
COMPLETE_DAY_SHARE = 0.90
AUTOMATED_SHARE = 0.5
#: PK WND is reported from 25 kt: a year whose class has no peak is censored there
REPORT_FLOOR_KT = 25
#: [D] 2026-12-14 (report 7m): a thunderstorm peak from this speed goes to the review list
#: instead of the sample when its report names no weather and no other station supports it
REVIEW_FROM_KT = 50
SUPPORT_KT = 30
SUPPORT_KM = 150.0
SUPPORT_WINDOW = dt.timedelta(hours=2)


@dataclass
class StationPeaks:
    station: str
    peaks: list[dict[str, Any]] = field(default_factory=list)
    marks: int = 0
    dropped_high: int = 0
    dropped_uncorroborated: list[dict[str, Any]] = field(default_factory=list)
    flagged: list[dict[str, Any]] = field(default_factory=list)
    reviewed: list[dict[str, Any]] = field(default_factory=list)
    years: dict[int, dict[str, Any]] = field(default_factory=dict)


def _year_quality(times: list[dt.datetime], routine: list[bool], automated: list[bool]):
    days: dict[int, set[int]] = defaultdict(set)
    routine_n: dict[int, int] = defaultdict(int)
    auto_n: dict[int, int] = defaultdict(int)
    for t, r, a in zip(times, routine, automated, strict=True):
        if r:
            days[t.year].add(t.timetuple().tm_yday)
            routine_n[t.year] += 1
            auto_n[t.year] += a
    out = {}
    for year in sorted(days):
        length = 366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365
        share = len(days[year]) / length
        auto = auto_n[year] / routine_n[year] if routine_n[year] else 0.0
        out[year] = {
            "days_with_routine_report": len(days[year]),
            "day_share": round(share, 4),
            "automated_share": round(auto, 4),
            "complete": share >= COMPLETE_DAY_SHARE and auto >= AUTOMATED_SHARE,
        }
    return out


def durst_everywhere(_: dt.datetime) -> float:
    """[P] The 5-s to 3-s factor for every year (no sonic-switch date known)."""
    return DURST_5S_TO_3S


def extract(
    table: pa.Table, factor: Callable[[dt.datetime], float] = durst_everywhere
) -> StationPeaks:
    """Peaks and thunderstorm marks of one station's compact table (``ghcnh.SCHEMA``).

    ``factor(time)`` turns a peak's 5-s speed into the standard 3-s gust at 10 m, open terrain.
    """
    station = table["station"][0].as_py() if table.num_rows else ""
    out = StationPeaks(station=station)
    times = table["time"].to_pylist()
    rems = table["rem"].to_pylist()
    wx = table["pres_wx"].to_pylist()
    kinds = table["report_type"].to_pylist()
    auto = table["automated"].to_pylist()
    out.years = _year_quality(times, [k == "FM15" for k in kinds], [a is not None for a in auto])
    speeds = table["wind_speed_ms"].to_pylist()
    support = sorted(
        (t.replace(tzinfo=None), v)
        for t, v in zip(times, speeds, strict=True)
        if t is not None and v is not None
    )
    support_times = [s[0] for s in support]
    marks: set[dt.datetime] = set()
    seen: dict[tuple[dt.datetime, int], dict[str, Any] | None] = {}
    for t, text, codes in zip(times, rems, wx, strict=True):
        if t is None:
            continue
        report = t.replace(tzinfo=None)
        if metar.thunder_in_codes(codes):
            marks.add(report)
        if not text:
            continue
        if metar.thunder_in_body(text):
            marks.add(report)
        marks.update(metar.thunder_times(text, report))
        peak = metar.peak_wind(text, report)
        if peak is None:
            continue
        key = (peak.time, peak.speed_kt)
        if key in seen:
            continue
        record = {
            "time": peak.time,
            "speed_kt": peak.speed_kt,
            "direction_deg": peak.direction_deg,
            "report_time": report,
            "metar": text,
        }
        if peak.speed_kt > DROP_ABOVE_KT:
            out.dropped_high += 1
            continue
        if peak.speed_kt > CORROBORATE_ABOVE_KT:
            lo = bisect.bisect_left(support_times, peak.time - CORROBORATE_WINDOW)
            hi = bisect.bisect_right(support_times, peak.time + CORROBORATE_WINDOW)
            best = max((s[1] for s in support[lo:hi]), default=0.0)
            if best < CORROBORATE_SHARE * peak.speed_ms:
                record["support_ms"] = best
                out.dropped_uncorroborated.append(record)
                seen[key] = None
                continue
        if peak.speed_kt > CHECK_ABOVE_KT:
            out.flagged.append(record)
        seen[key] = record
    ordered = sorted(marks)
    out.marks = len(ordered)
    for record in sorted((r for r in seen.values() if r), key=lambda r: r["time"]):
        i = bisect.bisect_left(ordered, record["time"] - WINDOW)
        thunder = i < len(ordered) and ordered[i] <= record["time"] + WINDOW
        record["class"] = "T" if thunder else "NT"
        record["factor"] = factor(record["time"])
        record["gust_3s_ms"] = record["speed_kt"] * metar.KNOT_MS * record["factor"]
        out.peaks.append(record)
    return out


def decluster(peaks: list[dict[str, Any]], window: dt.timedelta) -> list[dict[str, Any]]:
    """Keep the largest peak of each run of peaks separated by less than ``window``."""
    kept: list[dict[str, Any]] = []
    cluster: list[dict[str, Any]] = []
    for peak in sorted(peaks, key=lambda p: p["time"]):
        if cluster and peak["time"] - cluster[-1]["time"] >= window:
            kept.append(max(cluster, key=lambda p: p["speed_kt"]))
            cluster = []
        cluster.append(peak)
    if cluster:
        kept.append(max(cluster, key=lambda p: p["speed_kt"]))
    return kept


def independent(station: StationPeaks) -> dict[str, list[dict[str, Any]]]:
    return {
        cls: decluster([p for p in station.peaks if p["class"] == cls], INDEPENDENCE[cls])
        for cls in ("T", "NT")
    }


def annual_maxima(station: StationPeaks) -> list[dict[str, Any]]:
    """Per complete year: the largest thunderstorm, non-thunderstorm and overall 3-s gust (m/s).

    A class without a peak in a complete year is censored at the 25-kt reporting floor, entered
    at that floor and flagged [P].
    """
    floor = REPORT_FLOOR_KT * metar.KNOT_MS * DURST_5S_TO_3S
    by_year: dict[int, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for p in station.peaks:
        by_year[p["time"].year][p["class"]].append(p)
    rows = []
    for year, quality in station.years.items():
        if not quality["complete"] or not by_year.get(year):
            continue  # [P] a year counts only with at least one peak-wind remark
        row: dict[str, Any] = {"station": station.station, "year": year}
        for cls in ("T", "NT"):
            peaks = by_year[year][cls]
            best = max(peaks, key=lambda p: p["speed_kt"]) if peaks else None
            row[f"{cls}_ms"] = best["gust_3s_ms"] if best else floor
            row[f"{cls}_censored"] = best is None
            row[f"{cls}_time"] = best["time"] if best else None
        row["ALL_ms"] = max(row["T_ms"], row["NT_ms"])
        rows.append(row)
    return rows


def review(
    stations: dict[str, StationPeaks],
    where: dict[str, tuple[float, float]],
    distance: Callable[[float, float, float, float], float],
) -> list[dict[str, Any]]:
    """Move unsupported dry thunderstorm peaks out of the samples, to a review list [D] 2026-12-14.

    A thunderstorm peak of ``REVIEW_FROM_KT`` or more leaves ``station.peaks`` when the report
    that carried it names no thunderstorm, precipitation, dust, sand or haze in its body and gives
    no begin or end time of a thunderstorm or rain in its remarks (``metar.weather_named``; the
    remarks count since 2026-12-15) and no other station within ``SUPPORT_KM`` has a peak of
    ``SUPPORT_KT`` or more within ``SUPPORT_WINDOW``.
    Support is read from every station's peaks before any is moved. Returns the moved peaks.
    """
    support: dict[str, list[dt.datetime]] = {
        sid: sorted(p["time"] for p in st.peaks if p["speed_kt"] >= SUPPORT_KT)
        for sid, st in stations.items()
    }
    near: dict[str, list[str]] = {}
    moved: list[dict[str, Any]] = []
    for sid, st in stations.items():
        candidates = [
            p
            for p in st.peaks
            if p["class"] == "T"
            and p["speed_kt"] >= REVIEW_FROM_KT
            and not metar.weather_named(p["metar"])
        ]
        if not candidates or sid not in where:
            continue
        if sid not in near:
            la, lo = where[sid]
            near[sid] = [
                o
                for o in stations
                if o != sid and o in where and distance(la, lo, *where[o]) <= SUPPORT_KM
            ]
        out = []
        for p in candidates:
            supported = False
            for o in near[sid]:
                times = support[o]
                i = bisect.bisect_left(times, p["time"] - SUPPORT_WINDOW)
                if i < len(times) and times[i] <= p["time"] + SUPPORT_WINDOW:
                    supported = True
                    break
            if not supported:
                out.append(p)
        if out:
            ids = {id(p) for p in out}
            st.peaks = [p for p in st.peaks if id(p) not in ids]
            st.reviewed.extend(out)
            moved.extend(
                {"station": sid, "neighbours_in_range": len(near[sid])}
                | {k: p[k] for k in ("time", "speed_kt", "class", "metar")}
                for p in out
            )
    return moved
