"""Stage M2's arithmetic: exposure on the JRC pixel grid, depth bands and the province tally.

Pure numpy and shapely/rasterio-free except ``rasterize_regions``; no network. The fetchers are in
``exposure_sources``, the check in ``flood_lab.checks.m2_exposure``.

Transformation statement (the cell rules; requirements FR-5):

1. Grid. The exposure grid is the JRC mosaic's own grid of 3 arc-seconds (about 90 m), cut to the
   1 km cells of the Mozambique page (``page_mozambique.CELL`` = 11 pixels a side, aligned to
   multiples of ``CELL`` from the mosaic's origin) that cover ADM0. A pixel has one row and column.
2. A point (a building centroid) belongs to the pixel that contains it: column
   ``floor((lon - west) / dx)``, row ``floor((north - lat) / dy)``. Points outside the grid are
   dropped (and counted).
3. A source raster (GHSL population, WorldCover land cover) gives each of its pixels to the JRC
   pixel that contains the source pixel's centre (rule 2 applied to the centre). Population adds its
   value; cropland adds the source pixel's area in hectares (sphere of radius ``EARTH_RADIUS_KM``)
   when its class is cropland. GHSL's 3 arc-second grid lies 0.002 pixel from JRC's, so the
   assignment is one to one; ten by ten WorldCover pixels fall in each JRC pixel.
4. A pixel is in a province when its centre lies inside the province (GDAL's rasterize rule, not
   all-touched), and in the country when its centre lies inside ADM0 (a separate rasterization, so
   the province sum and the national figure are computed independently).
5. A pixel is "in water" at return period T when the publisher gives a depth there (finite, not
   nodata; ``jrc_maps.as_depths``) and the pixel is not in the permanent-water mask. Its band is
   the half-open interval of ``BAND_EDGES`` the depth falls in: [0, 0.5), [0.5, 1), [1, 2),
   [2, inf) metres. Its whole exposure counts in that band: no share of a pixel is dry.
6. Masks: a mask pixel counts when its value is finite, not nodata and not 0 (the M1 rule).
   Every count is given twice: all depths, and with pixels in the spurious-depth mask left out.
7. 1 km cells add the pixels of their 11 x 11 block.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

EARTH_RADIUS_KM = 6371.0088
#: FR-5 depth bands, metres: [0, 0.5), [0.5, 1), [1, 2), [2, inf)
BAND_EDGES = (0.5, 1.0, 2.0)
BAND_LABELS = ("0-0.5 m", "0.5-1 m", "1-2 m", "over 2 m")
METRICS = ("people", "buildings", "cropland_ha")
VARIANTS = ("all_depths", "spurious_masked")


@dataclass(frozen=True)
class Grid:
    """A block of the JRC pixel grid: north-west corner, pixel size, rows and columns."""

    west: float
    north: float
    dx: float
    dy: float
    height: int
    width: int
    cell: int = 11

    @property
    def size(self) -> int:
        return self.height * self.width

    @property
    def cells(self) -> tuple[int, int]:
        return self.height // self.cell, self.width // self.cell

    def transform(self) -> Any:
        from affine import Affine

        return Affine(self.dx, 0.0, self.west, 0.0, -self.dy, self.north)

    def col_of(self, lon: np.ndarray | float) -> np.ndarray:
        return np.floor((np.asarray(lon, dtype=np.float64) - self.west) / self.dx).astype(np.int64)

    def row_of(self, lat: np.ndarray | float) -> np.ndarray:
        return np.floor((self.north - np.asarray(lat, dtype=np.float64)) / self.dy).astype(np.int64)

    def row_lat(self, rows: np.ndarray) -> np.ndarray:
        """Latitude of the centre of grid rows."""
        return self.north - (np.asarray(rows) + 0.5) * self.dy


def grid_for(mosaic: Any, bounds: Sequence[float], cell: int) -> tuple[Grid, int, int]:
    """The cell-aligned block of ``mosaic``'s grid covering ``bounds`` (w, s, e, n), and the
    mosaic column and row of its north-west pixel (the page's ``country_grid`` rule)."""
    west, south, east, north = bounds
    k0 = math.floor(mosaic.col(west) / cell)
    k1 = math.ceil(mosaic.col(east) / cell)
    j0 = math.floor(mosaic.row(north) / cell)
    j1 = math.ceil(mosaic.row(south) / cell)
    c0, r0 = k0 * cell, j0 * cell
    grid = Grid(
        west=mosaic.left + c0 * mosaic.dx,
        north=mosaic.top - r0 * mosaic.dy,
        dx=mosaic.dx,
        dy=mosaic.dy,
        height=(j1 - j0) * cell,
        width=(k1 - k0) * cell,
        cell=cell,
    )
    return grid, c0, r0


# ---------------------------------------------------------------------------- areas
def row_area_km2(north_edges: np.ndarray, dlat: float, dlon: float) -> np.ndarray:
    """Area of one pixel per row (degrees ``dlon`` wide, ``dlat`` high) on the sphere."""
    top = np.radians(np.asarray(north_edges, dtype=np.float64))
    bottom = np.radians(np.asarray(north_edges, dtype=np.float64) - dlat)
    return EARTH_RADIUS_KM**2 * math.radians(dlon) * np.abs(np.sin(top) - np.sin(bottom))


# ---------------------------------------------------------------------------- adding to the grid
def _add_rows(target: np.ndarray, grid: Grid, rows: np.ndarray, cols: np.ndarray,
              weights: np.ndarray | None) -> None:  # fmt: skip
    """Add ``weights`` (1 each when None) at (rows, cols), all inside the grid."""
    if rows.size == 0:
        return
    lo, hi = int(rows.min()), int(rows.max()) + 1
    flat = (rows - lo) * grid.width + cols
    summed = np.bincount(flat, weights=weights, minlength=(hi - lo) * grid.width)
    block = target[lo:hi].reshape(-1)
    block += summed.astype(target.dtype, copy=False)
    target[lo:hi] = block.reshape(hi - lo, grid.width)


def add_points(target: np.ndarray, grid: Grid, lon: np.ndarray, lat: np.ndarray,
               weights: np.ndarray | None = None) -> int:  # fmt: skip
    """Statement rule 2: add points to the pixels that contain them; returns how many fell
    outside the grid."""
    rows, cols = grid.row_of(lat), grid.col_of(lon)
    inside = (rows >= 0) & (rows < grid.height) & (cols >= 0) & (cols < grid.width)
    flat = rows[inside] * grid.width + cols[inside]
    w = 1 if weights is None else np.asarray(weights)[inside].astype(target.dtype)
    np.add.at(target.reshape(-1), flat, w)  # points may span the whole grid: no bincount
    return int((~inside).sum())


def add_raster(
    target: np.ndarray,
    grid: Grid,
    values: np.ndarray,
    left: float,
    top: float,
    dx: float,
    dy: float,
) -> float:
    """Statement rule 3: add a source strip (``values``, rows from the north edge ``top``) to the
    JRC pixel containing each source pixel's centre. Zero and NaN values add nothing. Returns the
    sum of the values that fell outside the grid."""
    h, w = values.shape
    lon = left + (np.arange(w) + 0.5) * dx
    lat = top - (np.arange(h) + 0.5) * dy
    cols = grid.col_of(lon)
    rows = grid.row_of(lat)
    take = np.isfinite(values) & (values != 0)
    r, c = np.nonzero(take)
    if r.size == 0:
        return 0.0
    v = values[r, c].astype(np.float64)
    gr, gc = rows[r], cols[c]
    inside = (gr >= 0) & (gr < grid.height) & (gc >= 0) & (gc < grid.width)
    _add_rows(target, grid, gr[inside], gc[inside], v[inside])
    return float(v[~inside].sum())


def class_hectares(classes: np.ndarray, wanted: Sequence[int], top: float, dx: float,
                   dy: float) -> np.ndarray:  # fmt: skip
    """Hectares of each source pixel whose class is in ``wanted`` (0 elsewhere), float32."""
    h = classes.shape[0]
    north_edges = top - np.arange(h) * dy
    ha = (row_area_km2(north_edges, dy, dx) * 100.0).astype(np.float32)
    hit = np.isin(classes, np.asarray(wanted, dtype=classes.dtype))
    return np.where(hit, ha[:, None], np.float32(0))


# ---------------------------------------------------------------------------- regions
def rasterize_regions(grid: Grid, shapes: Sequence[Any]) -> np.ndarray:
    """Statement rule 4: region number (1 based, in the order of ``shapes``; 0 none) per pixel."""
    from rasterio import features

    pairs = [(shape, k + 1) for k, shape in enumerate(shapes)]
    return features.rasterize(
        pairs,
        out_shape=(grid.height, grid.width),
        transform=grid.transform(),
        fill=0,
        all_touched=False,
        dtype="uint8",
    )


# ---------------------------------------------------------------------------- the tally
def bands(depth: np.ndarray) -> np.ndarray:
    """Band number 0 to 3 of each depth (statement rule 5); meaningless where depth is NaN."""
    return np.digitize(np.nan_to_num(depth, nan=0.0), BAND_EDGES, right=False).astype(np.int64)


class Tally:
    """Counts per region x return period x band x metric x variant, and totals per region.

    ``regions`` is the number of regions (provinces); slot 0 collects pixels outside every one.
    The national counts use the ADM0 raster (slot 1 of ``national``).
    """

    def __init__(self, regions: int, periods: Sequence[int], rice_depth_m: float) -> None:
        self.n = regions + 1
        self.periods = tuple(periods)
        self.rice_depth_m = rice_depth_m
        shape = (self.n, len(self.periods), len(BAND_LABELS), len(METRICS), len(VARIANTS))
        self.flooded = np.zeros(shape)
        self.national = np.zeros(shape[1:])
        self.totals = np.zeros((self.n, len(METRICS)))
        self.national_totals = np.zeros(len(METRICS))
        self.in_permanent_water = np.zeros((self.n, len(METRICS)))
        #: rice screen: rice (or cropland) hectares at depth >= rice_depth_m, region x period x var
        self.rice = np.zeros((self.n, len(self.periods), len(VARIANTS)))
        self.rice_total = np.zeros(self.n)
        self.wet_pixels_adm0 = np.zeros(len(self.periods), dtype=np.int64)

    def add(
        self,
        depths: np.ndarray,
        water: np.ndarray,
        spurious: np.ndarray,
        region: np.ndarray,
        adm0: np.ndarray,
        metrics: Sequence[np.ndarray],
        rice: np.ndarray,
    ) -> dict[str, np.ndarray]:
        """Add one strip; returns per-pixel exposure in water per period (all depths) for the
        1 km layer: ``{"people": (periods, h, w), ...}`` and ``rice`` likewise."""
        reg = region.astype(np.int64)
        inside = adm0.astype(bool)
        for m, values in enumerate(metrics):
            self.totals[:, m] += np.bincount(reg.ravel(), weights=values.ravel(), minlength=self.n)
            self.national_totals[m] += float(values[inside].sum())
            self.in_permanent_water[:, m] += np.bincount(
                reg[water], weights=values[water], minlength=self.n
            )
        self.rice_total += np.bincount(reg.ravel(), weights=rice.ravel(), minlength=self.n)
        out = {name: np.zeros((len(self.periods), *region.shape), np.float32) for name in METRICS}
        out["rice"] = np.zeros((len(self.periods), *region.shape), np.float32)
        kept = ~spurious  # the spurious-masked variant keeps these pixels
        for k in range(len(self.periods)):
            d = depths[k]
            wet = ~np.isnan(d)
            self.wet_pixels_adm0[k] += int((wet & inside).sum())
            in_water = wet & ~water
            band = bands(d)
            deep = in_water & (np.nan_to_num(d, nan=-1.0) >= self.rice_depth_m)
            for v, extra in enumerate((None, kept)):
                sel = in_water if extra is None else in_water & extra
                idx = reg[sel] * len(BAND_LABELS) + band[sel]
                nat_sel = sel & inside
                for m, values in enumerate(metrics):
                    counts = np.bincount(
                        idx, weights=values[sel], minlength=self.n * len(BAND_LABELS)
                    ).reshape(self.n, len(BAND_LABELS))
                    self.flooded[:, k, :, m, v] += counts
                    self.national[k, :, m, v] += np.bincount(
                        band[nat_sel], weights=values[nat_sel], minlength=len(BAND_LABELS)
                    )
                rsel = deep if extra is None else deep & extra
                self.rice[:, k, v] += np.bincount(reg[rsel], weights=rice[rsel], minlength=self.n)
            for m, name in enumerate(METRICS):
                out[name][k] = np.where(in_water, metrics[m], 0.0)
            out["rice"][k] = np.where(deep, rice, 0.0)
        return out


def to_cells(values: np.ndarray, cell: int) -> np.ndarray:
    """Sum of each ``cell`` x ``cell`` block of the last two axes."""
    *lead, h, w = values.shape
    return values.reshape(*lead, h // cell, cell, w // cell, cell).sum(axis=(-3, -1))


# ---------------------------------------------------------------------------- coverage, checks
def coverage_flags(buildings: dict[str, float], people: dict[str, float]) -> dict[str, Any]:
    """Footprints per person by province; flag those under half the median of the provinces."""
    ratio = {k: (buildings[k] / people[k] if people[k] > 0 else float("nan")) for k in people}
    finite = [v for v in ratio.values() if math.isfinite(v)]
    median = float(np.median(finite)) if finite else float("nan")
    flagged = sorted(k for k, v in ratio.items() if math.isfinite(v) and v < 0.5 * median)
    return {"per_person": ratio, "median": median, "limit": 0.5 * median, "flagged": flagged}


def relative_difference(a: float, b: float) -> float:
    """|a - b| / |b|; 0 when both are 0, inf when only b is."""
    if a == b:
        return 0.0
    return abs(a - b) / abs(b) if b else float("inf")
