# ruff: noqa: E501
"""J.1: joint (MESH, gust) events: radar hail swaths matched to station gusts.

A joint event is a station and a convective day (12 UTC to 12 UTC, the day of the radar files) on
which a hail swath of the study area's catalogue (``data/assets/radar_r_north/``, MESH >= 19 mm,
8-connected, at least 4 pixels) comes within ``RADIUS_KM`` of the station [L] review §A6 (~20 km).
Its hail is the largest MESH within that radius over the day's swaths; its gust is the station's
largest thunderstorm peak of the day from the wind build (``data/wind/peaks.parquet``: ``PK WND``
remarks, 3-second gust at 10 m in open terrain, ``gust_3s_ms``).

Three gust states, because a day without a peak-wind remark is not a calm day:

* ``peak``: the station wrote a thunderstorm peak that day;
* ``below_floor``: the station wrote peak-wind remarks that year but none that day: the peak was
  under the 25-kt reporting floor, or the station did not report, which the build cannot tell apart [P];
* ``not_measured``: no peak-wind remark that year (a censored year, decision W-e): left out.

Timing (requirement J1: ±30 min). The daily swaths carry no time. For the MRMS era from 2020-10-14,
the daytime cache (``data/cache/mrms-daytime``, hourly maxima valid 13 to 03 UTC) keeps for each
pixel the hour of its daytime maximum. A joint event is **timed** when the gust peak falls in that
window and the pixel with the largest daytime MESH within the radius peaked in the hour ending at
``v``, with ``v - 90 min <= t_gust <= v + 30 min`` (the hour ending at ``v`` widened by 30 min on each
side) [P]. Night events and earlier eras are untimed; they enter the day-level statistics only.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.radar import analysis, daytime, swaths

RADIUS_KM = 20.0  # [L] review §A6: "~20 km"
WINDOW_MIN = 30.0  # [L] review §A6: "±30 min"
EARTH_KM = 6371.0088
KT_MS = 0.514444


@dataclass
class Catalogue:
    swaths: pd.DataFrame
    start: np.ndarray
    lat: np.ndarray  # per pixel
    lon: np.ndarray
    mesh: np.ndarray


def load_catalogue(folder: Path, root: Path) -> Catalogue:
    """The swath catalogue of a Stage R build with each pixel's latitude and longitude."""
    sw = pd.read_parquet(folder / "swaths.parquet")
    with np.load(folder / "swath_pixels.npz") as z:
        start, drow, dcol, mesh = z["start"], z["drow"], z["dcol"], z["mesh"]
    grid = analysis.grid_of(analysis.day_files(root / swaths.ERAS["mrms_aws"])[0])
    n = np.diff(start)
    ar = np.repeat(sw["anchor_row"].to_numpy(), n)
    ac = np.repeat(sw["anchor_col"].to_numpy(), n)
    lat = grid["lat0"] + grid["dlat"] * (ar + drow)
    lon = grid["lon0"] + grid["dlon"] * (ac + dcol)
    return Catalogue(sw, start, lat, lon, mesh.astype(np.float32))


def distance_km(lat0: float, lon0: float, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Great-circle distance (haversine) from one point to many."""
    p0, p = math.radians(lat0), np.radians(lat)
    dphi = p - p0
    dlmb = np.radians(lon - lon0)
    a = np.sin(dphi / 2) ** 2 + math.cos(p0) * np.cos(p) * np.sin(dlmb / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(a))


def convective_day(day: dt.date) -> tuple[pd.Timestamp, pd.Timestamp]:
    """UTC bounds of the convective day labelled ``day`` (12 UTC the day before to 12 UTC)."""
    end = pd.Timestamp(dt.datetime.combine(day, dt.time(12)), tz="UTC")
    return end - pd.Timedelta(hours=24), end


def swath_hits(
    cat: Catalogue, stations: pd.DataFrame, radius_km: float = RADIUS_KM
) -> pd.DataFrame:
    """One row per (swath, station) with a swath pixel within ``radius_km`` of the station."""
    sw = cat.swaths
    idx = np.repeat(np.arange(len(sw)), np.diff(cat.start))
    lat_min = pd.Series(cat.lat).groupby(idx).min().to_numpy()
    lat_max = pd.Series(cat.lat).groupby(idx).max().to_numpy()
    lon_min = pd.Series(cat.lon).groupby(idx).min().to_numpy()
    lon_max = pd.Series(cat.lon).groupby(idx).max().to_numpy()
    rows: list[dict[str, Any]] = []
    for st in stations.itertuples():
        dlat = radius_km / 111.0
        dlon = radius_km / (111.0 * math.cos(math.radians(st.latitude)))
        near = np.nonzero(
            (lat_min - dlat <= st.latitude)
            & (lat_max + dlat >= st.latitude)
            & (lon_min - dlon <= st.longitude)
            & (lon_max + dlon >= st.longitude)
        )[0]
        for i in near:
            a, b = cat.start[i], cat.start[i + 1]
            d = distance_km(st.latitude, st.longitude, cat.lat[a:b], cat.lon[a:b])
            inside = d <= radius_km
            if not inside.any():
                continue
            m = cat.mesh[a:b]
            nearest = int(np.argmin(d))
            rows.append(
                {
                    "station": st.station,
                    "swath_id": sw["swath_id"].iat[i],
                    "era": sw["era"].iat[i],
                    "day": sw["day"].iat[i],
                    "mesh_mm": float(m[inside].max()),
                    "mesh_nearest_mm": float(m[nearest]),
                    "distance_km": float(d[nearest]),
                    "swath_max_mesh_mm": float(sw["max_mesh_mm"].iat[i]),
                }
            )
    return pd.DataFrame(rows)


def station_days(hits: pd.DataFrame) -> pd.DataFrame:
    """(station, day) events: the largest MESH within the radius over the day's swaths."""
    if hits.empty:
        return hits
    g = hits.groupby(["station", "day"], as_index=False)
    out = g.agg(
        era=("era", "first"),
        mesh_mm=("mesh_mm", "max"),
        distance_km=("distance_km", "min"),
        swaths=("swath_id", "count"),
    )
    return out


def attach_gusts(
    events: pd.DataFrame, peaks: pd.DataFrame, measured_years: dict[str, set[int]]
) -> pd.DataFrame:
    """Add each event's largest thunderstorm gust of the convective day and its gust state."""
    peaks = peaks.copy()
    peaks["time"] = pd.to_datetime(peaks["time"], utc=True)
    by_station = {s: g.sort_values("time") for s, g in peaks.groupby("station")}
    cols: dict[str, list[Any]] = {
        k: []
        for k in (
            "gust_state",
            "gust_ms",
            "gust_kt",
            "gust_time",
            "gust_direction_deg",
            "gust_any_ms",
        )
    }
    for ev in events.itertuples():
        t0, t1 = convective_day(ev.day)
        g = by_station.get(ev.station)
        day_peaks = g[(g["time"] > t0) & (g["time"] <= t1)] if g is not None else None
        years = measured_years.get(ev.station, set())
        t_peaks = day_peaks[day_peaks["class"] == "T"] if day_peaks is not None else None
        if t_peaks is not None and len(t_peaks):
            top = t_peaks.loc[t_peaks["gust_3s_ms"].idxmax()]
            state = "peak"
            vals = (
                float(top["gust_3s_ms"]),
                int(top["speed_kt"]),
                top["time"],
                top["direction_deg"],
            )
        elif t0.year in years or t1.year in years:
            state, vals = "below_floor", (None, None, None, None)
        else:
            state, vals = "not_measured", (None, None, None, None)
        cols["gust_state"].append(state)
        cols["gust_ms"].append(vals[0])
        cols["gust_kt"].append(vals[1])
        cols["gust_time"].append(vals[2])
        cols["gust_direction_deg"].append(
            None if vals[3] is None or pd.isna(vals[3]) else float(vals[3])
        )
        cols["gust_any_ms"].append(
            float(day_peaks["gust_3s_ms"].max())
            if day_peaks is not None and len(day_peaks)
            else None
        )
    out = events.copy()
    for k, v in cols.items():
        out[k] = v
    return out


def _daytime_file(cache: Path, day: dt.date) -> Path:
    return cache / "days" / f"{day:%Y}" / f"{day:%Y%m%d}.npz"


def attach_timing(
    events: pd.DataFrame, stations: pd.DataFrame, cache: Path, radius_km: float = RADIUS_KM
) -> pd.DataFrame:
    """Timing check for MRMS-era events with a gust peak in the daytime window (module doc)."""
    where = stations.set_index("station")[["latitude", "longitude"]]
    state, hour_end, lag = [], [], []
    for ev in events.itertuples():
        s, v, lg = "untimed_era", None, None
        if ev.era == "mrms_aws" and ev.gust_state != "peak":
            s = "no_gust_peak"
        elif ev.era == "mrms_aws":
            path = _daytime_file(cache, ev.day)
            times = daytime.valid_times(ev.day)
            t = ev.gust_time
            window = (
                pd.Timestamp(times[0], tz="UTC") - pd.Timedelta(hours=1),
                pd.Timestamp(times[-1], tz="UTC"),
            )
            if not path.exists():
                s = "no_daytime_file"
            elif not (window[0] < t <= window[1]):
                s = "gust_outside_daytime"
            else:
                with np.load(path) as z:
                    r, c = z["rows"].astype(np.int64), z["cols"].astype(np.int64)
                    mm, hi = z["tenths"] / 10.0, z["hour_index"]
                    lat = float(z["lat0"]) + float(z["dlat"]) * r
                    lon = float(z["lon0"]) + float(z["dlon"]) * c
                la, lo = where.loc[ev.station]
                d = distance_km(float(la), float(lo), lat, lon)
                inside = d <= radius_km
                if not inside.any():
                    s = "no_daytime_mesh"
                else:
                    k = int(np.argmax(np.where(inside, mm, -1)))
                    vt = pd.Timestamp(times[int(hi[k])], tz="UTC")
                    lg = (t - vt).total_seconds() / 60.0
                    v = vt
                    ok = -60.0 - WINDOW_MIN <= lg <= WINDOW_MIN
                    s = "coincident" if ok else "apart"
        state.append(s)
        hour_end.append(v)
        lag.append(lg)
    out = events.copy()
    out["timing"] = state
    out["mesh_hour_end"] = hour_end
    out["gust_minus_mesh_hour_end_min"] = lag
    return out
