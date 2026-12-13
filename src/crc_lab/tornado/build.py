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
from crc_lab.wind.box import FOCUS, Box, parse_extent, versions
from lab_common.io import write_json_atomic


def plants_in_box(path: Path, box: Box = FOCUS) -> list[dict[str, Any]]:
    table = pq.read_table(
        path, columns=["asset_id", "name", "latitude", "longitude", "area_m2", "area_source"]
    )
    return [r for r in table.to_pylist() if box.contains(r["latitude"], r["longitude"])]


#: the other along-path and width rules, each a sensitivity beside the default (TN 2242 along the
#: path and across the width): (column prefix, along, width)
RULES = (
    ("whole_length", "max", "equal"),  # the first model: the whole length at the maximum rating
    ("equal_zones", "tn2242", "equal"),  # TN 2242 along the path, equal zones across the width
)


def variant_models(tracks: list[spc.Track], box: Box) -> dict[str, dict[str, cx.ClassModel]]:
    return {
        "main": cx.build_models(tracks, cx.EF_FIRST, cx.EF_LAST, box=box),
        "box_only": cx.build_models(tracks, cx.EF_FIRST, cx.EF_LAST, box=box, pool_ef3=False),
        "f_era": cx.build_models(tracks, cx.F_FIRST, cx.F_LAST, box=box),
    }


def counts(tracks: list[spc.Track], box: Box = FOCUS) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for label, first, last in (
        ("2007-2025", cx.EF_FIRST, cx.EF_LAST),
        ("1995-2006", cx.F_FIRST, cx.F_LAST),
    ):
        chosen = spc.in_region(tracks, box, first, last)
        by: dict[str, int] = {}
        for t in chosen:
            key = "unknown" if t.rating < 0 else f"{'EF' if t.ef_era else 'F'}{t.rating}"
            by[key] = by.get(key, 0) + 1
        out[label] = {"total": len(chosen), "by_rating": dict(sorted(by.items()))}
    return out


def plant_row(
    plant: dict[str, Any], variants: dict[str, dict[str, cx.ClassModel]]
) -> dict[str, Any]:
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
    for prefix, along, width in RULES:
        got = cx.probabilities(
            cx.crossing_rates(variants["main"], radius, along=along, width=width)
        )
        for k in range(5):
            row[f"{prefix}_p_ge_ef{k}"] = got[k]
    emp = cx.probabilities(cx.crossing_rates(variants["main"], radius, method="empirical"))
    full = cx.probabilities(cx.crossing_rates(variants["main"], radius, full_width=True))
    for k in range(5):
        row[f"empirical_p_ge_ef{k}"] = emp[k]
        row[f"full_width_p_ge_ef{k}"] = full[k]
    return row


def plant_rows(
    plants: list[dict[str, Any]], variants: dict[str, dict[str, cx.ClassModel]]
) -> list[dict[str, Any]]:
    return [plant_row(plant, variants) for plant in plants]


def centred_rows(
    plants: list[dict[str, Any]], tracks: list[spc.Track], step_deg: float = 0.25
) -> list[dict[str, Any]]:
    """Each plant with its own focus-sized box centred on it (statewide runs), the centre rounded
    to ``step_deg`` so that nearby plants share their models."""
    cache: dict[tuple[float, float], dict[str, dict[str, cx.ClassModel]]] = {}
    rows = []
    for plant in plants:
        key = (
            round(plant["latitude"] / step_deg) * step_deg,
            round(plant["longitude"] / step_deg) * step_deg,
        )
        if key not in cache:
            cache[key] = variant_models(tracks, FOCUS.centred(*key))
        row = plant_row(plant, cache[key])
        row["box_centre"] = list(key)
        rows.append(row)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache/spc-tornado"))
    parser.add_argument("--assets", type=Path, default=Path("data/assets/solar_tx.parquet"))
    parser.add_argument("--out", type=Path, default=Path("data/tornado"))
    parser.add_argument(
        "--extent", default="focus", help="focus (default), texas, or south,north,west,east"
    )
    parser.add_argument(
        "--centred",
        action="store_true",
        help="rate and fits from a focus-sized box centred on each plant (for --extent texas)",
    )
    args = parser.parse_args(argv)
    box = parse_extent(args.extent)

    path = spc.fetch(args.cache)
    tracks = spc.read(path)
    variants = variant_models(tracks, box)
    plants = plants_in_box(args.assets, box)
    if args.centred:
        near = box.grown(cx.POOL_GROW_DEG + 2.5)  # every centred box and its EF3+ pool
        rows = centred_rows(plants, [t for t in tracks if near.contains(t.slat, t.slon)])
    else:
        rows = plant_rows(plants, variants)
    args.out.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    tmp = args.out / "plant_crossing.parquet.part"
    pq.write_table(table, tmp)
    tmp.replace(args.out / "plant_crossing.parquet")
    summary = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "versions": versions(),
        "extent": args.extent,
        "centred": args.centred,
        "box": box.__dict__,
        "box_area_km2": box.area_km2(),
        "pool_region": box.grown(cx.POOL_GROW_DEG).__dict__,
        "pool_area_km2": box.grown(cx.POOL_GROW_DEG).area_km2(),
        "counts": counts(tracks, box),
        "models": {
            name: [m.summary() for m in models.values()] for name, models in variants.items()
        },
        "along_path_shares": {
            "source": "[S] NIST TN 2242 Table 3-19 p.127",
            **{f"EF{m}": list(cx.ALONG_PATH[m]) for m in range(6)},
        },
        "max_damage_width_shares": {
            "source": "[S] NIST TN 2242 Table 3-22 p.135; lower zones linear in k [P]",
            **{f"EF{m}": list(v) for m, v in cx.MAX_DAMAGE_WIDTH.items()},
        },
        "width_share_default": {
            f"EF{m}": [
                [round(cx.width_share(m, j, k), 4) for k in range(j + 1)] for j in range(m + 1)
            ]
            for m in range(6)
        },
        "zone_fraction_equal": {
            f"EF{m}": [cx.zone_fraction(m, k) for k in range(m + 1)] for m in range(5)
        },
        "sensitivities": {prefix: {"along": a, "width": w} for prefix, a, w in RULES},
        "plants": len(rows),
        "plant_crossing": rows,
    }
    write_json_atomic(args.out / "summary.json", summary, indent=1, default=str)
    write_json_atomic(
        args.out / "plant_crossing.card.json",
        spc.card(path, summary["counts"])
        | {
            "derived": f"per plant in the box ({args.extent}{', centred boxes' if args.centred else ''}): yearly probability that a tornado path crosses the "
            "footprint at EF k or more (data/tornado/plant_crossing.parquet)",
            "placeholders": [
                "length at each local rating: NIST TN 2242 Table 3-19 means [S], applied unchanged to Texas",
                "width at the segment's own rating: NIST TN 2242 Table 3-22 means [S]; lower zones linear in k [P]",
                "the parts of a path at EF k or more treated as one band [P]",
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
