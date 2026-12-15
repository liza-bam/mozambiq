# ruff: noqa: E501
"""Stage J build: joint (MESH, gust) events (J.1), stow cases and the J4 check (J.2), report 9.

``python -m crc_lab.joint.build`` after the wind build (``just wind``) and the study-area Stage R
build (``just radar-r-north``). Offline: reads ``data/wind/``, ``data/assets/radar_r_north/`` and the
daytime MRMS cache; writes ``data/joint/`` and ``docs/reports/9-joint-hail-wind.md`` with its data file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

import pandas as pd

from crc_lab.joint import match, report9, stow
from crc_lab.study_area import D1, STUDY
from crc_lab.wind.box import versions
from lab_common.io import write_json_atomic

ERA_LABEL = {
    "myrorss": "MYRORSS 1998-2011 (raw MESH, not era-mapped)",
    "mrms_isu": "MRMS, Iowa State 2019-09-28 to 2020-10-13",
    "mrms_aws": "MRMS, AWS from 2020-10-14",
}


def stations_in(summary: dict[str, Any], box) -> pd.DataFrame:
    rows = [
        {
            "station": s["station"],
            "name": s.get("name"),
            "latitude": float(s["latitude"]),
            "longitude": float(s["longitude"]),
            "in_study_area": STUDY.contains(float(s["latitude"]), float(s["longitude"])),
        }
        for s in summary["stations"]
        if s.get("latitude") is not None
        and box.contains(float(s["latitude"]), float(s["longitude"]))
        and s.get("peaks")
    ]
    return pd.DataFrame(rows)


def measured_years(path: Path) -> dict[str, set[int]]:
    am = pd.read_parquet(path, columns=["station", "year"])
    return {s: set(g["year"].astype(int)) for s, g in am.groupby("station")}


def era_years(cat: match.Catalogue) -> dict[str, float]:
    out = {}
    for era, g in cat.swaths.groupby("era"):
        days = pd.to_datetime(g["day"])
        out[era] = round((days.max() - days.min()).days / 365.25, 2)
    return out


RATE_YEARS = (2021, 2025)  # full MRMS (AWS) calendar years


def point_rates(
    events: pd.DataFrame, stations: pd.DataFrame, measured: dict[str, set[int]]
) -> dict[str, Any]:
    """Events per station-year in the full AWS years: hail within the radius, and with a gust above each threshold."""
    in_area = set(stations.loc[stations["in_study_area"], "station"])
    y0, y1 = RATE_YEARS
    station_years = {(s, y) for s in in_area for y in measured.get(s, set()) if y0 <= y <= y1}
    ev = stow.usable(events[events["station"].isin(in_area)])
    years = pd.to_datetime(ev["day"]).dt.year
    ev = ev[[(s, y) in station_years for s, y in zip(ev["station"], years, strict=True)]]
    n = len(station_years)
    out: dict[str, Any] = {
        "years": list(RATE_YEARS),
        "station_years": n,
        "hail_stow_events_per_year": round(len(ev) / n, 2) if n else None,
        "mesh_45_or_more_per_year": round(int((ev["mesh_mm"] >= 45).sum()) / n, 3) if n else None,
    }
    for key, th in stow.THRESHOLDS.items():
        out[f"with_{key}_per_year"] = (
            round(int(stow.exceed(ev, th["ms"]).sum()) / n, 3) if n else None
        )
    return out


def summarise(events: pd.DataFrame, stations: pd.DataFrame) -> dict[str, Any]:
    in_area = set(stations.loc[stations["in_study_area"], "station"])
    ev = events[events["station"].isin(in_area)]
    mrms = ev[ev["era"].isin(["mrms_isu", "mrms_aws"])]
    timed = ev[ev["timing"] == "coincident"]
    out: dict[str, Any] = {
        "events": {
            "all": int(len(ev)),
            "by_era": {k: int(v) for k, v in ev["era"].value_counts().items()},
            "by_gust_state": {k: int(v) for k, v in ev["gust_state"].value_counts().items()},
            "by_timing_mrms_aws": {
                k: int(v)
                for k, v in ev.loc[ev["era"] == "mrms_aws", "timing"].value_counts().items()
            },
        },
        "samples": {},
    }
    for name, part in (
        ("all_eras", ev),
        ("mrms", mrms),
        ("myrorss", ev[ev["era"] == "myrorss"]),
        ("timed", timed),
    ):
        out["samples"][name] = {
            "table": stow.table(part),
            "cases": stow.cases(part),
            "j4": stow.j4_check(part),
        }
    out["conditional_gust_given_mesh_mrms"] = stow.conditional(mrms)
    out["conditional_gust_given_mesh_all_eras"] = stow.conditional(ev)
    out["gust_given_hail_mrms"] = stow.conditional_pooled(mrms)
    out["gust_given_hail_all_eras"] = stow.conditional_pooled(ev)
    lags = ev.loc[ev["timing"].isin(["coincident", "apart"]), "gust_minus_mesh_hour_end_min"]
    out["timing_lag_min"] = {
        "n": int(len(lags)),
        "q10": round(float(lags.quantile(0.1)), 0) if len(lags) else None,
        "median": round(float(lags.median()), 0) if len(lags) else None,
        "q90": round(float(lags.quantile(0.9)), 0) if len(lags) else None,
    }
    top = ev[ev["gust_state"] == "peak"].sort_values("gust_ms", ascending=False).head(12)
    out["largest_gusts"] = [
        {
            "station": r.station,
            "day": str(r.day),
            "era": r.era,
            "mesh_mm": round(r.mesh_mm, 1),
            "gust_ms": round(r.gust_ms, 1),
            "gust_kt": int(r.gust_kt),
            "timing": r.timing,
        }
        for r in top.itertuples()
    ]
    per_station = (
        ev.groupby("station")
        .agg(events=("day", "count"), with_peak=("gust_ms", "count"))
        .reset_index()
        .merge(stations[["station", "name"]], on="station")
        .sort_values("events", ascending=False)
    )
    out["per_station"] = per_station.to_dict(orient="records")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--wind", type=Path, default=Path("data/wind"))
    p.add_argument("--radar", type=Path, default=Path("data/assets/radar_r_north"))
    p.add_argument("--daytime", type=Path, default=Path("data/cache/mrms-daytime"))
    p.add_argument("--out", type=Path, default=Path("data/joint"))
    p.add_argument("--report", type=Path, default=Path("docs/reports/9-joint-hail-wind.md"))
    p.add_argument("--radius-km", type=float, default=match.RADIUS_KM)
    args = p.parse_args(argv)

    summary = json.loads((args.wind / "summary.json").read_text())
    stations = stations_in(summary, D1)
    cat = match.load_catalogue(args.radar, args.root)
    hits = match.swath_hits(cat, stations, args.radius_km)
    events = match.station_days(hits)
    peaks = pd.read_parquet(args.wind / "peaks.parquet")
    years_measured = measured_years(args.wind / "annual_maxima.parquet")
    events = match.attach_gusts(events, peaks, years_measured)
    events = match.attach_timing(events, stations, args.daytime, args.radius_km)

    args.out.mkdir(parents=True, exist_ok=True)
    tmp = args.out / "joint_events.part.parquet"
    events.to_parquet(tmp, index=False)
    tmp.replace(args.out / "joint_events.parquet")
    built = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    result = {
        "built_at": built,
        "versions": versions(),
        "inputs": {
            "wind_summary_built_at": summary.get("built_at"),
            "radar": str(args.radar),
            "daytime_cache": str(args.daytime),
        },
        "parameters": {
            "radius_km": args.radius_km,
            "window_min": match.WINDOW_MIN,
            "mesh_bins": list(stow.MESH_LABELS),
            "thresholds": stow.THRESHOLDS,
            "floor_ms": stow.FLOOR_MS,
        },
        "stations": {
            "in_d1": int(len(stations)),
            "in_study_area": int(stations["in_study_area"].sum()),
        },
        "eras": {
            k: {"label": ERA_LABEL.get(k, k), "span_years": v} for k, v in era_years(cat).items()
        },
        "swaths": int(len(cat.swaths)),
        **summarise(events, stations),
        "point_rates": point_rates(events, stations, years_measured),
        "station_names": dict(zip(stations["station"], stations["name"], strict=True)),
    }
    write_json_atomic(args.out / "summary.json", result, indent=1, default=str)
    data_path = args.report.with_suffix(".data.json")
    write_json_atomic(data_path, result, indent=1, default=str)
    report9.write(result, args.report, data_path)
    print(json.dumps({k: result[k] for k in ("stations", "swaths", "events")}, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
