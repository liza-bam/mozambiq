"""Offline tests for the sources-track builders (pure functions on synthetic rows)."""

from __future__ import annotations

import json
from pathlib import Path

import shapely

from crc_data_explorer import sources, tracks


def _track_row(
    sid: str,
    lon,
    lat,
    when: str,
    wind: str = "",
    name: str = "ALPHA",
    season: str = "2017",
    **extra,
) -> dict:
    return {
        "SID": sid,
        "NAME": name,
        "SEASON": season,
        "ISO_TIME": when,
        "LAT": str(lat),
        "LON": str(lon),
        "WMO_WIND": wind,
        "WMO_PRES": "",
        "NATURE": "TS",
        **extra,
    }


def test_storm_records_keep_storms_touching_texas_and_clip() -> None:
    rows = [
        _track_row(
            "A", -90.0, 25.0, "2017-08-24T00:00:00", wind="100"
        ),  # Gulf, inside the clip box
        _track_row("A", -97.0, 28.0, "2017-08-25T00:00:00", wind="115", USA_SSHS="4"),  # Texas
        _track_row("A", -98.0, 30.0, "2017-08-26T00:00:00", wind="", USA_WIND="40"),  # US wind only
        _track_row("A", -60.0, 20.0, "2017-08-20T00:00:00"),  # far away: clipped
        _track_row("B", -80.0, 25.0, "2017-09-10T00:00:00", name="BETA"),  # never in Texas
        _track_row("B", -81.0, 26.0, "2017-09-11T00:00:00", name="BETA"),
        _track_row("C", "x", -97.0, "2017-01-01T00:00:00"),  # bad coordinates ignored
        _track_row("D", -97.0, 28.0, "1900-08-25T00:00:00", season="1900"),  # before the window
    ]
    storms = tracks.storm_records(rows)
    assert [s["sid"] for s in storms] == ["A"]
    a = storms[0]
    assert a["label"] == "Alpha 2017" and a["season"] == 2017
    assert [p[:2] for p in a["points"]] == [[-90.0, 25.0], [-97.0, 28.0], [-98.0, 30.0]]
    assert a["max_wind_kt"] == 115 and a["max_wind_kt_in_texas"] == 115
    assert a["max_category"] == 4 and a["wind_source"] == "usa+wmo"
    assert (
        a["first_texas_point"] == "2017-08-25T00:00" and a["last_texas_point"] == "2017-08-26T00:00"
    )
    assert a["points"][2][2] == 40.0  # US wind filled the gap


def test_coops_feature_orders_published_levels_by_return_period() -> None:
    info = {"trend": "6.59", "trend_start_date": "09/15/1957", "trend_end_date": "12/15/2025"}
    levels = [
        {
            "station_id": "8771341",
            "station_name": "Galveston Bay Entrance, TX",
            "longitude": -94.724725,
            "latitude": 29.357461,
            "datum": "MHHW",
            "datum_epoch": "1997-2001",
            "published_return_period_years": rp,
            "water_level_m": level,
            "lower_90ci_m": level - 0.05,
            "upper_90ci_m": level + 0.05,
        }
        for rp, level in [(10.0, 1.5), (1.01, 0.37), (100.0, 2.4)]
    ]
    feature = sources.coops_feature(info, levels)
    assert feature["geometry"]["coordinates"] == [-94.72473, 29.35746]
    curve = feature["properties"]["curve"]
    assert curve["return_periods"] == [1.01, 10.0, 100.0]
    assert curve["values"] == [0.37, 1.5, 2.4]
    assert curve["unit"] == "m above MHHW"
    assert feature["properties"]["trend_mm_per_year"] == 6.59
    assert sources.coops_feature(info, []) is None


def test_station_features_carry_curve_and_params() -> None:
    point = shapely.Point(-97.68, 30.25)
    row = {  # a Dataset 2.0 row as crc-sdk 1.2 writes a fitted station
        "variable_id": "ghcnh:annual_maximum_daily_maximum_temperature",
        "scenario_id": None,
        "period_id": "2000-2024",
        "support_id": "USW00013904@0123456789abcdef0123",
        "cell_id": 617174794458152959,
        "geometry": shapely.to_wkb(point),
        "curve": {
            "kind": "parametric",
            "parametric": {"family": "genextreme", "location": 40.4, "scale": 1.47, "shape": 0.24},
        },
        "fit": None,
        "failure": None,
    }
    values = [tuple(float(40 + i) for i in range(len(sources.RETURN_PERIODS)))]
    feats = sources.station_features([row], values, {"USW00013904": "AUSTIN"}, "degC", horizon=2012)
    assert len(feats) == 1
    p = feats[0]["properties"]
    assert feats[0]["geometry"]["coordinates"] == [-97.68, 30.25]
    assert p["label"] == "AUSTIN (USW00013904)" and p["station"] == "USW00013904"
    assert p["horizon"] == 2012 and p["cell_index"] == f"{617174794458152959:x}"
    assert p["curve"]["return_periods"] == list(sources.RETURN_PERIODS)
    assert p["curve"]["values"][0] == 40.0
    assert p["params"] == [0, "genextreme", 40.4, 1.47, 0.24]
    failed = {**row, "curve": None, "failure": {"code": "fit_failed", "message": "few years"}}
    p = sources.station_features([failed], [(None,) * 8], {}, "degC")[0]["properties"]
    assert p["curve_kind"] == "no_data" and p["params"] == [4, "fit_failed"]


def test_coops_levels_adapt_crc_sdk_rows_to_the_feature() -> None:
    geometry = shapely.to_wkb(shapely.Point(-94.724725, 29.357461))
    variable = "noaa:8771341:annual_high_water"
    rows = [  # confidence_intervals() rows of crc-sdk 1.2, in no particular order
        {
            "variable_id": variable,
            "scenario_id": None,
            "period_id": None,
            "support_id": "8771341@abc",
            "cell_id": 1,
            "geometry": geometry,
            "coordinate": {"kind": "return_period", "years": rp},
            "probability": None,
            "value": level,
            "interval": None if rp == 100.0 else {"confidence": 0.9, "lower": level - 0.05,
                                                  "upper": level + 0.05},
            "station_id": "8771341",
            "failure": None,
        }
        for rp, level in [(10.0, 1.5), (1.01, 0.37), (100.0, 2.4)]
    ]  # fmt: skip
    variables = {
        variable: (
            "Annual high-water elevation at Galveston Bay Entrance, TX",
            "noaa:8771341:MHHW:1997-2001",
        )
    }
    levels = sources.coops_levels(rows, variables)
    assert levels[0]["station_name"] == "Galveston Bay Entrance, TX"
    assert levels[0]["datum"] == "MHHW" and levels[0]["datum_epoch"] == "1997-2001"
    feature = sources.coops_feature({}, levels)
    p = feature["properties"]
    assert feature["geometry"]["coordinates"] == [-94.72473, 29.35746]
    assert p["label"] == "Galveston Bay Entrance, TX (8771341)"
    assert p["datum"] == "MHHW (epoch 1997-2001)"
    assert p["trend_mm_per_year"] is None and p["station_title"] is None
    assert p["curve"]["return_periods"] == [1.01, 10.0, 100.0]
    assert p["curve"]["values"] == [0.37, 1.5, 2.4]
    assert p["curve"]["upper_90ci"] == [0.42, 1.55, None]
    assert p["curve"]["unit"] == "m above MHHW"
    assert sources.coops_levels([], variables) == []


def test_largest_by_cell_takes_the_largest_pixel_touching_a_cell() -> None:
    import h3
    import numpy as np

    # a pixel of about 90 m that spans several r10 cells, and a point inside one of them
    pixel = shapely.to_wkb(shapely.box(-97.0, 30.0, -96.999, 30.001))
    covered = sources.cells_touching(pixel, 10)
    assert len(covered) > 1 and all(h3.get_resolution(h3.int_to_str(c)) == 10 for c in covered)
    inside = shapely.to_wkb(shapely.Point(-96.9995, 30.0005))
    nan = float("nan")
    values = [[nan, 1.0, 2.0], [nan, 3.0, nan]]
    cells, largest, counts = sources.largest_by_cell([pixel, inside], values, 10)
    assert sorted(int(c) for c in cells) == covered
    shared = list(cells).index(sources.cells_touching(inside, 10)[0])
    assert counts[shared] == 2 and largest[shared, 1] == 3.0 and largest[shared, 2] == 2.0
    assert np.isnan(largest[:, 0]).all()  # every pixel empty: stays empty


def test_evaluate_points_reads_published_knots_through_crc_sdk() -> None:
    import pytest
    from crc_framework import DepthAboveGround, LengthUnit, Tail
    from crc_sdk import Dataset, Probability, Variable

    depth = Dataset.from_quantiles(
        {
            "support_id": ["p1"] * 3,
            "longitude": [24.0] * 3,
            "latitude": [60.0] * 3,
            "probability": [0.9, 0.99, 0.998],
            "value": [0.5, 1.0, 1.5],
        },
        variable=Variable("lab:depth", measurement=DepthAboveGround(unit=LengthUnit.METRE)),
        probability=Probability.annual(tail=Tail.UPPER),
    )
    found = sources.evaluate_points(
        depth, [("a", 24.0, 60.0), ("far", 30.0, 60.0)], [5, 10, 100, 500]
    )
    assert set(found) == {"a"}
    support, values = found["a"]
    assert support == "p1"
    assert values[0] is None  # 5 years lies outside the knots: null, not extrapolated
    assert values[1:] == pytest.approx([0.5, 1.0, 1.5])
    assert sources.point_of(shapely.to_wkb(shapely.box(0, 0, 2, 2))) == (1.0, 1.0)


def test_box_cells_and_centre_year() -> None:
    cells = sources.box_cells((-98.0, 30.0, -97.0, 31.0), 4)
    assert cells == sorted(cells) and 3 <= len(cells) <= 20
    assert sources._centre_year((1991, 2020)) == 2005 and sources._centre_year((2000, 2024)) == 2012


def test_build_tracks_stops_on_the_crc_sdk_gap(tmp_path: Path) -> None:
    import pytest

    out = tmp_path / "ibtracs.json"
    with pytest.raises(RuntimeError, match="USA_SSHS"):
        tracks.build_tracks(tmp_path, out)
    assert not out.exists()


def test_registry_lists_the_sources_layers() -> None:
    root = Path(__file__).resolve().parents[1] / "site"
    registry = json.loads((root / "layers.json").read_text())
    kinds = {layer["id"]: layer["kind"] for layer in registry["layers"]}
    assert kinds["ibtracs"] == "tracks"
    assert kinds["coops"] == "points"
    assert kinds["ghcnh"] == "points"
    era5 = next(layer for layer in registry["layers"] if layer["id"] == "era5_txx")
    assert era5["kind"] == "h3-cells" and era5["horizons"] == [2005]
    assert "{horizon}" in era5["file"] and era5["file"].startswith("data/sources/")
    for layer in registry["layers"]:
        if layer["kind"] in ("points", "lines"):
            assert layer["file"].startswith(
                (
                    "data/sources/",
                    "data/assets/",
                    "data/wind/",
                    "data/tornado/",
                    "data/joint/",
                    "validation/data/review/",
                )
            )
            assert layer["licence"] and layer["source"] and layer["caveat"]
    declared = {source["id"] for source in registry["sources"]}
    assert registry["defaults"]["source"] == "ibtracs"
    assert {
        "ibtracs",
        "storm_events",
        "storm_curves",
        "coops",
        "ghcnh",
        "era5",
        "crc_open",
        "solar_plants",
        "hail_compare",
        "wind_reports",
        "wind_stations",
        "gust_regions",
        "tornado",
        "joint",
        "study_area",
        "jrc_flood",
        "flood_evidence",
    } == declared
    # regions are optional: a source or layer without one belongs to Texas
    regions = {region["id"] for region in registry["regions"]}
    assert registry["defaults"]["region"] == "texas" and "texas" in regions
    for source in registry["sources"]:
        assert set(source.get("regions", ["texas"])) <= regions
    for layer in registry["layers"]:
        assert layer.get("region", "texas") in regions
    flood = [layer for layer in registry["layers"] if layer["source_id"] == "jrc_flood"]
    assert {layer["region"] for layer in flood} == regions
    assert all(layer["horizons"] == [0] and layer["group"] for layer in flood)
    for layer in flood:  # a review layer names a field of a file of the validation project
        review = layer["id"].startswith(("jrc_review_", "jrc_evidence_"))
        assert review == ("field" in layer)
        assert layer["file"].startswith("validation/data/review/" if review else "data/sources/")
        # every layer says what it shows and where its values come from
        assert layer["what"] in registry["whats"] and layer["provenance"] in registry["provenances"]
        assert (layer["provenance"] == "crc-sdk") == (not review)
        assert (layer["what"] == "findings") == ("finding" in layer)
    inventory = json.loads((root / "validation" / "data" / "inventory.json").read_text())
    known = {finding["id"] for finding in inventory["findings"]}
    shown = {layer["finding"] for layer in flood if "finding" in layer}
    assert shown == {"CRC-013-FWK", "CRC-014-JRC", "CRC-015-JRC", "CRC-019-JRC"} and shown <= known
    for layer in registry["layers"]:
        assert layer.get("provenance", "crc-sdk") in registry["provenances"]
    # every map link of the JRC assessment names a layer or a source of the registry; the links
    # are in the 0.11.2 record (the 1.0 record has no charts or map links), which the page keeps
    folder = root / "validation" / "data" / "records" / "0.11.2"
    records = json.loads((folder / "jrc-flood.json").read_text())
    ids = {layer["id"] for layer in registry["layers"]}
    linked = [
        link["href"]
        for part in (
            records["tables"],
            records["charts"],
            records["comparisons"],
            [records["chart"]],
        )
        for item in part
        for link in item.get("map", ())
    ]
    assert len(linked) > 40
    for href in linked:
        kind, _, name = href.removeprefix("explore/#tab=crc&").partition("=")
        assert (kind == "layer" and name in ids) or (kind == "source" and name in declared), href
    # every assessed source says what the framework adds and how it is compared
    for source in inventory["sources"]:
        if source["records"]:
            assert len(source["adds"]) > 60 and len(source["compared"]) > 60, source["id"]
    for layer in registry["layers"]:
        assert layer["source_id"] is None or layer["source_id"] in declared
    groups = {g["id"] for g in registry["groups"]}
    assert groups == {"crc-sdk", "crc-lab"}
    new_here = {s["id"] for s in registry["sources"] if s["origin"] == "crc-lab"}
    assert new_here == {
        "storm_events",
        "storm_curves",
        "solar_plants",
        "hail_compare",
        "wind_reports",
        "wind_stations",
        "gust_regions",
        "tornado",
        "joint",
        "study_area",
    }
    for source in registry["sources"]:
        assert source["origin"] in groups
        assert source["status"] in ("loaded", "prototype", "planned")
        assert source["licence"] and source["coverage"] and source["returns"]


def test_storm_records_carry_quadrant_radii() -> None:
    radii = {"USA_R34_NE": "120", "USA_R34_SE": "90", "USA_R34_SW": "80", "USA_R34_NW": "70"}
    rows = [
        _track_row("A", -96.0, 27.0, "2017-08-25T00:00:00", wind="100", USA_RMW="15", **radii),
        _track_row("A", -97.0, 28.0, "2017-08-25T03:00:00", wind="115", USA_R64_NE="35"),
        _track_row("A", -98.0, 30.0, "2017-08-26T00:00:00", wind="40", USA_R34_NE="-1"),
    ]
    storm = tracks.storm_records(rows)[0]
    first, second, third = storm["points"]
    assert first[7] == [120.0, 90.0, 80.0, 70.0] and first[8] is None and first[9] is None
    assert first[10] == 15.0 and first[11] is None
    assert second[9] == [35.0, None, None, None]
    assert third[7] is None  # negative fill values are not radii
    assert storm["extent_points"] == {"r34": 1, "r50": 0, "r64": 1, "rmw": 1, "roci": 0}


def test_hail_compare_layer_and_grouped_plant_panel() -> None:
    root = Path(__file__).resolve().parents[1] / "site"
    registry = json.loads((root / "layers.json").read_text())
    layer = next(x for x in registry["layers"] if x["id"] == "hail_compare")
    assert layer["kind"] == "h3-compare" and layer["source_id"] == "hail_compare"
    data = json.loads((root / layer["file"]).read_text())
    assert set(layer["style"]["series"]) == set(data["sources"])
    assert {"low", "mid", "high"} == set(layer["style"]["diverging"])
    assert layer["defaults"]["a"] in data["sources"] and layer["defaults"]["b"] in data["sources"]
    for source in data["sources"].values():
        assert len(source["values"]) == len(data["cells"])
    plants = next(x for x in registry["layers"] if x["id"] == "solar_plants")
    titles = [g["title"] for g in plants["panel_groups"]]
    assert titles[:6] == [
        "Plant",
        "Value",
        "Hail from reports",
        "Hail from reports, bias-corrected",
        "Radar",
        "Hail loss, first approximation (v0 curve, placeholder inputs)",
    ]
    properties = json.loads((root / plants["file"]).read_text())["features"][0]["properties"]
    for group in plants["panel_groups"]:
        for field in group["fields"]:
            assert field[0] in properties, field[0]
