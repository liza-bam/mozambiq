"""lab_common.h3cells: the cell rules of crc-sdk 0.11.2's polyfill_wkb, over h3."""

from __future__ import annotations

import h3
import pyarrow as pa
import shapely

from lab_common.h3cells import polyfill_wkb


def _cells(geometry, resolution: int = 5) -> list[int]:
    return polyfill_wkb(pa.array([shapely.to_wkb(geometry)], pa.binary()), resolution)[0].as_py()


def test_point_is_its_cell() -> None:
    assert _cells(shapely.Point(-97.74, 30.27)) == [
        h3.str_to_int(h3.latlng_to_cell(30.27, -97.74, 5))
    ]


def test_polygon_smaller_than_a_cell_keeps_the_cell_around_it() -> None:
    tiny = shapely.Point(-97.74, 30.27).buffer(0.001)
    assert _cells(tiny) == [h3.str_to_int(h3.latlng_to_cell(30.27, -97.74, 5))]


def test_polygon_keeps_every_overlapping_cell() -> None:
    box = shapely.box(-98.0, 30.0, -97.5, 30.5)
    cells = _cells(box)
    poly = h3.LatLngPoly([(30, -98), (30, -97.5), (30.5, -97.5), (30.5, -98)])
    centres = h3.polygon_to_cells(poly, 5)
    assert {h3.str_to_int(c) for c in centres} <= set(cells)
    assert cells == sorted(set(cells))


def test_line_follows_the_grid_path_between_vertices() -> None:
    a = h3.latlng_to_cell(30.0, -98.0, 5)
    b = h3.latlng_to_cell(30.0, -97.0, 5)
    path = {h3.str_to_int(c) for c in h3.grid_path_cells(a, b)}
    assert set(_cells(shapely.LineString([(-98.0, 30.0), (-97.0, 30.0)]))) == path


def test_null_and_empty_rows_and_flatten() -> None:
    wkbs = pa.array(
        [None, shapely.to_wkb(shapely.Point()), shapely.to_wkb(shapely.Point(0, 0))], pa.binary()
    )
    rows = polyfill_wkb(wkbs, 5)
    assert rows[0].as_py() is None
    assert rows[1].as_py() == []
    assert len(rows[2].as_py()) == 1
    assert polyfill_wkb(wkbs, 5, flatten=True).to_pylist() == rows[2].as_py()
