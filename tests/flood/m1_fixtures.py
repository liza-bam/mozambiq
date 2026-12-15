"""Small synthetic GeoTIFFs and publisher folders for the M1 tests (offline)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

NODATA = -9999.0
#: a 32 x 32 grid of 1/32 degree pixels, west edge 0, north edge 0
SIZE = 32
DX = 1 / SIZE


def write_tif(path: Path, array: np.ndarray, *, nodata: float | None = NODATA,
              left: float = 0.0, top: float = 0.0, dx: float = DX,
              tiled: bool = True) -> Path:  # fmt: skip
    import rasterio
    from affine import Affine

    path.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "driver": "GTiff", "height": array.shape[0], "width": array.shape[1], "count": 1,
        "dtype": array.dtype.name, "crs": "EPSG:4326",
        "transform": Affine(dx, 0, left, 0, -dx, top), "compress": "deflate",
    }  # fmt: skip
    if nodata is not None:
        profile["nodata"] = nodata
    if tiled:
        profile |= {"tiled": True, "blockxsize": 16, "blockysize": 16}
    with rasterio.open(path, "w", **profile) as target:
        target.write(array, 1)
    return path


def depth_stack(seed: int = 7, periods: int = 7) -> np.ndarray:
    """Depths per period (periods, SIZE, SIZE) float32 with NaN for none: wet, dry, gaps, falls."""
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.1, 3.0, (SIZE, SIZE)).astype(np.float32)
    stack = np.stack([base + 0.2 * k for k in range(periods)])
    first = rng.integers(0, periods + 1, (SIZE, SIZE))  # first period with a depth; 7 = dry
    for k in range(periods):
        stack[k][first > k] = np.nan
    falls = rng.random((SIZE, SIZE)) < 0.05
    stack[-1][falls & (first < periods - 1)] = 0.01  # a fall at the last period
    gaps = rng.random((SIZE, SIZE)) < 0.05
    stack[3][gaps & (first < 3)] = np.nan  # a hole in the middle: read as 0 m, so a fall
    return stack


def publisher(root: Path, tile: str = "ID1_S0_E0", stack: np.ndarray | None = None,
              periods: tuple[int, ...] = (10, 20, 50, 75, 100, 200, 500)) -> Path:  # fmt: skip
    """A folder laid out as the JRC publisher's: README, tile index, listing, depth files."""
    stack = depth_stack() if stack is None else stack
    for k, period in enumerate(periods):
        name = f"RP{period}/{tile}_RP{period}_depth.tif"
        layer = np.where(np.isnan(stack[k]), NODATA, stack[k]).astype(np.float32)
        write_tif(root / name, layer)
        held(root / name)
    (root / "README.txt").write_text(
        "G01. Dataset version 2.1.2 \nG09. Last update of the README file: 12.01.2026\n"
        "A02. License information, restrictions on use: Open Data Commons Open Database "
        "License v1.0\nR03. This dataset incorporates the following other datasets: "
        "MERIT-DEM, MERIT-HYDRO, GloFAS v4.0 hydrological reanalysis\n",
        encoding="utf-8",
    )
    number, name = tile[2:].split("_", 1)
    index = {"type": "FeatureCollection", "features": [{
        "type": "Feature", "properties": {"id": int(number), "name": name},
        "geometry": {"type": "Polygon",
                     "coordinates": [[[0, -1], [1, -1], [1, 0], [0, 0], [0, -1]]]}}]}  # fmt: skip
    (root / "tile_extents.geojson").write_text(json.dumps(index), encoding="utf-8")
    for extra in ("README.txt", "tile_extents.geojson"):
        held(root / extra)
    folders = {f"RP{p}": [{"name": f"{tile}_RP{p}_depth.tif", "modified": "", "size": ""}]
               for p in periods}  # fmt: skip
    (root / "listing.json").write_text(
        json.dumps({"retrieved_at": "test", "top": [], "folders": folders}), encoding="utf-8"
    )
    return root


def held(path: Path) -> None:
    """The checksum sidecar ``flood_lab.net`` writes for a whole copy."""
    from flood_lab import net

    net.write_json(path.with_name(path.name + ".json"), {
        "url": f"https://example.invalid/{path.name}", "sha256": net.sha256(path),
        "bytes": path.stat().st_size, "retrieved_at": "2026-12-15T00:00:00Z",
        "last_modified": "", "etag": "",
    })  # fmt: skip
