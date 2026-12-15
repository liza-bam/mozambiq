"""M2: exposure on the JRC grid, the depth-band tally and the checks' logic (offline, synthetic)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import box

from flood_lab.checks import m2_exposure as m2
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import exposure_sources as srcs

PERIODS = (10, 100)
NAN = np.nan


def tiny() -> ex.Grid:
    """2 x 2 pixels of 1 degree, one cell of 2 x 2 pixels, north-west corner (0, 0)."""
    return ex.Grid(west=0.0, north=0.0, dx=1.0, dy=1.0, height=2, width=2, cell=2)


def hand_cell() -> dict:
    grid = tiny()
    people = np.array([[10, 20], [30, 40]], dtype=np.float32)
    buildings = np.zeros((2, 2), dtype=np.uint16)
    outside = ex.add_points(buildings, grid, np.array([0.5, 0.2, 1.2, 5.0]),
                            np.array([-0.5, -0.9, -1.7, -0.5]))  # fmt: skip
    cropland = np.array([[1.0, 0.0], [0.0, 5.0]], dtype=np.float32)
    depth = np.array([[0.3, NAN], [1.5, 2.5]], dtype=np.float32)
    depths = np.stack([depth, depth + 0.1])  # 10 and 100 years
    water = np.array([[False, False], [True, False]])
    spurious = np.array([[False, False], [False, True]])
    region = np.ones((2, 2), dtype=np.uint8)
    adm0 = np.ones((2, 2), dtype=bool)
    t = ex.Tally(1, PERIODS, rice_depth_m=1.0)
    metrics = [people, buildings.astype(np.float32), cropland]
    out = t.add(depths, water, spurious, region, adm0, metrics, cropland)
    return {"t": t, "out": out, "outside": outside, "buildings": buildings}


def test_points_go_to_the_pixel_containing_them() -> None:
    case = hand_cell()
    assert case["buildings"].tolist() == [[2, 0], [0, 1]]
    assert case["outside"] == 1


def test_hand_computed_cell() -> None:
    """By hand: pixel (0,0) 0.3 m -> band 0-0.5 (10 people, 2 buildings, 1 ha); (0,1) dry;
    (1,0) permanent water, excluded; (1,1) 2.5 m -> band over 2 m (40, 1, 5 ha), spurious."""
    t = hand_cell()["t"]
    k = 0
    all_d = t.flooded[1, k, :, :, 0]  # band x metric
    assert all_d[0].tolist() == [10, 2, 1]
    assert all_d[1].tolist() == [0, 0, 0]
    assert all_d[2].tolist() == [0, 0, 0]  # 1.5 m pixel is permanent water
    assert all_d[3].tolist() == [40, 1, 5]
    masked = t.flooded[1, k, :, :, 1]
    assert masked[0].tolist() == [10, 2, 1]
    assert masked[3].tolist() == [0, 0, 0]
    # totals and the permanent water share
    assert t.totals[1].tolist() == [100, 3, 6]
    assert t.in_permanent_water[1].tolist() == [30, 0, 0]
    # rice screen at 1.0 m: only the 2.5 m pixel (5 ha), which the spurious mask removes
    assert t.rice[1, k].tolist() == [5, 0]
    # wet pixels inside ADM0 count permanent water too (M1's rule): 3 of 4
    assert t.wet_pixels_adm0.tolist() == [3, 3]


def test_band_edges_are_half_open() -> None:
    d = np.array([0.0, 0.49, 0.5, 0.99, 1.0, 1.99, 2.0, 9.0])
    assert ex.bands(d).tolist() == [0, 0, 1, 1, 2, 2, 3, 3]


def test_one_km_cell_sums_the_block() -> None:
    out = hand_cell()["out"]
    cells = ex.to_cells(out["people"], 2)
    assert cells.shape == (2, 1, 1)
    assert cells[:, 0, 0].tolist() == [50, 50]
    assert ex.to_cells(out["rice"], 2)[:, 0, 0].tolist() == [5, 5]


def test_provinces_sum_to_national() -> None:
    grid = ex.Grid(west=0.0, north=0.0, dx=1.0, dy=1.0, height=4, width=4, cell=2)
    west, east = box(0, -4, 2, 0), box(2, -4, 4, 0)
    region = ex.rasterize_regions(grid, [west, east])
    assert region.tolist() == [[1, 1, 2, 2]] * 4
    adm0 = ex.rasterize_regions(grid, [box(0, -4, 4, 0)]).astype(bool)
    rng = np.random.default_rng(3)
    people = rng.uniform(0, 10, (4, 4)).astype(np.float32)
    depths = np.where(rng.random((2, 4, 4)) < 0.6, rng.uniform(0, 3, (2, 4, 4)), NAN)
    t = ex.Tally(2, PERIODS, 1.0)
    zeros = np.zeros((4, 4), np.float32)
    t.add(depths.astype(np.float32), zeros.astype(bool), zeros.astype(bool), region, adm0,
          [people, zeros, zeros], zeros)  # fmt: skip
    assert math.isclose(t.totals[1:, 0].sum(), t.national_totals[0], rel_tol=1e-6)
    np.testing.assert_allclose(t.flooded[1:].sum(axis=0), t.national, rtol=1e-6)


def test_raster_centres_on_a_shifted_grid() -> None:
    """A source of half-size pixels whose grid is offset: each source centre lands in one pixel."""
    grid = ex.Grid(west=0.0, north=0.0, dx=1.0, dy=1.0, height=2, width=2, cell=2)
    target = np.zeros((2, 2), np.float32)
    values = np.ones((5, 5), np.float32)
    # source west edge -0.25: centres at 0.0, 0.5, 1.0, 1.5, 2.0 (2.0 is outside: floor 2)
    lost = ex.add_raster(target, grid, values, left=-0.25, top=0.25, dx=0.5, dy=0.5)
    assert target.tolist() == [[4, 4], [4, 4]]
    assert lost == 9


def test_class_hectares_follow_latitude() -> None:
    classes = np.array([[40, 10], [40, 40]], dtype=np.uint8)
    ha = ex.class_hectares(classes, (40,), top=0.0, dx=1.0, dy=1.0)
    assert ha[0, 1] == 0
    expected = ex.row_area_km2(np.array([0.0]), 1.0, 1.0)[0] * 100
    assert math.isclose(float(ha[0, 0]), expected, rel_tol=1e-6)
    assert ha[1, 0] < ha[0, 0]  # a row further from the equator is smaller


def test_coverage_flags_under_half_the_median() -> None:
    flags = ex.coverage_flags({"A": 10, "B": 20, "C": 2, "D": 0},
                              {"A": 100, "B": 100, "C": 100, "D": 0})  # fmt: skip
    assert flags["median"] == pytest.approx(0.1)
    assert flags["flagged"] == ["C"]
    assert math.isnan(flags["per_person"]["D"])


def test_population_check_logic() -> None:
    assert ex.relative_difference(105, 100) == pytest.approx(0.05)
    assert ex.relative_difference(94.9, 100) > m2.POPULATION_TOLERANCE
    assert ex.relative_difference(0, 0) == 0
    assert ex.relative_difference(1, 0) == math.inf


def test_source_tiles_meeting_mozambique() -> None:
    bounds = (30.2173, -26.8687, 40.8406, -10.4722)  # COD-AB ADM0 (M1 record)
    assert srcs.ghsl_tiles(bounds) == [f"R{r}_C{c}" for r in (10, 11, 12) for c in (22, 23)]
    names = srcs.wc_tiles(box(*bounds))
    assert "S27E030" in names and "S12E039" in names and len(names) == 24


def test_aggregate_resumes_without_counting_twice(tmp_path: Path) -> None:
    grid = tiny()
    agg = srcs.Aggregate(tmp_path, "x", grid, "float32")
    agg.values += 1
    agg.save("chunk-1", {"bytes": 3})
    again = srcs.Aggregate(tmp_path, "x", grid, "float32")
    assert again.done("chunk-1") and not again.done("chunk-2")
    assert again.values.sum() == 4
    assert json.loads(json.dumps(again.ledger))["chunks"]["chunk-1"]["bytes"] == 3


def test_province_rows_and_table(tmp_path: Path) -> None:
    t = hand_cell()["t"]
    rows = m2.province_rows(t, ["P"], buildings_ok={"P": False})
    assert len(rows) == 2 * len(PERIODS) * 4 * 2
    first = rows[0]
    assert first["province"] == "P" and first["depth_band"] == "0-0.5 m"
    assert first["people"] == 10 and first["buildings_footprints_complete"] is False
    written = m2.write_table(rows, tmp_path, {"disclaimer": m2.DISCLAIMER})
    assert set(written) == {"province_exposure.csv", "province_exposure.json"}
    assert (tmp_path / "province_exposure.csv").read_text().startswith("province,")


def test_pmtiles_classes_and_tiles(tmp_path: Path) -> None:
    from pmtiles.reader import MmapSource, Reader

    from flood_lab.mozambique import pmtiles_layer

    values = np.array([[0, 5], [50, 5000]], dtype=np.float32)
    classes = pmtiles_layer.classify(values, (10, 100, 1000))
    assert classes.tolist() == [[0, 1], [2, 4]]
    grid = ex.Grid(west=32.0, north=-24.0, dx=0.5, dy=0.5, height=4, width=4, cell=2)
    drawn = pmtiles_layer.tiles(grid, classes, (4,))
    assert drawn and all(index.shape == (256, 256) for index in drawn.values())
    assert {int(v) for index in drawn.values() for v in np.unique(index)} == {0, 1, 2, 4}
    palette = [(0, 0, 0, 0), (1, 1, 1, 255), (2, 2, 2, 255), (3, 3, 3, 255), (4, 4, 4, 255)]
    path = tmp_path / "x.pmtiles"
    done = pmtiles_layer.write(path, grid, classes, palette, (4, 5), {"name": "t"})
    with path.open("rb") as handle:
        header = Reader(MmapSource(handle)).header()
    assert header["min_zoom"] == 4 and header["max_zoom"] == 5
    assert done["tiles"] >= 2
