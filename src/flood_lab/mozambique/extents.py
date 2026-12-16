"""Flood extents on one metric grid (Mozambique stage M6, FR-11 and FR-12).

Every extent is put on ``UtmGrid``: UTM zone 36 south (EPSG:32736), 30 m pixels, covering the
M5 domain. Each source keeps its own layer; nothing is merged (plan M6 step 6). For each layer two
masks are kept: ``flood`` (water the source maps as flood, permanent water not removed here) and
``valid`` (where the source looked: image footprint minus areas it could not analyse, clouds or
radar exclusions).

Source rules, as stated by each publisher:

- Landsat Collection 2 Level-2 (USGS): QA_PIXEL bits 0 fill, 1 dilated cloud, 2 cirrus (Landsat 8
  and 9 only), 3 cloud, 4 cloud shadow mark a pixel invalid; surface reflectance is
  ``DN * 0.0000275 - 0.2``. Water is MNDWI = (green - SWIR1) / (green + SWIR1) above a threshold
  (Xu 2006). This is a lab-made water map, not a published extent.
- GFM (Copernicus EMS Global Flood Monitoring): ``ensemble_flood_extent`` 1 flood, 0 no flood,
  255 no data; ``exclusion_mask`` 1 excluded (areas where the radar cannot see flooding).
- JRC Global Surface Water 1984-2021, ``transitions`` layer: classes 1 permanent, 2 new
  permanent, 7 seasonal to permanent are water that is permanent in the last year of the record;
  255 is no data (Data Users Guide v2021). They form the permanent-water mask.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

UTM = "EPSG:32736"
SR_SCALE = 2.75e-5
SR_OFFSET = -0.2
GSW_PERMANENT = (1, 2, 7)


@dataclass(frozen=True)
class UtmGrid:
    west: float
    north: float
    res: float
    width: int
    height: int
    crs: str = UTM

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return (
            self.west,
            self.north - self.height * self.res,
            self.west + self.width * self.res,
            self.north,
        )

    def transform(self) -> Any:
        from affine import Affine

        return Affine(self.res, 0.0, self.west, 0.0, -self.res, self.north)

    def window(self, bounds: tuple[float, float, float, float]) -> UtmGrid:
        """The block of this grid holding ``bounds`` (w, s, e, n), clipped to the grid."""
        w, s, e, n = bounds
        c0 = max(0, math.floor((w - self.west) / self.res))
        c1 = min(self.width, math.ceil((e - self.west) / self.res))
        r0 = max(0, math.floor((self.north - n) / self.res))
        r1 = min(self.height, math.ceil((self.north - s) / self.res))
        return UtmGrid(
            west=self.west + c0 * self.res,
            north=self.north - r0 * self.res,
            res=self.res,
            width=max(0, c1 - c0),
            height=max(0, r1 - r0),
            crs=self.crs,
        )

    def offset_in(self, parent: UtmGrid) -> tuple[int, int]:
        """Row and column of this block's north-west pixel in ``parent``."""
        return (
            round((parent.north - self.north) / self.res),
            round((self.west - parent.west) / self.res),
        )

    def profile(self, dtype: str, nodata: Any) -> dict[str, Any]:
        return {
            "driver": "GTiff",
            "height": self.height,
            "width": self.width,
            "count": 1,
            "dtype": dtype,
            "crs": self.crs,
            "transform": self.transform(),
            "nodata": nodata,
            "compress": "deflate",
            "tiled": True,
        }


def grid_for(bounds_lonlat: tuple[float, float, float, float], res: float = 30.0) -> UtmGrid:
    """The UTM grid, snapped to whole multiples of ``res``, covering lon/lat bounds."""
    from pyproj import Transformer

    w, s, e, n = bounds_lonlat
    t = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    xs, ys = t.transform([w, e, w, e], [s, s, n, n])
    x0 = math.floor(min(xs) / res) * res
    x1 = math.ceil(max(xs) / res) * res
    y0 = math.floor(min(ys) / res) * res
    y1 = math.ceil(max(ys) / res) * res
    return UtmGrid(
        west=x0, north=y1, res=res, width=int((x1 - x0) / res), height=int((y1 - y0) / res)
    )


def to_utm(geometry: Any) -> Any:
    import shapely
    from pyproj import Transformer

    t = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    return shapely.transform(geometry, lambda xy: np.column_stack(t.transform(xy[:, 0], xy[:, 1])))


def to_lonlat(geometry: Any) -> Any:
    import shapely
    from pyproj import Transformer

    t = Transformer.from_crs(UTM, "EPSG:4326", always_xy=True)
    return shapely.transform(geometry, lambda xy: np.column_stack(t.transform(xy[:, 0], xy[:, 1])))


def rasterize_utm(geometry: Any, grid: UtmGrid) -> np.ndarray:
    """Pixels whose centre lies in ``geometry`` (given in the grid's CRS), or in any geometry of
    a sequence (burnt one by one, without a union)."""
    from rasterio import features

    parts = list(geometry) if isinstance(geometry, (list, tuple, np.ndarray)) else [geometry]
    parts = [g for g in parts if g is not None and not g.is_empty]
    if not parts:
        return np.zeros((grid.height, grid.width), dtype=bool)
    return features.rasterize(
        [(g, 1) for g in parts],
        out_shape=(grid.height, grid.width),
        transform=grid.transform(),
        fill=0,
        all_touched=False,
        dtype="uint8",
    ).astype(bool)


def reproject_to(
    source: np.ndarray,
    src_transform: Any,
    src_crs: Any,
    grid: UtmGrid,
    *,
    nodata: float,
    resampling: str = "nearest",
    dtype: str | None = None,
) -> np.ndarray:
    from rasterio.warp import Resampling, reproject

    out = np.full((grid.height, grid.width), nodata, dtype=dtype or source.dtype)
    reproject(
        source,
        out,
        src_transform=src_transform,
        src_crs=src_crs,
        src_nodata=nodata,
        dst_transform=grid.transform(),
        dst_crs=grid.crs,
        dst_nodata=nodata,
        resampling=getattr(Resampling, resampling),
    )
    return out


def read_onto(
    path: str, grid: UtmGrid, *, nodata: float, resampling: str = "nearest"
) -> np.ndarray:
    """A raster file (any CRS) read onto ``grid``, reading only the source window it needs."""
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling

    with rasterio.open(path) as src:
        src_nodata = src.nodata if src.nodata is not None else nodata
        with WarpedVRT(
            src,
            crs=grid.crs,
            transform=grid.transform(),
            width=grid.width,
            height=grid.height,
            resampling=getattr(Resampling, resampling),
            src_nodata=src_nodata,
            nodata=nodata,
        ) as vrt:
            return vrt.read(1)


# ---------------------------------------------------------------------------- source rules
def qa_invalid(qa: np.ndarray, *, cirrus: bool) -> np.ndarray:
    bits = (1 << 0) | (1 << 1) | (1 << 3) | (1 << 4)
    if cirrus:
        bits |= 1 << 2
    return (qa.astype(np.uint32) & bits) != 0


def reflectance(dn: np.ndarray) -> np.ndarray:
    return dn.astype(np.float32) * SR_SCALE + SR_OFFSET


def landsat_water(
    green: np.ndarray, swir: np.ndarray, qa: np.ndarray, *, threshold: float, cirrus: bool
) -> tuple[np.ndarray, np.ndarray]:
    """(water, valid) from Collection 2 Level-2 bands (module docstring)."""
    valid = ~qa_invalid(qa, cirrus=cirrus) & (green > 0) & (swir > 0)
    g, s = reflectance(green), reflectance(swir)
    with np.errstate(divide="ignore", invalid="ignore"):
        mndwi = (g - s) / (g + s)
    water = valid & np.isfinite(mndwi) & (mndwi > threshold)
    return water, valid


def gfm_layers(flood: np.ndarray, exclusion: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    valid = (flood != 255) & (exclusion != 1) & (exclusion != 255)
    return valid & (flood == 1), valid


def gsw_permanent(transitions: np.ndarray) -> np.ndarray:
    return np.isin(transitions, GSW_PERMANENT)


def share(mask: np.ndarray, within: np.ndarray) -> float:
    n = int(within.sum())
    return float((mask & within).sum()) / n if n else 0.0


def coarsen(mask: np.ndarray, block: int) -> np.ndarray:
    """Block majority: a ``block`` x ``block`` cell is set when more than half its pixels are
    (edges padded with unset pixels)."""
    if block == 1:
        return mask
    h, w = mask.shape
    H, W = -(-h // block) * block, -(-w // block) * block
    pad = np.zeros((H, W), dtype=bool)
    pad[:h, :w] = mask
    counts = pad.reshape(H // block, block, W // block, block).sum(axis=(1, 3))
    return counts * 2 > block * block


def outline(
    mask: np.ndarray, grid: UtmGrid, *, tolerance_m: float, min_area_m2: float, block: int = 1
) -> Any:
    """Polygons of ``mask`` in the grid's CRS: traced on ``block`` x ``block`` majority cells,
    patches and holes under ``min_area_m2`` dropped, simplified. For display only."""
    import shapely
    from affine import Affine
    from rasterio import features

    m = coarsen(mask, block)
    if not m.any():
        return shapely.Polygon()
    transform = grid.transform() @ Affine.scale(block)
    kept = []
    for g, v in features.shapes(m.astype(np.uint8), mask=m, transform=transform, connectivity=4):
        if v != 1:
            continue
        poly = shapely.geometry.shape(g)
        if poly.area < min_area_m2:
            continue
        holes = [r for r in poly.interiors if shapely.Polygon(r).area >= min_area_m2]
        kept.append(shapely.Polygon(poly.exterior, holes))
    # polygons traced from one raster do not overlap: no union and no repair needed
    simple = [shapely.simplify(p, tolerance_m, preserve_topology=True) for p in kept]
    return shapely.MultiPolygon([p for p in simple if not p.is_empty and p.geom_type == "Polygon"])
