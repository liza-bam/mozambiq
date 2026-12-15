"""Stage M2's exposure sources, fetched one chunk at a time and added to the JRC pixel grid.

    uv run --extra flood python -m flood_lab.checks.m2_exposure --source ghsl|buildings|worldcover

Each source is read chunk by chunk (a GHSL tile, an Open Buildings S2 cell, a WorldCover tile):
the chunk is downloaded (or, for Open Buildings, streamed), added to the source's aggregate grid
(``exposure`` statement rules 2 and 3), and the raw file is deleted. The aggregate and a ledger of
every chunk (url, bytes, sha256, what it added, what fell outside the grid) are kept together in one
``<source>.npz`` under ``data/cache/flood/mozambique/m2/``, written atomically after each chunk, so
an interrupted run resumes at the next chunk without counting one twice.

- GHSL GHS_POP_E2025_GLOBE_R2023A_4326_3ss V1-0 (people, 2025 epoch), tiles ``R<row>_C<col>`` of
  10 x 10 degrees, zipped GeoTIFF float64 (read through ``/vsizip``).
- Google Open Buildings v3, points (centroids) per S2 level-4 cell, ``csv.gz``; the tile index
  ``tiles.geojson`` names the cells; the bucket listing gives each file's size and MD5, both
  checked against the bytes streamed.
- ESA WorldCover 2021 v200, 3 x 3 degree COG tiles, class 40 (cropland), as hectares.
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import os
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net
from flood_lab.mozambique.exposure import Grid, add_points, add_raster, class_hectares

GHSL_BASE = (
    "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/"
    "GHS_POP_E2025_GLOBE_R2023A_4326_3ss/V1-0"
)
GHSL_NAME = "GHS_POP_E2025_GLOBE_R2023A_4326_3ss_V1_0"
#: GHSL 4326 tiles: 10 degrees; C1's west edge and R1's north edge (read from tile R12_C22:
#: west 29.99208, north -20.90042, 12000 x 12000 pixels)
GHSL_TILE_DEG = 10.0
GHSL_WEST0 = -180.0 + (29.992083236938157 - 30.0)
GHSL_NORTH0 = 89.09958362035107
OB_BUCKET = "https://storage.googleapis.com/open-buildings-data"
OB_LISTING = (
    "https://storage.googleapis.com/storage/v1/b/open-buildings-data/o?prefix="
    "v3/points_s2_level_4_gzip/&fields=items(name,size,md5Hash,updated),nextPageToken"
    "&maxResults=1000"
)
OB_TILES = "https://openbuildings-public-dot-gweb-research.uw.r.appspot.com/public/tiles.geojson"
WC_BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
WC_CROPLAND = (40,)
#: rows of a source raster read at a time
STRIP_ROWS = 1200
#: the M2 cache must stay under this (task constraint, bytes)
CACHE_LIMIT = 12 * 1024**3


def folder() -> Path:
    return cache.root() / "mozambique" / "m2"


def folder_bytes(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


# ---------------------------------------------------------------------------- the aggregate file
class Aggregate:
    """A source's grid and ledger in ``<folder>/<name>.npz``."""

    def __init__(self, root: Path, name: str, grid: Grid, dtype: str) -> None:
        self.path = root / f"{name}.npz"
        self.grid = grid
        if self.path.exists():
            with np.load(self.path) as held:
                self.values = held["grid"]
                self.ledger = json.loads(str(held["ledger"]))
            if self.values.shape != (grid.height, grid.width):
                raise ValueError(f"{self.path.name}: grid shape differs; delete it to rebuild")
        else:
            self.values = np.zeros((grid.height, grid.width), dtype=dtype)
            self.ledger = {"chunks": {}, "peak_cache_bytes": 0}

    def done(self, chunk: str) -> bool:
        return chunk in self.ledger["chunks"]

    def save(self, chunk: str, entry: dict[str, Any]) -> None:
        self.ledger["chunks"][chunk] = entry
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_name(self.path.name + ".tmp.npz")
        np.savez(part, grid=self.values, ledger=np.array(json.dumps(self.ledger)))
        os.replace(part, self.path)

    def note_cache(self, root: Path) -> int:
        size = folder_bytes(root.parent)  # data/cache/flood/mozambique/ : M1's files included
        self.ledger["peak_cache_bytes"] = max(self.ledger.get("peak_cache_bytes", 0), size)
        return size


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _guard(root: Path, adding: int) -> None:
    if folder_bytes(root.parent) + adding > CACHE_LIMIT:
        raise RuntimeError(f"cache would pass {CACHE_LIMIT} bytes; stopped")


# ---------------------------------------------------------------------------- GHSL
def ghsl_tiles(bounds: tuple[float, float, float, float]) -> list[str]:
    """GHSL tile names (``R<r>_C<c>``) meeting ``bounds`` (w, s, e, n)."""
    west, south, east, north = bounds
    c0 = int((west - GHSL_WEST0) // GHSL_TILE_DEG) + 1
    c1 = int((east - GHSL_WEST0) // GHSL_TILE_DEG) + 1
    r0 = int((GHSL_NORTH0 - north) // GHSL_TILE_DEG) + 1
    r1 = int((GHSL_NORTH0 - south) // GHSL_TILE_DEG) + 1
    return [f"R{r}_C{c}" for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]


def read_strips(path: str) -> Iterator[tuple[np.ndarray, float, float, float, float]]:
    """A one-band raster in strips: (values, west, north of strip, dx, dy)."""
    import rasterio
    from rasterio.windows import Window

    with rasterio.open(path) as src:
        t = src.transform
        if t.b != 0 or t.d != 0:
            raise ValueError(f"{path}: rotated grid")
        if src.crs is None or src.crs.to_epsg() != 4326:
            raise ValueError(f"{path}: CRS is not EPSG:4326")
        for top in range(0, src.height, STRIP_ROWS):
            rows = min(STRIP_ROWS, src.height - top)
            values = src.read(1, window=Window(0, top, src.width, rows))
            yield values, t.c, t.f + top * t.e, t.a, -t.e


def run_ghsl(grid: Grid, bounds: tuple[float, ...], *, root: Path | None = None) -> Aggregate:
    root = root or folder()
    agg = Aggregate(root, "ghsl", grid, "float32")
    for tile in ghsl_tiles(tuple(bounds)):  # type: ignore[arg-type]
        name = f"{GHSL_NAME}_{tile}.zip"
        if agg.done(tile):
            continue
        url = f"{GHSL_BASE}/tiles/{name}"
        path = root / "raw" / name
        _guard(root, 0)
        record = net.fetch(url, path, live=True, timeout=600)
        size_now = agg.note_cache(root)
        added, outside, cells = 0.0, 0.0, 0
        tif = f"/vsizip/{path}/{name.removesuffix('.zip')}.tif"
        before = float(agg.values.sum(dtype=np.float64))
        for values, west, north, dx, dy in read_strips(tif):
            values = np.where(values > 0, values, 0.0)
            added += float(values.sum())
            outside += add_raster(agg.values, grid, values, west, north, dx, dy)
            cells += int((values > 0).sum())
        gained = float(agg.values.sum(dtype=np.float64)) - before
        path.unlink()
        net.sidecar(path).unlink(missing_ok=True)
        agg.save(tile, {**record, "people_in_tile": added, "people_outside_grid": outside,
                        "people_added": gained, "pixels_populated": cells,
                        "cache_bytes_while_held": size_now, "deleted_at": _now()})  # fmt: skip
        print(f"ghsl {tile}: {added:,.0f} people, {outside:,.0f} outside the grid", flush=True)
    return agg


# ---------------------------------------------------------------------------- Open Buildings
def ob_cells(adm0: Any, tiles: dict[str, Any]) -> list[str]:
    """S2 cells of the tile index meeting ADM0."""
    from shapely.geometry import shape

    return sorted(
        f["properties"]["tile_id"]
        for f in tiles["features"]
        if shape(f["geometry"]).intersects(adm0)
    )


def ob_index(root: Path, *, live: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """The tile index and the bucket listing (name -> size, md5), fetched once and kept."""
    tiles_path = root / "open-buildings" / "tiles.geojson"
    net.fetch(OB_TILES, tiles_path, live=live)
    listing_path = root / "open-buildings" / "listing.json"
    if not listing_path.exists():
        if not live:
            raise FileNotFoundError(listing_path)
        with net.urlopen(OB_LISTING, timeout=120) as response:
            listed = json.loads(response.read())
        if listed.get("nextPageToken"):
            raise RuntimeError("Open Buildings listing has more than one page")
        net.write_json(listing_path, {"url": OB_LISTING, "retrieved_at": _now(), **listed})
    tiles = json.loads(tiles_path.read_text(encoding="utf-8"))
    listing = json.loads(listing_path.read_text(encoding="utf-8"))
    files = {item["name"].rsplit("/", 1)[1].split("_")[0]: item for item in listing["items"]}
    return tiles, files


class _Hashing(io.RawIOBase):
    """A readable stream that hashes (sha256, md5) and counts what passes through."""

    def __init__(self, raw: Any) -> None:
        self.raw, self.sha, self.md5, self.bytes = raw, hashlib.sha256(), hashlib.md5(), 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        data = self.raw.read(len(buffer))
        n = len(data)
        buffer[:n] = data
        self.sha.update(data)
        self.md5.update(data)
        self.bytes += n
        return n


def read_points(stream: Any, on_chunk: Callable[[np.ndarray, np.ndarray, np.ndarray], None],
                *, rows: int = 2_000_000) -> int:  # fmt: skip
    """Open Buildings points from a gzip ``csv`` stream; calls ``on_chunk(lat, lon, conf)``."""
    import pandas as pd

    total = 0
    with gzip.GzipFile(fileobj=stream) as text:
        reader = pd.read_csv(text, usecols=["latitude", "longitude", "confidence"],
                             dtype="float64", chunksize=rows)  # fmt: skip
        for frame in reader:
            on_chunk(frame["latitude"].to_numpy(), frame["longitude"].to_numpy(),
                     frame["confidence"].to_numpy())  # fmt: skip
            total += len(frame)
    return total


def _points_into(
    work: np.ndarray, grid: Grid, stats: dict[str, Any]
) -> Callable[[np.ndarray, np.ndarray, np.ndarray], None]:
    """A ``read_points`` callback adding centroids to ``work`` and keeping counts in ``stats``."""

    def on_chunk(lat: np.ndarray, lon: np.ndarray, conf: np.ndarray) -> None:
        stats["outside"] += add_points(work, grid, lon, lat)
        if conf.size:
            stats["conf_min"] = min(stats["conf_min"], float(conf.min()))
            stats["conf_ge_075"] += int((conf >= 0.75).sum())

    return on_chunk


def run_buildings(grid: Grid, adm0: Any, *, root: Path | None = None, tries: int = 3) -> Aggregate:
    root = root or folder()
    agg = Aggregate(root, "buildings", grid, "uint16")
    tiles, files = ob_index(root, live=True)
    for cell in ob_cells(adm0, tiles):
        if agg.done(cell):
            continue
        item = files[cell]
        url = f"{OB_BUCKET}/{item['name']}"
        for attempt in range(1, tries + 1):
            work = np.zeros_like(agg.values, dtype=np.uint32)
            stats: dict[str, Any] = {"outside": 0, "conf_min": 1.0, "conf_ge_075": 0}
            on_chunk = _points_into(work, grid, stats)
            started = time.perf_counter()
            try:
                with net.urlopen(url, timeout=300) as response:
                    hashing = _Hashing(response)
                    buffered = io.BufferedReader(hashing, buffer_size=1 << 20)
                    n = read_points(buffered, on_chunk)
                    buffered.read()  # drain to the end so the hash covers every byte
            except Exception as error:  # noqa: BLE001
                print(f"buildings {cell}: attempt {attempt} failed: {error}", flush=True)
                if attempt == tries:
                    raise
                continue
            md5 = base64.b64encode(hashing.md5.digest()).decode()
            if hashing.bytes != int(item["size"]) or md5 != item["md5Hash"]:
                print(f"buildings {cell}: size or MD5 differs from the listing", flush=True)
                if attempt == tries:
                    raise RuntimeError(f"{cell}: size or MD5 differs from the bucket listing")
                continue
            if int(work.max(initial=0)) > np.iinfo(np.uint16).max - int(agg.values.max()):
                raise OverflowError("buildings per pixel above uint16")
            agg.values += work.astype(np.uint16)
            inside = int(work.sum(dtype=np.int64))
            del work
            agg.save(cell, {"url": url, "bytes": hashing.bytes, "sha256": hashing.sha.hexdigest(),
                            "md5_listing": item["md5Hash"], "updated": item.get("updated", ""),
                            "retrieved_at": _now(), "points": n, "points_in_grid": inside,
                            "points_outside_grid": stats["outside"],
                            "confidence_min": stats["conf_min"],
                            "points_confidence_ge_0_75": stats["conf_ge_075"],
                            "seconds": round(time.perf_counter() - started, 1),
                            "streamed_not_stored": True})  # fmt: skip
            print(f"buildings {cell}: {n:,} points, {inside:,} in the grid", flush=True)
            break
    return agg


# ---------------------------------------------------------------------------- WorldCover
def wc_tiles(adm0: Any) -> list[str]:
    """WorldCover 3 x 3 degree tiles (named by their south-west corner) meeting ADM0."""
    import math

    from shapely.geometry import box

    west, south, east, north = adm0.bounds
    out = []
    for lat in range(math.floor(south / 3) * 3, math.ceil(north / 3) * 3, 3):
        for lon in range(math.floor(west / 3) * 3, math.ceil(east / 3) * 3, 3):
            if box(lon, lat, lon + 3, lat + 3).intersects(adm0):
                ns = f"{'S' if lat < 0 else 'N'}{abs(lat):02d}"
                ew = f"{'W' if lon < 0 else 'E'}{abs(lon):03d}"
                out.append(f"{ns}{ew}")
    return out


def run_raster_classes(
    grid: Grid,
    name: str,
    tiles: list[str],
    url_of: Callable[[str], str],
    wanted: tuple[int, ...],
    *,
    root: Path | None = None,
) -> Aggregate:
    """Hectares of the ``wanted`` classes of a tiled class raster (WorldCover, or the rice mask
    when it is a tiled class raster), per JRC pixel."""
    root = root or folder()
    agg = Aggregate(root, name, grid, "float32")
    for tile in tiles:
        if agg.done(tile):
            continue
        url = url_of(tile)
        path = root / "raw" / url.rsplit("/", 1)[1]
        ok, how = net.reachable(url)
        if not ok:
            agg.save(tile, {"url": url, "missing": how, "checked_at": _now()})
            print(f"{name} {tile}: not on the server ({how})", flush=True)
            continue
        _guard(root, 0)
        record = net.fetch(url, path, live=True, timeout=900)
        size_now = agg.note_cache(root)
        added, outside = 0.0, 0.0
        for classes, west, north, dx, dy in read_strips(str(path)):
            ha = class_hectares(classes, wanted, north, dx, dy)
            added += float(ha.sum(dtype=np.float64))
            outside += add_raster(agg.values, grid, ha, west, north, dx, dy)
        path.unlink()
        net.sidecar(path).unlink(missing_ok=True)
        agg.save(tile, {**record, "hectares_in_tile": added, "hectares_outside_grid": outside,
                        "cache_bytes_while_held": size_now, "deleted_at": _now()})  # fmt: skip
        print(f"{name} {tile}: {added:,.0f} ha, {outside:,.0f} outside the grid", flush=True)
    return agg


def run_worldcover(grid: Grid, adm0: Any, *, root: Path | None = None) -> Aggregate:
    return run_raster_classes(
        grid, "worldcover", wc_tiles(adm0),
        lambda t: f"{WC_BASE}/ESA_WorldCover_10m_2021_v200_{t}_Map.tif", WC_CROPLAND, root=root,
    )  # fmt: skip


def run_rice_file(grid: Grid, path: Path, wanted: tuple[int, ...], *,
                  root: Path | None = None) -> Aggregate:  # fmt: skip
    """A rice mask supplied as one local GeoTIFF in EPSG:4326 (the pluggable input of the rice
    screen): hectares of the ``wanted`` classes per JRC pixel, kept as ``rice.npz``."""
    root = root or folder()
    agg = Aggregate(root, "rice", grid, "float32")
    agg.values[:] = 0
    agg.ledger = {"chunks": {}, "peak_cache_bytes": 0}
    added = 0.0
    for classes, west, north, dx, dy in read_strips(str(path)):
        ha = class_hectares(classes, wanted, north, dx, dy)
        added += float(ha.sum(dtype=np.float64))
        add_raster(agg.values, grid, ha, west, north, dx, dy)
    agg.save(path.name, {"path": str(path), "sha256": net.sha256(path),
                         "bytes": path.stat().st_size, "hectares": added})  # fmt: skip
    return agg
