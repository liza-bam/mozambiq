"""Data of the Mozambique river flood page (site/mozambique/): JRC flood depth as map images.

    uv run --extra flood python -m flood_lab.page_mozambique

Reads the publisher's JRC tiles held in the cache (``data/cache/flood/mozambique/jrc/``, the three
tiles that meet the country, seven return periods and the permanent-water masks), COD-AB's ADM0
and ADM1 (``flood_lab.mozambique.boundary``, cached copy) and the stage M1 record
``site/flood/tests/records/m1.json``; writes under ``site/mozambique/data/``:

- ``country_rp<T>.png``: flood depth over the whole country at about 1 km, one per return period;
- ``chokwe_rp<T>.png``: flood depth at full resolution (3 arc-seconds, about 90 m) over the box
  ``CHOKWE`` (Chókwè and Guijá);
- ``country_water.png``, ``chokwe_water.png``: the publisher's permanent water bodies;
- ``country_frame_rp<T>.png``, ``country_frame_water.png``: the country images with every cell whose
  centre lies inside the Chókwè image cleared, shown around the 90 m images so the flood does not
  stop at the box edge;
- ``provinces.geojson``: the 11 provinces' outlines, simplified for display, and a label point each;
- ``layers.json``: the page's manifest of sources and layers (not ``site/layers.json``);
- ``story_hero_country_rp<T>.png``: the country images again, one per return period, in the
  dark-background classes ``--c1-dark`` to ``--c4-dark`` (the story's title card only, which
  cycles through them; ``story_hero`` names the default period's);
- ``social_map.png``, ``social_story.png``: the 1200 x 630 social images of the map page and the
  story (``og:image``), drawn from the images above (step 14);
- ``meta.json``: every number the page states, the disclaimer, the limitations and a reference
  value the tests and the smoke test reproduce through the page.

It also reads the stage M2 record ``site/flood/tests/records/m2.json`` (exposure), the facts file
``src/flood_lab/facts/cbs-netherlands-area.toml`` (the comparison area) and the source of
``flood_lab.sources.jrc_mozambique`` (the crc-sdk call shown on the page).

Transformation statement:

1. Mosaic. The tiles share one grid of 3 arc-seconds (checked: same pixel size, edges meet), so a
   pixel has one global column and row. A pixel with no tile, nodata or a non-finite value has no
   depth (``jrc_maps.as_depths``). A pixel counts when its centre lies inside ADM0 (the M1 rule).
2. Country images: cells of ``CELL`` x ``CELL`` pixels (about 1 km), aligned to multiples of
   ``CELL`` from the grid's origin. A cell takes the largest depth of its pixels inside ADM0; a cell
   with no such pixel is transparent. Chókwè images: every pixel the box touches, one image pixel
   each.
3. Depth classes are the publisher's (README F02): under 1 m, 1 to under 3 m, 3 to under 10 m,
   10 m and over. Palette index 0 is transparent, 1 to 4 the classes, coloured ``--c1`` to ``--c4``
   read from ``site/shared/tokens.css``.
4. Permanent water: a mask pixel counts when its value is finite, not nodata and not 0 (the M1
   rule). A 1 km cell is drawn as water when at least ``WATER_SHARE`` of its pixels are mask pixels
   inside ADM0; at 90 m every such pixel is drawn. Colour ``--mute``.
5. Web Mercator rows. MapLibre stretches an image linearly between its corners in Web Mercator,
   so rows are written evenly spaced in Mercator y; each output row repeats the grid row its centre
   falls in, with enough rows that none is skipped. ``row_repeats`` in the manifest says how many
   output rows each grid row got; the corners are the grid's own edges.
6. Numbers: wet pixels inside ADM0 per return period, counted here, must equal the M1 record's
   ``reader_country.with_depth`` (else the build stops). Areas in km² sum the pixels' areas on a
   sphere of radius ``EARTH_RADIUS_KM``. The reference value is the number of wet 1 km cells at
   100 years.
7. Province outlines: ``shapely.coverage_simplify`` with tolerance ``SIMPLIFY_DEG`` (shared edges
   stay shared), coordinates rounded to ``DECIMALS``.
8. Dates per source: ``added`` is the day its first data file was first committed, ``updated``
   the day any of its data files last changed; today (UTC) when a file is new or differs from
   the last commit.
9. Land: ``land_km2`` is ``area_km2`` less ``area_in_permanent_water_km2`` (both rounded), per
   period. In the Chókwè box, ``chokwe_land_km2`` sums the areas of its wet pixels (centre inside
   ADM0) outside the permanent-water mask, with the pixel areas of step 6.
10. Comparison: ``reference_ratio`` is ``land_km2`` over the reference area's km², rounded to one
   decimal; the reference area is read from its facts file's ``land_area`` passage.
11. Exposure: the national rows of the M2 record (``tables.national_by_period``, variant
   ``EXPOSURE_VARIANT``), rounded to whole numbers. Infrastructure was not computed in M2.
12. The crc-sdk call: the statements of ``read_piece`` in ``flood_lab.sources.jrc_mozambique``
   from the ``select`` to the ``read``, as written there (dedented); ``matched_pixels`` is the
   M1 record's crc-sdk row count on check 0's box, which equals the reader's.
13. Satellite comparison: the M3 record's scores of the JRC map at its best-matching return period
   against EMSR857 delineation ``SATELLITE_PRODUCT`` (variant ``EXPOSURE_VARIANT``), rounded to
   three decimals; the outcome map is M3's figure (same 3 arc-second grid, rows checked), its
   hits, misses and false alarms kept and the rest made transparent, re-spaced to Mercator rows
   as in step 5.
14. Social images: ``SOCIAL_SIZE`` pixels on a token background (``--page`` for the map page,
   ``--hero-bg`` for the story), with panels of equal height (``SOCIAL_MARGIN`` above and below)
   side by side, centred, ``SOCIAL_GAP`` apart: for the map page the country and Chókwè images at
   the default period with their permanent water drawn over the depth (as on the map); for the
   story the dark title-card images at the shortest, default and longest return periods. Each
   panel is the image read back from its PNG and shrunk by taking the largest class index in each
   block of pixels that falls on one output pixel (deeper wins, as in step 2). No text is drawn:
   no font library is among the dependencies; the pages' ``og:title`` and ``og:description``
   carry the words.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import re
import struct
import subprocess
import textwrap
import time
import zlib
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from lab_common.io import write_text_atomic

from . import paths
from .facts import load as load_facts
from .mozambique import CHOKWE_EVENT_YEARS, jrc_files
from .mozambique import boundary as moz_boundary
from .reference.jrc_maps import PERIODS, Tiff, as_depths, depth_name

OUT = paths.ROOT / "site" / "mozambique" / "data"
TOKENS = paths.ROOT / "site" / "shared" / "tokens.css"
RECORD = paths.RECORDS / "m1.json"
M2_RECORD = paths.RECORDS / "m2.json"
M3_RECORD = paths.RECORDS / "m3.json"
#: stage M3's map of hits, misses and false alarms on the JRC grid (indices 1 to 5: outcome_map)
M3_OUTCOMES = paths.DOCS / "figures" / "m3" / "m3_outcomes_2216.png"
#: the FR-7 truth: EMSR857 delineation 2216 (18 Jan 2026)
SATELLITE_PRODUCT = "2216"
SATELLITE_IMAGE = "satellite_outcomes_2216.png"
#: M3's outcome indices shown on the page, with M3's colour tokens; 4 (permanent water) and 5 (dry,
#: both agree) stay transparent, as the page draws permanent water itself
OUTCOMES = (
    (1, "hit", "Flooded on the map and seen flooded by the satellite", "--c3"),
    (2, "miss", "Seen flooded by the satellite, dry on the map", "--report"),
    (3, "false_alarm", "Flooded on the map, seen dry by the satellite", "--c1"),
)
#: the M2 figures shown: the record's main table (MZ2, "National, by return period (all depths)");
#: the spurious-depth mask is not applied
EXPOSURE_VARIANT = "all_depths"
#: the familiar area beside the headline (work item G2)
REFERENCE_FACTS = paths.FACTS / "cbs-netherlands-area.toml"
REFERENCE_NAME = "the Netherlands' dry land"
REFERENCE_PAGE = "https://opendata.cbs.nl/statline/#/CBS/nl/dataset/70072ned/table"
#: the code that read check 0's box through crc-sdk in M1, and its function
CRC_CODE = paths.ROOT / "src" / "flood_lab" / "sources" / "jrc_mozambique.py"
CRC_FUNCTION = "read_piece"
TILES = ("ID152_S10_E30", "ID153_S20_E30", "ID163_S10_E40")
#: pixels of 3 arc-seconds per side of a country cell (about 1 km)
CELL = 11
#: Chókwè and Guijá (west, south, east, north)
CHOKWE = (32.5, -25.0, 33.5, -24.0)
#: the publisher's class edges in metres (README F02)
EDGES = (1.0, 3.0, 10.0)
CLASS_LABELS = ("under 1 m", "1 to 3 m", "3 to 10 m", "over 10 m")
CLASS_TOKENS = ("--c1", "--c2", "--c3", "--c4")
WATER_TOKEN = "--mute"
#: the same classes for a dark background: the story's title card image only
DARK_TOKENS = ("--c1-dark", "--c2-dark", "--c3-dark", "--c4-dark")
STORY_HERO_NAME = "story_hero_country_rp{period}.png"
STORY_HERO = STORY_HERO_NAME.format(period=100)  # the default period's, read by older pages
#: share of a country cell's pixels in the permanent-water mask for the cell to show as water
WATER_SHARE = 0.5
SIMPLIFY_DEG = 0.005
DECIMALS = 4
EARTH_RADIUS_KM = 6371.0088
#: rows of cells read at a time
STRIP_CELLS = 24
DEFAULT_PERIOD = 100
SOCIAL_SIZE = (1200, 630)
SOCIAL_MARGIN = 40
SOCIAL_GAP = 40
SOCIAL_FILES = {"map": "social_map.png", "story": "social_story.png"}
SOCIAL_BACKGROUND = {"map": "--page", "story": "--hero-bg"}
GITHUB = "https://github.com/shlyakh/crc-lab/blob/main"

DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
#: requirements §11, the ones that apply to this layer, in plain words
LIMITATIONS = (
    "The published maps assume no flood protection: dikes and levees are not in them.",
    "They cover rivers draining 500 km² or more; flooding from smaller streams and from rain "
    "falling on the spot is not shown.",
    "The JRC maps are built on the GloFAS v4.0 river-flow reanalysis; later stages of this study "
    "use v5.0, so their flows will differ from those behind this map.",
    "The JRC's README gives the licence as the Open Database License 1.0; its copyright "
    "statement gives CC BY 4.0. The two differ; both ask for credit.",
    "Country images show the deepest of about 120 pixels in each 1 km cell, so they "
    "overstate the wet area at that scale; the Chókwè and Guijá view shows every 90 m pixel.",
)


# ---------------------------------------------------------------------------- PNG
def _chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def png_indexed(index: np.ndarray, palette: Sequence[tuple[int, int, int, int]]) -> bytes:
    """An indexed PNG (bit depth 1, 2, 4 or 8, the smallest that holds the palette)."""
    if not 1 <= len(palette) <= 256:
        raise ValueError("palette of 1 to 256 colours")
    depth = next(d for d in (1, 2, 4, 8) if len(palette) <= 1 << d)
    height, width = index.shape
    data = index.astype(np.uint8)
    if depth < 8:
        per = 8 // depth
        pad = (-width) % per
        data = np.pad(data, ((0, 0), (0, pad)))
        groups = data.reshape(height, -1, per)
        shifts = np.array([8 - depth * (k + 1) for k in range(per)], dtype=np.uint8)
        data = np.bitwise_or.reduce(groups << shifts, axis=2).astype(np.uint8)
    rows = []
    previous = None
    for row in data:
        raw = row.tobytes()
        # filter 2 (Up) turns a repeated row into zeros; filter 0 otherwise
        rows.append(b"\x02" + bytes(len(raw)) if raw == previous else b"\x00" + raw)
        previous = raw
    header = struct.pack(">IIBBBBB", width, height, depth, 3, 0, 0, 0)
    plte = b"".join(bytes(c[:3]) for c in palette)
    trns = bytes(c[3] for c in palette)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"PLTE", plte)
        + _chunk(b"tRNS", trns)
        + _chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
        + _chunk(b"IEND", b"")
    )


def png_size(data: bytes) -> tuple[int, int]:
    """Width and height from a PNG's header."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return struct.unpack(">II", data[16:24])


def png_palette(data: bytes) -> list[tuple[int, int, int, int]]:
    """The palette of an indexed PNG with its alpha."""
    at, plte, trns = 8, b"", b""
    while at < len(data):
        (length,) = struct.unpack(">I", data[at : at + 4])
        kind = data[at + 4 : at + 8]
        body = data[at + 8 : at + 8 + length]
        if kind == b"PLTE":
            plte = body
        elif kind == b"tRNS":
            trns = body
        at += 12 + length
    n = len(plte) // 3
    return [
        (plte[3 * k], plte[3 * k + 1], plte[3 * k + 2], trns[k] if k < len(trns) else 255)
        for k in range(n)
    ]


def png_read(data: bytes) -> np.ndarray:
    """Palette indices of an indexed PNG this module wrote (filters None and Up only)."""
    width, height = png_size(data)
    depth = data[24]
    at, idat = 8, b""
    while at < len(data):
        (length,) = struct.unpack(">I", data[at : at + 4])
        if data[at + 4 : at + 8] == b"IDAT":
            idat += data[at + 8 : at + 8 + length]
        at += 12 + length
    raw = np.frombuffer(zlib.decompress(idat), dtype=np.uint8)
    stride = (width * depth + 7) // 8
    rows = raw.reshape(height, stride + 1)
    out = np.empty((height, stride), dtype=np.uint8)
    for i in range(height):
        kind = rows[i, 0]
        if kind == 0:
            out[i] = rows[i, 1:]
        elif kind == 2:
            out[i] = rows[i, 1:] + (out[i - 1] if i else 0)
        else:
            raise ValueError(f"PNG filter {kind} is not one this module writes")
    bits = np.unpackbits(out, axis=1)[:, : width * depth].reshape(height, width, depth)
    weights = (1 << np.arange(depth - 1, -1, -1)).astype(np.uint8)
    return (bits * weights).sum(axis=2).astype(np.uint8)


# ---------------------------------------------------------------------------- tokens
def token_colours(text: str, names: Iterable[str]) -> dict[str, str]:
    out = {}
    for name in names:
        found = re.search(rf"{re.escape(name)}\s*:\s*(#[0-9a-fA-F]{{6}})\b", text)
        if not found:
            raise ValueError(f"token {name} not found in tokens.css")
        out[name] = found.group(1).lower()
    return out


def rgb(hex_colour: str) -> tuple[int, int, int]:
    return tuple(int(hex_colour[k : k + 2], 16) for k in (1, 3, 5))  # type: ignore[return-value]


# ---------------------------------------------------------------------------- classes, rows
def classify(depth: np.ndarray) -> np.ndarray:
    """Palette index per depth: 0 no depth (NaN), 1 to 4 the publisher's classes."""
    out = np.zeros(depth.shape, dtype=np.uint8)
    wet = ~np.isnan(depth)
    d = np.where(wet, depth, 0.0)
    out[wet] = 1 + sum((d[wet] >= e).astype(np.uint8) for e in EDGES)
    return out


def mercator_y(lat: float | np.ndarray) -> Any:
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def row_repeats(north: float, row_deg: float, rows: int) -> list[int]:
    """How many output rows each grid row gets so that output rows are evenly spaced in Web
    Mercator y and none is skipped (statement step 5)."""
    south = north - rows * row_deg
    near_equator = min(abs(north), abs(south)) if north * south > 0 else 0.0
    step = math.radians(row_deg) / math.cos(math.radians(near_equator))
    y_n, y_s = float(mercator_y(north)), float(mercator_y(south))
    count = math.ceil((y_n - y_s) / step)
    centres = y_n - (np.arange(count) + 0.5) * (y_n - y_s) / count
    lat = np.degrees(2 * np.arctan(np.exp(centres)) - np.pi / 2)
    source = np.clip(np.floor((north - lat) / row_deg).astype(int), 0, rows - 1)
    repeats = np.bincount(source, minlength=rows)
    if (repeats == 0).any() or (repeats > 9).any():
        raise ValueError("a grid row got no output row, or more than 9")
    return [int(r) for r in repeats]


def expand_rows(grid: np.ndarray, repeats: Sequence[int]) -> np.ndarray:
    return np.repeat(grid, repeats, axis=0)


# ---------------------------------------------------------------------------- the mosaic
class Mosaic:
    """The tiles' common grid: global column and row of every pixel (statement step 1)."""

    def __init__(self, root: Path, tiles: Sequence[str] = TILES) -> None:
        self.depth: dict[str, list[Tiff]] = {}
        self.water: dict[str, Tiff] = {}
        for tile in tiles:
            self.depth[tile] = [Tiff(root / depth_name(tile, p)) for p in PERIODS]
            self.water[tile] = Tiff(root / "Permanent_WaterBodies" / f"{tile}_permanent_water.tif")
        first = self.depth[tiles[0]][0]
        self.dx, self.dy = first.dx, first.dy
        self.left = min(s[0].left for s in self.depth.values())
        self.top = max(s[0].top for s in self.depth.values())
        self.offset: dict[str, tuple[int, int]] = {}
        for tile, stack in self.depth.items():
            for t in [*stack, self.water[tile]]:
                if not (math.isclose(t.dx, self.dx, abs_tol=1e-12) and t.same_grid(stack[0])):
                    raise ValueError(f"{t.path.name}: not on the common grid")
            col = (stack[0].left - self.left) / self.dx
            row = (self.top - stack[0].top) / self.dy
            if abs(col - round(col)) > 1e-3 or abs(row - round(row)) > 1e-3:
                raise ValueError(f"{tile}: edges do not fall on the common grid")
            self.offset[tile] = (round(col), round(row))

    def close(self) -> None:
        for stack in self.depth.values():
            for t in stack:
                t.close()
        for t in self.water.values():
            t.close()

    def col(self, lon: float) -> float:
        return (lon - self.left) / self.dx

    def row(self, lat: float) -> float:
        return (self.top - lat) / self.dy

    def read(self, c0: int, r0: int, c1: int, r1: int) -> tuple[np.ndarray, np.ndarray]:
        """Depths (period, row, col; NaN without a depth) and the water mask of a window."""
        depths = np.full((len(PERIODS), r1 - r0, c1 - c0), np.nan, dtype=np.float32)
        water = np.zeros((r1 - r0, c1 - c0), dtype=bool)
        for tile, stack in self.depth.items():
            tc, tr = self.offset[tile]
            w = stack[0]
            a0, a1 = max(c0, tc), min(c1, tc + w.width)
            b0, b1 = max(r0, tr), min(r1, tr + w.height)
            if a0 >= a1 or b0 >= b1:
                continue
            window = (a0 - tc, b0 - tr, a1 - tc, b1 - tr)
            into = (slice(b0 - r0, b1 - r0), slice(a0 - c0, a1 - c0))
            for k, t in enumerate(stack):
                depths[(k, *into)] = as_depths(t.read(window), t.nodata)
            m = self.water[tile]
            raw = m.read(window)
            values = raw.astype(np.float64)
            inside = np.isfinite(values) & (values != 0)
            if m.nodata is not None:
                inside &= raw != np.asarray(m.nodata, dtype=raw.dtype)
            water[into] = inside
        return depths, water


def _inside(adm0: Any, mosaic: Mosaic, c0: int, r0: int, candidates: np.ndarray) -> np.ndarray:
    """Pixels of ``candidates`` (a boolean window) whose centre lies inside ADM0."""
    import shapely

    out = np.zeros(candidates.shape, dtype=bool)
    rows, cols = np.nonzero(candidates)
    if rows.size:
        x = mosaic.left + (cols + c0 + 0.5) * mosaic.dx
        y = mosaic.top - (rows + r0 + 0.5) * mosaic.dy
        out[rows, cols] = shapely.contains_xy(adm0, x, y)
    return out


def _row_areas(mosaic: Mosaic, r0: int, r1: int) -> np.ndarray:
    """Area in km² of one pixel in each row (sphere of radius EARTH_RADIUS_KM)."""
    top = mosaic.top - np.arange(r0, r1) * mosaic.dy
    bottom = top - mosaic.dy
    s = np.abs(np.sin(np.radians(top)) - np.sin(np.radians(bottom)))
    return EARTH_RADIUS_KM**2 * math.radians(mosaic.dx) * s


def country_grid(mosaic: Mosaic, adm0: Any) -> dict[str, Any]:
    """1 km class grids per period, the water grid and the counts (statement steps 1 to 4, 6)."""
    import shapely

    shapely.prepare(adm0)
    west, south, east, north = adm0.bounds
    k0 = math.floor(mosaic.col(west) / CELL)
    k1 = math.ceil(mosaic.col(east) / CELL)
    j0 = math.floor(mosaic.row(north) / CELL)
    j1 = math.ceil(mosaic.row(south) / CELL)
    rows, cols = j1 - j0, k1 - k0
    classes = np.zeros((len(PERIODS), rows, cols), dtype=np.uint8)
    water_cells = np.zeros((rows, cols), dtype=bool)
    wet_pixels = np.zeros(len(PERIODS), dtype=np.int64)
    area = np.zeros(len(PERIODS))
    area_water = np.zeros(len(PERIODS))
    water_area = 0.0
    c0, c1 = k0 * CELL, k1 * CELL
    for j in range(j0, j1, STRIP_CELLS):
        jn = min(j1, j + STRIP_CELLS)
        r0, r1 = j * CELL, jn * CELL
        depths, water = mosaic.read(c0, r0, c1, r1)
        wet_any = ~np.isnan(depths).all(axis=0)
        inside = _inside(adm0, mosaic, c0, r0, wet_any | water)
        water &= inside
        row_km2 = _row_areas(mosaic, r0, r1)[:, None]
        water_area += float((water * row_km2).sum())
        shape = (jn - j, CELL, cols, CELL)
        for k in range(len(PERIODS)):
            d = np.where(inside, depths[k], np.nan)
            wet = ~np.isnan(d)
            wet_pixels[k] += int(wet.sum())
            area[k] += float((wet * row_km2).sum())
            area_water[k] += float(((wet & water) * row_km2).sum())
            biggest = np.where(wet, d, -1.0).reshape(shape).max(axis=(1, 3))
            classes[k, j - j0 : jn - j0] = classify(np.where(biggest < 0, np.nan, biggest))
        share = water.reshape(shape).sum(axis=(1, 3)) / (CELL * CELL)
        water_cells[j - j0 : jn - j0] = share >= WATER_SHARE
        del depths, water, inside
    north_edge = mosaic.top - j0 * CELL * mosaic.dy
    west_edge = mosaic.left + k0 * CELL * mosaic.dx
    return {
        "classes": classes,
        "water": water_cells,
        "wet_pixels": wet_pixels,
        "area_km2": area,
        "area_in_water_km2": area_water,
        "water_km2": water_area,
        "bounds": (
            west_edge,
            north_edge - rows * CELL * mosaic.dy,
            west_edge + cols * CELL * mosaic.dx,
            north_edge,
        ),
        "row_deg": CELL * mosaic.dy,
    }


def box_grid(mosaic: Mosaic, adm0: Any, box: Sequence[float]) -> dict[str, Any]:
    """90 m class grids per period and the water grid of a box (every pixel the box touches)."""
    import shapely

    shapely.prepare(adm0)
    west, south, east, north = box
    edge = 1e-9
    c0, c1 = math.floor(mosaic.col(west) + edge), math.ceil(mosaic.col(east) - edge)
    r0, r1 = math.floor(mosaic.row(north) + edge), math.ceil(mosaic.row(south) - edge)
    depths, water = mosaic.read(c0, r0, c1, r1)
    inside = _inside(adm0, mosaic, c0, r0, ~np.isnan(depths).all(axis=0) | water)
    classes = np.stack([classify(np.where(inside, d, np.nan)) for d in depths])
    water &= inside
    row_km2 = _row_areas(mosaic, r0, r1)[:, None]
    return {
        "classes": classes,
        "water": water,
        "wet_pixels": classes.astype(bool).sum(axis=(1, 2)),
        "land_km2": [float((((k > 0) & ~water) * row_km2).sum()) for k in classes],
        "bounds": (
            mosaic.left + c0 * mosaic.dx,
            mosaic.top - r1 * mosaic.dy,
            mosaic.left + c1 * mosaic.dx,
            mosaic.top - r0 * mosaic.dy,
        ),
        "row_deg": mosaic.dy,
    }


# ---------------------------------------------------------------------------- provinces
def provinces(adm1: dict[str, Any]) -> dict[str, Any]:
    import shapely

    names = list(adm1)
    simple = shapely.coverage_simplify(list(adm1.values()), SIMPLIFY_DEG)
    simple = shapely.set_precision(simple, 10**-DECIMALS)
    features = []
    for name, shape in zip(names, simple, strict=True):
        features.append(
            {
                "type": "Feature",
                "properties": {"name": name, "kind": "outline"},
                "geometry": shape.__geo_interface__,
            }
        )
    for name, shape in adm1.items():
        p = shape.representative_point()
        features.append(
            {
                "type": "Feature",
                "properties": {"name": name, "kind": "label"},
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(p.x, DECIMALS), round(p.y, DECIMALS)],
                },
            }
        )
    vertices = int(sum(shapely.get_num_coordinates(simple)))
    return {"type": "FeatureCollection", "features": features}, vertices


# ---------------------------------------------------------------------------- dates
def _git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return done.stdout.strip() if done.returncode == 0 else ""


def git_dates(root: Path, files: Sequence[Path], today: str) -> dict[str, str]:
    """``added`` and ``updated`` of a source's data files (statement step 8)."""
    rel = [str(f.relative_to(root)) for f in files]
    added_days = _git(root, "log", "--diff-filter=A", "--format=%cs", "--", *rel).split()
    last = _git(root, "log", "-1", "--format=%cs", "--", *rel)
    changed = _git(root, "status", "--porcelain", "--untracked-files=all", "--", *rel)
    added = min(added_days) if added_days else today
    updated = today if (changed or not last) else max(last, added)
    return {"added": added, "updated": updated}


# ---------------------------------------------------------------------------- facts, call, exposure
def _shown(path: Path) -> str:
    return str(path.relative_to(paths.ROOT)) if path.is_relative_to(paths.ROOT) else path.name


def reference_area(path: Path = REFERENCE_FACTS) -> dict[str, Any]:
    """The comparison area from its facts file: km² from the ``land_area`` passage."""
    source = load_facts(path)
    fact = source.fact("land_area")
    if fact is None or fact.outcome != "confirmed":
        raise ValueError(f"{path.name}: no confirmed land_area fact")
    found = re.search(r'"Land_218":([0-9]+(?:\.[0-9]+)?)', fact.passage)
    if not found:
        raise ValueError(f"{path.name}: land_area passage names no Land_218 value")
    value = float(found.group(1))
    return {
        "name": REFERENCE_NAME,
        "km2": int(value) if value.is_integer() else value,
        "source_title": "CBS, Statistics Netherlands: Regionale kerncijfers Nederland, land, 2026",
        "source_url": REFERENCE_PAGE,
        "read_on": source.checked_on,
        "facts": _shown(path),
    }


def crc_call(path: Path = CRC_CODE, function: str = CRC_FUNCTION) -> dict[str, Any]:
    """The crc-sdk call as written in ``function``: from the statement that calls ``select``
    to the one that calls ``read``, dedented (statement step 12)."""
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == function)

    def calls(stmt: ast.stmt, attr: str) -> bool:
        return any(
            isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == attr
            for c in ast.walk(stmt)
        )

    statements = [s for s in ast.walk(node) if isinstance(s, ast.Assign)]
    first = next(s for s in statements if calls(s, "select"))
    last = next(s for s in statements if calls(s, "read") and s.lineno > first.lineno)
    lines = text.splitlines()[first.lineno - 1 : last.end_lineno]
    return {
        "call": textwrap.dedent("\n".join(lines)),
        "file": _shown(path),
        "function": function,
        "lines": [first.lineno, last.end_lineno],
    }


EXPOSURE_ITEMS = (
    ("people", "People", "people"),
    ("buildings", "Buildings", "buildings"),
    ("cropland", "Cropland (ha)", "cropland_ha"),
)


def exposure(m2: dict[str, Any]) -> dict[str, Any]:
    """National exposure per period from the M2 record (statement step 11)."""
    table = m2["tables"]["national_by_period"]
    flagged = m2["numbers"]["coverage"]["flagged"]
    items: list[dict[str, Any]] = [
        {
            "id": item_id,
            "label": label,
            "values": {str(p): round(table[str(p)][EXPOSURE_VARIANT][key]) for p in PERIODS},
            "path": f"tables.national_by_period.<rp>.{EXPOSURE_VARIANT}.{key}",
        }
        for item_id, label, key in EXPOSURE_ITEMS
    ]
    items.append(
        {
            "id": "infrastructure",
            "label": "Infrastructure",
            "status": "not computed",
            "note": "Not computed in stage M2: the infrastructure cross-check was cut.",
        }
    )
    caveats = [
        "Counts are per map pixel of about 90 m: everything in a pixel counts as in water when the "
        "map gives it a depth. Permanent lakes and rivers are left out.",
    ]
    if flagged:
        caveats.append(
            f"Buildings in {', '.join(flagged)} are undercounted: the building footprints used "
            "(Google Open Buildings v3) are largely missing there."
        )
    caveats.append(
        "Cropland is all cropland, rice not separated: no open map of rice fields was found."
    )
    return {
        "status": "done",
        "stage": m2["id"].upper(),
        "record": {"id": m2["id"], "file": "site/flood/tests/records/m2.json"},
        "report": f"{GITHUB}/docs/flood/reports/MZ2-exposure.md",
        "created_at": m2["created_at"],
        "variant": EXPOSURE_VARIANT,
        "spurious_depth_mask": "not applied (the M2 record gives counts with and without it)",
        "permanent_water": "excluded",
        "buildings_incomplete_in": list(flagged),
        "caveats": caveats,
        "items": items,
    }


# ---------------------------------------------------------------------------- the build
def _at(document: Any, path: str) -> Any:
    for part in path.split("."):
        document = document[part]
    return document


def satellite(m3: dict[str, Any]) -> dict[str, Any]:
    """The page's block on the M3 score against the satellite delineation (from the M3 record)."""
    s = m3["tables"]["scores"][SATELLITE_PRODUCT]
    best = s["best"][EXPOSURE_VARIANT]
    row = s["rows"][f"{EXPOSURE_VARIANT}/{best['period']}"]
    numbers = m3["numbers"]
    product = next(p for p in numbers["products"] if str(p["id"]) == SATELLITE_PRODUCT)
    fill = s["terrain_fill"]

    def r3(x: float) -> float:
        return round(float(x), 3)

    def span(v: dict[str, Any]) -> dict[str, float]:
        return {"low": r3(v["low"]), "high": r3(v["high"])}

    return {
        "record": {"id": m3["id"], "file": "site/flood/tests/records/m3.json"},
        "report": f"{GITHUB}/docs/flood/reports/MZ3-chokwe-score.md",
        "product": int(SATELLITE_PRODUCT),
        "service": "Copernicus Emergency Management Service, activation EMSR857",
        "product_url": product["url"],
        "acquired": s["acquired"],
        "sensors": list(s["sensors"]),
        "observed_km2": round(numbers["masks"][SATELLITE_PRODUCT]["observed_flooded_km2"]),
        "share_of_box": r3(numbers["aoi_against_box"][str(product["aoi"])]["share_of_box"]),
        "period": int(best["period"]),
        "scores": {k: r3(v) for k, v in row["scores"].items()},
        "intervals": {k: span(v) for k, v in row["intervals"].items()},
        "terrain_fill": {
            "csi": r3(fill["scores"]["csi"]),
            "interval": span(fill["intervals"]["csi"]),
        },
        "paired_csi_difference": {
            "value": r3(best["paired_against_terrain_fill"]["csi_difference"]),
            "interval": span(best["paired_against_terrain_fill"]["interval"]),
        },
    }


def frame_mask(
    bounds: Sequence[float], shape: tuple[int, int], inner: Sequence[float]
) -> np.ndarray:
    """Cells of a grid over ``bounds`` (west, south, east, north) with their centre in ``inner``."""
    west, south, east, north = bounds
    rows, cols = shape
    lon = west + (np.arange(cols) + 0.5) * (east - west) / cols
    lat = north - (np.arange(rows) + 0.5) * (north - south) / rows
    in_lon = (lon >= inner[0]) & (lon <= inner[2])
    in_lat = (lat >= inner[1]) & (lat <= inner[3])
    return in_lat[:, None] & in_lon[None, :]


def _image(index: np.ndarray, repeats: Sequence[int], palette: list[tuple[int, ...]]) -> bytes:
    return png_indexed(expand_rows(index, repeats), palette)  # type: ignore[arg-type]


def pool_max(index: np.ndarray, height: int, width: int) -> np.ndarray:
    """``index`` resized to ``height`` x ``width``: each output pixel takes the largest value of the
    block of input pixels that falls on it (step 14)."""
    h, w = index.shape
    rows = (np.arange(height) * h) // height
    cols = (np.arange(width) * w) // width
    return np.maximum.reduceat(np.maximum.reduceat(index, rows, axis=0), cols, axis=1)


def social_image(
    panels: Sequence[np.ndarray],
    palette: Sequence[tuple[int, int, int, int]],
    size: tuple[int, int] = SOCIAL_SIZE,
    margin: int = SOCIAL_MARGIN,
    gap: int = SOCIAL_GAP,
) -> bytes:
    """Panels of palette indices side by side on palette entry 0, as an indexed PNG (step 14)."""
    width, height = size
    tall = height - 2 * margin
    widths = [max(1, round(p.shape[1] * tall / p.shape[0])) for p in panels]
    total = sum(widths) + gap * (len(panels) - 1)
    if total > width - 2 * margin:
        raise ValueError(f"social image panels are {total} px wide, more than {width - 2 * margin}")
    canvas = np.zeros((height, width), dtype=np.uint8)
    x = (width - total) // 2
    for panel, w in zip(panels, widths, strict=True):
        canvas[margin : margin + tall, x : x + w] = pool_max(panel, tall, w)
        x += w + gap
    return png_indexed(canvas, palette)


def social_palettes(colours: dict[str, str]) -> dict[str, list[tuple[int, int, int, int]]]:
    """Palette of each social image: its background, then the classes its panels use."""
    return {
        "map": [(*rgb(colours[SOCIAL_BACKGROUND["map"]]), 255)]
        + [(*rgb(colours[t]), 255) for t in (*CLASS_TOKENS, WATER_TOKEN)],
        "story": [(*rgb(colours[SOCIAL_BACKGROUND["story"]]), 255)]
        + [(*rgb(colours[t]), 255) for t in DARK_TOKENS],
    }


def social_panels(data: Path) -> dict[str, list[np.ndarray]]:
    """The panels of each social image, read back from the page's images (step 14)."""
    water_index = 1 + len(CLASS_TOKENS)

    def with_water(depth: str, water: str) -> np.ndarray:
        d, w = png_read((data / depth).read_bytes()), png_read((data / water).read_bytes())
        return np.where(w > 0, water_index, d).astype(np.uint8)

    p = str(DEFAULT_PERIOD)
    story = [STORY_HERO_NAME.format(period=rp) for rp in (PERIODS[0], DEFAULT_PERIOD, PERIODS[-1])]
    return {
        "map": [
            with_water(f"country_rp{p}.png", "country_water.png"),
            with_water(f"chokwe_rp{p}.png", "chokwe_water.png"),
        ],
        "story": [png_read((data / name).read_bytes()) for name in story],
    }


def _corners(bounds: Sequence[float]) -> list[list[float]]:
    w, s, e, n = (round(v, 9) for v in bounds)
    return [[w, n], [e, n], [e, s], [w, s]]


def build(
    jrc_root: Path | None = None,
    record_path: Path = RECORD,
    out: Path = OUT,
    m2_path: Path = M2_RECORD,
    m3_path: Path = M3_RECORD,
    outcomes_path: Path = M3_OUTCOMES,
    tokens_path: Path = TOKENS,
    root: Path = paths.ROOT,
) -> dict[str, Any]:
    started = time.perf_counter()
    jrc_root = jrc_root or jrc_files.folder()
    record = json.loads(record_path.read_text(encoding="utf-8"))
    numbers = record["numbers"]
    if list(numbers["tiles_meeting_adm0"]) != list(TILES):
        raise ValueError(f"M1 names tiles {numbers['tiles_meeting_adm0']}, this page {TILES}")
    found = moz_boundary.load(live=False)
    m2 = json.loads(m2_path.read_text(encoding="utf-8"))
    m3 = json.loads(m3_path.read_text(encoding="utf-8"))
    colours = token_colours(
        tokens_path.read_text(encoding="utf-8"),
        [
            *CLASS_TOKENS,
            WATER_TOKEN,
            *DARK_TOKENS,
            *(t for *_, t in OUTCOMES),
            *SOCIAL_BACKGROUND.values(),
        ],
    )
    depth_palette = [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t in CLASS_TOKENS]
    water_palette = [(0, 0, 0, 0), (*rgb(colours[WATER_TOKEN]), 255)]
    dark_palette = [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t in DARK_TOKENS]

    mosaic = Mosaic(jrc_root)
    try:
        country = country_grid(mosaic, found.adm0)
        chokwe = box_grid(mosaic, found.adm0, CHOKWE)
    finally:
        mosaic.close()

    expected = numbers["reader_country"]["with_depth"]
    for k, p in enumerate(PERIODS):
        if int(country["wet_pixels"][k]) != int(expected[str(p)]):
            raise ValueError(
                f"RP{p}: {int(country['wet_pixels'][k])} wet pixels inside ADM0 here, "
                f"{expected[str(p)]} in the M1 record"
            )

    out.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}

    def put(name: str, data: bytes | str) -> None:
        path = out / name
        if isinstance(data, str):
            write_text_atomic(path, data)
            written[name] = len(data.encode("utf-8"))
        else:
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_bytes(data)
            tmp.replace(path)
            written[name] = len(data)

    views: dict[str, dict[str, Any]] = {}
    for view, grid in (("country", country), ("chokwe", chokwe)):
        repeats = row_repeats(grid["bounds"][3], grid["row_deg"], grid["classes"].shape[1])
        files = {}
        for k, p in enumerate(PERIODS):
            name = f"{view}_rp{p}.png"
            put(name, _image(grid["classes"][k], repeats, depth_palette))
            files[str(p)] = name
        put(f"{view}_water.png", _image(grid["water"].astype(np.uint8), repeats, water_palette))
        frame: dict[str, Any] = {}
        if view == "country":
            for k, p in enumerate(PERIODS):
                put(
                    STORY_HERO_NAME.format(period=p),
                    _image(grid["classes"][k], repeats, dark_palette),
                )
            cut = frame_mask(grid["bounds"], grid["water"].shape, chokwe["bounds"])
            frame = {"frame_files": {}, "frame_water": f"{view}_frame_water.png"}
            for k, p in enumerate(PERIODS):
                name = f"{view}_frame_rp{p}.png"
                put(name, _image(np.where(cut, 0, grid["classes"][k]), repeats, depth_palette))
                frame["frame_files"][str(p)] = name
            water = np.where(cut, 0, grid["water"].astype(np.uint8))
            put(frame["frame_water"], _image(water, repeats, water_palette))
        views[view] = {
            **frame,
            "files": files,
            "water": f"{view}_water.png",
            "bounds": [round(v, 9) for v in grid["bounds"]],
            "coordinates": _corners(grid["bounds"]),
            "grid": {
                "rows": int(grid["classes"].shape[1]),
                "cols": int(grid["classes"].shape[2]),
                "row_deg": grid["row_deg"],
                "pixels_per_cell": CELL if view == "country" else 1,
                # one digit per grid row: the output rows it got (1 or 2)
                "row_repeats": "".join(str(r) for r in repeats),
            },
        }

    geo, vertices = provinces(found.adm1)
    put("provinces.geojson", json.dumps(geo, separators=(",", ":"), ensure_ascii=False) + "\n")

    today = time.strftime("%Y-%m-%d", time.gmtime())
    jrc_files_written = [
        out / n for n in written if n.startswith(("country_", "chokwe_")) and n.endswith(".png")
    ]
    versions = numbers["versions"]
    bnd = numbers["boundary"]
    legend_depth = {
        "title": "Flood depth",
        "unit": "m",
        "edges": list(EDGES),
        "classes": [
            {"index": k + 1, "label": label, "token": token}
            for k, (label, token) in enumerate(zip(CLASS_LABELS, CLASS_TOKENS, strict=True))
        ],
        "source_note": "The publisher's own four classes (README F02).",
    }
    legend_water = {
        "title": "Permanent water",
        "classes": [{"index": 1, "label": "lakes, reservoirs, wide rivers", "token": WATER_TOKEN}],
    }
    sources = [
        {
            "id": "jrc-flood-maps",
            "title": "Global river flood hazard maps, version "
            + versions["readme_dataset_version"],
            "provider": "European Commission Joint Research Centre, Copernicus Emergency "
            "Management Service (GloFAS)",
            "short": "JRC flood maps",
            "licence": "Open Database License 1.0 (README); CC BY 4.0 (copyright statement)",
            "status": "draft",
            **git_dates(root, sorted(jrc_files_written), today),
            "caveats": list(LIMITATIONS[:4]),
            "origin": "crc-lab",
            "glofas_version": versions["glofas_version_from_r03"],
            "readme_updated": versions["readme_last_update"],
        },
        {
            "id": "cod-ab-moz",
            "title": "Mozambique administrative boundaries (COD-AB)",
            "provider": "OCHA, Humanitarian Data Exchange",
            "short": "COD-AB",
            "licence": bnd["licence"]["title"],
            "status": "draft",
            **git_dates(root, [out / "provinces.geojson"], today),
            "caveats": ["Outlines simplified for display (about 500 m)."],
            "origin": "crc-lab",
            "dataset_date": bnd["dataset_date"],
        },
    ]
    layers = []
    for view, label in (("country", "whole country, about 1 km"), ("chokwe", "Chókwè, 90 m")):
        v = views[view]
        layers.append(
            {
                "id": f"depth-{view}",
                "source_id": "jrc-flood-maps",
                "title": f"River flood depth ({label})",
                "group": "depth",
                "view": view,
                "kind": "image",
                "files": v["files"],
                **({"frame_files": v["frame_files"]} if "frame_files" in v else {}),
                "bounds": v["bounds"],
                "coordinates": v["coordinates"],
                "grid": v["grid"],
                "legend": legend_depth,
            }
        )
        layers.append(
            {
                "id": f"water-{view}",
                "source_id": "jrc-flood-maps",
                "title": f"Permanent water ({label})",
                "group": "water",
                "view": view,
                "kind": "image",
                "file": v["water"],
                **({"frame_file": v["frame_water"]} if "frame_water" in v else {}),
                "bounds": v["bounds"],
                "coordinates": v["coordinates"],
                "grid": v["grid"],
                "legend": legend_water,
            }
        )
    layers.append(
        {
            "id": "provinces",
            "source_id": "cod-ab-moz",
            "title": "Province outlines",
            "group": "provinces",
            "view": None,
            "kind": "geojson",
            "file": "provinces.geojson",
            "bounds": [round(v, DECIMALS) for v in found.adm0.bounds],
            "legend": None,
        }
    )
    manifest = {
        "page": "mozambique",
        "periods": list(PERIODS),
        "default_period": DEFAULT_PERIOD,
        "views": {
            "country": {"title": "Whole country", "bounds": views["country"]["bounds"]},
            "chokwe": {"title": "Chókwè and Guijá", "bounds": list(CHOKWE)},
        },
        "sources": sources,
        "layers": layers,
    }
    put("layers.json", json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")

    from_record = [
        {"name": f"wet_pixels_in_country_rp{p}", "path": f"numbers.reader_country.with_depth.{p}"}
        for p in PERIODS
    ] + [
        {"name": "wet_pixels_in_country_any", "path": "numbers.reader_country.wet"},
        {"name": "provinces", "path": "numbers.boundary.adm1_count"},
        {"name": "jrc_release", "path": "numbers.versions.readme_dataset_version"},
        {"name": "glofas_version", "path": "numbers.versions.glofas_version_from_r03"},
        {"name": "readme_licence", "path": "numbers.versions.readme_licence_a02"},
        {"name": "record_created_at", "path": "created_at"},
        {"name": "record_passed", "path": "passed"},
    ]
    for item in from_record:
        item["value"] = _at(record, item["path"])
    reference = reference_area()
    per_period: dict[str, dict[str, Any]] = {}
    for k, p in enumerate(PERIODS):
        area = round(float(country["area_km2"][k]))
        in_water = round(float(country["area_in_water_km2"][k]))
        per_period[str(p)] = {
            "wet_pixels": int(country["wet_pixels"][k]),
            "wet_cells_1km": int(np.count_nonzero(country["classes"][k])),
            "area_km2": area,
            "area_in_permanent_water_km2": in_water,
            "land_km2": area - in_water,
            "reference_ratio": round((area - in_water) / reference["km2"], 1),
            "chokwe_wet_pixels": int(chokwe["wet_pixels"][k]),
            "chokwe_land_km2": round(chokwe["land_km2"][k]),
        }
    reference["ratio_100"] = per_period[str(DEFAULT_PERIOD)]["reference_ratio"]
    test_box = record["tables"]["test_box"]
    if not (test_box["agree"] and test_box["rows_crc_sdk"] == test_box["deliverable_reader"]):
        raise ValueError("M1 record: crc-sdk and the reader differ on check 0's box")
    crc = {
        **crc_call(),
        "sdk_version": record["software"]["crc-sdk"],
        "matched_pixels": test_box["rows_crc_sdk"],
        "matched_path": "tables.test_box.rows_crc_sdk",
        "box": test_box["bounds"],
        "compared_with": "the lab's independent reader of the publisher's files",
        "checked_on": record["created_at"][:10],
    }
    # the M3 outcome map, re-spaced to Mercator rows like the other images (statement step 13)
    sat = satellite(m3)
    crop = m3["numbers"]["figure_crop"]
    sw, ss, se, sn = (float(v) for v in crop["bounds"])
    outcome = png_read(outcomes_path.read_bytes())
    rows_deg = (sn - ss) / outcome.shape[0]
    if not math.isclose(rows_deg, chokwe["row_deg"], rel_tol=1e-6):
        raise ValueError(
            f"M3 outcome rows are {rows_deg} degrees, the JRC grid {chokwe['row_deg']}"
        )
    shown = np.zeros_like(outcome)
    for index, *_ in OUTCOMES:
        shown[outcome == index] = index
    outcome_palette = [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for *_, t in OUTCOMES]
    put(SATELLITE_IMAGE, _image(shown, row_repeats(sn, rows_deg, shown.shape[0]), outcome_palette))
    sat["image"] = {
        "file": SATELLITE_IMAGE,
        "source": _shown(outcomes_path),
        "coordinates": _corners((sw, ss, se, sn)),
        "legend": [{"index": i, "id": k, "label": lab, "token": t} for i, k, lab, t in OUTCOMES],
    }

    # the social images, drawn from the images written above (step 14)
    panels, social_pal, social = social_panels(out), social_palettes(colours), {}
    for page, name in SOCIAL_FILES.items():
        put(name, social_image(panels[page], social_pal[page]))
        social[page] = {
            "file": name,
            "size": list(SOCIAL_SIZE),
            "background": SOCIAL_BACKGROUND[page],
        }

    meta = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "record": {"id": record["id"], "file": "site/flood/tests/records/m1.json"},
        "versions": {
            "jrc_maps": versions["readme_dataset_version"],
            "glofas": versions["glofas_version_from_r03"],
            "crc-sdk (M1)": record["software"]["crc-sdk"],
            "crc-framework (M1)": record["software"]["crc-framework"],
        },
        "disclaimer": DISCLAIMER,
        "limitations": list(LIMITATIONS),
        "how_computed": f"{GITHUB}/docs/flood/reports/MZ1-jrc-hazard.md",
        "generator": f"{GITHUB}/src/flood_lab/page_mozambique.py",
        "from_record": from_record,
        "computed": {
            "periods": per_period,
            "permanent_water_km2": round(country["water_km2"]),
            "how": {
                "wet_pixels": "pixels with a depth whose centre is inside ADM0; equals the "
                "M1 record (checked at build)",
                "wet_cells_1km": f"cells of {CELL} x {CELL} pixels with at least one such pixel",
                "area_km2": f"sum of those pixels' areas on a sphere of radius "
                f"{EARTH_RADIUS_KM} km",
                "area_in_permanent_water_km2": "the part of area_km2 in the publisher's "
                "permanent-water mask",
                "land_km2": "area_km2 less area_in_permanent_water_km2",
                "reference_ratio": "land_km2 over reference_area.km2, one decimal",
                "chokwe_wet_pixels": "wet pixels in the Chókwè box whose centre is inside ADM0",
                "chokwe_land_km2": "the areas of those pixels outside the permanent-water mask",
            },
        },
        "reference_area": reference,
        "crc": crc,
        "exposure": exposure(m2),
        "chokwe_events": list(CHOKWE_EVENT_YEARS),
        "story_hero": STORY_HERO_NAME.format(period=DEFAULT_PERIOD),
        "story_hero_files": {str(p): STORY_HERO_NAME.format(period=p) for p in PERIODS},
        "satellite": sat,
        "social": social,
        "parameters": {
            "cell_pixels": CELL,
            "chokwe_box": list(CHOKWE),
            "class_edges_m": list(EDGES),
            "water_share": WATER_SHARE,
            "simplify_deg": SIMPLIFY_DEG,
            "decimals": DECIMALS,
        },
        "provinces": {"vertices": vertices, "names": list(found.adm1)},
        "reference": {
            "name": f"wet_cells_1km_rp{DEFAULT_PERIOD}",
            "value": per_period[str(DEFAULT_PERIOD)]["wet_cells_1km"],
            "how": f"non-transparent cells of {views['country']['files'][str(DEFAULT_PERIOD)]}, "
            "one row per grid row (row_repeats)",
        },
        "bytes": dict(sorted(written.items())),
        "seconds": round(time.perf_counter() - started, 1),
    }
    put("meta.json", json.dumps(meta, indent=1, ensure_ascii=False) + "\n")

    keep = set(written)
    for p in out.iterdir():
        if p.is_file() and p.name not in keep:
            p.unlink()
    return meta


# ---------------------------------------------------------------------------- the site check
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def faults(data: Path = OUT, root: Path = paths.ROOT, tokens_path: Path | None = None) -> list[str]:
    """What ``check_site`` finds wrong with the committed page data (no cache needed)."""
    where = data.relative_to(root) if data.is_relative_to(root) else data
    manifest = json.loads((data / "layers.json").read_text(encoding="utf-8"))
    meta = json.loads((data / "meta.json").read_text(encoding="utf-8"))
    record = json.loads((root / meta["record"]["file"]).read_text(encoding="utf-8"))
    tokens = (tokens_path or root / "site" / "shared" / "tokens.css").read_text(encoding="utf-8")
    colours = token_colours(
        tokens, [*CLASS_TOKENS, WATER_TOKEN, *DARK_TOKENS, *SOCIAL_BACKGROUND.values()]
    )
    palettes = {
        "depth": [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t in CLASS_TOKENS],
        "water": [(0, 0, 0, 0), (*rgb(colours[WATER_TOKEN]), 255)],
        "dark": [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t in DARK_TOKENS],
    }
    found: list[str] = []
    named = {"layers.json", "meta.json"}
    source_ids = {s["id"] for s in manifest["sources"]}
    for s in manifest["sources"]:
        if not (DATE.match(s.get("added", "")) and DATE.match(s.get("updated", ""))):
            found.append(f"{where}/layers.json: source {s['id']} lacks ISO dates")
        elif s["added"] > s["updated"]:
            found.append(f"{where}/layers.json: source {s['id']} updated before it was added")
    for layer in manifest["layers"]:
        if layer["source_id"] not in source_ids:
            found.append(f"{where}/layers.json: layer {layer['id']} names no source")
        files = list(layer.get("files", {}).values()) or [layer["file"]]
        files += list(layer.get("frame_files", {}).values())
        files += [layer["frame_file"]] if "frame_file" in layer else []
        for name in files:
            named.add(name)
            path = data / name
            if not path.is_file():
                found.append(f"missing: {where}/{name}")
                continue
            if layer["kind"] != "image":
                continue
            png = path.read_bytes()
            grid = layer["grid"]
            size = (grid["cols"], sum(int(r) for r in grid["row_repeats"]))
            if png_size(png) != size or len(grid["row_repeats"]) != grid["rows"]:
                found.append(f"{where}/{name}: size {png_size(png)}, the manifest says {size}")
            if png_palette(png) != palettes[layer["group"]]:
                found.append(f"{where}/{name}: palette differs from site/shared/tokens.css")
    image = (meta.get("satellite") or {}).get("image")
    if image:
        named.add(image["file"])
        if not (data / image["file"]).is_file():
            found.append(f"missing: {where}/{image['file']}")
    # the story's title-card images: one per period in the dark tokens, each the size of its twin
    country = next(lay for lay in manifest["layers"] if lay["id"] == "depth-country")
    heroes = dict(meta.get("story_hero_files") or {})
    if meta.get("story_hero"):
        heroes.setdefault(str(DEFAULT_PERIOD), meta["story_hero"])
        if heroes[str(DEFAULT_PERIOD)] != meta["story_hero"]:
            found.append(f"{where}/meta.json: story_hero is not the default period's hero image")
    for period, hero in heroes.items():
        named.add(hero)
        path, twin = data / hero, data / country["files"].get(period, "")
        if not path.is_file():
            found.append(f"missing: {where}/{hero}")
            continue
        png = path.read_bytes()
        if not twin.is_file():
            found.append(f"{where}/{hero}: no country image for period {period}")
        elif png_size(png) != png_size(twin.read_bytes()):
            found.append(f"{where}/{hero}: size differs from {twin.name}")
        if png_palette(png) != palettes["dark"]:
            found.append(f"{where}/{hero}: palette differs from the dark tokens")
    # the social images: named in meta.json, 1200 x 630, palettes from the tokens
    social_pal = social_palettes(colours)
    for page, item in (meta.get("social") or {}).items():
        named.add(item["file"])
        path = data / item["file"]
        if not path.is_file():
            found.append(f"missing: {where}/{item['file']}")
            continue
        png = path.read_bytes()
        if png_size(png) != SOCIAL_SIZE:
            found.append(f"{where}/{item['file']}: size {png_size(png)}, not {SOCIAL_SIZE}")
        if page in social_pal and png_palette(png) != social_pal[page]:
            found.append(f"{where}/{item['file']}: palette differs from site/shared/tokens.css")
    present = {p.name for p in data.iterdir() if p.is_file()}
    found += [f"not in layers.json: {where}/{n}" for n in sorted(present - named)]
    for item in meta["from_record"]:
        if _at(record, item["path"]) != item["value"]:
            found.append(f"{where}/meta.json: {item['name']} differs from m1.json {item['path']}")
    ref = meta["reference"]
    depth = next(lay for lay in manifest["layers"] if lay["id"] == "depth-country")
    name = depth["files"][str(DEFAULT_PERIOD)]
    if (data / name).is_file():
        cells = png_read((data / name).read_bytes())
        first = np.cumsum([0] + [int(r) for r in depth["grid"]["row_repeats"]])[:-1]
        counted = int(np.count_nonzero(cells[first]))
        if counted != ref["value"]:
            found.append(f"{where}/{name}: {counted} wet cells, meta.json reference {ref['value']}")
    return found


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jrc", type=Path, default=None, help="the JRC cache folder")
    parser.add_argument("--out", type=Path, default=OUT)
    a = parser.parse_args(argv)
    held = jrc_files.Publisher(a.jrc or jrc_files.folder(), live=False)
    missing = [t for t in TILES if not held.has_tile(t)]
    if missing:
        print(
            "page_mozambique: skipped, JRC tiles not in the cache: "
            f"{', '.join(missing)} (run just flood-m1)"
        )
        return
    m = build(a.jrc, out=a.out)
    print(
        json.dumps(
            {
                "reference": m["reference"],
                "provinces": m["provinces"]["vertices"],
                "bytes": m["bytes"],
                "seconds": m["seconds"],
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
