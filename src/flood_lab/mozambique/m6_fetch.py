"""Downloads and catalogue answers of Mozambique stage M6, each held whole in the cache with a
sidecar (``net.fetch`` or ``satellite._store``).

Layout under ``$FLOOD_CACHE/mozambique/m6/``:

- ``catalogue/``: STAC and CMR answers for 2000 and 2013; ``holdout_2026/catalogue/`` for 2026;
- ``gsw/``: the JRC Global Surface Water transitions tile;
- ``landsat/``: Landsat Collection 2 Level-2 bands (green, SWIR1, QA_PIXEL) of the scenes used,
  from the Microsoft Planetary Computer, signed with its anonymous token (the sidecar keeps the
  unsigned address);
- ``unosat/``: UNOSAT FL20130121MOZ shapefiles (2013);
- ``holdout_2026/``: GFM tiles and UNOSAT FL20251229MOZ (2026), with every 2026 output;
- ``benchmark/``: the Global Flood Database event 4023 (CC BY-NC 4.0: benchmark-only, never in
  ``site/`` or a commit);
- ``flexth/``: the FLEXTH clone (``flexth.clone``).

EMSR857 products are fetched through ``ems`` into M3's folder, which is a hold-out root.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flood_lab import cache, net
from flood_lab.mozambique import holdout

PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
PC_TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}"
CDSE_STAC = "https://stac.dataspace.copernicus.eu/v1/search"
EODC_STAC = "https://stac.eodc.eu/api/v1/search"
GSW_URL = (
    "https://storage.googleapis.com/global-surface-water/downloads2021/transitions/"
    "transitions_30E_20Sv1_4_2021.tif"
)
UNOSAT_2013 = (
    "https://unosat.docs.cern.ch/unosat-maps/MZ/FL2013000018MOZ/UNOSAT_FL20130121MOZ_shp.zip"
)
UNOSAT_2026 = "https://unosat.org/static/unosat_filesystem/4231/FL20251231MOZ_SHP.zip"
UNOSAT_2026_HDX = (
    "https://data.humdata.org/dataset/water-extents-from-23-to-24-january-2026-in-gaza-maputo-"
    "and-maputo-city-provinces-mozambiq"
)
GFD_4023 = "https://storage.googleapis.com/gfd_v1_4/DFO_4023_From_20130117_to_20130304.zip"
GFD_LISTING = "https://storage.googleapis.com/gfd_v1_4/"


def folder() -> Path:
    return cache.root() / "mozambique" / "m6"


def holdout_folder() -> Path:
    return folder() / holdout.HOLDOUT_DIR


def benchmark_folder() -> Path:
    return folder() / "benchmark"


def event_folder(event: str) -> Path:
    return holdout_folder() if event == "2026" else folder()


def gsw_path() -> Path:
    return folder() / "gsw" / GSW_URL.rsplit("/", 1)[1]


def unosat_2013_path() -> Path:
    return folder() / "unosat" / UNOSAT_2013.rsplit("/", 1)[1]


def unosat_2026_path() -> Path:
    return holdout_folder() / "unosat" / "4231_FL20251231MOZ_SHP.zip"


def gfd_path() -> Path:
    return benchmark_folder() / "gfd" / GFD_4023.rsplit("/", 1)[1]


def gfd_listing_path() -> Path:
    return benchmark_folder() / "gfd" / "bucket_listing.xml"


# ---------------------------------------------------------------------------- signed downloads
def pc_token(collection: str) -> str:
    with net.urlopen(PC_TOKEN.format(collection=collection), timeout=60) as response:
        return json.loads(response.read())["token"]


def fetch_signed(url: str, token: str, path: Path, *, live: bool) -> dict[str, Any]:
    """``net.fetch`` of ``url?token``; the sidecar records the unsigned ``url``."""
    record = net.held(path)
    if record is not None:
        return record
    if not live:
        raise FileNotFoundError(f"no copy of {url} at {path}")
    record = net.fetch(f"{url}?{token}", path, live=True, timeout=900)
    record["url"] = url
    record["signed_with"] = "Planetary Computer anonymous SAS token (not stored)"
    net.write_json(net.sidecar(path), record)
    return record


def landsat_assets(item: dict[str, Any]) -> dict[str, str]:
    """Green, SWIR1 and QA_PIXEL asset addresses of a Collection 2 Level-2 item."""
    a = item["assets"]
    return {"green": a["green"]["href"], "swir16": a["swir16"]["href"], "qa": a["qa_pixel"]["href"]}


def landsat_paths(item_id: str) -> dict[str, Path]:
    base = folder() / "landsat" / item_id
    return {k: base / f"{item_id}_{k}.tif" for k in ("green", "swir16", "qa")}


def gfm_paths(item: dict[str, Any]) -> dict[str, Path]:
    base = holdout_folder() / "gfm"
    return {
        k: base / item["assets"][k]["href"].rsplit("/", 1)[1]
        for k in ("ensemble_flood_extent", "exclusion_mask")
    }
