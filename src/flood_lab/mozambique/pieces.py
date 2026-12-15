"""The grid of boxes ("pieces") a country is read in through crc-sdk (plan M1 step 2).

Boxes are aligned to whole multiples of ``step`` degrees, so the same piece has the same bounds in
every run; a box is kept when it shares area with the geometry. Rows run north to south, west to
east within a row.
"""

from __future__ import annotations

import math
import random
from collections.abc import Sequence
from typing import Any

Bounds = tuple[float, float, float, float]
#: plan M1 step 2: pieces of at most 1 million pixels with a depth; 0.5 deg is 600 x 600 pixels
STEP = 0.5


def grid(geometry: Any, step: float = STEP) -> list[Bounds]:
    """Aligned boxes of ``step`` degrees that share area with ``geometry`` (shapely, WGS84)."""
    import shapely
    from shapely.geometry import box

    west, south, east, north = geometry.bounds
    shapely.prepare(geometry)
    out = []
    top = math.ceil(north / step)
    for row in range(top, math.floor(south / step), -1):
        for col in range(math.floor(west / step), math.ceil(east / step)):
            bounds = (col * step, (row - 1) * step, (col + 1) * step, row * step)
            bounds = tuple(round(v, 9) for v in bounds)
            if shapely.intersection(box(*bounds), geometry).area > 0:
                out.append(bounds)
    return out


def sample(pieces: Sequence[Bounds], count: int, seed: int) -> list[Bounds]:
    """``count`` pieces drawn without replacement with a seeded generator, in grid order."""
    if count >= len(pieces):
        return list(pieces)
    chosen = set(random.Random(seed).sample(range(len(pieces)), count))
    return [p for i, p in enumerate(pieces) if i in chosen]


def label(bounds: Sequence[float]) -> str:
    """A file-safe name of a piece, e.g. ``E32.50_S24.50``: its west and south edges."""
    west, south = bounds[0], bounds[1]
    return f"{'E' if west >= 0 else 'W'}{abs(west):.2f}_{'S' if south < 0 else 'N'}{abs(south):.2f}"
