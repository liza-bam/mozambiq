# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""``python -m crc_lab.tornado.build``: SPC tracks, Weibull fits, crossing probability per plant (T.1)."""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from crc_lab.tornado import crossing as cx
from crc_lab.tornado import spc
from crc_lab.wind.box import FOCUS, versions
from lab_common.io import write_json_atomic


def plants_in_box(path: Path) -> list[dict[str, Any]]:
    table = pq.read_table(
        path, columns=["asset_id", "name", "latitude", "longitude", "area_m2", "area_source"]
    )
    return [r for r in table.to_pylist() if FOCUS.contains(r["latitude"], r["longitude"])]


def counts(tracks: list[spc.Track]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for label, first, last in (
        ("2007-2025", cx.EF_FIRST, cx.EF_LAST),
        ("1995-2006", cx.F_FIRST, cx.F_LAST),
    ):
        chosen = spc.in_region(tracks, FOCUS, first, last)
        by: dict[str, int] = {}
        for t in chosen:
            key = "unknown" if t.rating < 0 else f"{'EF' if t.ef_era else 'F'}{t.rating}"
            by[key] = by.get(key, 0) + 1
        out[label] = {"total": len(chosen), "by_rating": dict(sorted(by.items()))}
    return out


def plant_rows(
    plants: list[dict[str, Any]], variants: dict[str, dict[str, cx.ClassModel]]
) -> list[dict[str, Any]]:
    rows = []
    for plant in plants:
        radius = cx.footprint_radius_km(plant["area_m2"])
        row = {
            "asset_id": plant["asset_id"],
            "name": plant["name"],
            "latitude": plant["latitude"],
            "longitude": plant["longitude"],
            "area_m2": plant["area_m2"],
            "area_source": plant["area_source"],
            "radius_km": radius,
        }
        main = cx.probabilities(cx.crossing_rates(variants["main"], radius))
        for k, p in enumerate(main):
            row[f"p_ge_ef{k}"] = p
        for k in range(5):
            upper = main[k + 1] if k < 4 else 0.0
            row[f"p_ef{k}_max"] = main[k] - upper  # approximately: at most one crossing a year
        for name, models in variants.items():
            if name == "main":
                continue
            for k, p in enumerate(cx.probabilities(cx.crossing_rates(models, radius))):
                row[f"{name}_p_ge_ef{k}"] = p
        emp = cx.probabilities(cx.crossing_rates(variants["main"], radius, method="empirical"))
        full = cx.probabilities(cx.crossing_rates(variants["main"], radius, full_width=True))
        for k in range(5):
            row[f"empirical_p_ge_ef{k}"] = emp[k]
            row[f"full_width_p_ge_ef{k}"] = full[k]
        rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache/spc-tornado"))
    parser.add_argument("--assets", type=Path, default=Path("data/assets/solar_tx.parquet"))
    parser.add_argument("--out", type=Path, default=Path("data/tornado"))
    args = parser.parse_args(argv)

    path = spc.fetch(args.cache)
    tracks = spc.read(path)
    variants = {
        "main": cx.build_models(tracks, cx.EF_FIRST, cx.EF_LAST),
        "box_only": cx.build_models(tracks, cx.EF_FIRST, cx.EF_LAST, pool_ef3=False),
        "f_era": cx.build_models(tracks, cx.F_FIRST, cx.F_LAST),
    }
    plants = plants_in_box(args.assets)
    rows = plant_rows(plants, variants)
    args.out.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    tmp = args.out / "plant_crossing.parquet.part"
    pq.write_table(table, tmp)
    tmp.replace(args.out / "plant_crossing.parquet")
    summary = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "versions": versions(),
        "box": FOCUS.__dict__,
        "box_area_km2": FOCUS.area_km2(),
        "pool_region": FOCUS.grown(cx.POOL_GROW_DEG).__dict__,
        "pool_area_km2": FOCUS.grown(cx.POOL_GROW_DEG).area_km2(),
        "counts": counts(tracks),
        "models": {
            name: [m.summary() for m in models.values()] for name, models in variants.items()
        },
        "zone_fraction": {
            f"EF{m}": [cx.zone_fraction(m, k) for k in range(m + 1)] for m in range(5)
        },
        "plants": len(rows),
        "plant_crossing": rows,
    }
    write_json_atomic(args.out / "summary.json", summary, indent=1, default=str)
    write_json_atomic(
        args.out / "plant_crossing.card.json",
        spc.card(path, summary["counts"])
        | {
            "derived": "per plant in the focus box: yearly probability that a tornado path crosses the "
            "footprint at EF k or more (data/tornado/plant_crossing.parquet)",
            "placeholders": [
                "EF sub-swath widths: equal zones across the width [P]",
                "EF3+ pooled over the focus box grown by 2 degrees [P]",
                "EFU counted as EF0 [P]",
                "footprint as a disc of the plant area [P]",
                "uniform rate density over the box [P]",
                "length and width independent in the Weibull expectation [P]",
            ],
            "versions": versions(),
        },
        indent=1,
        default=str,
    )
    for name, models in variants.items():
        for m in models.values():
            s = m.summary()
            print(
                name,
                s["class"],
                s["tracks"],
                f"rate/1e4km2/yr={s['rate_per_10000km2_year']:.3f}",
                s["width_weibull"] and round(s["width_weibull"]["mean"]),
                s["length_weibull"] and round(s["length_weibull"]["mean"], 2),
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
