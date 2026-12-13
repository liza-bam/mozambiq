"""``python -m crc_lab.wind.indicative``: an indicative yearly damage ratio from the v0 wind curves.

Not a loss model (Stages J and V build that). It shows what the placeholders imply:

- gust: ``E[D(V)]`` with ``V`` the annual maximum thunderstorm 3-s gust (regional pooled GEV and
  Gumbel of Stage W), ``D`` the v0 tracker or fixed curve. One event a year (the annual maximum),
  so smaller gusts in the same year are ignored [P];
- tornado: ``sum_k P(EF k is the highest rating crossing the footprint) * r(k)``, the footprint
  wholly inside the swath (share 1): an upper bound for large footprints [P].
"""

from __future__ import annotations

import json
from pathlib import Path

import crc_framework as cf
import numpy as np
import pyarrow.parquet as pq

from crc_lab.impacts import wind_curves as w
from crc_lab.wind.fit import FAMILIES
from lab_common.io import write_json_atomic

PROBS = np.linspace(0.0005, 0.9995, 2000)


def _distribution(fit: dict) -> cf.Distribution:
    return cf.Distribution.parametric(
        FAMILIES[fit["family"]],
        location=fit["location"],
        scale=fit["scale"],
        shape=fit["shape_crc"] if fit["family"] == "gev" else None,
    )


def gust_expectation(fit: dict, curve) -> float:
    """Mean of ``curve`` over the annual-maximum distribution (midpoint rule in probability)."""
    values = np.asarray(_distribution(fit).quantile(PROBS.tolist()))
    return float(np.mean(curve(np.maximum(values, 0.0))))


def main() -> int:
    summary = json.loads(Path("data/wind/summary.json").read_text())
    regional = summary["regional_pooled_T"]
    gust = {}
    for family, fit in regional.items():
        gust[family] = {
            "tracker_1P": gust_expectation(fit, w.pv_tracker_wind_v0),
            "tracker_2P": gust_expectation(
                fit, lambda v: w.pv_tracker_wind_v0(v, tracker_type="2P")
            ),
            "tracker_1P_all_stowed": gust_expectation(
                fit, lambda v: w.pv_tracker_wind_v0(v, p_stow=1.0)
            ),
            "fixed": gust_expectation(fit, w.pv_fixed_wind_v0),
        }
    table = pq.read_table("data/tornado/plant_crossing.parquet").to_pylist()
    ratios = w.pv_plant_tornado_v0(np.arange(5)).tolist()
    tornado = []
    for row in table:
        exact = [row[f"p_ef{k}_max"] for k in range(5)]
        tornado.append(
            {
                "asset_id": row["asset_id"],
                "name": row["name"],
                "upper_bound": float(sum(p * r for p, r in zip(exact, ratios, strict=True))),
            }
        )
    values = sorted(t["upper_bound"] for t in tornado)
    out = {
        "note": "indicative only; every curve parameter is a placeholder",
        "gust_regional": gust,
        "tornado_upper_bound": {
            "min": values[0],
            "median": values[len(values) // 2],
            "max": values[-1],
            "plants": tornado,
        },
    }
    write_json_atomic(Path("data/wind/indicative_loss.json"), out, indent=1)
    print(
        json.dumps(
            {
                "gust": gust,
                "tornado": {k: out["tornado_upper_bound"][k] for k in ("min", "median", "max")},
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
