"""Copernicus EMS rapid mapping EMSR857: the activation's products, held whole, and their extents
on the JRC grid (Mozambique stage M3).

The activation is read from the public dashboard API and stored as JSON beside the product zips
in ``data/cache/flood/mozambique/ems/``, each with a checksum sidecar (``flood_lab.net``). A
product zip holds one GeoJSON file per layer; this module reads four of them:

- ``areaOfInterestA``: the mapped area of interest of that product (it differs between products
  of one AOI);
- ``imageFootprintA``: footprints of the images used; a footprint is post-event when its
  ``or_src_id`` names a source whose ``eventphase`` is "Post-event" in the source table
  (``source_v<version>.dbf``), and
  ``obj_type`` "Not Analysed - No data" marks parts the analyst could not map;
- ``observedEventA``: the flood delineated from the post-event image ("Semi-automatic
  extraction"); this is the truth;
- ``modelledEventA``: flood modelled by the service ("Modelling", source "Not Applicable"); not
  observed, so never used as truth; only its area is reported.

Extents go onto a grid of the JRC map by supersampling: each JRC pixel is split into ``k`` x
``k`` sub-pixels, a polygon is burnt by sub-pixel centre (GDAL rasterize), and the share of a
pixel's sub-pixels inside is returned. The rules on those shares are the caller's.

Files read from a zip are data, not code: nothing from a product is executed, and the zip is
read in place through GDAL's ``/vsizip/``.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net

CODE = "EMSR857"
ACTIVATION_URL = (
    "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/"
    f"?code={CODE}"
)
DASHBOARD = f"https://rapidmapping.emergency.copernicus.eu/{CODE}/"
NOT_ANALYSED = "Not Analysed"


def folder() -> Path:
    return cache.root() / "mozambique" / "ems"


def activation(root: Path, *, live: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """The activation as the API returns it (one result), and the stored copy's sidecar."""
    path = root / f"activation_{CODE}.json"
    sidecar = net.fetch(ACTIVATION_URL, path, live=live)
    data = json.loads(path.read_text(encoding="utf-8"))
    results = [r for r in data["results"] if r["code"] == CODE]
    if len(results) != 1:
        raise ValueError(f"{path.name}: {len(results)} results for {CODE}")
    return results[0], sidecar


@dataclass(frozen=True)
class Product:
    id: int
    aoi: int
    aoi_name: str
    kind: str  # FEP first estimate, DEL delineation, GRA grading
    monitoring: int
    version: int
    status: str
    reason: str
    url: str
    images: tuple[dict[str, str], ...]

    @property
    def label(self) -> str:
        names = {"FEP": "first estimate", "DEL": "delineation", "GRA": "grading"}
        step = f" monitoring {self.monitoring}" if self.monitoring else ""
        return f"{self.id} AOI {self.aoi:02d} {names.get(self.kind, self.kind)}{step}"

    @property
    def delivered(self) -> bool:
        return self.status == "F" and bool(self.url)

    def path(self, root: Path) -> Path:
        return root / "products" / self.url.split("/backend/", 1)[1]

    @property
    def first_image(self) -> str:
        return min(i["acquisitionTime"] for i in self.images) if self.images else ""


def products(result: dict[str, Any], aois: Iterable[int]) -> list[Product]:
    """The products of the named AOIs, by AOI then image time."""
    wanted = set(aois)
    out = []
    for aoi in result["aois"]:
        if aoi["number"] not in wanted:
            continue
        for p in aoi["products"]:
            images = tuple(
                {k: str(i.get(k, "")) for k in ("sensorName", "sensorType", "acquisitionTime",
                                                "resolutionClass", "fileName")}
                for i in p["images"]
            )  # fmt: skip
            version = p.get("version") or {}
            out.append(Product(
                id=int(p["id"]), aoi=int(aoi["number"]), aoi_name=aoi["name"], kind=p["type"],
                monitoring=int(p.get("monitoringNumber") or 0),
                version=int(version.get("number") or 0), status=str(version.get("statusCode", "")),
                reason=str(version.get("reason") or ""), url=p.get("downloadPath") or "",
                images=images,
            ))  # fmt: skip
    return sorted(out, key=lambda p: (p.aoi, p.first_image, p.id))


def aoi_extent(result: dict[str, Any], number: int) -> Any:
    import shapely

    aoi = next(a for a in result["aois"] if a["number"] == number)
    return shapely.from_wkt(aoi["extent"])


# ---------------------------------------------------------------------------- one product
@dataclass
class Layers:
    """The geometries of one product zip, in EPSG:4326."""

    aoi: Any
    post_footprint: Any
    not_analysed: Any
    observed: Any
    modelled: Any
    depth_member: str
    members: list[str]
    sources: list[dict[str, str]]
    observed_features: int
    observed_attributes: dict[str, dict[str, int]]


def _member(names: Sequence[str], layer: str) -> str | None:
    hits = [n for n in names if f"_{layer}_" in n and n.endswith(".json")]
    return hits[0] if hits else None


def _union(frame: Any) -> Any:
    import shapely

    if frame is None or len(frame) == 0:
        return shapely.Polygon()
    if frame.crs is not None and frame.crs.to_epsg() != 4326:
        raise ValueError(f"layer in {frame.crs}, expected EPSG:4326")
    return shapely.make_valid(frame.geometry.union_all())


def read(zip_path: Path) -> Layers:
    """The layers of a product zip (module docstring)."""
    import zipfile

    import pyogrio

    with zipfile.ZipFile(zip_path) as z:
        names = sorted(z.namelist())

    def frame(layer: str) -> Any:
        name = _member(names, layer)
        return None if name is None else pyogrio.read_dataframe(f"/vsizip/{zip_path}/{name}")

    source_name = next((n for n in names if "_source_v" in n and n.endswith(".dbf")), None)
    sources: list[dict[str, str]] = []
    if source_name:
        table = pyogrio.read_dataframe(f"/vsizip/{zip_path}/{source_name}", read_geometry=False)
        sources = [{k: str(v) for k, v in row.items()} for row in table.to_dict("records")]
    post = {s["src_id"] for s in sources if s.get("eventphase") == "Post-event"}
    if not post:
        raise ValueError(f"{zip_path.name}: no post-event source in the source table")
    footprints = frame("imageFootprintA")
    if footprints is None:
        raise ValueError(f"{zip_path.name}: no imageFootprintA layer")
    kind = footprints["obj_type"].astype(str)
    is_na = kind.str.startswith(NOT_ANALYSED)
    is_post = footprints["or_src_id"].astype(str).isin(post) & ~is_na
    observed = frame("observedEventA")
    attributes = {}
    if observed is not None:
        for column in ("det_method", "notation", "obj_desc", "dmg_src_id"):
            if column in observed:
                counts = observed[column].astype(str).value_counts()
                attributes[column] = {str(k): int(v) for k, v in counts.items()}
    depth = next((n for n in names if "floodDepth" in n and n.endswith(".tif")), "")
    return Layers(
        aoi=_union(frame("areaOfInterestA")),
        post_footprint=_union(footprints[is_post]),
        not_analysed=_union(footprints[is_na]),
        observed=_union(observed),
        modelled=_union(frame("modelledEventA")),
        depth_member=depth,
        members=names,
        sources=sources,
        observed_features=0 if observed is None else len(observed),
        observed_attributes=attributes,
    )


def describe_depth(zip_path: Path, member: str) -> dict[str, Any]:
    """What the product's flood-depth raster is (it is not used for the extent score)."""
    import rasterio

    if not member:
        return {}
    with rasterio.open(f"/vsizip/{zip_path}/{member}") as src:
        band = src.read(1, masked=True)
        held = band.compressed()
        return {
            "member": member,
            "crs": str(src.crs),
            "resolution": [float(src.res[0]), float(src.res[1])],
            "shape": [int(src.height), int(src.width)],
            "dtype": src.dtypes[0],
            "nodata": None if src.nodata is None else float(src.nodata),
            "values_held": int(held.size),
            "min": float(held.min()) if held.size else None,
            "max": float(held.max()) if held.size else None,
            "units": src.units[0] or "",
            "description": src.descriptions[0] or "",
        }


# ---------------------------------------------------------------------------- onto the grid
def shares(geometry: Any, grid: Any, k: int) -> np.ndarray:
    """Share of each pixel of ``grid`` (``exposure.Grid``) covered by ``geometry``: the pixel is
    split into k x k sub-pixels, each counted by its centre."""
    from affine import Affine
    from rasterio import features

    if geometry.is_empty:
        return np.zeros((grid.height, grid.width), dtype=np.float32)
    fine = features.rasterize(
        [(geometry, 1)],
        out_shape=(grid.height * k, grid.width * k),
        transform=Affine(grid.dx / k, 0.0, grid.west, 0.0, -grid.dy / k, grid.north),
        fill=0,
        all_touched=False,
        dtype="uint8",
    )
    out = fine.reshape(grid.height, k, grid.width, k).sum(axis=(1, 3), dtype=np.int32)
    return (out / float(k * k)).astype(np.float32)
