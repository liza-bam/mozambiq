"""M1: COD-AB boundaries read from a held copy (offline; a small synthetic GeoPackage)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import box

from flood_lab import net
from flood_lab.mozambique import boundary

pyogrio = pytest.importorskip("pyogrio")


def write_layer(path: Path, layer: str, names: list[str], shapes: list) -> None:
    import shapely

    pyogrio.raw.write(
        str(path), np.array(shapely.to_wkb(shapes), dtype=object),
        [np.array(names, dtype=object)], fields=[f"adm{layer[-1]}_name"],
        layer=layer, driver="GPKG", geometry_type="Polygon", crs="EPSG:4326",
        append=path.exists(),
    )  # fmt: skip


def held(path: Path, url: str) -> None:
    net.write_json(path.with_name(path.name + ".json"), {
        "url": url, "sha256": net.sha256(path), "bytes": path.stat().st_size,
        "retrieved_at": "2026-12-15T00:00:00Z", "last_modified": "", "etag": "",
    })  # fmt: skip


def test_pick_resource_takes_the_smallest_with_geometry() -> None:
    package = {"resources": [
        {"format": "XLSX", "size": 1, "url": "a.xlsx"},
        {"format": "SHP", "size": 56, "url": "b.shp.zip"},
        {"format": "Geodatabase", "size": 25, "url": "c.gdb.zip"},
        {"format": "GeoJSON", "size": 57, "url": "d.geojson.zip"},
    ]}  # fmt: skip
    assert boundary.pick_resource(package)["url"] == "c.gdb.zip"
    with pytest.raises(ValueError):
        boundary.pick_resource({"resources": [{"format": "XLSX", "size": 1}]})


def test_load_reads_adm0_and_adm1_from_the_held_copy(tmp_path: Path) -> None:
    data = tmp_path / "moz_admin_boundaries.gpkg"
    write_layer(data, "moz_admin0", ["Moçambique"], [box(30, -27, 41, -10)])
    write_layer(
        data, "moz_admin1", ["Gaza", "Tete"], [box(31, -25, 34, -21), box(30, -17, 35, -14)]
    )
    write_layer(data, "moz_adminlines", ["x"], [box(0, 0, 1, 1)])
    held(data, "https://example.invalid/moz_admin_boundaries.gpkg")
    url = "https://example.invalid/moz_admin_boundaries.gpkg"
    api = tmp_path / "package_show.json"
    api.write_text(json.dumps({"result": {
        "license_id": "cc-by-igo", "license_title": "CC BY-IGO", "license_url": "u",
        "dataset_date": "d", "resources": [{"format": "GeoPackage", "size": 9, "url": url,
                                            "name": "gpkg"}]}}), encoding="utf-8")  # fmt: skip
    held(api, boundary.API)
    found = boundary.load(live=False, root=tmp_path)
    assert list(found.adm1) == ["Gaza", "Tete"]
    assert found.adm0.bounds == (30, -27, 41, -10)
    assert found.source["licence"]["id"] == "cc-by-igo"
    assert found.source["read"]["adm1"]["features"] == 2


def test_nothing_is_fetched_offline(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        boundary.load(live=False, root=tmp_path)
