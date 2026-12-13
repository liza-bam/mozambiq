"""``python -m crc_lab.study_area``: the study-area outlines on the hail page (Hail evidence tab).

Three boxes. The study area is northern Texas, with the Panhandle, Odessa and Waco (decision R-c
revised 2026-12-13): the radar hail, thunderstorm wind and tornado results are reported for its
plants. D1 is the study area grown by 1 degree on every side, the domain within which radar hail
swaths are transposed (requirement R9). The pilot box is the former focus box, where the first
results were built (decision R-c, 2026-12-13, before the revision). Plants and their value
inside each box are counted from the Risk tab's plants file (``site/data/assets/plants.json``),
so they follow the build that made it. Writes
``site/data/assets/study_area.geojson``.
"""

from __future__ import annotations

import json
from pathlib import Path

from crc_lab.radar import daytime
from crc_lab.wind.box import FOCUS, NORTH_TX, Box
from lab_common.io import write_json_atomic

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
OUT = SITE / "data" / "assets" / "study_area.geojson"
PLANTS = SITE / "data" / "assets" / "plants.json"

STUDY = NORTH_TX
D1 = STUDY.grown(1.0)

AREAS = (
    (
        "Study area: northern Texas",
        STUDY,
        [194, 65, 12],
        "Plant-level results of the v2 plan: radar hail event set and loss, thunderstorm wind by "
        "climate region, tornado path crossings. Takes in the Panhandle, Odessa and Waco",
        "decision R-c revised 2026-12-13 (was the pilot box)",
    ),
    (
        "D1 (study area + 1°)",
        D1,
        [20, 33, 61],
        "Domain within which measured radar hail swaths are moved to build the 10,000 simulated "
        "years; also the radar calibration area",
        "requirement R9, domains decided 2026-12-13",
    ),
    (
        "Pilot box",
        FOCUS,
        [120, 120, 120],
        "Where the first radar hail, wind and tornado results were built and checked; they are "
        "rebuilt for the study area",
        "decision R-c, 2026-12-13 (the focus box until the revision)",
    ),
)


def _ring(box: Box) -> list[list[float]]:
    return [
        [box.west, box.south],
        [box.east, box.south],
        [box.east, box.north],
        [box.west, box.north],
        [box.west, box.south],
    ]


def _inside(box: Box, plants: list[dict]) -> list[dict]:
    return [p for p in plants if box.contains(p["lat"], p["lon"])]


def features(plants: list[dict]) -> list[dict]:
    """One polygon feature per area, with the fields the points view shows in its panel."""
    out = []
    for label, box, colour, used_for, basis in AREAS:
        inside = _inside(box, plants)
        out.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [_ring(box)]},
                "properties": {
                    "label": label,
                    "color": colour,
                    "centre": [(box.west + box.east) / 2, (box.south + box.north) / 2],
                    "bounds": [box.west, box.south, box.east, box.north],
                    "extent": f"{box.south:g}–{box.north:g}° N, {-box.east:g}–{-box.west:g}° W",
                    "area_km2": f"{round(box.area_km2(), -3):,.0f}",
                    "plants_inside": len(inside),
                    "plant_value": f"${sum(p['value'] for p in inside) / 1e9:.1f} B",
                    "used_for": used_for,
                    "basis": basis,
                },
            }
        )
    return out


def main() -> None:
    radar = daytime.FOCUS  # lon_min, lat_min, lon_max, lat_max
    if (FOCUS.west, FOCUS.south, FOCUS.east, FOCUS.north) != radar:
        raise SystemExit(f"focus boxes differ: wind {FOCUS}, radar {radar}")
    plants = json.loads(PLANTS.read_text())["plants"]
    fc = {"type": "FeatureCollection", "features": features(plants)}
    write_json_atomic(OUT, fc)
    for f in fc["features"]:
        p = f["properties"]
        print(f"{p['label']}: {p['extent']}, {p['area_km2']} km²", end=", ")
        print(f"{p['plants_inside']} plants, {p['plant_value']}")


if __name__ == "__main__":
    main()
