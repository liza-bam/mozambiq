"""Stage S speedups: each new path against the old one on a fixed sample (equivalence tests).

The old paths are kept here, copied as they were before the speedup, so the comparison stays
possible after they left the code. Outputs must be identical (tables, JSON) or within relative
1e-6 (fitted curve values).
"""

from __future__ import annotations

import numpy as np


def _swath_areas_before(hit: np.ndarray, row_area: np.ndarray, min_swath_cells: int) -> list[float]:
    """``radar/analysis.py`` before Stage S: ``ndimage.sum`` over the whole grid."""
    from scipy import ndimage

    labels, n = ndimage.label(hit)
    if not n:
        return []
    areas = ndimage.sum(
        np.broadcast_to(row_area[:, None], hit.shape), labels, index=np.arange(1, n + 1)
    )
    sizes = ndimage.sum(hit, labels, index=np.arange(1, n + 1))
    return [float(a) for a, s in zip(areas, sizes, strict=True) if s >= min_swath_cells]


def test_swath_areas_equal_the_full_grid_sums_bit_for_bit() -> None:
    from crc_lab.radar.analysis import cell_area_km2, swath_areas

    grid = {"shape": (230, 280), "lat0": 37.0, "lon0": -107.0, "dlat": -0.01, "dlon": 0.01}
    row_area = cell_area_km2(grid)
    rng = np.random.default_rng(11)
    checked = 0
    for day in range(40):
        dense = np.zeros(grid["shape"], dtype=np.float32)
        for _ in range(int(rng.integers(0, 6))):  # a few storms of blobs per day
            r, c = rng.integers(0, 230), rng.integers(0, 280)
            h, w = rng.integers(1, 40, size=2)
            block = rng.gamma(2.0, 15.0, size=(h, w)).astype(np.float32)
            window = dense[r : r + h, c : c + w]
            window[...] = np.maximum(window, block[: window.shape[0], : window.shape[1]])
        if day == 0:
            dense[0, :] = 60.0  # edges of the grid
            dense[:, -1] = 60.0
        for threshold in (30.0, 50.0):
            hit = dense >= threshold
            for minimum in (1, 5):
                old = _swath_areas_before(hit, row_area, minimum)
                new = swath_areas(hit, row_area, minimum)
                assert new == old  # exact float equality, same order
                checked += len(old)
    assert checked > 100


def _polyfill_before(wkb_values, resolution: int):
    """``lab_common.h3cells.polyfill_wkb`` rows before Stage S: every row decoded and filled."""
    import shapely

    from lab_common.h3cells import _unique, geometry_cells

    geometries = shapely.force_2d(
        shapely.from_wkb(np.asarray(wkb_values.to_numpy(zero_copy_only=False)))
    )
    return [
        None if g is None else _unique(geometry_cells(g, resolution)).tolist() for g in geometries
    ]


def test_polyfill_fills_each_distinct_wkb_once_with_the_same_rows() -> None:
    import pyarrow as pa
    import shapely

    from lab_common.h3cells import polyfill_wkb

    county = shapely.box(-99.4, 31.0, -98.9, 31.4)
    zone = shapely.MultiPolygon(
        [shapely.box(-97.0, 29.0, -96.8, 29.1), shapely.box(-96.0, 30.0, -95.7, 30.2)]
    )
    path = shapely.LineString([(-101.0, 33.0), (-100.2, 33.3), (-100.2, 33.3), (-99.0, 34.0)])
    point = shapely.Point(-95.37, 29.76)
    point_z = shapely.Point(-95.37, 29.76, 12.0)
    tiny = shapely.box(-97.701, 30.301, -97.700, 30.302)
    sample = [county, None, zone, point, county, path, point_z, county, None, tiny, zone]
    sample += [shapely.Polygon(), shapely.LineString(), county, point]
    wkbs = pa.array([None if g is None else shapely.to_wkb(g) for g in sample], pa.binary())
    for resolution in (4, 5, 7):
        new = polyfill_wkb(wkbs, resolution)
        assert new.to_pylist() == _polyfill_before(wkbs, resolution)
        flat = polyfill_wkb(wkbs, resolution, flatten=True).to_pylist()
        assert flat == [c for row in _polyfill_before(wkbs, resolution) if row for c in row]
    assert polyfill_wkb(pa.array([], pa.binary()), 5).to_pylist() == []
