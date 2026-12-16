"""The terrain-fill baseline of Mozambique stage M3 (requirements FR-7, section 8 rule 8).

Height above the nearest river cell: every pixel takes the terrain height of the river cell
nearest to it (straight-line distance in metres on the pixel grid), and its height above that
cell is its own terrain height minus that one. The baseline floods every pixel whose height
above the nearest river cell is at or below one water level, and the level is the lowest that
floods at least as many valid pixels as the observed extent holds, so the modelled and observed
flooded areas match (ties at the level can add a few pixels; the record gives the count).

What a river cell is, which terrain, and the distance rule are the caller's choices and are
recorded as parameters. Terrain here is GLO-30 as published (a surface model: trees and
buildings included); the vegetation and building correction comes in M5.

numpy and scipy only; nothing is read here except the terrain tiles by ``on_grid``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from scipy import ndimage

TILE_URL = "https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif"


def tile_name(lat_south: int, lon_west: int) -> str:
    """GLO-30 tile named by the latitude and longitude of its south-west corner (whole degrees)."""
    ns = f"{'S' if lat_south < 0 else 'N'}{abs(lat_south):02d}"
    ew = f"{'W' if lon_west < 0 else 'E'}{abs(lon_west):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def tiles_for(bounds: Sequence[float]) -> list[str]:
    """Tiles meeting a box (west, south, east, north); a box edge on a whole degree does not
    reach into the next tile."""
    west, south, east, north = bounds
    lats = range(math.floor(south), math.ceil(north))
    lons = range(math.floor(west), math.ceil(east))
    return [tile_name(a, o) for a in lats for o in lons]


def on_grid(paths: Sequence[Path], grid: Any) -> np.ndarray:
    """Terrain height on ``grid`` (``exposure.Grid``): the tiles merged, then averaged onto the
    grid's pixels (GDAL average resampling); NaN where no tile reaches."""
    import rasterio
    from rasterio.merge import merge
    from rasterio.warp import Resampling, reproject

    sources = [rasterio.open(p) for p in paths]
    try:
        mosaic, transform = merge(sources, nodata=np.nan, dtype="float32")
        crs = sources[0].crs
    finally:
        for s in sources:
            s.close()
    out = np.full((grid.height, grid.width), np.nan, dtype=np.float32)
    reproject(
        mosaic[0],
        out,
        src_transform=transform,
        src_crs=crs,
        src_nodata=np.nan,
        dst_transform=grid.transform(),
        dst_crs="EPSG:4326",
        dst_nodata=np.nan,
        resampling=Resampling.average,
    )
    return out


def pixel_metres(grid: Any, radius_km: float) -> tuple[float, float]:
    """North-south and east-west size of a pixel at the grid's middle latitude, on a sphere."""
    middle = grid.north - grid.height * grid.dy / 2.0
    dy = radius_km * 1000.0 * math.radians(grid.dy)
    dx = radius_km * 1000.0 * math.radians(grid.dx) * math.cos(math.radians(middle))
    return dy, dx


def height_above_river(
    terrain: np.ndarray, river: np.ndarray, sampling: tuple[float, float]
) -> np.ndarray:
    """Terrain minus the terrain of the nearest river cell (straight line, ``sampling`` metres
    per row and column); NaN where the terrain or that river cell's terrain is missing."""
    if not river.any():
        raise ValueError("no river cell")
    rows, cols = ndimage.distance_transform_edt(
        ~river, sampling=sampling, return_distances=False, return_indices=True
    )
    return terrain - terrain[rows, cols]


def level_for_area(hand: np.ndarray, valid: np.ndarray, target: int) -> tuple[float, int]:
    """The lowest level that floods at least ``target`` valid pixels, and the count it floods."""
    values = np.sort(hand[valid & np.isfinite(hand)])
    if target <= 0:
        return -math.inf, 0
    if target > values.size:
        raise ValueError(f"{target} pixels asked, {values.size} valid with a height")
    level = float(values[target - 1])
    return level, int(np.count_nonzero(values <= level))


def flooded(hand: np.ndarray, level: float) -> np.ndarray:
    return np.isfinite(hand) & (hand <= level)
