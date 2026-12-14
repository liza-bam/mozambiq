# ruff: noqa: E501  (long strings read better on one line)
"""Hail page layer for tornadoes: the yearly chance that a tornado path crosses each plant (Stage T.1).

Reads the outputs of ``python -m crc_lab.tornado.build --extent texas --centred`` (``data/tornado/``:
``plant_crossing.parquet``, ``summary.json``, ``plant_crossing.card.json``) and writes:

- ``site/data/tornado/plants.geojson``: one point per plant with P(>=EF0) ... P(>=EF4) per year, also as
  "1 in N years", the empirical sensitivity beside the Weibull value, and a colour class of P(>=EF2);
  the classes (quintiles over the plants) and the legend wording travel in the file's ``legend`` member;
- ``site/data/tornado/card.json``: the data card;
- the registry entries ``tornado`` (source) and ``tornado_plants`` (layer) in ``site/layers.json``, whose
  counts and period are read from the inputs (the registry keeps its format: indent 2, ASCII, no final
  newline).

Every number comes from the inputs; the class colours are the sequential tokens ``--c0`` ... ``--c4`` of
``site/shared/tokens.css``.

Run: ``python -m crc_lab.tornado.site_layer`` (``just tornado-site``).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from lab_common.io import write_json_atomic, write_text_atomic

RATINGS = range(5)
#: the rating the points are coloured by
COLOUR_BY = 2
CLASSES = 5
SOURCE_ID = "tornado"
LAYER_ID = "tornado_plants"
#: registry entries are placed after these (same group as the wind layers)
AFTER_SOURCE = "gust_regions"
AFTER_LAYER = "gust_region_plants"


def sig(value: float, digits: int = 2) -> float:
    """``value`` rounded to ``digits`` significant figures."""
    return float(f"{value:.{digits}g}")


def one_in(p: float) -> str:
    """A yearly probability as "1 in N years" (N = 1/p to two significant figures)."""
    if p <= 0:
        return "none in the record"
    n = sig(1.0 / p)
    return f"1 in {n:,.0f} years" if n >= 1 else f"{p:.2g} a year"


def percent(p: float) -> str:
    return "0%" if p <= 0 else f"{sig(100.0 * p):g}%"


def both(p: float) -> str:
    return (
        f"{percent(p)} · {one_in(p)}" if p > 0 else "0: no track of this rating in the record used"
    )


def token_colours(tokens_css: str) -> list[list[int]]:
    """The sequential data colours ``--c0`` ... ``--c4`` of the design tokens, as RGB."""
    found = dict(re.findall(r"--c(\d):\s*#([0-9a-fA-F]{6})", tokens_css))
    hexes = [found[str(i)] for i in range(CLASSES)]
    return [[int(h[i : i + 2], 16) for i in (0, 2, 4)] for h in hexes]


def ef_period(summary: dict) -> str:
    """The EF-era record the main model is fitted to, e.g. "2007–2025" (a key of ``counts``)."""
    key = next(k for k, v in summary["counts"].items() if "EF0" in v["by_rating"])
    return key.replace("-", "–")


def class_edges(values: list[float], classes: int = CLASSES) -> list[float]:
    """Inner class edges: the quantiles of ``values`` at 1/classes ... (classes-1)/classes, each rounded
    so that its "1 in N years" has two significant figures; equal edges are merged."""
    ordered = sorted(values)
    edges: list[float] = []
    for i in range(1, classes):
        q = ordered[min(len(ordered) - 1, round(i * len(ordered) / classes))]
        edge = 1.0 / sig(1.0 / q) if q > 0 else 0.0
        if edge > 0 and (not edges or edge > edges[-1]):
            edges.append(edge)
    return edges


def classify(p: float, edges: list[float]) -> int:
    return sum(1 for e in edges if p >= e)


def class_labels(edges: list[float]) -> list[str]:
    n = [f"{1.0 / e:,.0f}" for e in edges]
    if not edges:
        return ["all plants"]
    labels = [f"less often than 1 in {n[0]} years"]
    labels += [f"1 in {n[i]} to 1 in {n[i + 1]} years" for i in range(len(n) - 1)]
    labels.append(f"1 in {n[-1]} years or more often")
    return labels


def plants_payload(rows: list[dict[str, Any]], summary: dict, colours: list[list[int]]) -> dict:
    key = f"p_ge_ef{COLOUR_BY}"
    edges = class_edges([r[key] for r in rows])
    labels = class_labels(edges)
    # with fewer classes than colours, spread them over the ramp (keep its two ends)
    ramp = [
        colours[round(i * (len(colours) - 1) / max(1, len(labels) - 1))] for i in range(len(labels))
    ]
    period = ef_period(summary)
    features = []
    for r in rows:
        c = classify(r[key], edges)
        props: dict[str, Any] = {
            "label": r["name"],
            "asset_id": r["asset_id"],
            "color": ramp[c],
            "class": labels[c],
            "hover": f"EF{COLOUR_BY} or stronger: {one_in(r[key])}",
            "short": one_in(r[key]).removesuffix(" years"),
            "radius_km": round(float(r["radius_km"]), 3),
            "area_source": r.get("area_source"),
            "box_centre": ", ".join(f"{v:g}" for v in r["box_centre"])
            if r.get("box_centre") is not None
            else None,
        }
        for k in RATINGS:
            p = float(r[f"p_ge_ef{k}"])
            e = float(r[f"empirical_p_ge_ef{k}"])
            props[f"p_ge_ef{k}"] = sig(p, 3)
            props[f"ef{k}"] = both(p)
            props[f"empirical_ef{k}"] = both(e)
            props[f"empirical_ratio_ef{k}"] = round(e / p, 3) if p > 0 else None
        props["f_era_ef2"] = both(float(r["f_era_p_ge_ef2"]))
        props["full_width_ef2"] = both(float(r["full_width_p_ge_ef2"]))
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [
                        round(float(r["longitude"]), 5),
                        round(float(r["latitude"]), 5),
                    ],
                },
                "properties": props,
            }
        )
    features.sort(key=lambda f: -f["properties"][key])
    counts = [sum(1 for f in features if f["properties"]["class"] == lab) for lab in labels]
    p_all = [r[key] for r in rows]
    return {
        "type": "FeatureCollection",
        "legend": {
            "unit": f"chance a year · regional screening · {len(rows)} plants · SPC tracks {period}",
            "classes": [
                {"color": ramp[i], "label": labels[i], "n": counts[i]} for i in range(len(labels))
            ],
            "foot": (
                f"Colour: chance that a path rated EF{COLOUR_BY} or more crosses the plant, from "
                f"{one_in(min(p_all))} to {one_in(max(p_all))}; classes are fifths of the {len(rows)} plants. "
                "Click a plant for EF0 to EF4."
            ),
        },
        "features": features,
    }


def weibull_check(summary: dict) -> dict:
    """Which fitter made the Weibulls recorded in the summary (the box-wide models; the per-plant boxes
    are not recorded in the inputs)."""
    from crc_lab.tornado import crossing as cx

    fitted: dict[str, int] = {}
    for models in summary["models"].values():
        for m in models:
            for w in ("width_weibull", "length_weibull"):
                if m.get(w):
                    who = m[w]["fitted_by"]
                    fitted[who] = fitted.get(who, 0) + 1
    return {
        "rule": (
            "Each width and length Weibull fitted by crc-framework is checked against scipy's maximum-likelihood fit "
            f"(location 0); where scipy's log-likelihood is higher by more than {cx.LOGLIK_TOL:g}, or crc-framework fails, "
            "scipy's parameters are used (docs/algorithms.md §40)."
        ),
        "box_wide_fits_by_fitter": fitted,
        "per_plant_boxes": "the fitter of each centred box's fits is not kept in data/tornado; docs/algorithms.md §40 gives the statewide count",
    }


def card(summary: dict, source_card: dict) -> dict:
    period = ef_period(summary)
    return {
        "name": "Tornado crossing probability per plant on the hail page (Stage T.1)",
        "built_at": summary["built_at"],
        "files": ["plants.geojson"],
        "source": {
            "what": "Actual tornadoes 1950-2025, NOAA/NWS Storm Prediction Center Severe Weather Database",
            **source_card["source"],
            "card": "data/tornado/plant_crossing.card.json",
        },
        "licence": source_card["licence"],
        "attribution": source_card["attribution"],
        "coverage": {
            "extent": summary["extent"],
            "centred": summary["centred"],
            "plants": summary["plants"],
            "fitted_tracks": period,
            "tracks": source_card["coverage"],
        },
        "derived": source_card["derived"],
        "known_biases": [
            "Regional screening: the rate is uniform over a box of the pilot box's size centred on each plant "
            "(centre rounded to 0.25 degrees; EF3+ from that box grown by 2 degrees), not a value for the plant's own ground.",
            f"Fitted to the EF-era tracks ({period}); the F-era tracks (1995-2006) are a sensitivity: F ratings and "
            "widths differ from EF ones, so the two eras are not pooled.",
            *source_card["known_biases"],
            *source_card["placeholders"],
        ],
        "weibull_check": weibull_check(summary),
        "sensitivities_shown": "empirical (mean over the tracks themselves) for every rating; for EF2: F-era tracks and the full width at the maximum rating (an upper bound)",
        "versions": summary["versions"],
    }


def registry_entries(payload: dict, summary: dict, source_card: dict) -> tuple[dict, dict]:
    period = ef_period(summary)
    n = len(payload["features"])
    retrieved = str(source_card["source"].get("retrieved_at", ""))[:10]
    source = {
        "id": SOURCE_ID,
        "title": "Tornado crossing per plant",
        "provider": "NOAA/NWS Storm Prediction Center tornado tracks (1950-2025 actual tornadoes), crossing probability per plant by crc-lab (Stage T.1), Weibull widths and lengths with crc-framework",
        "short": f"The yearly chance that a tornado path crosses each of the {n} solar plants, by rating EF0 to EF4.",
        "returns": "Per plant, the yearly probability that a tornado path rated EF0 or more ... EF4 or more crosses its footprint, also as 1 in N years, with the empirical value (mean over the tracks) beside it. Data card: data/tornado/card.json.",
        "coverage": f"{n} plants in Texas (statewide run, a box centred on each plant), EF-era tracks {period}; SPC file fetched {retrieved}",
        "licence": "U.S. government work; NOAA asks for attribution",
        "status": "prototype",
        "caveats": [
            "Regional screening: the rate is uniform over a pilot-box-sized box centred on each plant, not a value for the plant's own ground.",
            "Ratings come from damage: a tornado over open land is rated low or EFU (counted as EF0 [P]).",
            "How much of a path is at each rating follows NIST TN 2242 means [S], applied unchanged to Texas; the parts at EF k or more are treated as one band [P].",
            "The footprint is a disc of the plant's area [P].",
        ],
        "origin": "crc-lab",
    }
    layer = {
        "id": LAYER_ID,
        "source_id": SOURCE_ID,
        "kind": "points",
        "title": f"Tornado crossing, EF{COLOUR_BY} or stronger (regional screening)",
        "file": "data/tornado/plants.geojson",
        "source": f"NOAA/NWS SPC tornado tracks {period}, crossing probability by crc-lab",
        "licence": "U.S. government work; attribution requested",
        "caveat": f"Regional screening: rate and track sizes from a box centred on the plant, SPC tracks {period}. Placeholders [P]: EFU as EF0, the parts at EF k or more as one band, footprint a disc. The empirical value (mean over the tracks) is the sensitivity beside the Weibull value.",
        "style": {
            "line": [20, 20, 20, 200],
            "radius": 5,
            "width": 1,
            "hue": 250,
            "chroma": 0.14,
            "noun": "plants",
            "legend": "classes",
            "pick": f"The number is EF{COLOUR_BY} or stronger, 1 in N years. Pick a plant for EF0 to EF4.",
        },
        "empty": "Click a plant for the yearly chance that a tornado path crosses it, EF0 to EF4, with the empirical value beside it. The plant is ringed on the map.",
        "panel_groups": [
            {
                "title": "Chance a year that a path crosses the plant (Weibull widths and lengths)",
                "fields": [[f"ef{k}", f"EF{k} or stronger"] for k in RATINGS],
            },
            {
                "title": "Beside it: empirical (mean over the tracks themselves)",
                "fields": [[f"empirical_ef{k}", f"EF{k} or stronger"] for k in RATINGS],
            },
            {
                "title": f"Other sensitivities, EF{COLOUR_BY} or stronger",
                "fields": [
                    ["f_era_ef2", "F-era tracks, 1995–2006"],
                    ["full_width_ef2", "Full width at the maximum rating (upper bound)"],
                ],
            },
            {
                "title": "Plant",
                "fields": [
                    ["radius_km", "Footprint radius, km (disc of the plant's area)"],
                    ["area_source", "Area from"],
                    ["box_centre", "Centre of its box, ° N, ° E"],
                    ["asset_id", "Asset id"],
                ],
            },
        ],
    }
    return source, layer


def _place(items: list[dict], entry: dict, after: str) -> list[dict]:
    """``items`` with ``entry`` replacing the item of the same id, or inserted after id ``after``."""
    ids = [x["id"] for x in items]
    if entry["id"] in ids:
        return [entry if x["id"] == entry["id"] else x for x in items]
    at = ids.index(after) + 1 if after in ids else len(items)
    return [*items[:at], entry, *items[at:]]


def update_registry(path: Path, source: dict, layer: dict) -> None:
    registry = json.loads(path.read_text())
    registry["sources"] = _place(registry["sources"], source, AFTER_SOURCE)
    registry["layers"] = _place(registry["layers"], layer, AFTER_LAYER)
    write_text_atomic(
        path, json.dumps(registry, indent=2, ensure_ascii=True, separators=(",", ": "))
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tornado", type=Path, default=Path("data/tornado"))
    parser.add_argument("--site", type=Path, default=Path("site/data/tornado"))
    parser.add_argument("--registry", type=Path, default=Path("site/layers.json"))
    parser.add_argument("--tokens", type=Path, default=Path("site/shared/tokens.css"))
    args = parser.parse_args(argv)
    import pyarrow.parquet as pq

    rows = pq.read_table(args.tornado / "plant_crossing.parquet").to_pylist()
    summary = json.loads((args.tornado / "summary.json").read_text())
    source_card = json.loads((args.tornado / "plant_crossing.card.json").read_text())
    payload = plants_payload(rows, summary, token_colours(args.tokens.read_text()))
    write_json_atomic(args.site / "plants.geojson", payload)
    write_json_atomic(
        args.site / "card.json", card(summary, source_card), indent=1, separators=(",", ": ")
    )
    update_registry(args.registry, *registry_entries(payload, summary, source_card))
    print(f"wrote {args.site}: {len(payload['features'])} plants; registry {args.registry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
