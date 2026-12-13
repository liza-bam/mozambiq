# ruff: noqa: E501
"""R.1: population mask for the radar-report pairs, after Kopp et al. (2024), on H3.

Kopp et al. (2024, AMT 17, §2.3; checked #3) keep 1 km cells with more than 100 inhabitants, dilate
them by a 3 km x 3 km window, and keep only contiguous areas of 200 km² or more: where people live
densely, hail that falls is likely to be reported, so radar-report pairs there say something about
the radar, not about who was around. Here:

* population: GHS-POP R2023A, epoch 2020, 1 km Mollweide grid (ESRI:54009), four tiles over the
  focus box (``data/cache/population/``, card ``population.card.json``);
* rule: > ``MIN_PEOPLE`` per 1 km cell [S], 3 x 3 cell dilation [S], 8-connected areas of at least
  ``min_area_km2`` [P] (200 km² in Switzerland; Texas towns are smaller and farther apart, so the
  default and its sensitivity are reported), and inside Texas only (reports outside Texas are not in
  the event table with times);
* H3: an H3 cell (resolution ``RES_MASK`` = 8, about 0.74 km²) is in the mask when its centre is;
  a pairing unit (``RES_UNIT`` = 6, about 36 km², see ``pairs.py``) is in the mask when at least
  half of its resolution-8 children are.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

MIN_PEOPLE = 100.0  # [S] Kopp et al. 2024 §2.3: "more than 100 inhabitants"
DILATE_CELLS = 3  # [S] 3 km x 3 km
MIN_AREA_KM2 = 200.0  # [P] Kopp's Swiss value, kept as the default for Texas; 50 as a sensitivity
RES_MASK = 8
RES_UNIT = 6
UNIT_SHARE = 0.5  # [P] share of a unit's r8 children that must be in the mask
TILES = ("R5_C9", "R5_C10", "R6_C9", "R6_C10")
FOLDER = "population/ghs-pop-e2020-r2023a-54009-1000"
SOURCE = {
    "name": "GHS-POP R2023A, epoch 2020, 1 km (Mollweide, ESRI:54009)",
    "publisher": "European Commission, Joint Research Centre (GHSL)",
    "doi": "10.2905/2FF68A52-5B5B-4A22-8F40-C41DA8332CFE",
    "citation": "Schiavina M., Freire S., Carioli A., MacManus K. (2023): GHS-POP R2023A - GHS population grid multitemporal (1975-2030). European Commission, Joint Research Centre (JRC)",
    "url": "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_1000/V1-0/tiles/",
    "licence": "CC BY 4.0",
}


@dataclass(frozen=True)
class Raster:
    values: np.ndarray  # people per 1 km cell
    transform: object  # rasterio Affine (Mollweide metres)


def read_tiles(cache: Path) -> Raster:
    import rasterio
    from rasterio.merge import merge

    paths = [
        cache / FOLDER / t / f"GHS_POP_E2020_GLOBE_R2023A_54009_1000_V1_0_{t}.tif" for t in TILES
    ]
    sources = [rasterio.open(p) for p in paths]
    try:
        mosaic, transform = merge(sources)
    finally:
        for s in sources:
            s.close()
    values = mosaic[0].astype(np.float64)
    values[values < 0] = 0.0  # nodata (-200) over sea and outside the tiles
    return Raster(values, transform)


def mask_raster(
    people: np.ndarray, min_area_km2: float, *, min_people: float = MIN_PEOPLE
) -> np.ndarray:
    """Kopp's rule on a 1 km grid: threshold, 3 x 3 dilation, drop areas below ``min_area_km2``."""
    from scipy import ndimage

    dense = people > min_people
    grown = ndimage.binary_dilation(dense, structure=np.ones((DILATE_CELLS, DILATE_CELLS), bool))
    labels, n = ndimage.label(grown, structure=np.ones((3, 3), bool))
    if n == 0:
        return grown
    sizes = np.bincount(labels.ravel(), minlength=n + 1)  # 1 km² per cell
    keep = sizes >= min_area_km2
    keep[0] = False
    return keep[labels]


def box_cells(box: tuple[float, float, float, float], res: int) -> np.ndarray:
    """H3 cells (int) whose centre lies in the lon/lat box."""
    import h3

    poly = h3.LatLngPoly([(box[1], box[0]), (box[1], box[2]), (box[3], box[2]), (box[3], box[0])])
    return np.array(
        sorted(h3.str_to_int(c) for c in h3.polygon_to_cells(poly, res)), dtype=np.uint64
    )


def cell_centres(cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    import h3

    ll = np.array([h3.cell_to_latlng(h3.int_to_str(int(c))) for c in cells])
    return ll[:, 0], ll[:, 1]


def sample(raster: Raster, mask: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Mask value at lon/lat points (Mollweide lookup)."""
    from pyproj import Transformer

    x, y = Transformer.from_crs(4326, "ESRI:54009", always_xy=True).transform(lon, lat)
    inv = ~raster.transform
    col, row = inv * (np.asarray(x), np.asarray(y))
    row, col = np.floor(row).astype(int), np.floor(col).astype(int)
    ok = (row >= 0) & (row < mask.shape[0]) & (col >= 0) & (col < mask.shape[1])
    out = np.zeros(len(lat), dtype=bool)
    out[ok] = mask[row[ok], col[ok]]
    return out


def people_at(raster: Raster, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    from pyproj import Transformer

    x, y = Transformer.from_crs(4326, "ESRI:54009", always_xy=True).transform(lon, lat)
    col, row = ~raster.transform * (np.asarray(x), np.asarray(y))
    row, col = np.floor(row).astype(int), np.floor(col).astype(int)
    ok = (row >= 0) & (row < raster.values.shape[0]) & (col >= 0) & (col < raster.values.shape[1])
    out = np.zeros(len(lat))
    out[ok] = raster.values[row[ok], col[ok]]
    return out


def in_texas(lat: np.ndarray, lon: np.ndarray, cache: Path) -> np.ndarray:
    import shapely

    from lab_common.texas import texas_boundary

    tx = texas_boundary(cache).geometry
    shapely.prepare(tx)
    return shapely.contains_xy(tx, lon, lat)


def units_in_mask(mask_cells: set[int], units: np.ndarray, share: float = UNIT_SHARE) -> np.ndarray:
    """Boolean per unit: at least ``share`` of its resolution-8 children are in ``mask_cells``."""
    import h3

    out = np.zeros(len(units), dtype=bool)
    for i, u in enumerate(units):
        kids = h3.cell_to_children(h3.int_to_str(int(u)), RES_MASK)
        inside = sum(1 for k in kids if h3.str_to_int(k) in mask_cells)
        out[i] = inside >= share * len(kids)
    return out


def build(
    cache: Path, box: tuple[float, float, float, float], min_area_km2: float = MIN_AREA_KM2
) -> dict[str, object]:
    """Mask cells at resolution 8 and pairing units at resolution 6 for the box, with areas."""
    import h3

    raster = read_tiles(cache)
    mask = mask_raster(raster.values, min_area_km2)
    cells = box_cells(box, RES_MASK)
    lat, lon = cell_centres(cells)
    tx = in_texas(lat, lon, cache)
    inside = sample(raster, mask, lat, lon) & tx
    mask_cells = {int(c) for c in cells[inside]}
    units = box_cells(box, RES_UNIT)
    ulat, ulon = cell_centres(units)
    unit_in = units_in_mask(mask_cells, units) & in_texas(ulat, ulon, cache)
    area8 = h3.average_hexagon_area(RES_MASK, "km^2")
    area6 = h3.average_hexagon_area(RES_UNIT, "km^2")
    return {
        "box": list(box),
        "min_area_km2": min_area_km2,
        "mask_cells_r8": sorted(mask_cells),
        "units_r6": [int(u) for u in units[unit_in]],
        "all_units_r6": [int(u) for u in units],
        "units_r6_texas": [
            int(u) for u, t in zip(units, in_texas(ulat, ulon, cache), strict=True) if t
        ],
        "area_mask_km2": round(len(mask_cells) * area8, 1),
        "area_units_km2": round(int(unit_in.sum()) * area6, 1),
        "area_box_texas_km2": round(int(tx.sum()) * area8, 1),
        "people_in_box_texas": float(
            people_at(raster, lat, lon)[tx].sum() * area8
        ),  # approx: r8 area x density per km²
    }


def write(doc: dict[str, object], path: Path) -> None:
    from lab_common.texas import write_json_atomic

    write_json_atomic(path, doc)


def fetch(cache: Path) -> list[str]:
    """Download and unpack the four GHS-POP tiles (about 3 MB each) once; return their SHA-256."""
    import hashlib
    import os
    import tempfile
    import urllib.request
    import zipfile

    folder = cache / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    digests = []
    for tile in TILES:
        target = folder / f"{tile}.zip"
        if not target.exists():
            fd, tmp = tempfile.mkstemp(dir=folder, suffix=".part")
            os.close(fd)
            urllib.request.urlretrieve(
                f"{SOURCE['url']}GHS_POP_E2020_GLOBE_R2023A_54009_1000_V1_0_{tile}.zip", tmp
            )
            os.replace(tmp, target)
        with zipfile.ZipFile(target) as z:
            z.extractall(folder / tile, members=[n for n in z.namelist() if n.endswith(".tif")])
        digests.append(f"{tile}.zip {hashlib.sha256(target.read_bytes()).hexdigest()}")
    return digests


if __name__ == "__main__":
    import sys

    from crc_lab.radar.daytime import FOCUS

    if "--fetch" in sys.argv:
        print("\n".join(fetch(Path("data/cache"))))
        raise SystemExit(0)
    for a in (MIN_AREA_KM2, 50.0):
        d = build(Path("data/cache"), FOCUS, a)
        print(
            json.dumps(
                {k: v for k, v in d.items() if not isinstance(v, list) or k == "box"}
                | {"units": len(d["units_r6"])}
            )
        )
