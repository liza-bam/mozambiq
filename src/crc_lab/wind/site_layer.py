# ruff: noqa: E501
"""Hail page layers for convective wind: Storm Events gust reports per cell and the 22 gust stations.

Reads the outputs of ``python -m crc_lab.wind.build`` (``data/wind/summary.json`` and
``data/wind/storm_events_gusts_layer.json``) and writes, under ``site/data/wind/``:

- ``cells.json``: measured (MG) and estimated (EG) thunderstorm gust reports per year per H3 r5 cell, in
  the two-series comparison format of ``site/data/hail_compare/cells.json``;
- ``stations.geojson``: the qualifying stations with their thunderstorm gust curve (GEV) and, in the panel,
  the Gumbel levels and the regional pooled levels;
- ``card.json``: the data card for both.

Run: ``python -m crc_lab.wind.site_layer`` (``just wind-site``).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lab_common.io import write_json_atomic

RPS = (2, 5, 10, 20, 50)


def _r(value: float | None, digits: int = 2) -> float | None:
    return None if value is None else round(float(value), digits)


def cells_payload(layer: dict) -> dict:
    first, last = layer["years"]
    cells = sorted(layer["cells"], key=lambda c: c["cell"])
    period = f"{first}–{last}"
    return {
        "unit": "reports per year",
        "title": "Thunderstorm gust reports per year in this cell",
        "subtitle": "Measured and estimated gusts, NOAA Storm Events",
        "h3_resolution": layer["resolution"],
        "cells": [c["cell"] for c in cells],
        "sources": {
            "MG": {
                "title": "Measured gusts (MG)",
                "period": period,
                "values": [_r(c["MG_per_year"], 3) for c in cells],
            },
            "EG": {
                "title": "Estimated gusts (EG), occurrence only",
                "period": period,
                "values": [_r(c["EG_per_year"], 3) for c in cells],
            },
        },
        "extra": {
            "label": "Largest measured gust",
            "unit": "m/s",
            "values": [_r(c.get("MG_max"), 1) for c in cells],
        },
        "notes": (
            "Regional screening: a cell is about 253 km². Reports need a person or an instrument nearby, "
            "so an empty cell may be unobserved, not calm. Measured gusts in this area are mostly the same "
            "airport anemometers as the stations. Estimated gusts give occurrence only: their speeds are "
            "human estimates and are not used as values."
        ),
    }


def stations_payload(summary: dict) -> dict:
    regional = summary["regional_pooled_T"]
    qualifying = set(summary["qualifying"])
    names = [s["name"] for s in summary["stations"] if s["id"] in qualifying]
    features = []
    for s in summary["stations"]:
        if s["id"] not in qualifying:
            continue
        gev = s["fits_T"]["gev"]
        gum = s["fits_T"]["gumbel"]
        props = {
            # two GHCNh ids carry the name ALTUS AFB (USAF 723528 and 723520, about 40 km apart, different records)
            "label": s["name"].title() + (f" ({s['id']})" if names.count(s["name"]) > 1 else ""),
            "station": s["id"],
            "usaf": s.get("usaf"),
            "complete_years": s.get("complete_years"),
            "years": f"{s.get('complete_first')}–{s.get('complete_last')}",
            "fit_years": gev["n"],
            "gev_rp50": _r(gev["levels"]["rp50"], 1),
            "gev_rp100": _r(gev["levels"]["rp100"], 1),
            "gumbel_rp50": _r(gum["levels"]["rp50"], 1),
            "gumbel_rp100": _r(gum["levels"]["rp100"], 1),
            "gev_xi": _r(gev["xi"], 3),
            "regional_gev_rp50": _r(regional["gev"]["levels"]["rp50"], 1),
            "regional_gev_rp100": _r(regional["gev"]["levels"]["rp100"], 1),
            "regional_gumbel_rp50": _r(regional["gumbel"]["levels"]["rp50"], 1),
            "regional_gumbel_rp100": _r(regional["gumbel"]["levels"]["rp100"], 1),
            "nist_file": bool(s.get("nist_file")),
            "standardisation": s.get("standardisation"),
            "curve": {
                "return_periods": list(RPS),
                "values": [_r(gev["levels"][f"rp{t}"], 2) for t in RPS],
                "unit": "m/s",
                "note": (
                    f"GEV fitted to {gev['n']} thunderstorm annual maxima (3-s gust, 10 m, open terrain), "
                    "crc-framework; the panel also gives Gumbel and the regional pooled curve."
                ),
            },
        }
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [s["longitude"], s["latitude"]]},
                "properties": props,
            }
        )
    features.sort(key=lambda f: f["properties"]["label"])
    return {"type": "FeatureCollection", "features": features}


def card(summary: dict, layer: dict) -> dict:
    regional = summary["regional_pooled_T"]
    return {
        "name": "Convective wind on the hail page: Storm Events gust reports per cell and gust stations",
        "built_at": layer["built_at"],
        "files": ["cells.json", "stations.geojson"],
        "sources": [
            {
                "what": "Thunderstorm wind reports (MG, EG), NOAA NCEI Storm Events Database",
                "url": "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/",
                "card": "data/wind/storm_events_gusts_layer.card.json",
            },
            {
                "what": "Hourly station records (METAR peak wind remarks), NOAA GHCNh",
                "url": "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year/",
                "card": "data/wind/station_gusts.card.json",
            },
        ],
        "licence": "U.S. government works; NOAA asks for attribution",
        "attribution": "NOAA National Centers for Environmental Information",
        "coverage": {
            "box": summary["box"],
            "report_years": layer["years"],
            "cells": len(layer["cells"]),
            "stations": len(summary["qualifying"]),
            "station_years_pooled": regional["gev"]["n"],
        },
        "known_biases": [
            "Regional screening: a cell is about 253 km².",
            "Report-based: an empty cell may be unobserved, not calm. Reports follow people and roads.",
            "Estimated gusts (EG) give occurrence only; their speeds are human estimates and are not shown "
            "as values.",
            "Measured gusts (MG) here are mostly the airport anemometers that also make the station curves.",
            "Station gusts are 3-s gusts at 10 m in open terrain after the standardisation in "
            "docs/algorithms.md §38 (Durst ×1.03 before the sonic sensor, height factor from the NIST files); "
            "stations without a NIST file assume 10 m [P].",
            "A station curve stands for its own site; the regional curve pools all 22 stations "
            "(report 7w §10 compares the two at every plant).",
        ],
        "versions": summary["versions"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wind", type=Path, default=Path("data/wind"))
    parser.add_argument("--site", type=Path, default=Path("site/data/wind"))
    args = parser.parse_args(argv)
    summary = json.loads((args.wind / "summary.json").read_text())
    layer = json.loads((args.wind / "storm_events_gusts_layer.json").read_text())
    args.site.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.site / "cells.json", cells_payload(layer))
    write_json_atomic(args.site / "stations.geojson", stations_payload(summary))
    write_json_atomic(args.site / "card.json", card(summary, layer))
    print(f"wrote {args.site}: {len(layer['cells'])} cells, {len(summary['qualifying'])} stations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
