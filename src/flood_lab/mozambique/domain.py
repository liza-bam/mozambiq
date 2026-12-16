"""The model domain of Mozambique stage M5 (requirements section 7 "Domain"; FR-9).

Statement. The domain is the default of requirements section 7: the Limpopo from Combomune and
the Elefantes from the Massingir tailwater down to below Chókwè and Guijá. Xai-Xai is left out by
the owner's decision of 16 Dec 2026 (Q6 stays open, deferred to M8).

1. Named points with their sources (``POINTS``). Each is snapped to the nearest centreline node
   of its river (``snap``).
2. The centreline nodes kept are those from the upstream points down to the downstream end
   (``keep_between``).
3. Candidate pixels on the JRC 3 arc-second grid: those wet in the largest JRC map (1 in 500
   years) in a part that touches the centreline and no further than ``wet_reach_m`` from it
   (beyond, the map floods tributaries from their own flow, which the model does not carry),
   together with every pixel within ``buffer_m`` of the centreline; the union is grown by
   ``buffer_m``.
4. Each candidate pixel goes with its nearest centreline node (straight line), and only those
   whose node is kept stay (``segment_mask``): this cuts the corridor at right angles to the
   river at the end points without drawing a line by hand.
5. The largest connected part, holes filled, is the domain; its area is geodesic.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy import ndimage


@dataclass(frozen=True)
class Point:
    name: str
    lon: float
    lat: float
    role: str
    tag: str
    source: str


POINTS = (
    Point(
        "Combomune",
        32.46972222,
        -23.49833333,
        "upstream end, Limpopo",
        "S",
        "Wikidata Q5150937, coordinate of the settlement (the gauge site itself was not found "
        "in OSM or Wikidata)",
    ),
    Point(
        "Massingir Dam",
        32.1615,
        -23.9065,
        "upstream end, Elefantes (tailwater)",
        "S",
        "centre of EMSR857 AOI 12 'Massingir Dam' (32.138 to 32.185 E, 23.949 to 23.864 S), "
        "Copernicus EMS activation record",
    ),
    Point(
        "Macarretane barrage",
        32.885,
        -24.3965,
        "structure on the main stem",
        "S",
        "centre of EMSR857 AOI 11 'Barragem de Macarretane' (32.859 to 32.911 E, 24.420 to "
        "24.373 S)",
    ),
    Point(
        "Chókwè",
        33.0036810,
        -24.5249260,
        "town, right bank",
        "S",
        "OpenStreetMap node 2130849762 (place=town)",
    ),
    Point(
        "Guijá",
        33.0262,
        -24.5015,
        "village, left bank",
        "S",
        "OpenStreetMap node 561058033 (place=village, name 'Guija')",
    ),
)


def point(name: str) -> Point:
    return next(p for p in POINTS if p.name == name)


def snap(lon: float, lat: float, node_lon: np.ndarray, node_lat: np.ndarray) -> int:
    """Index of the node nearest a point (local equirectangular distance)."""
    k = np.cos(np.radians(lat))
    d2 = ((node_lon - lon) * k) ** 2 + (node_lat - lat) ** 2
    return int(np.argmin(d2))


def segment_mask(
    candidate: np.ndarray, node_rc: np.ndarray, keep: np.ndarray, sampling: tuple[float, float]
) -> np.ndarray:
    """Candidate pixels whose nearest node (straight line, ``sampling`` metres per row and
    column) is kept. ``node_rc`` holds (row, col) of each node; nodes off the grid are ignored."""
    h, w = candidate.shape
    seeds = np.zeros((h, w), dtype=np.int64)
    rr, cc = node_rc[:, 0].astype(int), node_rc[:, 1].astype(int)
    on = (rr >= 0) & (rr < h) & (cc >= 0) & (cc < w)
    # a pixel holding several nodes keeps the first; kept nodes are written last so they win
    order = np.argsort(keep.astype(int), kind="stable")
    for i in order:
        if on[i]:
            seeds[rr[i], cc[i]] = i + 1
    if not seeds.any():
        raise ValueError("no node on the grid")
    rows, cols = ndimage.distance_transform_edt(
        seeds == 0, sampling=sampling, return_distances=False, return_indices=True
    )
    nearest = seeds[rows, cols] - 1
    return candidate & keep[nearest]


def largest_part(mask: np.ndarray) -> np.ndarray:
    labels, n = ndimage.label(mask, structure=np.ones((3, 3), dtype=bool))
    if n == 0:
        return mask.copy()
    sizes = ndimage.sum(mask, labels, index=range(1, n + 1))
    return ndimage.binary_fill_holes(labels == (int(np.argmax(sizes)) + 1))


def disk(radius_px: float) -> np.ndarray:
    r = int(np.ceil(radius_px))
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    return (yy * yy + xx * xx) <= radius_px * radius_px


def polygon(mask: np.ndarray, transform: Any) -> Any:
    """The mask as one shapely polygon (the largest part) in the grid's coordinates."""
    import shapely
    from rasterio import features

    parts = [
        shapely.geometry.shape(g)
        for g, v in features.shapes(mask.astype(np.uint8), mask=mask, transform=transform)
        if v == 1
    ]
    if not parts:
        raise ValueError("empty mask")
    return max(parts, key=lambda p: p.area)


def geodesic_km2(geometry: Any) -> float:
    from pyproj import Geod

    area, _ = Geod(ellps="WGS84").geometry_area_perimeter(geometry)
    return abs(area) / 1e6


def bounds_of(geometry: Any, decimals: int = 4) -> list[float]:
    return [round(float(v), decimals) for v in geometry.bounds]


def keep_between(order: Sequence[int], start: int, end: int) -> list[int]:
    """Nodes of a path (indices in downstream order) from ``start`` to ``end`` inclusive."""
    i, j = list(order).index(start), list(order).index(end)
    if j < i:
        raise ValueError("the end lies upstream of the start")
    return list(order)[i : j + 1]
