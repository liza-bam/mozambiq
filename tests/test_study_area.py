"""The study-area outlines: northern Texas, D1 around it, and the pilot box."""

from crc_lab.radar import daytime
from crc_lab.study_area import D1, STUDY, features
from crc_lab.wind.box import EXTENTS, FOCUS


def test_d1_is_the_study_area_grown_by_one_degree() -> None:
    assert (FOCUS.west, FOCUS.south, FOCUS.east, FOCUS.north) == daytime.FOCUS
    assert EXTENTS["north"] == STUDY
    assert (STUDY.south, STUDY.north, STUDY.west, STUDY.east) == (31.0, 36.5, -103.1, -93.5)
    assert (D1.south, D1.north, D1.west, D1.east) == (30.0, 37.5, -104.1, -92.5)


def test_features_count_plants_and_value_inside_each_box() -> None:
    plants = [
        {"lat": 33.0, "lon": -97.0, "value": 2e9},  # in all three
        {"lat": 31.85, "lon": -102.37, "value": 1e9},  # Odessa: study area and D1
        {"lat": 30.5, "lon": -97.7, "value": 4e9},  # Austin area: D1 only
        {"lat": 29.0, "lon": -97.0, "value": 5e9},  # in none
    ]
    study, d1, pilot = (f["properties"] for f in features(plants))
    assert study["label"] == "Study area: northern Texas" and study["plants_inside"] == 2
    assert study["plant_value"] == "$3.0 B" and d1["plants_inside"] == 3
    assert pilot["label"] == "Pilot box" and pilot["plants_inside"] == 1
    assert d1["bounds"] == [-104.1, 30.0, -92.5, 37.5]
    assert study["extent"] == "31–36.5° N, 93.5–103.1° W"
