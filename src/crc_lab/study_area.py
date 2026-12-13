"""``python -m crc_lab.study_area``: the study-area outlines on the hail page (Hail evidence tab).

Two boxes, both from the v2 plan: the focus box (decision R-c, 2026-12-13), where the radar hail,
thunderstorm wind and tornado work runs at plant level, and D1, the focus box grown by 1 degree on
every side, the domain within which radar hail swaths are transposed (requirement R9, decided
2026-12-13). Plants and their value inside each box are counted from the Risk tab's plants file
(``site/data/assets/plants.json``), so they follow the build that made it. Writes
``site/data/assets/study_area.geojson``.
"""

from __future__ import annotations

import json
from pathlib import Path

from crc_lab.radar import daytime
from crc_lab.wind.box import FOCUS, Box
from lab_common.io import write_json_atomic

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
OUT = SITE / "data" / "assets" / "study_area.geojson"
PLANTS = SITE / "data" / "assets" / "plants.json"

D1 = FOCUS.grown(1.0)

AREAS = (
    (
        "Focus box",
        FOCUS,
        [194, 65, 12],
        "Plant-level work of the v2 plan: radar hail event set and loss, thunderstorm wind by "
        "climate region, tornado path crossings",
        "decision R-c, 2026-12-13",
    ),
    (
        "D1 (focus box + 1°)",
        D1,
        [20, 33, 61],
        "Domain within which measured radar hail swaths are moved to build the 10,000 simulated "
        "years; also the radar calibration area",
        "requirement R9, domains decided 2026-12-13",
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
