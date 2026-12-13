# ruff: noqa: E501  (long strings read better on one line)
"""``python -m crc_lab.wind.compare``: gust curves per plant from three choices, side by side.

For every plant: the 50- and 100-year thunderstorm 3-s gust (GEV and Gumbel) from

- (a) the regional pooled curve (all qualifying stations' annual maxima together);
- (b) the inverse-distance-squared mean of the 3 nearest qualifying stations (the Stage W value);
- (c) the single nearest qualifying station (name and distance given);

the differences b - a and c - a, and the indicative yearly damage ratio of a 1P tracker plant (v0
curve at defaults, one event a year) under each. For (b) the damage ratio is the same weighted mean
of the three stations' damage ratios [P]. No default is chosen here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from crc_lab.impacts import wind_curves as w
from crc_lab.wind.box import haversine_km
from crc_lab.wind.fit import FAMILIES, NEAREST
from crc_lab.wind.indicative import gust_expectation

#: plants whose nearest qualifying station is farther than this are flagged
FAR_KM = 50.0
FLAG_STATION = "USW00023007"  # Childress: one 89-kt squall peak pulls its Gumbel up


def _levels(fits: dict[str, Any]) -> dict[str, float]:
    out = {}
    for family in FAMILIES:
        for rp in ("rp50", "rp100"):
            out[f"{family}_{rp}"] = fits[family]["levels"][rp]
        out[f"{family}_damage"] = gust_expectation(fits[family], w.pv_tracker_wind_v0)
    return out


def rows(summary: dict[str, Any], plants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stations = [s for s in summary["stations"] if s["station"] in summary["qualifying"]]
    per_station = {s["station"]: _levels(s["fits_T"]) for s in stations}
    regional = _levels(summary["regional_pooled_T"])
    out = []
    for plant in plants:
        ranked = sorted(
            (
                (
                    haversine_km(
                        plant["latitude"], plant["longitude"], s["latitude"], s["longitude"]
                    ),
                    s,
                )
                for s in stations
            ),
            key=lambda pair: pair[0],
        )
        near = ranked[:NEAREST]
        weights = [1.0 / max(d, 1.0) ** 2 for d, _ in near]
        total = sum(weights)
        nearest_d, nearest = ranked[0]
        row: dict[str, Any] = {
            "asset_id": plant["asset_id"],
            "name": plant["name"],
            "latitude": plant["latitude"],
            "longitude": plant["longitude"],
            "nearest_station": nearest["station"],
            "nearest_name": nearest["name"],
            "nearest_km": nearest_d,
            "idw_stations": [s["station"] for _, s in near],
            "idw_km": [d for d, _ in near],
        }
        for key, value in regional.items():
            idw = (
                sum(
                    wt * per_station[s["station"]][key]
                    for wt, (_, s) in zip(weights, near, strict=True)
                )
                / total
            )
            single = per_station[nearest["station"]][key]
            row[f"a_{key}"] = value
            row[f"b_{key}"] = idw
            row[f"c_{key}"] = single
            row[f"b_minus_a_{key}"] = idw - value
            row[f"c_minus_a_{key}"] = single - value
        row["flag_childress"] = any(s["station"] == FLAG_STATION for _, s in near)
        row["flag_far"] = nearest_d > FAR_KM
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    summary = json.loads(Path("data/wind/summary.json").read_text())
    plants = summary["plants"]
    table = rows(summary, plants)
    path = Path("data/wind/plant_gust_compare.parquet")
    tmp = path.with_suffix(".parquet.part")
    pq.write_table(pa.Table.from_pylist(table), tmp)
    tmp.replace(path)
    print(f"{len(table)} plants -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
