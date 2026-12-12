"""H3 cells of vector geometries, over the ``h3`` package.

Reproduces ``crc_sdk.geometry.vector.polyfill_wkb`` of crc-sdk 0.11.2 (removed in 1.0), which built
the frozen cell sets of the hail project and the Texas cells:

- polygons keep every cell that overlaps them (H3 ``overlap`` containment), so a polygon smaller
  than a cell still gets the one cell around it;
- points map to their cell;
- lines take the grid path between the cells of consecutive vertices; a segment that
  ``grid_path_cells`` cannot trace (endpoints too far apart, or across a pentagon) is split at its
  coordinate midpoint until each piece has a path or its end cells touch;
- each row's cells are sorted and unique; a null geometry gives a null row, an empty one an empty
  list.
"""

from __future__ import annotations

from itertools import pairwise
from typing import Any

import h3
import numpy as np
import pyarrow as pa
import shapely
from h3.api import basic_int

_EMPTY = np.empty(0, dtype=np.uint64)
_MAX_SEGMENT_SPLITS = 32


def polyfill_wkb(wkb_values: pa.Array, resolution: int, *, flatten: bool = False) -> pa.Array:
    """One sorted, unique ``list<uint64>`` of cells per WKB row, or with ``flatten`` all cells."""
    if not 0 <= resolution <= 15:
        raise ValueError("H3 resolution must be between 0 and 15")
    # Equal WKB gives equal cells: each distinct value is decoded and filled once (the Storm
    # Events table names the same county or zone polygon in thousands of rows).
    values = wkb_values.to_pylist()
    distinct = list(dict.fromkeys(v for v in values if v is not None))
    geometries = shapely.force_2d(shapely.from_wkb(np.array(distinct + [None], dtype=object)))
    cells = {
        wkb: None if geometry is None else _unique(geometry_cells(geometry, resolution))
        for wkb, geometry in zip(distinct, geometries[:-1], strict=True)
    }
    rows = [None if value is None else cells[value] for value in values]
    flat = pa.array(
        np.concatenate([row for row in rows if row is not None] or [_EMPTY]), type=pa.uint64()
    )
    if flatten:
        return flat
    lengths = np.array([0 if row is None else len(row) for row in rows], dtype=np.int64)
    offsets = pa.array(np.concatenate([[0], np.cumsum(lengths)]).astype(np.int32), pa.int32())
    mask = pa.array([row is None for row in rows], type=pa.bool_())
    return pa.ListArray.from_arrays(offsets, flat, mask=mask if mask.true_count else None)


def geometry_cells(geometry: Any, resolution: int) -> list[int]:
    """Cells of one shapely geometry (not de-duplicated)."""
    if geometry.is_empty:
        return []
    kind = geometry.geom_type
    if kind in ("Polygon", "MultiPolygon"):
        shape = basic_int.geo_to_h3shape(geometry.__geo_interface__)
        return list(basic_int.h3shape_to_cells_experimental(shape, resolution, contain="overlap"))
    if kind in ("Point", "MultiPoint"):
        return [
            basic_int.latlng_to_cell(lat, lng, resolution)
            for lng, lat in shapely.get_coordinates(geometry)
        ]
    if kind in ("LineString", "LinearRing", "MultiLineString"):
        cells: list[int] = []
        for line in shapely.get_parts(geometry):
            vertices = [
                (basic_int.latlng_to_cell(lat, lng, resolution), (lng, lat))
                for lng, lat in shapely.get_coordinates(line)
            ]
            for (start_cell, start), (end_cell, end) in pairwise(vertices):
                cells.extend(_segment_cells(start_cell, end_cell, start, end, resolution))
        return cells
    if kind == "GeometryCollection":
        return [
            cell
            for part in shapely.get_parts(geometry)
            for cell in geometry_cells(part, resolution)
        ]
    raise TypeError(f"unsupported geometry type {kind!r}")


def _segment_cells(
    start_cell: int,
    end_cell: int,
    start: tuple[float, float],
    end: tuple[float, float],
    resolution: int,
    depth: int = 0,
) -> list[int]:
    try:
        return list(basic_int.grid_path_cells(start_cell, end_cell))
    except h3.H3FailedError:
        if start_cell == end_cell or basic_int.are_neighbor_cells(start_cell, end_cell):
            return [start_cell, end_cell]
        if depth >= _MAX_SEGMENT_SPLITS:
            raise
    middle = ((start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0)
    middle_cell = basic_int.latlng_to_cell(middle[1], middle[0], resolution)
    return _segment_cells(start_cell, middle_cell, start, middle, resolution, depth + 1) + (
        _segment_cells(middle_cell, end_cell, middle, end, resolution, depth + 1)
    )


def _unique(cells: list[int]) -> np.ndarray:
    return np.unique(np.asarray(cells, dtype=np.uint64)) if cells else _EMPTY
