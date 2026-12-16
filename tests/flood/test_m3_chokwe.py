"""M3: EMS products onto the grid, the terrain-fill baseline and the check's pieces (offline)."""

from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

import numpy as np
import pytest
import shapely
from shapely.geometry import box, mapping

from flood_lab.checks import m3_chokwe_score as m3
from flood_lab.mozambique import ems
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import terrain_fill as tf


def grid(n: int = 4) -> ex.Grid:
    """n x n pixels of 1 degree, north-west corner (0, 0)."""
    return ex.Grid(west=0.0, north=0.0, dx=1.0, dy=1.0, height=n, width=n, cell=1)


# ---------------------------------------------------------------------------- EMS products
def test_shares_count_sub_pixel_centres() -> None:
    g = grid(2)
    # covers the left half of pixel (0, 0) and the whole of pixel (1, 0)
    geometry = shapely.union(box(0.0, -1.0, 0.5, 0.0), box(0.0, -2.0, 1.0, -1.0))
    s = ems.shares(geometry, g, 2)
    assert s.tolist() == [[0.5, 0.0], [1.0, 0.0]]
    assert ems.shares(shapely.Polygon(), g, 3).sum() == 0


def _activation() -> dict:
    image = {"sensorName": "S", "sensorType": "sar", "acquisitionTime": "2026-01-18T14:55:00",
             "resolutionClass": "HR", "fileName": "f.tif"}  # fmt: skip
    url = "https://example.org/backend/EMSR857/AOI01/DEL_PRODUCT/EMSR857_AOI01_DEL_PRODUCT_v1.zip"
    return {
        "code": "EMSR857",
        "aois": [
            {"number": 1, "name": "Chibabel", "extent": "POLYGON ((0 0, 1 0, 1 -1, 0 0))",
             "products": [
                 {"id": 2216, "type": "DEL", "monitoringNumber": 0, "images": [image],
                  "downloadPath": url, "version": {"number": 1, "statusCode": "F",
                                                   "reason": ""},
                  "stats": {"Flooded area": {"None": {"unit": "ha", "total": "NA",
                                                      "affected": 12.5}}}},
                 {"id": 2225, "type": "DEL", "monitoringNumber": 2, "images": [],
                  "downloadPath": "", "version": {"number": 1, "statusCode": "N",
                                                  "reason": "Because of remote sensing"}},
             ]},
            {"number": 2, "name": "Other", "extent": "POLYGON ((0 0, 1 0, 1 -1, 0 0))",
             "products": []},
        ],
    }  # fmt: skip


def test_products_and_stated_area() -> None:
    found = ems.products(_activation(), [1])
    assert [p.id for p in found] == [2225, 2216]  # no image sorts first
    p = next(p for p in found if p.id == 2216)
    assert p.delivered and p.label == "2216 AOI 01 delineation"
    assert p.path(Path("/r")) == Path(
        "/r/products/EMSR857/AOI01/DEL_PRODUCT/EMSR857_AOI01_DEL_PRODUCT_v1.zip"
    )
    assert not next(p for p in found if p.id == 2225).delivered
    assert m3.stated_area_ha(_activation(), 2216) == 12.5
    assert m3.stated_area_ha(_activation(), 2225) is None


def _feature_collection(rows: list[tuple[object, dict]]) -> str:
    return json.dumps({
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": [{"type": "Feature", "geometry": mapping(g), "properties": p}
                     for g, p in rows],
    })  # fmt: skip


def _dbf(path: Path, rows: list[dict]) -> bytes:
    import geopandas as gpd
    import pandas as pd
    import pyogrio

    pyogrio.write_dataframe(gpd.GeoDataFrame(pd.DataFrame(rows)), path, driver="ESRI Shapefile")
    return path.with_suffix(".dbf").read_bytes()


def make_zip(tmp_path: Path, version: int = 2) -> Path:
    v = f"v{version}"
    base = f"EMSR857_AOI01_DEL_MONIT02_{{}}_{v}"
    sources = _dbf(tmp_path / "src.shp", [
        {"source_nam": "ESRI", "eventphase": "Pre-event", "src_id": "3"},
        {"source_nam": "CSG", "eventphase": "Post-event", "src_id": "5"},
    ])  # fmt: skip
    members = {
        base.format("areaOfInterestA") + ".json": _feature_collection(
            [(box(0, -4, 4, 0), {"area_id": "01"})]),
        base.format("imageFootprintA") + ".json": _feature_collection([
            (box(-1, -5, 5, 1), {"obj_type": "Image Footprint", "or_src_id": "3"}),
            (box(0, -4, 3, 0), {"obj_type": "Image Footprint", "or_src_id": "5"}),
            (box(0, -1, 1, 0), {"obj_type": "Not Analysed - No data", "or_src_id": "5"}),
        ]),
        base.format("observedEventA") + ".json": _feature_collection(
            [(box(1, -2, 2, -1), {"det_method": "Semi-automatic extraction",
                                  "notation": "Flooded area"})]),
        base.format("modelledEventA") + ".json": _feature_collection(
            [(box(1, -3, 3, -1), {"det_method": "Modelling"})]),
        base.format("source") + ".dbf": sources,
    }  # fmt: skip
    path = tmp_path / f"EMSR857_AOI01_DEL_MONIT02_{v}.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, data in members.items():
            z.writestr(name, data)
    return path


def test_read_takes_post_event_footprints_and_not_analysed(tmp_path: Path) -> None:
    layers = ems.read(make_zip(tmp_path))
    assert layers.post_footprint.equals(box(0, -4, 3, 0))  # the pre-event footprint is left out
    assert layers.not_analysed.equals(box(0, -1, 1, 0))
    assert layers.observed_features == 1
    assert layers.observed_attributes["det_method"] == {"Semi-automatic extraction": 1}
    assert math.isclose(layers.modelled.area, 4.0)


def test_truth_on_grid_rules(tmp_path: Path) -> None:
    """AOI 4 x 4 pixels; post-event footprint the left three columns; pixel (0, 0) not analysed;
    pixel (2, 2) permanent water; observed flood pixel (1, 1); modelled (1..2, 1..2)."""
    layers = ems.read(make_zip(tmp_path))
    water = np.zeros((4, 4), bool)
    water[2, 2] = True
    terrain = np.zeros((4, 4), np.float32)
    t = m3.truth_on_grid(layers, grid(), water, terrain)
    expect = np.zeros((4, 4), bool)
    expect[:, :3] = True
    expect[0, 0] = False
    expect[2, 2] = False
    assert (t["valid"] == expect).all()
    assert t["truth"].sum() == 1 and t["truth"][1, 1]
    assert t["not_analysed"][0, 0] and t["water_excluded"][2, 2]
    # modelled covers (1..2, 1..2): (1,1) observed, (2,2) water, so (1,2) and (2,1) are left
    assert sorted(zip(*np.nonzero(t["modelled_only"]), strict=True)) == [(1, 2), (2, 1)]
    assert t["modelled_or_observed"].sum() == 3


def test_read_refuses_a_zip_without_post_event_source(tmp_path: Path) -> None:
    path = make_zip(tmp_path)
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(broken, "w") as dst:
        for name in src.namelist():
            if not name.endswith(".dbf"):
                dst.writestr(name, src.read(name))
    with pytest.raises(ValueError, match="post-event"):
        ems.read(broken)


# ---------------------------------------------------------------------------- terrain fill
def test_tile_names() -> None:
    assert tf.tile_name(-25, 32) == "Copernicus_DSM_COG_10_S25_00_E032_00_DEM"
    assert tf.tile_name(10, -5) == "Copernicus_DSM_COG_10_N10_00_W005_00_DEM"
    assert tf.tiles_for((32.5, -25.0, 33.5, -24.0)) == [
        "Copernicus_DSM_COG_10_S25_00_E032_00_DEM",
        "Copernicus_DSM_COG_10_S25_00_E033_00_DEM",
    ]


def test_height_above_river_by_hand() -> None:
    """A river at column 0 (height 1) and column 4 (height 5); pixel at column 1 is nearest
    column 0, column 3 nearest column 4; column 2 is equidistant (either is a valid answer)."""
    terrain = np.array([[1.0, 3.0, 4.0, 6.0, 5.0]])
    river = np.array([[True, False, False, False, True]])
    hand = tf.height_above_river(terrain, river, (1.0, 1.0))
    assert hand[0, [0, 1, 3, 4]].tolist() == [0.0, 2.0, 1.0, 0.0]
    assert hand[0, 2] in (3.0, -1.0)


def test_sampling_decides_the_nearest_river() -> None:
    """Rows 10 m apart, columns 1 m: the river one column away is nearer than one row away."""
    terrain = np.array([[0.0, 9.0], [5.0, 7.0]])
    river = np.array([[True, False], [False, True]])
    hand = tf.height_above_river(terrain, river, (10.0, 1.0))
    assert hand[0, 1] == 9.0  # (0, 0) is 1 m away, (1, 1) 10 m
    assert hand[1, 0] == -2.0  # (1, 1) is 1 m away, (0, 0) 10 m
    with pytest.raises(ValueError):
        tf.height_above_river(terrain, np.zeros((2, 2), bool), (1.0, 1.0))


def test_level_matches_the_area() -> None:
    hand = np.array([[0.5, 1.0, 1.0, 3.0], [np.nan, 2.0, -1.0, 9.0]])
    valid = np.ones_like(hand, bool)
    valid[1, 3] = False
    assert tf.level_for_area(hand, valid, 2) == (0.5, 2)
    assert tf.level_for_area(hand, valid, 3) == (1.0, 4)  # a tie floods one more
    assert tf.level_for_area(hand, valid, 0) == (-math.inf, 0)
    with pytest.raises(ValueError):
        tf.level_for_area(hand, valid, 7)
    assert tf.flooded(hand, 1.0).sum() == 4


def test_pixel_metres_shrink_east_west_with_latitude() -> None:
    g = ex.Grid(west=0.0, north=-24.0, dx=1 / 1200, dy=1 / 1200, height=1200, width=10, cell=1)
    ns, ew = tf.pixel_metres(g, 6371.0088)
    assert ns == pytest.approx(6371008.8 * math.radians(1 / 1200))
    assert ew == pytest.approx(ns * math.cos(math.radians(-24.5)))


# ---------------------------------------------------------------------------- the check's pieces
def test_jrc_models_and_spurious_variant() -> None:
    depths = np.full((len(m3.PERIODS), 1, 3), np.nan, np.float32)
    depths[:, 0, 0] = 1.0
    depths[:, 0, 1] = 0.5
    spurious = np.array([[False, True, False]])
    models = m3.jrc_models(depths, spurious)
    assert models[(10, "all_depths")].tolist() == [[True, True, False]]
    assert models[(10, "spurious_masked")].tolist() == [[True, False, False]]


def _scene() -> tuple[dict, dict, np.ndarray]:
    rng = np.random.default_rng(0)
    truth = np.zeros((64, 64), bool)
    truth[:, :30] = True
    valid = np.ones((64, 64), bool)
    hand = np.tile(np.arange(64, dtype=float), (64, 1)) + rng.random((64, 64)) * 0.1
    models = {}
    for k, p in enumerate(m3.PERIODS):
        wet = np.zeros((64, 64), bool)
        wet[:, : 26 + 2 * k] = True
        models[(p, "all_depths")] = wet
        models[(p, "spurious_masked")] = wet
    return {"truth": truth, "valid": valid}, models, hand


def test_score_product_names_the_best_period_and_matches_area() -> None:
    truth, models, hand = _scene()
    out = m3.score_product(truth, models, hand, block=16)
    # widths 26, 28, 30, ...: the 30-column map (third period) is exact
    assert out["best"]["all_depths"]["period"] == m3.PERIODS[2]
    assert out["best"]["all_depths"]["csi"] == 1.0
    fill = out["terrain_fill"]
    assert fill["flooded_pixels"] == fill["target_pixels"] == 64 * 30
    assert fill["scores"]["bias"] == 1.0
    paired = out["best"]["all_depths"]["paired_against_terrain_fill"]
    assert paired["csi_difference"] == pytest.approx(1.0 - fill["scores"]["csi"])


def test_error_correlation_of_blocky_errors() -> None:
    truth = np.zeros((64, 64), bool)
    model = np.kron(np.eye(4, dtype=bool), np.ones((16, 16), bool))
    corr = m3.error_correlation(model, truth, np.ones((64, 64), bool))
    assert corr["1"] > corr["16"]
    assert corr["1"] > 0.9


def test_outcome_and_mask_maps() -> None:
    valid = np.ones((2, 3), bool)
    valid[1, 2] = False
    observed = np.array([[True, True, False], [False, False, False]])
    model = np.array([[True, False, True], [False, True, False]])
    whole = np.ones((2, 3), bool)
    water = np.zeros((2, 3), bool)
    water[1, 2] = True
    truth = {
        "valid": valid,
        "truth": observed,
        "whole": whole,
        "partial": ~whole,
        "not_analysed": ~whole,
        "no_terrain": ~whole,
        "water_excluded": whole & water,
    }
    crop = (slice(0, 2), slice(0, 3))
    assert m3.outcome_map(model, truth, water, crop).tolist() == [[1, 2, 3], [5, 3, 4]]
    assert m3.mask_map(truth, crop).tolist() == [[1, 1, 1], [1, 1, 2]]


def test_csi_svg_and_table_rows() -> None:
    truth, models, hand = _scene()
    out = m3.score_product(truth, models, hand, block=16)
    svg = m3.csi_svg(out["rows"], out["terrain_fill"], "test")
    assert svg.startswith("<svg") and "terrain fill" in svg and "JRC map" in svg
    per = {"1": {**{k: v for k, v in out.items() if not k.startswith("_")}, "label": "x",
                 "acquired": "2026-01-18T14:55:00"}}  # fmt: skip
    rows = m3.table_rows(per)
    assert len(rows) == len(m3.PERIODS) * len(m3.VARIANTS) + 1
    assert rows[-1]["model"] == "terrain_fill" and rows[-1]["bias"] == 1.0
