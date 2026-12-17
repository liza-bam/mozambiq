"""Downloads of Mozambique stage M5, each kept whole in the cache with a sidecar (``net.fetch``).

- GLO-30 tiles (``terrain_fill.TILE_URL``), ESA WorldCover 2021 tiles, the GLAD 2020 forest
  height tile, the SWORD v16 GeoPackage archive (Zenodo record 10013982).
- OpenStreetMap ways through the Overpass API: the answer is saved as JSON with a sidecar that
  records the query and the ``osm_base`` timestamp; retried with doubling waits when the server is
  busy.
- GEOGLOWS v2 retrospective daily flow per river id (REST API ``retrospectivedaily``), and the
  river id nearest a point (``getriverid``) with its mean flow (``annualaverages``).
- FABDEM v1-2: only the address. It is not used (licence CC BY-NC-SA 4.0; owner's decision of
  16 Dec 2026); ``mozambique.fabdem_local`` fetches the archive under ``benchmark/`` for a local
  reference comparison that writes nothing to ``site/`` or ``docs/``.
"""

from __future__ import annotations

import json
import time
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from flood_lab import cache, net

GEOGLOWS = "https://geoglows.ecmwf.int/api/v2"
SWORD_URL = "https://zenodo.org/api/records/10013982/files/SWORD_v16_gpkg.zip/content"
SWORD_MD5 = "0a3a43cc22429f25f05e7199eca9060b"
FABDEM_URL = (
    "https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/S30E030-S20E040_FABDEM_V1-2.zip"
)


def folder() -> Path:
    return cache.root() / "mozambique" / "m5"


def benchmark_folder() -> Path:
    return folder() / "benchmark"


def overpass(query: str, path: Path, *, live: bool, url: str, tries: int = 6) -> dict[str, Any]:
    """The Overpass answer to ``query`` held at ``path`` (fetched when ``live`` and not held)."""
    if path.exists() and net.held(path):
        return json.loads(path.read_text(encoding="utf-8"))
    if not live:
        raise FileNotFoundError(f"no Overpass answer at {path}")
    from urllib.request import Request
    from urllib.request import urlopen as _urlopen

    body = urllib.parse.urlencode({"data": query}).encode()
    wait, last = 15.0, ""
    for _ in range(tries):
        request = Request(url, data=body, headers={"User-Agent": net.USER_AGENT})
        try:
            with _urlopen(request, timeout=400, context=net.CONTEXT) as response:  # noqa: S310
                raw = response.read()
            doc = json.loads(raw)
            break
        except Exception as error:  # noqa: BLE001  retried, then raised
            last = f"{type(error).__name__}: {str(error)[:200]}"
            time.sleep(wait)
            wait *= 2
    else:
        raise RuntimeError(f"Overpass refused {tries} times; last: {last}")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(raw)
    part.replace(path)
    net.write_json(
        net.sidecar(path),
        {
            "url": url,
            "query": query,
            "sha256": net.sha256(path),
            "bytes": path.stat().st_size,
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "osm_base": doc.get("osm3s", {}).get("timestamp_osm_base", ""),
            "copyright": doc.get("osm3s", {}).get("copyright", ""),
            "last_modified": "",
            "etag": "",
        },
    )
    return doc


def _json(url: str, path: Path, *, live: bool) -> Any:
    net.fetch(url, path, live=live, timeout=300)
    return json.loads(path.read_text(encoding="utf-8"))


def river_id(lat: float, lon: float, *, live: bool) -> int:
    url = f"{GEOGLOWS}/getriverid?lat={lat:.5f}&lon={lon:.5f}"
    doc = _json(url, folder() / "geoglows" / f"riverid_{lat:.5f}_{lon:.5f}.json", live=live)
    return int(doc["river_id"])


def mean_flow(rid: int, *, live: bool) -> float:
    """Mean of the annual mean flows of a river id (m³/s)."""
    url = f"{GEOGLOWS}/annualaverages/{rid}?format=json"
    doc = _json(url, folder() / "geoglows" / f"annual_{rid}.json", live=live)
    values = doc[str(rid)]
    return float(sum(values) / len(values))


def daily(rid: int, *, live: bool) -> Path:
    """The retrospective daily flow of a river id as the service's CSV (time, flow)."""
    url = f"{GEOGLOWS}/retrospectivedaily/{rid}?format=csv"
    path = folder() / "geoglows" / f"daily_{rid}.csv"
    net.fetch(url, path, live=live, timeout=600)
    return path
