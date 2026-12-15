"""M1: the independent reader of the JRC flood maps, on small synthetic GeoTIFFs (offline)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from m1_fixtures import DX, NODATA, SIZE, depth_stack, publisher, write_tif
from shapely.geometry import box

from flood_lab.reference import jrc_maps

PERIODS = jrc_maps.PERIODS
TILE = "ID1_S0_E0"


def files(root: Path) -> list[Path]:
    return [root / jrc_maps.depth_name(TILE, p) for p in PERIODS]


def expected(stack: np.ndarray, select: np.ndarray | None = None) -> dict[str, int]:
    """The classes counted directly on the whole array (no strips)."""
    values = stack.reshape(len(stack), -1)
    valid = ~np.isnan(values)
    knots = valid.sum(axis=0)
    falls = (np.diff(np.where(valid, values, 0.0), axis=0) < 0).any(axis=0)
    sel = np.ones(values.shape[1], bool) if select is None else select.reshape(-1)
    wet = knots >= 1
    return {
        "wet": int((wet & sel).sum()),
        "one_depth": int(((knots == 1) & sel).sum()),
        "decreasing": int((wet & falls & sel).sum()),
        "deliverable": int((wet & ~falls & sel).sum()),
    }


def test_classify_by_hand() -> None:
    nan = np.nan
    # columns: dry; one depth at 500; one depth at 10 (falls to 0 m); rising with a gap at 50
    # (read as 0 m: falls); rising, filled from 50; equal depths
    values = np.array([
        [nan, nan, 1.0, 1.0, nan, 2.0],
        [nan, nan, nan, 1.2, nan, 2.0],
        [nan, nan, nan, nan, 0.5, 2.0],
        [nan, nan, nan, 1.4, 0.6, 2.0],
        [nan, nan, nan, 1.5, 0.7, 2.0],
        [nan, nan, nan, 1.6, 0.8, 2.0],
        [nan, 0.3, nan, 1.7, 0.9, 2.0],
    ])  # fmt: skip
    found = jrc_maps.classify(values)
    assert found["dry"].tolist() == [True, False, False, False, False, False]
    assert found["one_depth"].tolist() == [False, True, True, False, False, False]
    assert found["decreasing"].tolist() == [False, False, True, True, False, False]
    assert found["deliverable"].tolist() == [False, True, False, False, True, True]


def test_strips_equal_the_whole_and_a_direct_count(tmp_path: Path) -> None:
    stack = depth_stack()
    root = publisher(tmp_path, TILE, stack)
    whole = jrc_maps.summarise(files(root), strip_rows=SIZE)["counts"]["all"]
    strips = jrc_maps.summarise(files(root), strip_rows=3)["counts"]["all"]
    blocks = jrc_maps.summarise(files(root))["counts"]["all"]
    assert whole == strips == blocks
    direct = expected(stack)
    assert {k: whole[k] for k in direct} == direct
    assert whole["pixels"] == SIZE * SIZE
    assert whole["dry"] + whole["wet"] == SIZE * SIZE
    assert whole["decreasing"] + whole["deliverable"] == whole["wet"]
    assert whole["decreasing"] > 0 and whole["one_depth"] > 0 and whole["dry"] > 0
    assert whole["with_depth"]["500"] == int((~np.isnan(stack[-1])).sum())


def test_a_box_reads_the_pixels_it_touches(tmp_path: Path) -> None:
    stack = depth_stack()
    root = publisher(tmp_path, TILE, stack)
    # rows 4..9 and columns 2..12 touched (edges inside pixels)
    bounds = (2.5 * DX, -9.5 * DX, 12.5 * DX, -4.5 * DX)
    found = jrc_maps.summarise(files(root), bounds=bounds)
    assert found["window"] == [2, 4, 13, 10]
    assert found["counts"]["all"]["pixels"] == 11 * 6
    direct = expected(stack[:, 4:10, 2:13])
    assert {k: found["counts"]["all"][k] for k in direct} == direct
    assert jrc_maps.summarise(files(root), bounds=(5, 5, 6, 6))["window"] is None


def test_boundary_and_masks(tmp_path: Path) -> None:
    stack = depth_stack()
    root = publisher(tmp_path, TILE, stack)
    rows, cols = np.mgrid[0:SIZE, 0:SIZE]
    spurious = ((rows + cols) % 3 == 0).astype(np.uint8)
    water = np.zeros((SIZE, SIZE), np.uint8)
    water[:5] = 1
    masks = {
        "spurious_depth": write_tif(tmp_path / "Spurious_Depths/m.tif", spurious, nodata=255),
        "permanent_water": write_tif(tmp_path / "Permanent_WaterBodies/w.tif", water, nodata=None),
    }
    geometry = box(0, -0.5, 0.5, 0)  # the north-west quarter: rows 0..15, columns 0..15
    found = jrc_maps.summarise(files(root), geometry=geometry, masks=masks, strip_rows=5)
    counts = found["counts"]
    inside = (rows < 16) & (cols < 16)
    assert {k: counts["boundary"][k] for k in ("wet", "decreasing", "deliverable")} == {
        k: expected(stack, inside)[k] for k in ("wet", "decreasing", "deliverable")
    }
    for name, mask in (("spurious_depth", spurious == 1), ("permanent_water", water == 1)):
        assert counts[f"in_{name}"]["wet"] == expected(stack, mask)["wet"]
        assert counts[f"boundary_in_{name}"]["wet"] == expected(stack, inside & mask)["wet"]
        for key in ("wet", "one_depth", "decreasing", "deliverable"):
            assert (
                counts[f"boundary_in_{name}"][key] + counts[f"boundary_without_{name}"][key]
                == counts["boundary"][key]
            )
    assert found["mask_values_seen"]["spurious_depth"] == [0, 1]


def test_a_mask_on_another_grid_is_not_used(tmp_path: Path) -> None:
    root = publisher(tmp_path, TILE)
    other = write_tif(tmp_path / "x.tif", np.ones((8, 8), np.uint8), nodata=None)
    found = jrc_maps.summarise(files(root), masks={"spurious_depth": other})
    assert found["masks"] == {} and "another grid" in found["notes"][0]


def test_nodata_and_untiled_files(tmp_path: Path) -> None:
    layer = np.full((SIZE, SIZE), NODATA, np.float32)
    layer[0, 0] = 1.0
    path = write_tif(tmp_path / "a.tif", layer, tiled=False)
    with jrc_maps.Tiff(path) as tiff:
        assert not tiff.tiled and tiff.nodata == NODATA
        assert np.array_equal(tiff.read(), layer)
        depths = jrc_maps.as_depths(tiff.read((0, 0, 2, 1)), tiff.nodata)
    assert depths[0, 0] == 1.0 and np.isnan(depths[0, 1])


def test_readme_versions_and_names() -> None:
    readme = (
        "G01. Dataset version 2.1.2 \nR03. This dataset incorporates the following other "
        "datasets: MERIT-DEM, MERIT-HYDRO, GloFAS v4.0 hydrological reanalysis\n"
        "A02. License information, restrictions on use: Open Data Commons Open Database "
        "License v1.0\n"
    )
    assert jrc_maps.version(readme) == "2.1.2"
    assert jrc_maps.glofas_version(readme) == "4.0"
    assert jrc_maps.readme_line(readme, "A02").startswith("Open Data Commons")
    assert jrc_maps.version("nothing") == "" and jrc_maps.glofas_version("") == ""
    rows = [{"name": n} for n in ("ID1_S0_E0_pw.tif", "ID12_S0_E0_pw.tif", "ID1_S0_E0.txt")]
    assert jrc_maps.mask_names(rows, "ID1_S0_E0") == ["ID1_S0_E0_pw.tif"]
    listing = {"folders": {"RP10": [], "RP500": [], "Permanent_WaterBodies": []}}
    assert jrc_maps.periods_listed(listing) == [10, 500]


def test_tiles_meeting_and_coverage() -> None:
    def feature(i: int, w: float, s: float) -> dict:
        ring = [[w, s], [w + 10, s], [w + 10, s + 10], [w, s + 10], [w, s]]
        return {"properties": {"id": i, "name": f"T{i}"},
                "geometry": {"type": "Polygon", "coordinates": [ring]}}  # fmt: skip

    index = {"features": [feature(1, 30, -20), feature(2, 30, -30), feature(3, 40, -20)]}
    shape = box(32, -25, 38, -15)
    assert jrc_maps.tiles_meeting(index, shape) == ["ID1_T1", "ID2_T2"]
    assert jrc_maps.tiles_meeting(index, (40, -20, 41, -19)) == ["ID3_T3"]  # touching T1 only
    full = jrc_maps.coverage(index, ["ID1_T1", "ID2_T2"], shape)
    assert full["outside_sq_deg"] == 0 and full["area_sq_deg"] == pytest.approx(60)
    half = jrc_maps.coverage(index, ["ID1_T1"], shape)
    assert half["outside_fraction"] == pytest.approx(0.5)
