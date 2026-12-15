"""A 1 km grid drawn as raster PMTiles (indexed PNG tiles in Web Mercator), for FR-8.

Each tile pixel takes the class of the 1 km cell that contains the pixel's centre (inverse Web
Mercator, then the cell rule of ``exposure``); class 0 is transparent and a tile with no other class
is not written. Written with the ``pmtiles`` package (pure Python, the ``flood`` extra) to a
temporary file, then ``os.replace``.
"""

from __future__ import annotations

import math
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab.mozambique.exposure import Grid

TILE = 256


def classify(values: np.ndarray, edges: Sequence[float]) -> np.ndarray:
    """0 where the value is 0 or less, else 1 + the number of ``edges`` at or below it."""
    out = np.zeros(values.shape, dtype=np.uint8)
    some = values > 0
    out[some] = 1 + np.searchsorted(np.asarray(edges), values[some], side="right")
    return out


def _lon(x: np.ndarray, z: int) -> np.ndarray:
    return x / (TILE * 2**z) * 360.0 - 180.0


def _lat(y: np.ndarray, z: int) -> np.ndarray:
    n = math.pi - 2.0 * math.pi * y / (TILE * 2**z)
    return np.degrees(np.arctan(np.sinh(n)))


def _tile_range(grid: Grid, z: int) -> tuple[range, range]:
    west, north = grid.west, grid.north
    east = grid.west + grid.width * grid.dx
    south = grid.north - grid.height * grid.dy

    def tx(lon: float) -> int:
        return int((lon + 180.0) / 360.0 * 2**z)

    def ty(lat: float) -> int:
        r = math.radians(lat)
        return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2**z)

    return range(tx(west), tx(east) + 1), range(ty(north), ty(south) + 1)


def tiles(
    grid: Grid, classes: np.ndarray, zooms: Sequence[int]
) -> dict[tuple[int, int, int], np.ndarray]:
    """Palette indices per tile ``(z, x, y)``; ``classes`` is one value per 1 km cell."""
    ch, cw = classes.shape
    cell_dx, cell_dy = grid.dx * grid.cell, grid.dy * grid.cell
    out = {}
    for z in zooms:
        xs, ys = _tile_range(grid, z)
        for x in xs:
            lon = _lon(x * TILE + np.arange(TILE) + 0.5, z)
            cols = np.floor((lon - grid.west) / cell_dx).astype(np.int64)
            for y in ys:
                lat = _lat(y * TILE + np.arange(TILE) + 0.5, z)
                rows = np.floor((grid.north - lat) / cell_dy).astype(np.int64)
                ok_r = (rows >= 0) & (rows < ch)
                ok_c = (cols >= 0) & (cols < cw)
                index = np.zeros((TILE, TILE), dtype=np.uint8)
                rr, cc = np.clip(rows, 0, ch - 1), np.clip(cols, 0, cw - 1)
                index[:] = classes[rr[:, None], cc[None, :]]
                index[~ok_r, :] = 0
                index[:, ~ok_c] = 0
                if index.any():
                    out[(z, x, y)] = index
    return out


def write(path: Path, grid: Grid, classes: np.ndarray, palette: Sequence[tuple[int, int, int, int]],
          zooms: Sequence[int], metadata: dict[str, Any]) -> dict[str, Any]:  # fmt: skip
    from pmtiles.tile import Compression, TileType, zxy_to_tileid
    from pmtiles.writer import Writer

    from flood_lab.page_mozambique import png_indexed

    drawn = tiles(grid, classes, zooms)
    east = grid.west + grid.width * grid.dx
    south = grid.north - grid.height * grid.dy
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".tmp")
    with part.open("wb") as handle:
        writer = Writer(handle)
        for (z, x, y), index in sorted(drawn.items(), key=lambda kv: zxy_to_tileid(*kv[0])):
            writer.write_tile(zxy_to_tileid(z, x, y), png_indexed(index, palette))
        writer.finalize(
            {
                "tile_type": TileType.PNG,
                "tile_compression": Compression.NONE,
                "min_lon_e7": int(grid.west * 1e7),
                "min_lat_e7": int(south * 1e7),
                "max_lon_e7": int(east * 1e7),
                "max_lat_e7": int(grid.north * 1e7),
                "center_zoom": int(zooms[0]),
                "center_lon_e7": int((grid.west + east) / 2 * 1e7),
                "center_lat_e7": int((grid.north + south) / 2 * 1e7),
            },
            metadata,
        )
    os.replace(part, path)
    return {"tiles": len(drawn), "zooms": list(zooms)}
