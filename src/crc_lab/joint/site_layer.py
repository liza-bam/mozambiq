# ruff: noqa: E501  (long strings read better on one line)
"""Hail page layer for Stage J: hail with strong wind at each gust station of the study area.

Reads ``data/joint/joint_events.parquet`` and ``summary.json`` (``python -m crc_lab.joint.build``), the wind
build's ``data/wind/summary.json`` and ``annual_maxima.parquet``, and writes:

- ``site/data/joint/stations.geojson``: one point per study-area gust station with, per year of the full
  MRMS years 2021-2025 (years with peak-wind remarks only), the hail-stow events (MESH >= 19 mm within
  20 km) and those with a gust at or above each stow threshold; the hail-first and wind-first shares over
  the MRMS era; a colour class of "hail with a gust of 37.3 mph or more, per year" (fifths of the stations
  with at least ``MIN_YEARS`` station-years; fewer years: no class). Classes and legend wording travel in
  the file's ``legend`` member;
- ``site/data/joint/card.json``: the data card;
- the registry entries ``joint`` (source) and ``joint_stations`` (layer) in ``site/layers.json``, with the
  source's ``updated`` date (the day the joint build ran).

Every number comes from the inputs; colours are the tokens ``--c0`` ... ``--c4`` and ``--nodata``.

Run: ``python -m crc_lab.joint.site_layer`` (``just joint-site``).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.joint import stow
from crc_lab.joint.build import RATE_YEARS
from crc_lab.tornado.site_layer import _place, token_colours
from lab_common.io import write_json_atomic, write_text_atomic

SOURCE_ID = "joint"
LAYER_ID = "joint_stations"
AFTER_SOURCE = "tornado"
AFTER_LAYER = "tornado_plants"
COLOUR_BY = "wind_trigger_high"  # 37.3 mph
CLASSES = 5
MIN_YEARS = 3  # [P] a station needs this many of the five years with peak-wind remarks for a class


def nodata_colour(tokens_css: str) -> list[int]:
    h = re.search(r"--nodata:\s*#([0-9a-fA-F]{6})", tokens_css)
    h = h.group(1) if h else "bbbbbb"
    return [int(h[i : i + 2], 16) for i in (0, 2, 4)]


def station_rows(
    events: pd.DataFrame, wind_summary: dict, annual: pd.DataFrame, in_area: set[str]
) -> list[dict[str, Any]]:
    y0, y1 = RATE_YEARS
    meta = {s["station"]: s for s in wind_summary["stations"]}
    years = (
        annual[(annual["year"] >= y0) & (annual["year"] <= y1)]
        .groupby("station")["year"]
        .apply(set)
    )
    ev = stow.usable(events)
    ev = ev.assign(year=pd.to_datetime(ev["day"]).dt.year)
    rows = []
    for sid in sorted(in_area):
        s = meta[sid]
        ys = years.get(sid, set())
        n = len(ys)
        mine = ev[ev["station"] == sid]
        rate_ev = mine[mine["year"].isin(ys)]
        mrms = mine[mine["era"].isin(["mrms_isu", "mrms_aws"])]
        row: dict[str, Any] = {
            "station": sid,
            "name": s.get("name"),
            "latitude": float(s["latitude"]),
            "longitude": float(s["longitude"]),
            "station_years": n,
            "events_all_eras": int(len(mine)),
            "events_mrms": int(len(mrms)),
        }
        row["hail_per_year"] = round(len(rate_ev) / n, 2) if n else None
        for key, th in stow.THRESHOLDS.items():
            k = int(stow.exceed(rate_ev, th["ms"]).sum())
            row[f"{key}_per_year"] = round(k / n, 2) if n else None
            km = int(stow.exceed(mrms, th["ms"]).sum())
            row[f"{key}_share_mrms"] = round(km / len(mrms), 3) if len(mrms) else None
        peaks = mrms["gust_ms"].dropna()
        row["largest_gust_mrms_ms"] = round(float(peaks.max()), 1) if len(peaks) else None
        rows.append(row)
    return rows


def _one(x: float | None, unit: str = "") -> str:
    return "–" if x is None else f"{x:g}{unit}"


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{100 * x:.0f}%"


def payload(rows: list[dict], ramp: list[list[int]], grey: list[int]) -> dict:
    key = f"{COLOUR_BY}_per_year"
    vals = [r[key] for r in rows if r["station_years"] >= MIN_YEARS and r[key] is not None]
    inner = sorted(
        {round(float(q), 2) for q in np.quantile(vals, [i / CLASSES for i in range(1, CLASSES)])}
    )
    edges = [min(vals), *inner, max(vals)]
    labels = [f"{edges[i]:g} to {edges[i + 1]:g}" for i in range(len(edges) - 1)]
    th = stow.THRESHOLDS
    features = []
    for r in rows:
        ok = r["station_years"] >= MIN_YEARS and r[key] is not None
        cls = int(np.searchsorted(inner, r[key], side="right")) if ok else None
        colour = ramp[min(cls, len(ramp) - 1)] if cls is not None else grey
        hover = (
            f"{_one(r[key])} a year with hail and a gust ≥ 37.3 mph"
            if ok
            else f"fewer than {MIN_YEARS} years with peak-wind remarks in {RATE_YEARS[0]}–{RATE_YEARS[1]}"
        )
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
                "properties": {
                    "label": f"{r['name']} ({r['station']})",
                    "color": colour,
                    "class": labels[cls] if cls is not None else "no class",
                    "hover": hover,
                    "hail_per_year": _one(r["hail_per_year"]),
                    **{f"{k}_per_year": _one(r[f"{k}_per_year"]) for k in th},
                    **{f"{k}_share": _pct(r[f"{k}_share_mrms"]) for k in th},
                    "station_years": r["station_years"],
                    "events_mrms": r["events_mrms"],
                    "events_all_eras": r["events_all_eras"],
                    "largest_gust": _one(r["largest_gust_mrms_ms"], " m/s"),
                    "station": r["station"],
                },
            }
        )
    counts = [sum(1 for f in features if f["properties"]["class"] == lab) for lab in labels]
    nocls = sum(1 for f in features if f["properties"]["class"] == "no class")
    features.sort(key=lambda f: (f["properties"]["class"] == "no class", f["properties"]["label"]))
    return {
        "type": "FeatureCollection",
        "legend": {
            "unit": f"events a year · {len(rows)} gust stations · MRMS {RATE_YEARS[0]}–{RATE_YEARS[1]}",
            "classes": [
                {"color": ramp[i], "label": labels[i], "n": counts[i]} for i in range(len(labels))
            ]
            + (
                [{"color": grey, "label": f"fewer than {MIN_YEARS} years of remarks", "n": nocls}]
                if nocls
                else []
            ),
            "foot": (
                "Colour: days a year with radar hail (MESH 19 mm or more) within 20 km of the station and a thunderstorm "
                "gust of 37.3 mph or more there (a wind-stow trigger); classes are fifths of the stations. Click a station "
                "for 67 mph (VDE's hail-stow check) and the hail-first and wind-first shares. Regional screening: point gusts, "
                "a 20-km disc is far larger than a plant. Draft, report 9."
            ),
        },
        "features": features,
    }


def _gust_label(t: dict) -> str:
    name = t["label"].split(":")[0]
    unit = f"{t['ms']:g} m/s"
    return f"… and a gust ≥ {unit}" + ("" if name == unit else f" ({name})")


def registry_entries(summary: dict, n: int) -> tuple[dict, dict]:
    th = stow.THRESHOLDS
    built = summary["built_at"][:10]
    source = {
        "id": SOURCE_ID,
        "title": "Hail with strong wind (stow conflict)",
        "provider": "NOAA MRMS and MYRORSS radar hail size (MESH) swaths and NOAA GHCNh peak-wind remarks, matched by crc-lab (Stage J, report 9)",
        "short": f"How often hail near each of the {n} gust stations of northern Texas comes with a gust strong enough to matter for tracker stow.",
        "returns": "Per station, per year: days with radar hail within 20 km, and of those the days with a thunderstorm gust at or above 30 and 37.3 mph (wind-stow triggers), 67 mph (VDE's hail-stow check) and 40 m/s; and the shares of hail days over each, MRMS era. Data card: data/joint/card.json; report 9.",
        "coverage": f"{n} gust stations in the study area 31–36.5°N, 93.5–103.1°W; rates over the full MRMS years {RATE_YEARS[0]}–{RATE_YEARS[1]}, years with peak-wind remarks only",
        "licence": "U.S. government works (NOAA); attribution requested",
        "status": "prototype",  # the registry's statuses; the legend and caveat say Draft (report 9)
        "added": built,  # kept from the registry when the source is already there
        "updated": built,
        "caveats": [
            "Regional screening: a gust is measured at the station; a downburst a few km away is missed, so shares above a threshold are lower bounds for a plant.",
            "Matched by convective day (12 to 12 UTC): outside the timed MRMS daytime events the gust may come from another storm the same day.",
            "Thresholds and station gusts are taken as the same quantity, a 3-second gust at 10 m [P].",
        ],
        "origin": "crc-lab",
    }
    layer = {
        "id": LAYER_ID,
        "source_id": SOURCE_ID,
        "kind": "points",
        "title": "Hail with a gust of 37.3 mph or more, days a year (regional screening)",
        "file": "data/joint/stations.geojson",
        "source": f"NOAA MRMS radar hail and GHCNh peak-wind remarks, MRMS {RATE_YEARS[0]}–{RATE_YEARS[1]}, matched by crc-lab",
        "licence": "U.S. government works; attribution requested",
        "caveat": "Draft (report 9). Hail-stow day: MESH 19 mm or more within 20 km [P]. Wind first: the tracker leaves hail stow at its wind trigger (30 to 37.3 mph, Sandia's modelled strategies [S]). Hail first: the conflict is a gust above what the tracker holds in hail stow (VDE's 67 mph check [S]).",
        "style": {
            "line": [20, 20, 20, 200],
            "radius": 6,
            "width": 1,
            "hue": 250,
            "chroma": 0.14,
            "noun": "stations",
            "legend": "classes",
            "pick": "The number is days a year with hail and a gust of 37.3 mph or more. Pick a station for the rest.",
        },
        "empty": "Click a station: how often hail within 20 km comes with a gust that would take a tracker out of hail stow, or test it in hail stow.",
        "panel_groups": [
            {
                "title": f"Days a year, {RATE_YEARS[0]}–{RATE_YEARS[1]}",
                "fields": [
                    ["hail_per_year", "Hail within 20 km (MESH ≥ 19 mm)"],
                    *[[f"{k}_per_year", _gust_label(th[k])] for k in th],
                ],
            },
            {
                "title": "Share of hail days, MRMS era (from 2019)",
                "fields": [
                    ["wind_trigger_low_share", "Wind first: leaves hail stow at 30 mph"],
                    ["wind_trigger_high_share", "Wind first: leaves hail stow at 37.3 mph"],
                    ["vde_hail_stow_share", "Hail first: gust ≥ 67 mph in hail stow"],
                    ["rohr_flat_share", "Gust ≥ 40 m/s"],
                ],
            },
            {
                "title": "Station",
                "fields": [
                    ["station", "GHCNh id"],
                    ["station_years", f"Years with remarks, {RATE_YEARS[0]}–{RATE_YEARS[1]}"],
                    ["events_mrms", "Hail days, MRMS era"],
                    ["events_all_eras", "Hail days, 1998–2025"],
                    ["largest_gust", "Largest gust on a hail day, MRMS era"],
                    ["class", "Colour class"],
                ],
            },
        ],
    }
    return source, layer


def card(summary: dict, wind_card: dict, n: int) -> dict:
    return {
        "name": "Hail with strong wind per gust station on the hail page (Stage J)",
        "built_at": summary["built_at"],
        "files": ["stations.geojson"],
        "source": {
            "what": "Radar hail swaths of the study-area Stage R catalogue (NOAA MRMS, MYRORSS) and thunderstorm gusts of the statewide wind build (NOAA GHCNh peak-wind remarks)",
            "wind_card": "site/data/wind/card.json",
            "wind_built_at": wind_card.get("built_at"),
            "report": "docs/reports/9-joint-hail-wind.md",
        },
        "licence": "U.S. government works (NOAA); attribution requested",
        "coverage": {"stations": n, "rate_years": list(RATE_YEARS), "events": summary["events"]},
        "parameters": summary["parameters"],
        "known_biases": [
            "Point gusts miss downbursts between stations: exceedance shares are lower bounds for a plant.",
            "Day-level matching outside the timed MRMS daytime events.",
            "A 20-km disc (about 1,257 km²) is far larger than a plant: rates are of storms near a point.",
            f"Stations with fewer than {MIN_YEARS} years of peak-wind remarks in {RATE_YEARS[0]}–{RATE_YEARS[1]} get no colour class [P].",
        ],
        "versions": summary["versions"],
    }


def update_registry(path: Path, source: dict, layer: dict) -> None:
    registry = json.loads(path.read_text())
    old = next((s for s in registry["sources"] if s["id"] == source["id"]), {})
    if old.get("added"):
        source = {**source, "added": old["added"]}
    registry["sources"] = _place(registry["sources"], source, AFTER_SOURCE)
    registry["layers"] = _place(registry["layers"], layer, AFTER_LAYER)
    write_text_atomic(
        path, json.dumps(registry, indent=2, ensure_ascii=True, separators=(",", ": "))
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--joint", type=Path, default=Path("data/joint"))
    p.add_argument("--wind", type=Path, default=Path("data/wind"))
    p.add_argument("--site", type=Path, default=Path("site/data/joint"))
    p.add_argument("--registry", type=Path, default=Path("site/layers.json"))
    p.add_argument("--tokens", type=Path, default=Path("site/shared/tokens.css"))
    args = p.parse_args(argv)
    events = pd.read_parquet(args.joint / "joint_events.parquet")
    summary = json.loads((args.joint / "summary.json").read_text())
    wind_summary = json.loads((args.wind / "summary.json").read_text())
    annual = pd.read_parquet(args.wind / "annual_maxima.parquet", columns=["station", "year"])
    in_area = {r["station"] for r in summary["per_station"]}
    rows = station_rows(events, wind_summary, annual, in_area)
    tokens = args.tokens.read_text()
    data = payload(rows, token_colours(tokens), nodata_colour(tokens))
    write_json_atomic(args.site / "stations.geojson", data)
    wind_card = json.loads(Path("site/data/wind/card.json").read_text())
    write_json_atomic(
        args.site / "card.json",
        card(summary, wind_card, len(rows)),
        indent=1,
        separators=(",", ": "),
    )
    update_registry(args.registry, *registry_entries(summary, len(rows)))
    print(f"wrote {args.site}: {len(rows)} stations; registry {args.registry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
