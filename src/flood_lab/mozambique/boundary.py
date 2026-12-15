"""Mozambique's national (ADM0) and provincial (ADM1) boundaries from COD-AB on HDX.

    uv run --extra flood python -m flood_lab.mozambique.boundary [--live]

The HDX CKAN API (``package_show?id=cod-ab-moz``) lists the dataset's files; the smallest one
that carries geometry is taken (on 15 Dec 2026 the File Geodatabase zip, 25.6 MB, against 56 MB
for the shapefile zip and 57 MB for the GeoJSON zip; the 351 KB xlsx has no geometry). The API's
answer and the zip are kept under ``data/cache/flood/mozambique/cod-ab/`` with a checksum
sidecar each; a later run reads the copy. Layers are found by name (``adm0``, ``adm1``) and read
with pyogrio (the ``flood`` extra); geometry stays in WGS84 (COD-AB is published in EPSG:4326).
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from flood_lab import cache, net

PACKAGE = "cod-ab-moz"
API = f"https://data.humdata.org/api/3/action/package_show?id={PACKAGE}"
#: formats that carry geometry, in the order tried when two have the same size
GEOMETRY_FORMATS = ("geodatabase", "gdb", "shp", "geojson", "gpkg", "geopackage")


def folder() -> Path:
    return cache.root() / "mozambique" / "cod-ab"


@dataclass
class Boundaries:
    adm0: Any
    adm1: dict[str, Any]
    source: dict[str, Any] = field(default_factory=dict)


def pick_resource(package: dict[str, Any]) -> dict[str, Any]:
    """The smallest resource of the package whose format carries geometry."""
    found = [
        r
        for r in package["resources"]
        if str(r.get("format", "")).lower() in GEOMETRY_FORMATS and r.get("size")
    ]
    if not found:
        raise ValueError(f"{PACKAGE}: no resource with geometry listed")
    return min(found, key=lambda r: int(r["size"]))


def layer_names(path: Path) -> list[str]:
    import pyogrio

    return [str(row[0]) for row in pyogrio.list_layers(_vsi(path))]


def _vsi(path: Path) -> str:
    return f"/vsizip/{path}" if path.suffix == ".zip" else str(path)


def _layer(names: list[str], level: int) -> str:
    pattern = re.compile(rf"(^|_)adm(in)?{level}($|_)", re.IGNORECASE)
    hits = [
        n for n in names if pattern.search(n) and not re.search(r"(line|point|capital)", n, re.I)
    ]
    if len(hits) != 1:
        raise ValueError(f"expected one ADM{level} polygon layer, found {hits} in {names}")
    return hits[0]


def _name_field(fields: list[str], level: int) -> str:
    for candidate in (f"adm{level}_pt", f"adm{level}_name", f"ADM{level}_PT", f"ADM{level}_EN"):
        if candidate in fields:
            return candidate
    hits = [f for f in fields if re.fullmatch(rf"adm{level}_(name|pt|en)\w*", f, re.IGNORECASE)]
    if not hits:
        raise ValueError(f"no ADM{level} name field among {fields}")
    return hits[0]


def read(path: Path) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """ADM0 (one geometry), ADM1 by name, and what was read, from a COD-AB file."""
    import pyogrio
    import shapely

    names = layer_names(path)
    out: dict[int, tuple[list[str], list[Any]]] = {}
    read_from: dict[str, Any] = {"layers": names}
    for level in (0, 1):
        layer = _layer(names, level)
        meta, _, geometry, fields = pyogrio.raw.read(_vsi(path), layer=layer)
        columns = list(meta["fields"])
        label = _name_field(columns, level)
        labels = [str(v) for v in fields[columns.index(label)]]
        shapes = list(shapely.from_wkb(geometry))
        crs = meta.get("crs") or ""
        if crs and "4326" not in crs:
            raise ValueError(f"{layer}: CRS {crs} is not WGS84 (EPSG:4326)")
        out[level] = (labels, shapes)
        read_from[f"adm{level}"] = {"layer": layer, "name_field": label, "features": len(shapes),
                                    "crs": crs}  # fmt: skip
    adm0 = shapely.make_valid(shapely.union_all(out[0][1]))
    adm1: dict[str, Any] = {}
    for label, shape in zip(*out[1], strict=True):
        adm1[label] = (
            shapely.make_valid(shape)
            if label not in adm1
            else shapely.union_all([adm1[label], shape])
        )
    return adm0, dict(sorted(adm1.items())), read_from


def load(*, live: bool, root: Path | None = None) -> Boundaries:
    """The boundaries, from the cached copy or (``live``) fetched first."""
    root = root or folder()
    api_path = root / "package_show.json"
    record = net.held(api_path)
    if record is None:
        record = net.fetch(API, api_path, live=live)
    package = json.loads(api_path.read_text(encoding="utf-8"))["result"]
    resource = pick_resource(package)
    path = root / Path(resource["url"]).name
    copy = net.fetch(resource["url"], path, live=live)
    adm0, adm1, read_from = read(path)
    source = {
        "package": PACKAGE,
        "api": {"url": API, "sha256": record["sha256"], "retrieved_at": record["retrieved_at"]},
        "licence": {
            "id": package.get("license_id", ""),
            "title": package.get("license_title", ""),
            "url": package.get("license_url", ""),
        },  # fmt: skip
        "dataset_source": package.get("dataset_source", ""),
        "dataset_date": package.get("dataset_date", ""),
        "last_modified": package.get("last_modified", ""),
        "resource": {
            "name": resource.get("name", ""),
            "format": resource.get("format", ""),
            "size_listed": int(resource.get("size") or 0),
            "last_modified": resource.get("last_modified", ""),
        },  # fmt: skip
        "file": {**copy, "path": str(path)},
        "read": read_from,
    }
    return Boundaries(adm0=adm0, adm1=adm1, source=source)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--live", action="store_true", help="fetch what the cache lacks")
    args = parser.parse_args(argv)
    found = load(live=args.live)
    print(json.dumps({"adm0_bounds": list(found.adm0.bounds), "adm1": list(found.adm1),
                      "source": found.source}, indent=1, default=str))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
