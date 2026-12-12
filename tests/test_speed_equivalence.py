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
