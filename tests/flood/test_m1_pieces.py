"""M1: the grid of pieces crc-sdk reads the country in (offline)."""

from __future__ import annotations

import shapely
from shapely.geometry import Polygon, box

from flood_lab.mozambique import pieces


def test_the_pieces_cover_the_boundary_and_are_aligned() -> None:
    shape = Polygon([(30.2, -26.9), (35.1, -26.6), (40.8, -10.5), (32.3, -11.0), (30.2, -26.9)])
    found = pieces.grid(shape)
    union = shapely.union_all([box(*b) for b in found])
    assert union.covers(shape)
    for west, south, east, north in found:
        assert east - west == north - south == pieces.STEP
        assert (west / pieces.STEP).is_integer() and (south / pieces.STEP).is_integer()
        assert shapely.intersection(box(west, south, east, north), shape).area > 0
    assert len(found) == len(set(found))
    norths = [b[3] for b in found]
    assert norths == sorted(norths, reverse=True)


def test_a_box_that_only_touches_is_left_out() -> None:
    assert pieces.grid(box(0, 0, 1, 1)) == [(0, 0.5, 0.5, 1), (0.5, 0.5, 1, 1), (0, 0, 0.5, 0.5),
                                             (0.5, 0, 1, 0.5)]  # fmt: skip


def test_sample_is_seeded_and_label() -> None:
    found = pieces.grid(box(30, -27, 41, -10))
    first = pieces.sample(found, 10, seed=1)
    assert first == pieces.sample(found, 10, seed=1) and len(first) == 10
    assert first != pieces.sample(found, 10, seed=2)
    assert pieces.sample(found[:3], 10, seed=1) == found[:3]
    assert pieces.label((32.5, -24.5, 33.0, -24.0)) == "E32.50_S24.50"


def test_run_pieces_stops_at_the_limits(monkeypatch, tmp_path) -> None:  # noqa: ANN001
    from flood_lab.sources import jrc_mozambique as crc

    def fake(bounds, out, *, publisher=None, reuse=True):  # noqa: ANN001, ANN202
        big = bounds[0] >= 4
        return {"bounds": list(bounds), "error": "", "rows": 1, "seconds": 60.0,
                "peak_mb": 9000.0 if big else 100.0}  # fmt: skip

    monkeypatch.setattr(crc, "run_piece", fake)
    chosen = [(float(i), 0.0, i + 0.5, 0.5) for i in range(5)]
    slow = crc.run_pieces(chosen[:4], tmp_path, total_pieces=200)
    assert slow["read"] == 3 and "extrapolated 200.0 min" in slow["stopped"]
    assert slow["extrapolated_minutes"] == 200.0
    fast = crc.run_pieces(chosen[:2], tmp_path, total_pieces=10)
    assert fast["stopped"] == "" and fast["extrapolated_minutes"] == 10.0
    heavy = crc.run_pieces(chosen, tmp_path, total_pieces=3)
    assert heavy["read"] == 5 and "peaked at 9000.0 MB" in heavy["stopped"]
