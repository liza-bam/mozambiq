import importlib.util
from pathlib import Path

import pandas as pd

from crc_lab.joint import site_layer

ROOT = Path(__file__).resolve().parent.parent


def _rows():
    events = pd.DataFrame(
        {
            "station": ["A"] * 3 + ["B"],
            "day": pd.to_datetime(["2022-05-01", "2023-05-02", "2023-06-01", "2022-05-01"]).date,
            "era": ["mrms_aws"] * 4,
            "mesh_mm": [30.0, 50.0, 25.0, 40.0],
            "gust_state": ["peak", "peak", "below_floor", "peak"],
            "gust_ms": [31.0, 18.0, None, 20.0],
        }
    )
    summary = {
        "stations": [
            {"station": "A", "name": "Alpha", "latitude": 33.0, "longitude": -100.0},
            {"station": "B", "name": "Beta", "latitude": 34.0, "longitude": -99.0},
        ]
    }
    annual = pd.DataFrame(
        {"station": ["A"] * 5 + ["B"], "year": [2021, 2022, 2023, 2024, 2025, 2022]}
    )
    return site_layer.station_rows(events, summary, annual, {"A", "B"})


def test_station_rates_per_measured_year():
    a, b = _rows()
    assert a["station_years"] == 5 and a["hail_per_year"] == 0.6
    assert a["wind_trigger_high_per_year"] == 0.4  # 31 and 18 m/s reach 16.7
    assert a["vde_hail_stow_per_year"] == 0.2
    assert a["vde_hail_stow_share_mrms"] == round(1 / 3, 3)
    assert b["station_years"] == 1


def test_stations_with_few_years_get_no_class():
    rows = _rows() + [
        dict(_rows()[0], station=f"C{i}", wind_trigger_high_per_year=float(i)) for i in range(6)
    ]
    data = site_layer.payload(rows, [[i, i, i] for i in range(5)], [9, 9, 9])
    by = {f["properties"]["station"]: f["properties"] for f in data["features"]}
    assert by["B"]["class"] == "no class" and by["B"]["color"] == [9, 9, 9]
    assert by["A"]["class"] != "no class"
    assert sum(c["n"] for c in data["legend"]["classes"]) == len(rows)


def _stamp():
    spec = importlib.util.spec_from_file_location("stamp_updated", ROOT / "tools/stamp_updated.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_stamp_reads_the_layer_files_of_a_source():
    mod = _stamp()
    reg = {
        "layers": [
            {"source_id": "s", "file": "data/a.json"},
            {"source_id": "s", "file": "data/hazards/x/{horizon}.json"},
            {"source_id": "t", "file": "data/b.json"},
            {"source_id": "s"},
        ]
    }
    assert mod.paths_of(reg, "s") == ["site/data/a.json", "site/data/hazards/x/"]


def test_every_map_source_with_committed_data_is_dated():
    import json
    import re

    reg = json.loads((ROOT / "site/layers.json").read_text())
    for s in reg["sources"]:
        for key in ("added", "updated"):
            if key in s:
                assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", s[key]), (s["id"], key)
        if "added" in s and "updated" in s:
            assert s["added"] <= s["updated"], s["id"]
    lab = [s for s in reg["sources"] if s.get("origin") == "crc-lab"]
    assert all("updated" in s for s in lab), [s["id"] for s in lab if "updated" not in s]
