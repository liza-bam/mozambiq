"""The study-area outlines: the focus box and D1 around it."""

from crc_lab.radar import daytime
from crc_lab.study_area import D1, features
from crc_lab.wind.box import FOCUS


def test_d1_is_the_focus_box_grown_by_one_degree() -> None:
    assert (FOCUS.west, FOCUS.south, FOCUS.east, FOCUS.north) == daytime.FOCUS
    assert (D1.south, D1.north, D1.west, D1.east) == (31.0, 35.5, -102.0, -95.0)


def test_features_count_plants_and_value_inside_each_box() -> None:
    plants = [
        {"lat": 33.0, "lon": -97.0, "value": 2e9},  # in both
        {"lat": 35.0, "lon": -97.0, "value": 1e9},  # in D1 only
        {"lat": 29.0, "lon": -97.0, "value": 5e9},  # in neither
    ]
    focus, d1 = (f["properties"] for f in features(plants))
    assert focus["label"] == "Focus box" and focus["plants_inside"] == 1
    assert focus["plant_value"] == "$2.0 B" and d1["plants_inside"] == 2
    assert d1["bounds"] == [-102.0, 31.0, -95.0, 35.5]
    assert focus["extent"] == "32–34.5° N, 96–101° W"
