"""JRC global river flood maps (GloFAS 2.1.2) read from the publisher's files: the M1 reader.

The independent side of Mozambique stage M1 (requirements FR-2, FR-3). It imports neither crc-sdk
nor rasterio or GDAL, which crc-sdk reads the same files with: the TIFF container is parsed with
``struct`` and its blocks inflated with ``zlib``, after the validated reader of the source
validation project (``data_source_check/reference/jrc_flood.py``), which ``flood_lab`` may not
import; the container code is copied, trimmed, not shared.

A tile's seven depth files are read together in strips one TIFF block high (256 rows at
12,000 columns, about 86 MB of float32 for seven files), so a whole tile is never held. Each pixel
is classified as the validated reader does for crc-sdk 1.1.0 and later:

- dry: no depth at any return period (crc-sdk gives it no row and does not count it skipped);
- one depth: a depth at exactly one return period (a sub-count; such a pixel is deliverable or
  decreasing by the next rule);
- decreasing: missing depths read as 0 m, the depths then fall somewhere as the return period
  rises; crc-sdk skips it (finding CRC-023-JRC);
- deliverable: a depth somewhere and none falling; crc-sdk gives it one row.

Only counts are kept, per tile and per scope: the whole tile, the pixels whose centre is inside a
boundary (tested for wet pixels only), and each of those inside and outside the publisher's
permanent-water and spurious-depth masks.
"""

from __future__ import annotations

import math
import re
import struct
import time
import zlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-GLOFAS/flood_hazard"
PERIODS = (10, 20, 50, 75, 100, 200, 500)
#: mask name -> the publisher's folder (the listing of 15 Dec 2026 names these two)
MASK_FOLDERS = {"permanent_water": "Permanent_WaterBodies", "spurious_depth": "Spurious_Depths"}
#: how many distinct mask values a summary keeps, so the encoding can be read off the record
MASK_VALUES_KEPT = 20
Bounds = tuple[float, float, float, float]


# ---------------------------------------------------------------------------- names and README
def depth_name(tile: str, period: int) -> str:
    return f"RP{period}/{tile}_RP{period}_depth.tif"


def version(readme: str) -> str:
    """The release the README states ("G01. Dataset version X"); empty when not stated."""
    found = re.search(r"^G01\.\s*Dataset version\s+([0-9][0-9.]*[0-9])", readme, re.MULTILINE)
    return found.group(1) if found else ""


def glofas_version(readme: str) -> str:
    """The GloFAS reanalysis the README's R03 names ("GloFAS v4.0 hydrological reanalysis")."""
    line = re.search(r"^R03\.[^\n]*$", readme, re.MULTILINE)
    if not line:
        return ""
    found = re.search(r"GloFAS\s+v?(\d+(?:\.\d+)*)", line.group(0))
    return found.group(1) if found else ""


def readme_line(readme: str, key: str) -> str:
    found = re.search(rf"^{key}\.[^:]*:\s*(.*)$", readme, re.MULTILINE)
    return found.group(1).strip() if found else ""


def periods_listed(listing: Mapping[str, Any]) -> list[int]:
    """Return periods with a folder in the publisher's stored directory page."""
    return sorted(
        int(name[2:]) for name in listing.get("folders", {}) if re.fullmatch(r"RP\d+", name)
    )


def mask_names(rows: Sequence[Mapping[str, str]], tile: str) -> list[str]:
    """The files of a mask folder's listing that belong to ``tile``."""
    return sorted(
        row["name"]
        for row in rows
        if row["name"].startswith(f"{tile}_") and row["name"].lower().endswith(".tif")
    )


# ---------------------------------------------------------------------------- tile index
def _ring_bounds(feature: Mapping[str, Any]) -> Bounds:
    ring = feature["geometry"]["coordinates"][0]
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def tile_id(feature: Mapping[str, Any]) -> str:
    properties = feature["properties"]
    return f"ID{properties['id']}_{properties['name']}"


def tile_extents(index: Mapping[str, Any]) -> dict[str, Bounds]:
    return {tile_id(f): _ring_bounds(f) for f in index["features"]}


def tiles_meeting(index: Mapping[str, Any], geometry: Any) -> list[str]:
    """Tiles whose extent shares area with a shapely geometry (or a box ``(w, s, e, n)``)."""
    import shapely
    from shapely.geometry import box

    if isinstance(geometry, tuple | list):
        geometry = box(*geometry)
    out = []
    for name, extent in tile_extents(index).items():
        if shapely.intersection(box(*extent), geometry).area > 0:
            out.append(name)
    return sorted(out)


def coverage(index: Mapping[str, Any], tiles: Sequence[str], geometry: Any) -> dict[str, float]:
    """Area of ``geometry`` (square degrees) and the part of it outside the named tiles."""
    import shapely
    from shapely.geometry import box

    extents = tile_extents(index)
    union = shapely.union_all([box(*extents[t]) for t in tiles if t in extents])
    outside = shapely.difference(geometry, union).area if not union.is_empty else geometry.area
    area = float(geometry.area)
    return {
        "area_sq_deg": area,
        "outside_sq_deg": float(outside),
        "outside_fraction": float(outside / area) if area else 0.0,
    }


# ---------------------------------------------------------------------------- the TIFF container
_TYPES = {1: "B", 2: "c", 3: "H", 4: "I", 5: "II", 6: "b", 7: "B", 8: "h", 9: "i", 10: "ii",
          11: "f", 12: "d", 16: "Q", 17: "q", 18: "Q"}  # fmt: skip
_TAGS = {256: "width", 257: "height", 258: "bits", 259: "compression", 273: "strip_offsets",
         277: "samples", 278: "rows_per_strip", 279: "strip_counts", 317: "predictor",
         322: "tile_width", 323: "tile_height", 324: "tile_offsets", 325: "tile_counts",
         339: "sample_format", 33550: "pixel_scale", 33922: "tiepoint",
         42113: "nodata"}  # fmt: skip


class TiffError(ValueError):
    """The file is not a TIFF this reader understands; nothing is guessed."""


class Tiff:
    """One single-band GeoTIFF: classic or BigTIFF, tiles or strips, deflate or plain."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._file = path.open("rb")
        try:
            self._open()
        except Exception:
            self._file.close()
            raise

    def _open(self) -> None:
        head = self._file.read(16)
        if head[:2] not in (b"II", b"MM"):
            raise TiffError(f"{self.path.name}: not a TIFF")
        self.order = "<" if head[:2] == b"II" else ">"
        magic = struct.unpack(self.order + "H", head[2:4])[0]
        if magic == 42:
            self.big, first = False, struct.unpack(self.order + "I", head[4:8])[0]
        elif magic == 43:
            self.big, first = True, struct.unpack(self.order + "Q", head[8:16])[0]
        else:
            raise TiffError(f"{self.path.name}: unknown TIFF version {magic}")
        self.tags = self._directory(first)
        self._check()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> Tiff:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _directory(self, offset: int) -> dict[str, Any]:
        count_format, entry_size, inline = ("Q", 20, 8) if self.big else ("H", 12, 4)
        pointer = "Q" if self.big else "I"
        self._file.seek(offset)
        size = struct.calcsize(count_format)
        count = struct.unpack(self.order + count_format, self._file.read(size))[0]
        block = self._file.read(count * entry_size)
        tags: dict[str, Any] = {}
        for at in range(0, len(block), entry_size):
            tag, kind = struct.unpack(self.order + "HH", block[at : at + 4])
            if tag not in _TAGS:
                continue
            if kind not in _TYPES:
                raise TiffError(f"{self.path.name}: tag {tag} has unknown type {kind}")
            number = struct.unpack(self.order + pointer, block[at + 4 : at + 4 + inline])[0]
            unit = _TYPES[kind]
            width = struct.calcsize("=" + unit) * number
            raw = block[at + 4 + inline : at + 4 + 2 * inline]
            if width > inline:
                self._file.seek(struct.unpack(self.order + pointer, raw)[0])
                raw = self._file.read(width)
            if kind == 2:
                tags[_TAGS[tag]] = raw[:width].split(b"\0", 1)[0].decode("ascii", "replace")
            else:
                dtype = np.dtype(self.order + {"II": "u4", "ii": "i4"}.get(unit, unit))
                values = np.frombuffer(raw[:width], dtype=dtype)
                tags[_TAGS[tag]] = values[0].item() if len(values) == 1 else values
        return tags

    def _check(self) -> None:
        tags, name = self.tags, self.path.name
        if tags.get("samples", 1) != 1:
            raise TiffError(f"{name}: more than one band")
        if tags.get("compression", 1) not in (1, 8, 32946):
            raise TiffError(f"{name}: compression {tags.get('compression')} is not handled")
        if tags.get("predictor", 1) != 1:
            raise TiffError(f"{name}: predictor {tags.get('predictor')} is not handled")
        kind = {(3, 32): "f4", (3, 64): "f8", (1, 8): "u1", (2, 8): "i1", (1, 16): "u2",
                (2, 16): "i2", (2, 32): "i4", (1, 32): "u4"}.get(
            (tags.get("sample_format", 1), tags.get("bits")))  # fmt: skip
        if kind is None:
            raise TiffError(f"{name}: sample format is not handled")
        self.dtype = np.dtype(self.order + kind)
        self.width, self.height = int(tags["width"]), int(tags["height"])
        if "tile_offsets" in tags:
            self.block_width, self.block_height = int(tags["tile_width"]), int(tags["tile_height"])
            offsets, counts = tags["tile_offsets"], tags["tile_counts"]
        elif "strip_offsets" in tags:
            self.block_width = self.width
            self.block_height = min(int(tags.get("rows_per_strip", self.height)), self.height)
            offsets, counts = tags["strip_offsets"], tags["strip_counts"]
        else:
            raise TiffError(f"{name}: neither tiles nor strips")
        self._offsets, self._counts = np.atleast_1d(offsets), np.atleast_1d(counts)
        self.tiled = "tile_offsets" in tags
        self.across = math.ceil(self.width / self.block_width)
        if "pixel_scale" not in tags or "tiepoint" not in tags:
            raise TiffError(f"{name}: no pixel scale and tie point")
        scale, tie = tags["pixel_scale"], tags["tiepoint"]
        if len(tie) != 6 or tie[0] != 0 or tie[1] != 0:
            raise TiffError(f"{name}: the tie point is not the upper-left corner")
        self.left, self.dx = float(tie[3]), float(scale[0])
        self.top, self.dy = float(tie[4]), float(scale[1])
        text = str(tags.get("nodata", "")).strip()
        self.nodata: float | None = float(text) if text else None

    @property
    def bounds(self) -> Bounds:
        return (self.left, self.top - self.height * self.dy,
                self.left + self.width * self.dx, self.top)  # fmt: skip

    def same_grid(self, other: Tiff) -> bool:
        return (self.width, self.height) == (other.width, other.height) and all(
            math.isclose(a, b, rel_tol=0, abs_tol=1e-9)
            for a, b in zip(
                (self.left, self.top, self.dx, self.dy),
                (other.left, other.top, other.dx, other.dy),
                strict=True,
            )
        )

    def _block(self, number: int) -> np.ndarray:
        rows = self.block_height
        if not self.tiled:
            rows = min(self.block_height, self.height - number * self.block_height)
        count = int(self._counts[number])
        if count == 0:
            fill = self.nodata if self.nodata is not None else 0
            return np.full((rows, self.block_width), fill, dtype=self.dtype)
        self._file.seek(int(self._offsets[number]))
        raw = self._file.read(count)
        if int(self.tags.get("compression", 1)) != 1:
            raw = zlib.decompress(raw)
        return np.frombuffer(raw, dtype=self.dtype, count=rows * self.block_width).reshape(
            rows, self.block_width
        )

    def read(self, window: tuple[int, int, int, int] | None = None) -> np.ndarray:
        """Pixels of ``window`` (first column, first row, end column, end row), as stored."""
        c0, r0, c1, r1 = window or (0, 0, self.width, self.height)
        if not (0 <= c0 < c1 <= self.width and 0 <= r0 < r1 <= self.height):
            raise ValueError(f"window {window} is outside {self.path.name}")
        out = np.empty((r1 - r0, c1 - c0), dtype=self.dtype)
        for block_row in range(r0 // self.block_height, (r1 - 1) // self.block_height + 1):
            top = block_row * self.block_height
            for block_col in range(c0 // self.block_width, (c1 - 1) // self.block_width + 1):
                left = block_col * self.block_width
                block = self._block(block_row * self.across + block_col)
                rows = slice(max(r0, top), min(r1, top + block.shape[0]))
                cols = slice(max(c0, left), min(c1, left + block.shape[1]))
                out[rows.start - r0 : rows.stop - r0, cols.start - c0 : cols.stop - c0] = block[
                    rows.start - top : rows.stop - top, cols.start - left : cols.stop - left
                ]
        return out

    def window(
        self, bounds: Sequence[float], edge: float = 1e-9
    ) -> tuple[int, int, int, int] | None:
        """Every pixel a WGS84 box touches (crc-sdk's rule, as the validated reader states it)."""
        west, south, east, north = bounds
        c0, c1 = (west - self.left) / self.dx, (east - self.left) / self.dx
        r0, r1 = (self.top - north) / self.dy, (self.top - south) / self.dy
        first_col, first_row = math.floor(c0 + edge), math.floor(r0 + edge)
        end_col = max(first_col + 1, math.ceil(c1 - edge))
        end_row = max(first_row + 1, math.ceil(r1 - edge))
        first_col, first_row = max(0, first_col), max(0, first_row)
        end_col, end_row = min(self.width, end_col), min(self.height, end_row)
        if first_col >= end_col or first_row >= end_row:
            return None
        return first_col, first_row, end_col, end_row


# ---------------------------------------------------------------------------- classification
def as_depths(raw: np.ndarray, nodata: float | None) -> np.ndarray:
    """float32 with NaN where the publisher gives no depth (nodata or not finite)."""
    out = raw.astype(np.float32, copy=True)
    if nodata is not None:
        out[raw == np.asarray(nodata, dtype=raw.dtype)] = np.nan
    out[~np.isfinite(out)] = np.nan
    return out


def classify(values: np.ndarray) -> dict[str, np.ndarray]:
    """Per pixel: depths held, dry, one depth, decreasing, deliverable.

    ``values``: one row per return period (shortest first), one column per pixel, NaN where
    there is no depth. Missing depths of a wet pixel are read as 0 m (crc-sdk 1.1.0 and later);
    the pixel is decreasing when the depths so completed fall anywhere as the period rises.
    """
    valid = ~np.isnan(values)
    knots = valid.sum(axis=0)
    zeroed = np.where(valid, values, 0.0)
    falls = (np.diff(zeroed, axis=0) < 0).any(axis=0)
    wet = knots >= 1
    return {
        "valid": valid,
        "wet": wet,
        "dry": knots == 0,
        "one_depth": knots == 1,
        "decreasing": wet & falls,
        "deliverable": wet & ~falls,
    }


CLASSES = ("wet", "one_depth", "decreasing", "deliverable")


def empty_counts(periods: Sequence[int], *, with_pixels: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = dict.fromkeys(CLASSES, 0)
    if with_pixels:
        out = {"pixels": 0, "dry": 0, **out}
    out["with_depth"] = {str(p): 0 for p in periods}
    return out


def add_counts(
    counts: dict[str, Any],
    classes: Mapping[str, np.ndarray],
    periods: Sequence[int],
    select: np.ndarray | None = None,
) -> None:
    """Add a strip's counts, restricted to ``select`` (all pixels when None)."""

    def n(mask: np.ndarray) -> int:
        return int(np.count_nonzero(mask if select is None else mask & select))

    if "pixels" in counts:
        counts["pixels"] += int(classes["wet"].size if select is None else np.count_nonzero(select))
        counts["dry"] += n(classes["dry"])
    for name in CLASSES:
        counts[name] += n(classes[name])
    for k, period in enumerate(periods):
        counts["with_depth"][str(period)] += n(classes["valid"][k])


# ---------------------------------------------------------------------------- one tile
def _mask(raw: np.ndarray, nodata: float | None) -> np.ndarray:
    """A pixel is in a mask when its value is finite, not nodata and not zero."""
    values = raw.astype(np.float64)
    inside = np.isfinite(values) & (values != 0)
    if nodata is not None:
        inside &= raw != np.asarray(nodata, dtype=raw.dtype)
    return inside


def summarise(
    depth_paths: Sequence[Path],
    periods: Sequence[int] = PERIODS,
    *,
    bounds: Sequence[float] | None = None,
    geometry: Any = None,
    masks: Mapping[str, Path] | None = None,
    strip_rows: int | None = None,
) -> dict[str, Any]:
    """Counts of one tile's pixels (or of the pixels a box touches), read in strips.

    ``depth_paths``: one depth file per return period, in the order of ``periods``.
    ``geometry``: a shapely geometry in WGS84; a wet pixel whose centre it contains counts in
    the ``boundary`` scopes. ``masks``: mask name to the publisher's mask file for this tile.
    Scopes: ``all`` (with pixels and dry), ``in_<mask>``; with a geometry also ``boundary``,
    ``boundary_in_<mask>`` and ``boundary_without_<mask>``.
    """
    started = time.perf_counter()
    stack = [Tiff(p) for p in depth_paths]
    mask_tiffs: dict[str, Tiff] = {}
    notes: list[str] = []
    try:
        first = stack[0]
        for tiff in stack[1:]:
            if not tiff.same_grid(first):
                raise TiffError(f"{tiff.path.name}: grid differs from {first.path.name}")
        for name, path in (masks or {}).items():
            tiff = Tiff(path)
            if tiff.same_grid(first):
                mask_tiffs[name] = tiff
            else:
                notes.append(f"mask {name} ({path.name}) is on another grid; not used")
                tiff.close()
        window = (0, 0, first.width, first.height) if bounds is None else first.window(bounds)
        scopes: dict[str, dict[str, Any]] = {"all": empty_counts(periods, with_pixels=True)}
        for name in mask_tiffs:
            scopes[f"in_{name}"] = empty_counts(periods)
        prepared = None
        if geometry is not None:
            import shapely

            prepared = geometry
            shapely.prepare(prepared)
            scopes["boundary"] = empty_counts(periods)
            for name in mask_tiffs:
                scopes[f"boundary_in_{name}"] = empty_counts(periods)
                scopes[f"boundary_without_{name}"] = empty_counts(periods)
        mask_values: dict[str, set[float]] = {name: set() for name in mask_tiffs}
        if window is not None:
            c0, r0, c1, r1 = window
            step = strip_rows or first.block_height
            for top in range(r0, r1, step):
                bottom = min(r1, top + step)
                values = np.stack(
                    [as_depths(t.read((c0, top, c1, bottom)), t.nodata) for t in stack]
                ).reshape(len(stack), -1)
                classes = classify(values)
                del values
                add_counts(scopes["all"], classes, periods)
                in_mask = {}
                for name, tiff in mask_tiffs.items():
                    raw = tiff.read((c0, top, c1, bottom)).reshape(-1)
                    seen = mask_values[name]
                    if len(seen) < MASK_VALUES_KEPT:
                        seen.update(np.unique(raw)[:MASK_VALUES_KEPT].tolist())
                    in_mask[name] = _mask(raw, tiff.nodata)
                    add_counts(scopes[f"in_{name}"], classes, periods, in_mask[name])
                if prepared is not None:
                    import shapely

                    inside = np.zeros(classes["wet"].size, dtype=bool)
                    where = np.flatnonzero(classes["wet"])
                    if where.size:
                        rows, cols = np.divmod(where, c1 - c0)
                        x = first.left + (cols + c0 + 0.5) * first.dx
                        y = first.top - (rows + top + 0.5) * first.dy
                        inside[where] = shapely.contains_xy(prepared, x, y)
                    add_counts(scopes["boundary"], classes, periods, inside)
                    for name, mask in in_mask.items():
                        add_counts(scopes[f"boundary_in_{name}"], classes, periods, inside & mask)
                        add_counts(
                            scopes[f"boundary_without_{name}"], classes, periods, inside & ~mask
                        )
        return {
            "files": [p.name for p in depth_paths],
            "masks": {name: t.path.name for name, t in mask_tiffs.items()},
            "mask_values_seen": {k: sorted(v)[:MASK_VALUES_KEPT] for k, v in mask_values.items()},
            "window": list(window) if window else None,
            "grid": {
                "width": first.width,
                "height": first.height,
                "bounds": list(first.bounds),
                "block": [first.block_width, first.block_height],
                "nodata": first.nodata,
            },  # fmt: skip
            "periods": list(periods),
            "counts": scopes,
            "seconds": round(time.perf_counter() - started, 2),
            "notes": notes,
        }
    finally:
        for tiff in [*stack, *mask_tiffs.values()]:
            tiff.close()
