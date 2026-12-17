"""The terrain of Mozambique stage M5: GLO-30 with a vegetation and building correction (FR-9).

Statement. GLO-30 is a surface model: over trees and buildings it gives a height above the
ground. The correction (``correct_surface``) works on the GLO-30 grid of 1 arc-second:

1. Pixels to correct: those whose share of ESA WorldCover 2021 tree cover (class 10) or built-up
   (class 50) at 10 m is at least ``share_min``, grown by ``grow`` pixels so the edges of a
   stand or a settlement go too.
2. A ground estimate there: the surrounding uncorrected pixels interpolated inward (GDAL's
   inverse-distance fill, ``rasterio.fill.fillnodata``), searching at most ``search_px`` pixels.
3. The corrected height is that estimate, bounded: never above the surface model, and for tree
   pixels never lower than the surface model minus the canopy height of the GLAD 2020 forest
   height map (Potapov et al. 2022; woody vegetation of 3 m or more), so a tree pixel is lowered
   by at most its canopy height and a pixel without mapped canopy is not lowered; for built-up
   pixels never lower than the surface model minus ``built_max``.
4. Pixels the fill cannot reach keep the surface height and are counted.
5. Pixels on traced structures (OpenStreetMap roads, railways, canals, dams and weirs, grown by
   one pixel) are left as they are: WorldCover counts roads as built-up, and lowering them
   would remove the embankments the model needs.

The X-band radar behind GLO-30 enters the canopy part of the way, so the surface sits below the
tree tops; the canopy bound therefore limits an over-correction rather than setting the size of
the correction. FABDEM (Hawker et al. 2022), the published bare-earth version of GLO-30, is not
used in this project because of its licence (CC BY-NC-SA 4.0); a small-area comparison with it is
a local reference only (``mozambique.fabdem_local``) and is never published.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from scipy import ndimage

#: ESA WorldCover 2021 classes (product user manual): tree cover and built-up
TREE, BUILT = 10, 50
WORLDCOVER_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
    "ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
)
GLAD_HEIGHT_URL = (
    "https://gladxfer.umd.edu/users/Potapov/GLCLUC2020/Forest_height_2020/2020_{tile}.tif"
)


def worldcover_tiles(bounds: Sequence[float]) -> list[str]:
    """WorldCover 3 x 3 degree tiles meeting a box, named by their south-west corner."""
    import math

    west, south, east, north = bounds
    out = []
    for lat in range(math.floor(south / 3) * 3, math.ceil(north / 3) * 3, 3):
        for lon in range(math.floor(west / 3) * 3, math.ceil(east / 3) * 3, 3):
            ns = f"{'S' if lat < 0 else 'N'}{abs(lat):02d}"
            ew = f"{'W' if lon < 0 else 'E'}{abs(lon):03d}"
            out.append(f"{ns}{ew}")
    return out


def glad_tiles(bounds: Sequence[float]) -> list[str]:
    """GLAD 10 x 10 degree tiles meeting a box, named by their north-west corner."""
    import math

    west, south, east, north = bounds
    out = []
    for top in range(math.ceil(north / 10) * 10, math.floor(south / 10) * 10, -10):
        for lon in range(math.floor(west / 10) * 10, math.ceil(east / 10) * 10, 10):
            ns = f"{abs(top):02d}{'S' if top < 0 else 'N'}"
            ew = f"{abs(lon):03d}{'W' if lon < 0 else 'E'}"
            out.append(f"{ns}_{ew}")
    return out


# ---------------------------------------------------------------------------- the correction
def correct_surface(
    dsm: np.ndarray,
    tree_share: np.ndarray,
    built_share: np.ndarray,
    canopy: np.ndarray,
    *,
    share_min: float,
    grow: int,
    search_px: int,
    built_max: float,
    keep: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The corrected terrain and the masks behind it (statement steps 1 to 4); pixels in
    ``keep`` (traced embankments, roads and canals) are never corrected."""
    from rasterio.fill import fillnodata

    valid = np.isfinite(dsm)
    structure = np.ones((3, 3), dtype=bool)
    tree = valid & (np.nan_to_num(tree_share) >= share_min)
    built = valid & (np.nan_to_num(built_share) >= share_min)
    if grow > 0:
        tree = valid & ndimage.binary_dilation(tree, structure, iterations=grow)
        built = valid & ndimage.binary_dilation(built, structure, iterations=grow)
    if keep is not None:
        tree &= ~keep
        built &= ~keep
    target = tree | built
    source = valid & ~target
    filled = fillnodata(
        np.where(source, dsm, 0).astype(np.float32),
        mask=source.astype(np.uint8),
        max_search_distance=float(search_px),
        smoothing_iterations=0,
    )
    reached = ndimage.binary_dilation(source, structure, iterations=search_px) & target
    h = np.nan_to_num(canopy).astype(np.float32)
    # lowest allowed height: canopy height below the surface for trees, built_max for built-up;
    # a pixel that is both takes the deeper bound
    lower = dsm.copy()
    lower = np.where(tree, dsm - h, lower)
    lower = np.where(built, np.minimum(lower, dsm - built_max), lower)
    corrected = dsm.copy()
    apply = target & reached & np.isfinite(filled)
    corrected[apply] = np.clip(filled[apply], lower[apply], dsm[apply])
    return corrected, {
        "tree": tree,
        "built": built,
        "target": target,
        "unreached": target & ~apply,
        "lowered": apply & (corrected < dsm),
    }


def difference_stats(
    a: np.ndarray, b: np.ndarray, valid: np.ndarray, pixel_km2: np.ndarray | float
) -> dict[str, Any]:
    """Statistics of ``a - b`` over ``valid`` pixels (heights in metres)."""
    ok = valid & np.isfinite(a) & np.isfinite(b)
    d = (a - b)[ok].astype(np.float64)
    area = np.broadcast_to(np.asarray(pixel_km2, dtype=np.float64), a.shape)[ok]
    if d.size == 0:
        return {"pixels": 0}
    changed = d != 0
    q = np.percentile(d, [1, 5, 25, 50, 75, 95, 99])
    return {
        "pixels": int(d.size),
        "area_km2": round(float(area.sum()), 1),
        "mean_m": round(float(d.mean()), 3),
        "std_m": round(float(d.std()), 3),
        "min_m": round(float(d.min()), 2),
        "max_m": round(float(d.max()), 2),
        "percentiles_m": {
            str(p): round(float(v), 3) for p, v in zip((1, 5, 25, 50, 75, 95, 99), q, strict=True)
        },
        "changed_pixels": int(changed.sum()),
        "changed_share": round(float(changed.mean()), 4),
        "changed_area_km2": round(float(area[changed].sum()), 1),
        "mean_where_changed_m": round(float(d[changed].mean()), 3) if changed.any() else 0.0,
        "rmse_m": round(float(np.sqrt(np.mean(d * d))), 3),
    }


# ---------------------------------------------------------------------------- readers
def _window(src: Any, bounds: Sequence[float]) -> Any:
    """The file's window over a box, grown to whole pixels and cut to the file; None when they
    do not meet."""
    import math

    from rasterio.windows import Window, from_bounds

    w = from_bounds(*bounds, src.transform)
    c0, r0 = max(0, math.floor(w.col_off)), max(0, math.floor(w.row_off))
    c1 = min(src.width, math.ceil(w.col_off + w.width))
    r1 = min(src.height, math.ceil(w.row_off + w.height))
    if c1 <= c0 or r1 <= r0:
        return None
    return Window(c0, r0, c1 - c0, r1 - r0)


def share_on_grid(paths: Sequence[Path], grid: Any, classes: Sequence[int]) -> np.ndarray:
    """Share of each grid pixel whose 10 m WorldCover class is one of ``classes`` (0 to 1),
    averaged from the tiles' window over the grid; NaN where no tile reaches."""
    import rasterio
    from rasterio.warp import Resampling, reproject

    west, north = grid.west, grid.north
    east, south = west + grid.width * grid.dx, north - grid.height * grid.dy
    out = np.full((grid.height, grid.width), np.nan, dtype=np.float32)
    for p in paths:
        with rasterio.open(p) as src:
            win = _window(src, (west, south, east, north))
            if win is None:
                continue
            data = src.read(1, window=win)
            hit = np.isin(data, list(classes)).astype(np.float32)
            hit[data == 0] = np.nan  # 0 is no data in WorldCover
            part = np.full_like(out, np.nan)
            reproject(
                hit,
                part,
                src_transform=src.window_transform(win),
                src_crs=src.crs,
                src_nodata=np.nan,
                dst_transform=grid.transform(),
                dst_crs="EPSG:4326",
                dst_nodata=np.nan,
                resampling=Resampling.average,
            )
            out = np.where(np.isfinite(part), part, out)
    return out


def height_on_grid(paths: Sequence[Path], grid: Any, *, nodata_above: float) -> np.ndarray:
    """Canopy height (m) averaged onto the grid; values above ``nodata_above`` (GLAD's water,
    snow and no-data codes) count as no data."""
    import rasterio
    from rasterio.warp import Resampling, reproject

    west, north = grid.west, grid.north
    east, south = west + grid.width * grid.dx, north - grid.height * grid.dy
    out = np.full((grid.height, grid.width), np.nan, dtype=np.float32)
    for p in paths:
        with rasterio.open(p) as src:
            win = _window(src, (west, south, east, north))
            if win is None:
                continue
            data = src.read(1, window=win).astype(np.float32)
            data[data > nodata_above] = np.nan
            part = np.full_like(out, np.nan)
            reproject(
                data,
                part,
                src_transform=src.window_transform(win),
                src_crs=src.crs,
                src_nodata=np.nan,
                dst_transform=grid.transform(),
                dst_crs="EPSG:4326",
                dst_nodata=np.nan,
                resampling=Resampling.average,
            )
            out = np.where(np.isfinite(part), part, out)
    return out
