"""M6 check: satellite inventory, truth set and depth from extents at Chókwè.

    uv run --extra flood --with matplotlib --with opencv-python-headless==5.1.0.95 \
        --with astropy==8.0.3 \
        python -m flood_lab.checks.m6_truth_set [--fetch]

Mozambique stage M6 (docs/flood/mozambique_implementation_plan.md; requirements FR-11, FR-12,
FR-16).

1. Inventory (``mozambique.satellite``): every acquisition over the M5 domain in the three flood
   windows from catalogues that answer without a login (Planetary Computer, Copernicus Data
   Space, EODC, NASA CMR), the EMSR857 activation, UNOSAT folders and the Global Flood Database
   bucket, plus sources checked by hand (published figures, archives that are gone). Access is
   stated per row; a source that needs an account says which.
2. Acquisition times against the reported peak dates (the M7 hydrographs do not exist yet).
3. to 5. Extents (``mozambique.extents``), one layer per source and acquisition, never merged:
   2026 EMSR857 products, GFM passes and UNOSAT; 2013 UNOSAT, a lab Landsat 7 water map and the
   Global Flood Database (benchmark-only); 2000 a lab Landsat 7 water map.
6. Each layer: a data card (``src/flood_lab/facts/``), domain coverage, days from the peak, an
   outline small enough to commit when its licence allows.
7. The permanent-water mask from JRC Global Surface Water, published as an outline.
8. FLEXTH (``mozambique.flexth``) on each extent over the M5 corrected GLO-30.
9. Every 2026 layer under ``holdout_2026`` (``mozambique.holdout``); the FR-16 test is
   ``tests/flood/test_m6_holdout.py``.

Writes ``site/flood/tests/records/m6.json``, outlines and acquisition tables under
``site/flood/data/mozambique/m6/``, figures under ``docs/flood/figures/m6/`` and the report
``docs/flood/reports/MZ6-satellite-truth-depth.md`` (generated from the record).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import re
import resource
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net, paths
from flood_lab.mozambique import ems, m5_fetch
from flood_lab.mozambique import extents as xt
from flood_lab.mozambique import flexth as fx
from flood_lab.mozambique import holdout as ho
from flood_lab.mozambique import m6_fetch as mf
from flood_lab.mozambique import satellite as sat
from flood_lab.records import Check, Input, Parameter, Record

RECORD_ID = "m6"
REPORT = paths.DOCS / "reports" / "MZ6-satellite-truth-depth.md"
DATA = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m6"
FIGURES = paths.DOCS / "figures" / "m6"
TESTS = (
    paths.ROOT / "tests" / "flood" / "test_m6_truth.py",
    paths.ROOT / "tests" / "flood" / "test_m6_holdout.py",
)
DOMAIN_GEOJSON = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m5_domain.geojson"
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
EMS_AOIS = (1, 5, 6)
GFM_PASSES = ("2026-01-14T16:38", "2026-01-16T16:22", "2026-01-17T03:18")
LANDSAT_PASSES = {
    "2000": ("LE07_L2SP_167076_20000301_02_T1", "LE07_L2SP_167077_20000301_02_T1"),
    "2013": ("LE07_L2SP_168076_20130123_02_T1", "LE07_L2SP_168077_20130123_02_T1"),
}
RES_M = 30.0
MNDWI_THRESHOLD = 0.0
PASS_MINUTES = 5.0
OUTLINE_BLOCK = 3
OUTLINE_TOLERANCE_M = 90.0
OUTLINE_MIN_AREA_M2 = 50_000.0
OUTLINE_MAX_BYTES = 1_500_000
FLEXTH_MARGIN_M = 5000.0
COVERAGE_JUDGED = 0.20
CHECKED_ON = "2026-12-16"


def _relative(path: Path) -> str:
    for base, prefix in ((paths.ROOT, ""), (cache.root().resolve(), "$FLOOD_CACHE/")):
        try:
            return prefix + str(path.resolve().relative_to(base))
        except ValueError:
            continue
    return f"(outside the repository and cache) {path.name}"


def _input(path: Path, url: str = "") -> Input:
    held = net.held(path) or {}
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url or held.get("url", ""))


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024, 1)


def domain_polygon() -> Any:
    import shapely

    doc = json.loads(DOMAIN_GEOJSON.read_text(encoding="utf-8"))
    parts = [shapely.geometry.shape(f["geometry"]) for f in doc["features"]]
    return shapely.make_valid(shapely.union_all(parts))


# ---------------------------------------------------------------------------- catalogue searches
def _window(event: str) -> str:
    e = sat.EVENTS[event]
    return f"{e.window_start.isoformat()}T00:00:00Z/{e.window_end.isoformat()}T23:59:59Z"


def _cmr_window(event: str) -> str:
    e = sat.EVENTS[event]
    return f"{e.window_start.isoformat()}T00:00:00Z,{e.window_end.isoformat()}T23:59:59Z"


def catalogue_path(event: str, name: str) -> Path:
    return mf.event_folder(event) / "catalogue" / f"{name}_{event}.json"


def bbox(domain: Any) -> list[float]:
    w, s, e, n = domain.bounds
    return [round(w, 4), round(s, 4), round(e, 4), round(n, 4)]


#: (name, url, collection, events)
STAC_SEARCHES = (
    ("landsat_c2_l2", mf.PC_STAC, "landsat-c2-l2", ("2000", "2013", "2026")),
    ("modis_09q1", mf.PC_STAC, "modis-09Q1-061", ("2000", "2013")),
    ("sentinel1_grd", mf.CDSE_STAC, "sentinel-1-grd", ("2026",)),
    ("sentinel2_l2a", mf.CDSE_STAC, "sentinel-2-l2a", ("2026",)),
    ("gfm", mf.EODC_STAC, "GFM", ("2026",)),
)
#: (name, short_name, version, events)
CMR_SEARCHES = (
    ("cmr_mod09gq", "MOD09GQ", "061", ("2000", "2013", "2026")),
    ("cmr_myd09gq", "MYD09GQ", "061", ("2013", "2026")),
    ("cmr_aster_l1t", "AST_L1T", "004", ("2000", "2013", "2026")),
    ("cmr_nisar_gcov", "NISAR_L2_GCOV_BETA_V1", "", ("2026",)),
    ("cmr_swot_riversp", "SWOT_L2_HR_RiverSP_D", "", ("2026",)),
)


def stac_answer(name: str, url: str, collection: str, event: str, domain: Any, live: bool) -> list:
    body = {
        "collections": [collection],
        "bbox": bbox(domain),
        "datetime": _window(event),
        "limit": 100,
    }
    return sat.stac_search(url, body, catalogue_path(event, name), live=live)


def cmr_answer(name: str, short: str, version: str, event: str, domain: Any, live: bool) -> list:
    w, s, e, n = bbox(domain)
    params = {
        "short_name": short,
        "bounding_box": f"{w},{s},{e},{n}",
        "temporal": _cmr_window(event),
    }
    if version:
        params["version"] = version
    return sat.cmr_search(params, catalogue_path(event, name), live=live)


# ---------------------------------------------------------------------------- fetch
def fetch(live: bool, domain: Any) -> None:
    for name, url, coll, events in STAC_SEARCHES:
        for ev in events:
            stac_answer(name, url, coll, ev, domain, live)
    for name, short, version, events in CMR_SEARCHES:
        for ev in events:
            cmr_answer(name, short, version, ev, domain, live)
    net.fetch(mf.GSW_URL, mf.gsw_path(), live=live, timeout=900)
    net.fetch(mf.UNOSAT_2013, mf.unosat_2013_path(), live=live, timeout=900)
    net.fetch(mf.UNOSAT_2026, mf.unosat_2026_path(), live=live, timeout=900)
    net.fetch(mf.GFD_4023, mf.gfd_path(), live=live, timeout=900)
    net.fetch(mf.GFD_LISTING, mf.gfd_listing_path(), live=live, timeout=300)
    # Landsat bands of the scenes used
    token = None
    for ev, ids in LANDSAT_PASSES.items():
        items = {
            f["id"]: f
            for f in stac_answer("landsat_c2_l2", mf.PC_STAC, "landsat-c2-l2", ev, domain, False)
        }
        for i in ids:
            for k, url in mf.landsat_assets(items[i]).items():
                p = mf.landsat_paths(i)[k]
                if net.held(p) is None and live and token is None:
                    token = mf.pc_token("landsat-c2-l2")
                mf.fetch_signed(url, token or "", p, live=live)
    # GFM tiles of the passes used
    for item in gfm_items(domain, live=False):
        for k, p in mf.gfm_paths(item).items():
            net.fetch(item["assets"][k]["href"], p, live=live, timeout=600)
    # EMSR857 products of the AOIs in the domain (M3's folder, a hold-out root)
    result, _ = ems.activation(ems.folder(), live=live)
    for p in ems.products(result, EMS_AOIS):
        if p.delivered:
            net.fetch(p.url, p.path(ems.folder()), live=live, timeout=900)
    fx.clone(mf.folder() / "flexth", live=live)


def gfm_items(domain: Any, *, live: bool) -> list[dict[str, Any]]:
    """GFM items of the passes used: within ``PASS_MINUTES`` after each pass start."""
    feats = stac_answer("gfm", mf.EODC_STAC, "GFM", "2026", domain, live)
    starts = [sat.parse_time(p + ":00Z") for p in GFM_PASSES]
    out = []
    for f in feats:
        t = sat.parse_time(f["properties"]["datetime"])
        if any(0 <= (t - s).total_seconds() <= (PASS_MINUTES + 1) * 60 for s in starts):
            out.append(f)
    return sorted(out, key=lambda f: f["id"])


# ---------------------------------------------------------------------------- inventory
EARTHDATA = "needs an account: NASA Earthdata Login"
CDSE_DOWNLOAD = "search open; download needs an account: Copernicus Data Space Ecosystem"
#: sources checked by hand on CHECKED_ON (web reads by a Sonnet subagent, listed in the report):
#: (event, source, sensor, product, time or "", access, usability, address)
HAND_CHECKED = (
    (
        "2000",
        "Spaliviero, De Dapper and Maló 2014 (NHESS 14, 2027-2039), figure 2",
        "Radarsat-1",
        "image of 28 Feb 2000 showing the maximum extent",
        "2000-02-28T12:00:00Z",
        "open paper (CC BY 4.0)",
        "not usable: a figure in the paper, no data supplement",
        "https://doi.org/10.5194/nhess-14-2027-2014",
    ),
    (
        "2000",
        "Spaliviero et al. 2014, figure 3 (source: INGC et al. 2003)",
        "not stated",
        "maximum extent of the 2000 floods",
        "",
        "open paper",
        "not usable: a figure; the INGC 2003 atlas was not found online",
        "https://doi.org/10.5194/nhess-14-2027-2014",
    ),
    (
        "2000",
        "Dartmouth Flood Observatory archive 2000-3",
        "Radarsat ScanSAR, Landsat 7",
        "image maps of 23 Feb and a composite to 1 Mar 2000",
        "",
        "archive pages gone (HTTP 404)",
        "not usable: image maps only, the old archive returns 404",
        "https://floodobservatory.colorado.edu/wiki/FloodReport:Report-001583",
    ),
    (
        "2000",
        "Global Flood Database v1",
        "MODIS",
        "DFO 1583 (Mozambique, 26 Jan to 27 Mar 2000)",
        "",
        "open bucket, no login",
        "not available: no DFO 1583 file in the bucket (913 events "
        "listed; MODIS Terra data begin 24 Feb 2000)",
        mf.GFD_LISTING,
    ),
    (
        "2000",
        "WFP, Limpopo basin area of flood inundation (1 Mar 2000)",
        "not stated",
        "PDF map",
        "2000-03-01T12:00:00Z",
        "ReliefWeb (refused automated reads)",
        "not usable: a PDF map",
        "https://reliefweb.int/map/mozambique/"
        "limpopo-basin-mozambique-area-flood-inundation-1-mar-2000",
    ),
    (
        "2000",
        "International Charter",
        "-",
        "no activation",
        "",
        "-",
        "not available: the Charter began operating in November 2000",
        "",
    ),
    (
        "2013",
        "NASA Earth Observatory, 'Close-up of flooding in Mozambique'",
        "ASTER (Terra)",
        "false-colour GeoTIFF mozambique_ast_2013025_geo.tif",
        "2013-01-25T07:54:33Z",
        "open (NASA)",
        "not usable as an extent: an RGB picture with no water classification; "
        "covers about a third of the domain's width",
        "https://science.nasa.gov/earth/"
        "earth-observatory/close-up-of-flooding-in-mozambique-80297/",
    ),
    (
        "2013",
        "International Charter activation 'Floods in Mozambique' (21 Jan 2013)",
        "TerraSAR-X, SPOT-5, FORMOSAT-2, Radarsat-2",
        "7 value-added products by UNITAR/UNOSAT",
        "",
        "thumbnails only",
        "the vector data are the UNOSAT FL20130121MOZ layers",
        "https://disasterscharter.org/web/guest/activations/-/article/floods-in-mozambi-16",
    ),
    (
        "2026",
        "International Charter activation 1015 (25 Jan 2026)",
        "several",
        "9 products incl. UNOSAT 'Limpopo River (Chokwe)' (5 Feb) and 'River flood depth "
        "estimate of Gaza Province' (10 Feb)",
        "",
        "product pages only (JavaScript)",
        "not obtained: no data download found for the 5 Feb and 10 Feb products",
        "https://disasterscharter.org/activations/flood-in-mozambique-activation-1015-",
    ),
    (
        "2026",
        "WFP ADAM flood event FL-20260120-MOZ-00 (HDX)",
        "not stated",
        "moz_wfpadam_flood_20260120.zip (GeoTIFF)",
        "2026-01-20T12:00:00Z",
        "open (HDX, CC BY-SA)",
        "not used: the sensor and source of the extent are not stated "
        "(the report PDF was not read)",
        "https://data.humdata.org/dataset/moz-flood-fl-20260120-moz-00",
    ),
    (
        "2026",
        "NASA LANCE MODIS and VIIRS near-real-time flood products (MCDWD, VCDWD)",
        "MODIS, VIIRS",
        "-",
        "",
        "open, no login",
        "not available: the archive holds about the last week only (earliest granule 9 Dec 2026)",
        "https://nrt3.modaps.eosdis.nasa.gov/",
    ),
    (
        "2026",
        "NOAA VIIRS flood maps (noaa-nesdis-n20-pds, VIIRS_VFM_MWS_MOSAIC)",
        "VIIRS",
        "-",
        "",
        "open bucket",
        "not available: holds September to December 2026 only",
        "",
    ),
    (
        "2026",
        "ALOS-2 and other L-band archives",
        "PALSAR-2",
        "-",
        "",
        "not verified",
        "not checked in the time box (JAXA archive; licence not verified, requirements section 6)",
        "",
    ),
)


def _row(
    event: str,
    source: str,
    sensor: str,
    product: str,
    when: str,
    access: str,
    usability: str,
    share: float | None = None,
    cloud: float | None = None,
    note: str = "",
) -> dict[str, Any]:
    t = sat.parse_time(when) if when else None
    return {
        "event": event,
        "source": source,
        "sensor": sensor,
        "product": product,
        "time_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else "",
        "days_from_peak": round(sat.days_from_peak(sat.EVENTS[event], t), 2) if t else None,
        "domain_share": None if share is None else round(share, 4),
        "cloud_percent": cloud,
        "access": access,
        "usability": usability,
        "note": note,
    }


def inventory(domain: Any, layers: list[Layer]) -> list[dict[str, Any]]:
    """Every acquisition over the domain in the three windows (module docstring, step 1)."""
    rows: list[dict[str, Any]] = []
    built = {lay.product: lay.id for lay in layers}

    def used(product: str) -> str | None:
        return next((v for k, v in built.items() if product in k), None)

    for ev in sat.EVENTS:
        # Landsat (Planetary Computer)
        for a in sat.passes(
            sat.stac_rows(
                stac_answer("landsat_c2_l2", mf.PC_STAC, "landsat-c2-l2", ev, domain, False),
                event=ev,
                source="USGS Landsat C2 L2 (Planetary Computer)",
                sensor="Landsat",
                access="open, no login (anonymous token)",
                domain=domain,
            ),
            minutes=PASS_MINUTES,
            domain=domain,
        ):
            ids = a.product.split(" + ")
            platform = ids[0][:4]
            lid = used(ids[0])
            if lid:
                u = f"used: layer {lid} (lab water map)"
            elif a.cloud is not None and a.cloud >= 90:
                u = "not usable: scene cloud cover 90% or more"
            elif ev == "2026":
                u = (
                    "not built: 2026 has published extents nearer the peak; "
                    "own optical maps cut with Sentinel-2"
                )
            else:
                u = "not built: one Landsat pass per event, the clearest nearest the peak"
            rows.append(
                {
                    **a.row(),
                    "sensor": {
                        "LE07": "Landsat 7 ETM+",
                        "LT05": "Landsat 5 TM",
                        "LC08": "Landsat 8 OLI",
                        "LC09": "Landsat 9 OLI-2",
                    }.get(platform, platform),
                    "usability": u,
                }
            )
        if ev in ("2000", "2013"):
            for a in sat.stac_rows(
                stac_answer("modis_09q1", mf.PC_STAC, "modis-09Q1-061", ev, domain, False),
                event=ev,
                source="MODIS MOD09Q1/MYD09Q1 8-day 250 m (Planetary Computer)",
                sensor="MODIS",
                access="open, no login",
                domain=domain,
            ):
                u = (
                    "not built: MODIS for 2013 is the plan's second cut; the Global Flood Database "
                    "holds the MODIS extent"
                    if ev == "2013"
                    else "not built: an 8-day composite mixes dates across the peak; daily "
                    "MOD09GQ needs an account"
                )
                rows.append(
                    {
                        **a.row(),
                        "usability": u,
                        "note": f"8-day {a.note}; time is the composite start",
                    }
                )
        for name, short, _v, events in CMR_SEARCHES:
            if ev not in events:
                continue
            entries = cmr_answer(name, short, _v, ev, domain, False)
            label = {
                "cmr_mod09gq": (
                    "MODIS Terra daily surface reflectance MOD09GQ (LP DAAC)",
                    "MODIS Terra",
                ),
                "cmr_myd09gq": (
                    "MODIS Aqua daily surface reflectance MYD09GQ (LP DAAC)",
                    "MODIS Aqua",
                ),
                "cmr_aster_l1t": ("ASTER L1T (LP DAAC)", "ASTER VNIR"),
                "cmr_nisar_gcov": ("NISAR L2 GCOV beta (ASF DAAC)", "NISAR L-SAR"),
                "cmr_swot_riversp": ("SWOT L2 HR RiverSP (PO.DAAC)", "SWOT KaRIn"),
            }[name]
            got = sat.cmr_rows(
                entries, event=ev, source=label[0], sensor=label[1], access=EARTHDATA, domain=domain
            )
            if name == "cmr_swot_riversp":
                got = sat.passes(got, minutes=30, domain=domain)
            for a in got:
                u = {
                    "cmr_mod09gq": "not built: needs an account; MODIS cut for 2013, the open "
                    "8-day composite noted above",
                    "cmr_myd09gq": "not built: needs an account; MODIS cut for 2013",
                    "cmr_aster_l1t": "not built: needs an account; ASTER has had no SWIR since "
                    "2008",
                    "cmr_nisar_gcov": "not built: own NISAR water maps are the plan's first cut; "
                    "needs an account",
                    "cmr_swot_riversp": "water levels, not an extent: for the M9 level check; "
                    "needs an account",
                }[name]
                rows.append({**a.row(), "usability": u})
        if ev == "2026":
            for a in sat.passes(
                sat.stac_rows(
                    stac_answer("sentinel1_grd", mf.CDSE_STAC, "sentinel-1-grd", ev, domain, False),
                    event=ev,
                    source="Sentinel-1 GRD (Copernicus Data Space)",
                    sensor="Sentinel-1 C-SAR",
                    access=CDSE_DOWNLOAD,
                    domain=domain,
                ),
                minutes=PASS_MINUTES,
                domain=domain,
            ):
                t = a.time.strftime("%Y-%m-%dT%H:%M")
                via = [
                    lay.id
                    for lay in layers
                    if lay.event == "2026"
                    and lay.time is not None
                    and abs((lay.time - a.time).total_seconds()) < 3600
                    and "Sentinel-1" in lay.sensor
                ]
                u = (
                    f"used through {', '.join(via)}"
                    if via
                    else "not built: no own Sentinel-1 map; GFM and EMSR857 map these passes"
                )
                rows.append({**a.row(), "usability": u, "note": f"pass {t}"})
            for a in sat.passes(
                sat.stac_rows(
                    stac_answer("sentinel2_l2a", mf.CDSE_STAC, "sentinel-2-l2a", ev, domain, False),
                    event=ev,
                    source="Sentinel-2 L2A (Copernicus Data Space)",
                    sensor="Sentinel-2 MSI",
                    access=CDSE_DOWNLOAD + " (also open on Planetary Computer)",
                    domain=domain,
                ),
                minutes=PASS_MINUTES,
                domain=domain,
            ):
                rows.append(
                    {
                        **a.row(),
                        "usability": "not built: own Sentinel-2 water maps are the plan's first "
                        "cut",
                    }
                )
            gfm = sat.stac_rows(
                stac_answer("gfm", mf.EODC_STAC, "GFM", ev, domain, False),
                event=ev,
                source="Copernicus EMS Global Flood Monitoring (EODC)",
                sensor="Sentinel-1 (GFM)",
                access="open, no login",
                domain=domain,
            )
            for a in sat.passes(gfm, minutes=PASS_MINUTES, domain=domain):
                lid = next(
                    (
                        lay.id
                        for lay in layers
                        if lay.id.startswith("gfm_")
                        and lay.time
                        and abs((lay.time - a.time).total_seconds()) < 120
                    ),
                    None,
                )
                u = f"used: layer {lid}" if lid else "not built: three GFM passes nearest the peak"
                n = len(a.product.split(" + "))
                rows.append(
                    {
                        **a.row(),
                        "product": f"{n} items, first {a.product.split(' + ')[0]}",
                        "usability": u,
                        "note": "domain share from the Equi7 tile footprints, not the swath",
                    }
                )
            result, _ = ems.activation(ems.folder(), live=False)
            for aoi in result["aois"]:
                g = ems.aoi_extent(result, aoi["number"])
                share = sat.domain_share(g, domain)
                if share <= 0:
                    continue
                for p in ems.products(result, [aoi["number"]]):
                    lid = f"ems_{p.id}" if any(lay.id == f"ems_{p.id}" for lay in layers) else None
                    if lid:
                        u = f"used: layer {lid}"
                    elif p.delivered and p.kind in ("FEP", "DEL"):
                        u = "not used: the product's mapped area does not meet the domain"
                    elif not p.delivered:
                        u = f"not produced (status {p.status})"
                    elif p.kind == "GRA":
                        u = "not used: damage grading of a structure, no flood delineation"
                    else:
                        u = "not used: the product could not be read (see the notes)"
                    rows.append(
                        _row(
                            ev,
                            "Copernicus EMS rapid mapping EMSR857 (no login)",
                            ", ".join(sorted({i["sensorName"] for i in p.images})),
                            p.label,
                            (p.first_image + "Z") if p.first_image else "",
                            "open, no login",
                            u,
                            share=share,
                            note="share is the AOI's dashboard extent",
                        )
                    )
        for lay in layers:
            if lay.event == ev and (lay.id.startswith("unosat_") or lay.id.startswith("gfd_")):
                rows.append(
                    _row(
                        ev,
                        lay.source,
                        lay.sensor,
                        lay.product,
                        lay.time.strftime("%Y-%m-%dT%H:%M:%SZ") if lay.time else "",
                        "open, no login",
                        f"used: layer {lay.id}" + (" (benchmark-only)" if lay.benchmark else ""),
                        share=lay.numbers.get("domain_share"),
                        note=lay.time_note,
                    )
                )
        for h in HAND_CHECKED:
            if h[0] == ev:
                rows.append(
                    _row(
                        h[0],
                        h[1],
                        h[2],
                        h[3],
                        h[4],
                        h[5],
                        h[6],
                        note=f"checked {CHECKED_ON}; {h[7]}",
                    )
                )
    return rows


# ---------------------------------------------------------------------------- layers
@dataclass
class Layer:
    """One extent: one source, one acquisition (or one composite), never merged."""

    id: str
    event: str
    source: str
    sensor: str
    product: str
    time: datetime | None
    time_note: str
    licence: str
    redistribute: bool
    card: str
    flood: np.ndarray  # mapped flood on the grid (permanent water not yet removed)
    valid: np.ndarray  # where the source looked
    kind: str = "published"  # published, lab-made, benchmark
    note: str = ""
    span: tuple[str, str] | None = None  # composites: first and last day
    numbers: dict[str, Any] = field(default_factory=dict)

    @property
    def benchmark(self) -> bool:
        return self.kind == "benchmark"

    def days_from_peak(self) -> float | None:
        if self.time is None:
            return None
        return round(sat.days_from_peak(sat.EVENTS[self.event], self.time), 2)

    def folder(self) -> Path:
        if self.benchmark:
            return mf.benchmark_folder() / "layers" / self.id
        return mf.event_folder(self.event) / "layers" / self.id


@dataclass
class Context:
    grid: xt.UtmGrid
    domain_ll: Any
    domain_utm: Any
    domain: np.ndarray
    permanent: np.ndarray
    notes: list[str] = field(default_factory=list)
    failed: list[dict[str, str]] = field(default_factory=list)


def ems_layers(ctx: Context) -> list[Layer]:
    import shapely

    result, _ = ems.activation(ems.folder(), live=False)
    out = []
    for p in ems.products(result, EMS_AOIS):
        if not p.delivered or p.kind not in ("FEP", "DEL"):
            continue
        z = p.path(ems.folder())
        try:
            lay = ems.read(z)
        except Exception as error:  # noqa: BLE001  recorded, the layer is skipped
            ctx.failed.append({"layer": f"ems_{p.id}", "why": f"{type(error).__name__}: {error}"})
            continue
        coverage = shapely.difference(
            shapely.intersection(lay.aoi, lay.post_footprint), lay.not_analysed
        )
        flood = xt.rasterize_utm(xt.to_utm(lay.observed), ctx.grid)
        valid = xt.rasterize_utm(xt.to_utm(coverage), ctx.grid) | flood
        sensors = sorted({i["sensorName"] for i in p.images})
        out.append(
            Layer(
                id=f"ems_{p.id}",
                event="2026",
                source=f"Copernicus EMS rapid mapping EMSR857, product {p.label}",
                sensor=", ".join(sensors),
                product=f"{p.id} ({p.kind}, AOI {p.aoi:02d} {p.aoi_name}, version {p.version})",
                time=sat.parse_time(p.first_image + "Z"),
                time_note="first post-event image of the product (activation record)",
                licence="CEMS On-Demand Mapping terms: free reproduction, distribution and "
                "adaptation with a source notice ('Copernicus Emergency Management Service "
                "(© European Union)')",
                redistribute=True,
                card="copernicus-ems-emsr857",
                flood=flood,
                valid=valid,
                note=f"observedEventA only (modelled flood not used); {lay.observed_features} "
                "polygons",
            )
        )
    return out


def gfm_layers(ctx: Context, domain_ll: Any) -> list[Layer]:
    items = gfm_items(domain_ll, live=False)
    out = []
    for start in GFM_PASSES:
        t0 = sat.parse_time(start + ":00Z")
        group = [
            f
            for f in items
            if 0
            <= (sat.parse_time(f["properties"]["datetime"]) - t0).total_seconds()
            <= (PASS_MINUTES + 1) * 60
        ]
        if not group:
            ctx.failed.append({"layer": f"gfm {start}", "why": "no GFM item in the catalogue"})
            continue
        flood = np.zeros((ctx.grid.height, ctx.grid.width), bool)
        valid = np.zeros_like(flood)
        for f in group:
            pth = mf.gfm_paths(f)
            fl = xt.read_onto(str(pth["ensemble_flood_extent"]), ctx.grid, nodata=255)
            ex = xt.read_onto(str(pth["exclusion_mask"]), ctx.grid, nodata=255)
            ff, vv = xt.gfm_layers(fl, ex)
            flood |= ff
            valid |= vv
        times = sorted(f["properties"]["datetime"] for f in group)
        out.append(
            Layer(
                id="gfm_" + start.replace("-", "").replace(":", "").replace("T", "t"),
                event="2026",
                source="Copernicus EMS Global Flood Monitoring (GFM), ensemble flood extent",
                sensor="Sentinel-1 IW, VV (GFM v"
                + str(group[0]["properties"].get("processing:version", "?"))
                + ")",
                product=f"{len(group)} items: " + ", ".join(f["id"] for f in group),
                time=sat.parse_time(times[0]),
                time_note=f"first sub-scene of the pass; last {times[-1]}",
                licence="Copernicus EMS terms (free, full and open; source to be acknowledged); "
                "the GFM terms page itself could not be read (JavaScript)",
                redistribute=True,
                card="copernicus-ems-gfm",
                flood=flood,
                valid=valid | flood,
                note="ensemble_flood_extent 1 = flood; exclusion_mask 1 and value 255 not "
                "valid; reference water not removed by this lab (GFM's flood excludes its own "
                "reference water)",
            )
        )
    return out


def _zip_members(z: Path) -> list[str]:
    import zipfile

    with zipfile.ZipFile(z) as f:
        return sorted(f.namelist())


def _read_vector(z: Path, member: str) -> Any:
    import pyogrio

    frame = pyogrio.read_dataframe(f"/vsizip/{z}/{member}")
    if frame.crs is not None and frame.crs.to_epsg() != 4326:
        frame = frame.to_crs(4326)
    return frame


def unosat_layers(ctx: Context, event: str) -> list[Layer]:
    import shapely

    z = mf.unosat_2013_path() if event == "2013" else mf.unosat_2026_path()
    members = [m for m in _zip_members(z) if m.lower().endswith(".shp")]
    crisis = [m for m in members if "_crisis" in m.lower() or "_waterextent_" in m.lower()]
    out = []
    for m in crisis:
        stem = m.rsplit("/", 1)[-1][:-4]
        pair = (
            stem.lower().replace("_crisis", "_extent").replace("_waterextent_", "_analysisextent_")
        )
        extent = next((x for x in members if x.rsplit("/", 1)[-1][:-4].lower() == pair), None)
        frame = _read_vector(z, m)
        if not frame.geometry.total_bounds.size or not shapely.intersects(
            shapely.box(*frame.geometry.total_bounds), ctx.domain_ll
        ):
            ctx.notes.append(f"UNOSAT {event} {stem}: outside the domain, not used")
            continue
        stats = {}
        for col in (
            "Water_Stat",
            "Water_Clas",
            "Sensor_ID",
            "Sensor_Dat",
            "SensorDate",
            "Confidence",
            "Field_Vali",
            "StaffID",
            "EventCode",
        ):
            if col in frame:
                stats[col] = {
                    str(k): int(v) for k, v in frame[col].astype(str).value_counts().items()
                }
        ctx.notes.append(f"UNOSAT {event} {stem}: {len(frame)} features, attributes {stats}")
        out.append({"member": m, "extent": extent, "stem": stem, "frame": frame, "stats": stats})
    layers = []
    for c in out:
        frame = c["frame"]
        status = frame["Water_Stat"].astype(str) if "Water_Stat" in frame else None
        if status is not None and status.str.contains("Decreas|No Water", case=False).all():
            ctx.notes.append(
                f"UNOSAT {event} {c['stem']}: every polygon is "
                f"'{status.iloc[0]}', a recession layer; not used as a flood extent"
            )
            continue
        # burnt part by part: rasterizing needs no valid geometry, and make_valid on a
        # one-feature layer of thousands of rings takes hours
        parts = [
            xt.to_utm(p) for g in frame.geometry if g is not None for p in shapely.get_parts(g)
        ]
        flood = xt.rasterize_utm(parts, ctx.grid)
        if c["extent"]:
            ext = [
                xt.to_utm(p)
                for g in _read_vector(z, c["extent"]).geometry
                for p in shapely.get_parts(g)
            ]
            valid = xt.rasterize_utm(ext, ctx.grid) | flood
            cov_note = f"coverage from {c['extent'].rsplit('/', 1)[-1]}"
        else:
            valid = flood.copy()
            cov_note = "no footprint layer in the archive: coverage taken as the flood itself"
        layers.append((c, flood, valid, cov_note))
    result = []
    for c, flood, valid, cov_note in layers:
        meta = unosat_meta(event, c["stem"], c["stats"], ctx.domain_ll)
        result.append(
            Layer(
                id=f"unosat_{meta['slug']}",
                event=event,
                source=f"UNITAR/UNOSAT {meta['code']}, layer {c['stem']}",
                sensor=meta["sensor"],
                product=f"{z.name}: {c['member']}",
                time=meta["time"],
                time_note=meta["time_note"],
                licence=meta["licence"],
                redistribute=True,
                card=meta["card"],
                flood=flood,
                valid=valid,
                note=f"{cov_note}; {len(c['frame'])} polygons; 'preliminary, not yet field "
                "validated'",
            )
        )
    return result


def s1_pass_time(day: str, domain_ll: Any) -> datetime | None:
    """The time of the only Sentinel-1 pass over the domain on ``day`` (CDSE catalogue)."""
    rows = sat.stac_rows(
        stac_answer("sentinel1_grd", mf.CDSE_STAC, "sentinel-1-grd", "2026", domain_ll, False),
        event="2026",
        source="S1",
        sensor="S1",
        access="",
        domain=domain_ll,
    )
    times = sorted({r.time for r in rows if r.time.strftime("%Y%m%d") == day})
    if not times or (times[-1] - times[0]).total_seconds() > PASS_MINUTES * 60:
        return None
    return times[0]


def unosat_meta(event: str, stem: str, stats: dict[str, Any], domain_ll: Any) -> dict[str, Any]:
    """Sensor, time and licence of a UNOSAT layer (from its attributes and the dataset pages)."""
    if event == "2013":
        sensors = list(stats.get("Sensor_ID", {}))
        day = re.search(r"_(\d{8})_", stem).group(1)
        return {
            "code": "FL20130121MOZ",
            "slug": stem.lower().replace("unosat_", "").replace("_crisis", ""),
            "sensor": ", ".join(sensors),
            "time": datetime.strptime(day + "12", "%Y%m%d%H").replace(tzinfo=UTC),
            "time_note": "date only (attribute Sensor_Dat); time of day not in the data, noon UTC "
            "assumed (half a day either way)",
            "licence": "CC BY-SA 3.0 (UNOSAT map footer of FL20130121MOZ); source imagery "
            "copyright as stated on the maps (TerraSAR-X: DLR)",
            "card": "unosat-fl20130121moz",
        }
    day = re.search(r"S1_(\d{8})_", stem).group(1)
    t = s1_pass_time(day, domain_ll)
    return {
        "code": "FL20251229MOZ",
        "slug": f"s1_{day}",
        "sensor": "Sentinel-1 (SensorID code 42 in the layer)",
        "time": t or datetime.strptime(day + "12", "%Y%m%d%H").replace(tzinfo=UTC),
        "time_note": "date from the layer name and Sensor_Dat; time of day inferred as the only "
        "Sentinel-1 pass over the domain that day in the Copernicus Data Space catalogue"
        if t
        else "date only; noon UTC assumed",
        "licence": "CC BY-SA (HDX dataset licence, UNOSAT); 'preliminary, not yet validated in "
        "the field'",
        "card": "unosat-fl20251229moz",
    }


def landsat_layers(ctx: Context, domain_ll: Any) -> list[Layer]:
    """Lab-made water maps from Landsat 7 ETM+ (MNDWI, module ``extents``), one per pass."""
    out = []
    for event, ids in LANDSAT_PASSES.items():
        items = {
            f["id"]: f
            for f in stac_answer(
                "landsat_c2_l2", mf.PC_STAC, "landsat-c2-l2", event, domain_ll, False
            )
        }
        water = np.zeros((ctx.grid.height, ctx.grid.width), bool)
        valid = np.zeros_like(water)
        clouds = []
        for i in ids:
            pth = mf.landsat_paths(i)
            g = xt.read_onto(str(pth["green"]), ctx.grid, nodata=0)
            sw = xt.read_onto(str(pth["swir16"]), ctx.grid, nodata=0)
            qa = xt.read_onto(str(pth["qa"]), ctx.grid, nodata=1)
            w, v = xt.landsat_water(
                g,
                sw,
                qa,
                threshold=MNDWI_THRESHOLD,
                cirrus=items[i]["properties"]["platform"] in ("landsat-8", "landsat-9"),
            )
            new = v & ~valid
            water |= w & new
            valid |= v
            clouds.append(items[i]["properties"].get("eo:cloud_cover"))
        t = min(sat.parse_time(items[i]["properties"]["datetime"]) for i in ids)
        slc = " SLC-off: the scan-line gaps are not valid." if event == "2013" else ""
        out.append(
            Layer(
                id=f"landsat7_{t:%Y%m%d}",
                event=event,
                source="Lab water map from USGS Landsat Collection 2 Level-2 (MNDWI above "
                f"{MNDWI_THRESHOLD}), via Microsoft Planetary Computer",
                sensor="Landsat 7 ETM+",
                product=" + ".join(ids),
                time=t,
                time_note="scene centre time of the first scene (STAC datetime)",
                licence="Landsat: public domain (USGS EROS); this lab's water map is "
                "released with the repository",
                redistribute=True,
                card="landsat-c2-l2",
                flood=water,
                valid=valid,
                kind="lab-made",
                note=f"scene cloud cover {clouds} %; QA_PIXEL fill, dilated cloud, cloud and "
                "cloud shadow masked; open water only, flooded vegetation missed." + slc,
            )
        )
    return out


def gfd_layers(ctx: Context) -> list[Layer]:
    """Global Flood Database event DFO 4023 (benchmark-only: CC BY-NC 4.0)."""
    import zipfile

    z = mf.gfd_path()
    tif = next(n for n in zipfile.ZipFile(z).namelist() if n.lower().endswith(".tif"))
    vsi = f"/vsizip/{z}/{tif}"
    import rasterio

    with rasterio.open(vsi) as src:
        names = list(src.descriptions)
    band = {n: i + 1 for i, n in enumerate(names)}
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling

    def read(b: int) -> np.ndarray:
        with (
            rasterio.open(vsi) as src,
            WarpedVRT(
                src,
                crs=ctx.grid.crs,
                transform=ctx.grid.transform(),
                width=ctx.grid.width,
                height=ctx.grid.height,
                resampling=Resampling.nearest,
                nodata=-1,
            ) as vrt,
        ):
            return vrt.read(b)

    flooded = read(band.get("flooded", 1))
    clear = read(band.get("clear_views", 3))
    valid = clear > 0
    return [
        Layer(
            id="gfd_dfo4023",
            event="2013",
            source="Global Flood Database v1 (Tellman et al. 2021), event DFO 4023",
            sensor="MODIS Terra and Aqua, 3-day composites, 250 m",
            product=f"{z.name}: {tif}",
            time=None,
            time_note="maximum over the event window 17 Jan to 4 Mar 2013, not a snapshot",
            licence="CC BY-NC 4.0 (LICENSE.txt in the archive): benchmark-only here",
            redistribute=False,
            card="global-flood-database-v1",
            flood=valid & (flooded == 1),
            valid=valid,
            kind="benchmark",
            span=("2013-01-17", "2013-03-04"),
            note=f"bands {names}; valid where clear_views > 0",
        )
    ]


def permanent_water(grid: xt.UtmGrid) -> np.ndarray:
    t = xt.read_onto(str(mf.gsw_path()), grid, nodata=255)
    return xt.gsw_permanent(t)


# ---------------------------------------------------------------------------- per layer
def write_tif(path: Path, data: np.ndarray, grid: xt.UtmGrid, nodata: Any = None) -> None:
    import rasterio

    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part.tif")
    with rasterio.open(part, "w", **grid.profile(str(data.dtype), nodata)) as dst:
        dst.write(data, 1)
    os.replace(part, path)


def outline_path(layer: Layer) -> Path:
    sub = ho.HOLDOUT_DIR if layer.event == "2026" else layer.event
    return DATA / sub / f"m6_{layer.event}_{layer.id}.geojson"


def _round(geom: Any, digits: int = 5) -> Any:
    import shapely

    # coordinates rounded in place (about 1 m); no topology work on outlines of many patches
    return shapely.transform(geom, lambda xy: np.round(xy, digits))


def layer_properties(layer: Layer) -> dict[str, Any]:
    n = layer.numbers
    return {
        "id": layer.id,
        "event": layer.event,
        "source": layer.source,
        "sensor": layer.sensor,
        "product": layer.product,
        "kind": layer.kind,
        "acquired_utc": None if layer.time is None else layer.time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "time_note": layer.time_note,
        "span": list(layer.span) if layer.span else None,
        "days_from_peak": layer.days_from_peak(),
        "reported_peak": [
            sat.EVENTS[layer.event].peak_first.isoformat(),
            sat.EVENTS[layer.event].peak_last.isoformat(),
        ],
        "domain_share": n.get("domain_share"),
        "judged": n.get("judged"),
        "flood_km2_in_domain": n.get("flood_km2"),
        "licence": layer.licence,
        "data_card": f"docs/flood/data-cards/{layer.card}.md",
        "note": layer.note,
    }


def write_outline(layer: Layer, flood_poly: Any, cover_poly: Any) -> dict[str, Any]:
    import shapely

    from lab_common.io import write_text_atomic

    props = layer_properties(layer)
    features = [
        {
            "type": "Feature",
            "properties": {**props, "role": "flood"},
            "geometry": shapely.geometry.mapping(_round(xt.to_lonlat(flood_poly))),
        },
        {
            "type": "Feature",
            "properties": {"id": layer.id, "role": "coverage edge"},
            "geometry": shapely.geometry.mapping(_round(xt.to_lonlat(cover_poly))),
        },
    ]
    doc = {"type": "FeatureCollection", "features": features}
    path = outline_path(layer)
    write_text_atomic(path, json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    return {
        "path": str(path.relative_to(paths.ROOT)),
        "bytes": path.stat().st_size,
        "sha256": net.sha256(path),
    }


def run_flexth(
    layer: Layer, ctx: Context, dtm: np.ndarray, script: str, flood_nf: np.ndarray, seen: np.ndarray
) -> dict[str, Any]:
    """FLEXTH over the layer's window (coverage in the domain plus a margin)."""
    rows, cols = np.nonzero(seen)
    g = ctx.grid
    w = g.west + cols.min() * g.res - FLEXTH_MARGIN_M
    e = g.west + (cols.max() + 1) * g.res + FLEXTH_MARGIN_M
    n = g.north - rows.min() * g.res + FLEXTH_MARGIN_M
    s_ = g.north - (rows.max() + 1) * g.res - FLEXTH_MARGIN_M
    win = g.window((w, s_, e, n))
    r0, c0 = win.offset_in(g)
    sl = (slice(r0, r0 + win.height), slice(c0, c0 + win.width))
    base = layer.folder() / "flexth"
    if base.exists():
        shutil.rmtree(base)
    inp, out = base / "in", base / "out"
    out.mkdir(parents=True)
    write_tif(inp / "flood.tif", (flood_nf[sl] & seen[sl]).astype(np.uint8), win)
    write_tif(inp / "dtm.tif", dtm[sl].astype(np.float32), win, nodata=float("nan"))
    write_tif(inp / "exclusion.tif", (~seen[sl]).astype(np.uint8), win)
    write_tif(inp / "permanent_water.tif", ctx.permanent[sl].astype(np.uint8), win)
    runner = base / "FLEXTH_run.py"
    runner.write_text(fx.prepare(script, inp, out), encoding="utf-8")
    done = fx.run(runner, base)
    done["window_pixels"] = [win.height, win.width]
    wd_files = sorted(out.glob("WD_*.tif"))
    if done["returncode"] != 0 or not wd_files:
        done["error"] = "FLEXTH failed: " + done["stderr_tail"][-300:]
        return done
    import rasterio

    with rasterio.open(wd_files[0]) as src:
        wd = src.read(1)
    depth = fx.depth_m(wd)
    full = np.full((g.height, g.width), np.nan, np.float32)
    full[sl] = depth
    write_tif(layer.folder() / "depth_m.tif", depth, win, nodata=float("nan"))
    observed = flood_nf & seen
    enhanced = (wd > 0) & (wd != fx.PERMANENT)
    dom = ctx.domain[sl]
    done.update(
        {
            "depth_tif": _relative(layer.folder() / "depth_m.tif"),
            "wd_file": wd_files[0].name,
            "observed_depth": fx.summary(full, observed),
            "enhanced_km2_in_domain": round(float((enhanced & dom).sum()) * g.res**2 / 1e6, 2),
            "enhanced_depth": fx.summary(depth, enhanced & dom),
            "share_at_wd_star": round(
                float(((wd == 10) & observed[sl]).sum()) / max(1, int(observed.sum())), 4
            ),
        }
    )
    layer.numbers["depth_preview"] = full[::8, ::8].copy()
    return done


def process(layer: Layer, ctx: Context, dtm: np.ndarray, script: str, *, run: bool) -> None:
    flood_nf = layer.flood & ~ctx.permanent & ctx.domain
    seen = layer.valid & ctx.domain
    px = ctx.grid.res**2 / 1e6
    share = xt.share(layer.valid, ctx.domain)
    layer.numbers.update(
        {
            "domain_share": round(share, 4),
            "judged": share >= COVERAGE_JUDGED,
            "flood_km2": round(float((flood_nf & seen).sum()) * px, 2),
            "flood_km2_with_permanent": round(float((layer.flood & seen).sum()) * px, 2),
            "flood_share_of_seen": round(
                float((flood_nf & seen).sum()) / max(1, int(seen.sum())), 4
            ),
        }
    )
    layer.numbers["preview_flood"] = (flood_nf & seen)[::8, ::8].copy()
    layer.numbers["preview_seen"] = seen[::8, ::8].copy()
    if not seen.any():
        layer.numbers["flexth"] = {"error": "no coverage in the domain"}
        return
    flood_poly = xt.outline(
        flood_nf & seen,
        ctx.grid,
        tolerance_m=OUTLINE_TOLERANCE_M,
        min_area_m2=OUTLINE_MIN_AREA_M2,
        block=OUTLINE_BLOCK,
    )
    cover_poly = xt.outline(
        seen,
        ctx.grid,
        tolerance_m=2 * OUTLINE_TOLERANCE_M,
        min_area_m2=20 * OUTLINE_MIN_AREA_M2,
        block=OUTLINE_BLOCK,
    )
    layer.numbers["outline_km2"] = round(flood_poly.area / 1e6, 2)
    if flood_poly.is_empty and cover_poly.is_empty:
        layer.numbers["outline"] = {
            "path": None,
            "why": "nothing to draw: no flood and no coverage patch of display size in the domain",
        }
    elif layer.redistribute and not layer.benchmark:
        layer.numbers["outline"] = write_outline(layer, flood_poly, cover_poly)
    else:
        layer.numbers["outline"] = {
            "path": None,
            "why": "licence does not allow redistribution "
            "(benchmark-only): not written under site/",
        }
    if run and flood_nf.any():
        layer.numbers["flexth"] = run_flexth(layer, ctx, dtm, script, flood_nf, seen)
    elif not flood_nf.any():
        layer.numbers["flexth"] = {"error": "no flood pixel in the domain"}


# ---------------------------------------------------------------------------- setup
def terrain_path() -> Path:
    return m5_fetch.folder() / "out" / "m5_terrain_corrected.tif"


def setup(domain_ll: Any) -> tuple[Context, np.ndarray]:
    grid = xt.grid_for(domain_ll.bounds, RES_M)
    dom_utm = xt.to_utm(domain_ll)
    dmask = xt.rasterize_utm(dom_utm, grid)
    perm = permanent_water(grid)
    dtm = xt.read_onto(str(terrain_path()), grid, nodata=np.nan, resampling="bilinear").astype(
        np.float32
    )
    dtm[~dmask] = np.nan
    return Context(
        grid=grid, domain_ll=domain_ll, domain_utm=dom_utm, domain=dmask, permanent=perm
    ), dtm


def flexth_script() -> tuple[str, str]:
    folder = mf.folder() / "flexth"
    commit = fx.clone(folder, live=False)
    return (folder / "FLEXTH.py").read_text(encoding="utf-8"), commit


# ---------------------------------------------------------------------------- tables
COLUMNS = (
    "event",
    "source",
    "sensor",
    "product",
    "time_utc",
    "days_from_peak",
    "domain_share",
    "cloud_percent",
    "access",
    "usability",
    "note",
)


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> dict[str, Any]:
    from lab_common.io import write_text_atomic

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(columns), lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in columns})
    write_text_atomic(path, buf.getvalue())
    return {
        "path": str(path.relative_to(paths.ROOT)),
        "rows": len(rows),
        "sha256": net.sha256(path),
    }


def acquisitions_path(event: str) -> Path:
    sub = ho.HOLDOUT_DIR if event == "2026" else event
    return DATA / sub / f"m6_acquisitions_{event}.csv"


def permanent_outline(ctx: Context) -> dict[str, Any]:
    import shapely

    from lab_common.io import write_text_atomic

    m = ctx.permanent & ctx.domain
    poly = xt.outline(
        m,
        ctx.grid,
        tolerance_m=OUTLINE_TOLERANCE_M,
        min_area_m2=OUTLINE_MIN_AREA_M2,
        block=OUTLINE_BLOCK,
    )
    km2 = float(m.sum()) * ctx.grid.res**2 / 1e6
    doc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "name": "M6 permanent-water mask, Chókwè domain",
                    "rule": "JRC Global Surface Water 1984-2021 v1.4, transitions classes 1 "
                    "(permanent), "
                    "2 (new permanent) and 7 (seasonal to permanent), on the M6 30 m UTM 36S grid",
                    "area_km2": round(km2, 2),
                    "licence": "free of charge, without restriction of use (Copernicus programme); "
                    "Source: EC JRC/Google; Pekel et al. 2016, Nature 540, 418-422",
                    "data_card": "docs/flood/data-cards/jrc-global-surface-water.md",
                },
                "geometry": shapely.geometry.mapping(_round(xt.to_lonlat(poly))),
            }
        ],
    }
    path = DATA / "m6_permanent_water.geojson"
    write_text_atomic(path, json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n")
    return {
        "path": str(path.relative_to(paths.ROOT)),
        "bytes": path.stat().st_size,
        "sha256": net.sha256(path),
        "area_km2": round(km2, 2),
        "share_of_domain": round(xt.share(ctx.permanent, ctx.domain), 4),
    }


def run_tests() -> dict[str, Any]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(  # noqa: S603  a fixed command
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *map(str, TESTS)],
        capture_output=True,
        text=True,
        cwd=paths.ROOT,
        env=env,
        check=False,
    )
    tail = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    summary = tail[-1] if tail else done.stdout[-200:]
    counts = {w: int(n) for n, w in re.findall(r"(\d+) (passed|failed|error|skipped)", summary)}
    return {
        "returncode": done.returncode,
        "summary": summary,
        "passed": counts.get("passed", 0),
        "failed": counts.get("failed", 0) + counts.get("error", 0),
        "skipped": counts.get("skipped", 0),
    }


def parameters(flexth_params: dict[str, Any], commit: str) -> list[Parameter]:
    P = Parameter
    out = [
        P(
            "grid",
            f"UTM 36S (EPSG:32736), {RES_M:.0f} m",
            "I",
            "metric grid for FLEXTH (projected CRS required); 30 m as GLO-30",
        ),
        P(
            "dem_for_flexth",
            "M5 GLO-30 corrected for trees and buildings (m5_terrain_corrected.tif, channel not "
            "burned), bilinear to the M6 grid",
            "I",
            "the brief: corrected GLO-30; the burned channel bed is not a floodplain level",
        ),
        P("peak_window_2000", "2000-02-26 to 2000-02-27", "I", sat.EVENTS["2000"].peak_source),
        P("peak_window_2013", "2013-01-23", "I", sat.EVENTS["2013"].peak_source),
        P("peak_window_2026", "2026-01-15 to 2026-01-16", "I", sat.EVENTS["2026"].peak_source),
        P(
            "days_from_peak_reference",
            "middle of the peak window",
            "I",
            "one reference per event; the window's half-width is the uncertainty",
        ),
        P(
            "inventory_windows",
            {k: [str(e.window_start), str(e.window_end)] for k, e in sat.EVENTS.items()},
            "P",
            "wide enough to hold the rise and the recession; not tuned",
        ),
        P(
            "mndwi_threshold",
            MNDWI_THRESHOLD,
            "I",
            "Xu 2006 (MNDWI): water above 0; not tuned to these scenes",
        ),
        P(
            "landsat_invalid_qa_bits",
            "0 fill, 1 dilated cloud, 3 cloud, 4 cloud shadow (2 cirrus for Landsat 8 and 9)",
            "S",
            "USGS Landsat C2 L2 Science Product Guide, QA_PIXEL bit table",
        ),
        P(
            "gfm_passes",
            list(GFM_PASSES),
            "I",
            "the GFM passes nearest the peak: before (14 Jan), at (16 Jan evening) and after (17 "
            "Jan morning)",
        ),
        P(
            "ems_aois",
            list(EMS_AOIS),
            "I",
            "EMSR857 areas of interest whose extents meet the domain with flood delineations "
            "(AOIs 11 and 12 are gradings)",
        ),
        P(
            "permanent_water_classes",
            list(xt.GSW_PERMANENT),
            "I",
            "GSW transitions classes permanent in the last year of the record (Data Users Guide "
            "v2021)",
        ),
        P(
            "coverage_judged_share",
            COVERAGE_JUDGED,
            "S",
            "requirements section 8: not judged when covering less than 20% of the domain",
        ),
        P("pass_minutes", PASS_MINUTES, "I", "scenes of one overpass are seconds apart"),
        P(
            "outline_tolerance_m",
            OUTLINE_TOLERANCE_M,
            "P",
            "simplification of committed outlines (one 90 m cell); not used in any score",
        ),
        P(
            "outline_min_area_m2",
            OUTLINE_MIN_AREA_M2,
            "P",
            "patches and holes under 5 ha dropped from outlines only; the outline's area is "
            "recorded beside the mask's",
        ),
        P(
            "outline_block",
            OUTLINE_BLOCK,
            "P",
            "outlines traced on 90 m majority cells, for display; areas and FLEXTH use the 30 m "
            "masks",
        ),
        P("outline_max_bytes", OUTLINE_MAX_BYTES, "P", "an outline small enough to commit"),
        P(
            "flexth_margin_m",
            FLEXTH_MARGIN_M,
            "P",
            "window around the coverage for each FLEXTH run",
        ),
        P("flexth_commit", commit, "S", "https://code.europa.eu/floods/floods-river/flexth"),
    ]
    for k, v in flexth_params.items():
        out.append(
            P(
                f"flexth.{k}",
                v,
                "S",
                "FLEXTH.py default, kept unchanged (Betterle and Salamon 2024)",
            )
        )
    return out


# ---------------------------------------------------------------------------- figures
def _tokens() -> dict[str, str]:
    from flood_lab.page_mozambique import TOKENS, token_colours

    names = ["--ink", "--ink-2", "--mute", "--rule", "--c1", "--c2", "--c3", "--c4", "--report"]
    return token_colours(TOKENS.read_text(encoding="utf-8"), names)


def _save(fig: Any, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.stem + ".part.png")
    fig.savefig(part, dpi=110, bbox_inches="tight")
    os.replace(part, path)
    return str(path.relative_to(paths.ROOT))


def figure_path(event: str | None, name: str) -> Path:
    if event == "2026":
        return FIGURES / ho.HOLDOUT_DIR / f"{name}_{event}.png"
    return FIGURES / (f"{name}_{event}.png" if event else f"{name}.png")


def _short(source: str) -> str:
    for key, label in (
        ("Landsat C2", "Landsat"),
        ("MODIS", "MODIS"),
        ("ASTER", "ASTER"),
        ("NISAR", "NISAR"),
        ("SWOT", "SWOT"),
        ("Sentinel-1 GRD", "Sentinel-1"),
        ("Sentinel-2", "Sentinel-2"),
        ("Global Flood Monitoring", "GFM"),
        ("EMSR857", "EMS EMSR857"),
        ("UNOSAT", "UNOSAT"),
        ("Global Flood Database", "GFD"),
        ("Lab water map", "Landsat"),
    ):
        if key in source:
            return label
    return "other (hand-checked)"


def figures(ctx: Context, layers: list[Layer], rows: list[dict[str, Any]]) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap

    t = _tokens()
    out: list[str] = []
    g = ctx.grid
    ext = [g.west, g.west + g.width * g.res, g.north - g.height * g.res, g.north]
    dx, dy = ctx.domain_utm.exterior.xy

    # 1. acquisition times against the reported peak (plan M6 step 2)
    for ev, e in sat.EVENTS.items():
        ev_rows = [r for r in rows if r["event"] == ev and r["days_from_peak"] is not None]
        cats = sorted({_short(r["source"]) for r in ev_rows})
        fig, ax = plt.subplots(figsize=(9, 0.45 * max(4, len(cats)) + 1.4))
        half = (
            sat.reference_peak(e)
            - datetime(e.peak_first.year, e.peak_first.month, e.peak_first.day, tzinfo=UTC)
        ).total_seconds() / 86400
        ax.axvspan(-half, half, color=t["--c3"], alpha=0.25, lw=0, label="reported peak window")
        for r in ev_rows:
            y = cats.index(_short(r["source"]))
            used = str(r["usability"]).startswith("used")
            share = r["domain_share"] if r["domain_share"] is not None else 0.3
            ax.scatter(
                r["days_from_peak"],
                y,
                s=20 + 120 * share,
                facecolor=t["--c1"] if used else "none",
                edgecolor=t["--c1"] if used else t["--mute"],
                lw=1.0,
                zorder=3,
            )
        ax.scatter(
            [], [], s=60, facecolor=t["--c1"], edgecolor=t["--c1"], label="used as an extent"
        )
        ax.scatter([], [], s=60, facecolor="none", edgecolor=t["--mute"], label="listed, not used")
        ax.set_yticks(range(len(cats)), cats)
        ax.set_xlabel(
            f"days from the reported peak at Chókwè ({e.peak_first:%d %b %Y}"
            + (f" to {e.peak_last:%d %b}" if e.peak_last != e.peak_first else "")
            + ")"
        )
        ax.axvline(0, color=t["--ink"], lw=0.8)
        ax.grid(axis="x", color=t["--rule"], lw=0.5)
        ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=8)
        ax.set_title(
            f"Satellite acquisitions over the Chókwè domain, {ev} flood "
            "(marker size: share of the domain covered)",
            fontsize=10,
            loc="left",
        )
        fig.text(
            0.0,
            -0.10,
            f"Source: M6 acquisition table ({acquisitions_path(ev).name}). Peak window "
            f"inferred from press and situation reports. {DISCLAIMER}",
            fontsize=6.5,
            color=t["--mute"],
            wrap=True,
        )
        out.append(_save(fig, figure_path(ev, "m6_acquisitions")))
        plt.close(fig)

    # 2. extents and 3. depth, per event (benchmark-only layers never drawn here)
    for ev in sat.EVENTS:
        lays = [
            lay
            for lay in layers
            if lay.event == ev
            and not lay.benchmark
            and "preview_flood" in lay.numbers
            and lay.numbers["domain_share"] > 0  # a sliver rounded to 0 % shows nothing
        ]
        if not lays:
            continue
        ncol = min(4, len(lays))
        nrow = math.ceil(len(lays) / ncol)
        fig, axes = plt.subplots(
            nrow, ncol, figsize=(max(7.0, 3.2 * ncol), 3.2 * nrow + 0.6), squeeze=False
        )
        cmap = ListedColormap(["#ffffff00", t["--rule"], t["--c1"]])
        for ax, lay in zip(axes.flat, lays, strict=False):
            img = np.where(
                lay.numbers["preview_flood"], 2, np.where(lay.numbers["preview_seen"], 1, 0)
            )
            ax.imshow(img, extent=ext, cmap=cmap, vmin=0, vmax=2, interpolation="nearest")
            ax.plot(dx, dy, color=t["--ink"], lw=0.6)
            when = "" if lay.time is None else f"{lay.time:%d %b %H:%M} UTC"
            d = lay.days_from_peak()
            ax.set_title(
                f"{lay.id}\n{when} ({'' if d is None else f'{d:+.1f} d'}), "
                f"{lay.numbers['domain_share']:.0%} seen",
                fontsize=7.5,
            )
            ax.set_xticks([])
            ax.set_yticks([])
        for ax in list(axes.flat)[len(lays) :]:
            ax.axis("off")
        fig.suptitle(
            f"{ev} flood extents in the Chókwè domain, one panel per source and acquisition\n"
            "(blue flood, grey seen, permanent water removed)",
            fontsize=10,
            x=0.0,
            y=1.0 + 0.14 / nrow,
            ha="left",
        )
        fig.text(
            0.0,
            -0.02,
            "Sources: see each layer's data card. " + DISCLAIMER,
            fontsize=6.5,
            color=t["--mute"],
        )
        out.append(_save(fig, figure_path(ev, "m6_extents")))
        plt.close(fig)

        dl = [lay for lay in lays if "depth_preview" in lay.numbers]
        if not dl:
            continue
        ncol = min(4, len(dl))
        nrow = math.ceil(len(dl) / ncol)
        fig, axes = plt.subplots(
            nrow, ncol, figsize=(max(7.0, 3.2 * ncol), 3.2 * nrow + 0.6), squeeze=False
        )
        im = None
        for ax, lay in zip(axes.flat, dl, strict=False):
            im = ax.imshow(
                lay.numbers["depth_preview"],
                extent=ext,
                cmap="Blues",
                vmin=0,
                vmax=5,
                interpolation="nearest",
            )
            ax.plot(dx, dy, color=t["--ink"], lw=0.6)
            od = lay.numbers.get("flexth", {}).get("observed_depth", {})
            ax.set_title(
                f"{lay.id}\nmedian {od.get('median_m', float('nan')):.2f} m, "
                f"p95 {od.get('p95_m', float('nan')):.2f} m",
                fontsize=7.5,
            )
            ax.set_xticks([])
            ax.set_yticks([])
        for ax in list(axes.flat)[len(dl) :]:
            ax.axis("off")
        if im is not None:
            fig.colorbar(im, ax=axes, shrink=0.6, label="depth (m); 5 m and over darkest")
        fig.suptitle(
            f"{ev}: FLEXTH depth from each extent over the M5 corrected GLO-30",
            fontsize=10,
            x=0.0,
            y=1.02,
            ha="left",
        )
        fig.text(
            0.0,
            -0.02,
            "FLEXTH (JRC, EUPL-1.2) at its default parameters. " + DISCLAIMER,
            fontsize=6.5,
            color=t["--mute"],
        )
        out.append(_save(fig, figure_path(ev, "m6_depth")))
        plt.close(fig)

    # 4. permanent water
    fig, ax = plt.subplots(figsize=(6.5, 7))
    pm = (ctx.permanent & ctx.domain)[::4, ::4]
    ax.imshow(
        np.where(pm, 1.0, np.nan),
        extent=ext,
        cmap=ListedColormap([t["--c4"]]),
        interpolation="nearest",
    )
    ax.plot(dx, dy, color=t["--ink"], lw=0.8)
    ax.set_title(
        "Permanent-water mask in the Chókwè domain (JRC Global Surface Water 1984-2021, "
        "transitions classes 1, 2, 7)",
        fontsize=9,
        loc="left",
    )
    ax.set_xlabel("UTM 36S easting (m)")
    ax.set_ylabel("northing (m)")
    fig.text(
        0.0,
        0.0,
        "Source: EC JRC/Google (Pekel et al. 2016). " + DISCLAIMER,
        fontsize=6.5,
        color=t["--mute"],
    )
    out.append(_save(fig, figure_path(None, "m6_permanent_water")))
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------- build
def build(args: argparse.Namespace, domain_ll: Any) -> Record:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []
    timing: dict[str, float] = {}

    def lap(name: str, since: float) -> float:
        now = time.perf_counter()
        timing[name] = round(now - since, 1)
        return now

    tests = run_tests()
    numbers["synthetic_tests"] = tests
    checks.append(
        Check(
            "synthetic_tests",
            "the M6 synthetic tests and the FR-16 hold-out test pass "
            "(tests/flood/test_m6_truth.py, "
            "tests/flood/test_m6_holdout.py); counted: tests failed, with pytest's exit code 0",
            tests["returncode"] == 0 and tests["failed"] == 0 and tests["passed"] > 0,
            value=tests["failed"],
            threshold=0,
            unit="tests failed",
            note=tests["summary"],
        )
    )
    t0 = time.perf_counter()
    ctx, dtm = setup(domain_ll)
    script, commit = flexth_script()
    fparams = fx.parameters(script)
    t0 = lap("setup", t0)

    layers: list[Layer] = []
    builders = (
        ("landsat", lambda: landsat_layers(ctx, domain_ll)),
        ("unosat_2013", lambda: unosat_layers(ctx, "2013")),
        ("gfd", lambda: gfd_layers(ctx)),
        ("ems", lambda: ems_layers(ctx)),
        ("gfm", lambda: gfm_layers(ctx, domain_ll)),
        ("unosat_2026", lambda: unosat_layers(ctx, "2026")),
    )
    for name, make in builders:
        try:
            got = make()
        except Exception as error:  # noqa: BLE001  recorded; the source is reported as failed
            ctx.failed.append({"layer": name, "why": f"{type(error).__name__}: {str(error)[:300]}"})
            got = []
        for lay in got:
            if not (lay.valid & ctx.domain).any():
                ctx.notes.append(
                    f"{lay.id} ({lay.source}): its coverage does not meet the domain; not a layer"
                )
                numbers.setdefault("outside_domain", []).append(lay.id)
                continue
            process(lay, ctx, dtm, script, run=not args.no_flexth)
            lay.flood = lay.valid = None  # type: ignore[assignment]  free the full grids
            layers.append(lay)
        t0 = lap(f"layers_{name}", t0)

    # inventory and acquisition tables ---------------------------------------------------------
    rows = inventory(domain_ll, layers)
    for ev in sat.EVENTS:
        ev_rows = [r for r in rows if r["event"] == ev]
        tables[f"acquisitions_{ev}"] = write_csv(acquisitions_path(ev), ev_rows, COLUMNS)
    numbers["acquisitions"] = {
        ev: {
            "rows": sum(r["event"] == ev for r in rows),
            "used": sum(r["event"] == ev and str(r["usability"]).startswith("used") for r in rows),
            "needs_account": sorted(
                {
                    r["access"]
                    for r in rows
                    if r["event"] == ev and "needs an account" in r["access"]
                }
            ),
            "sources": sorted({r["source"] for r in rows if r["event"] == ev}),
        }
        for ev in sat.EVENTS
    }
    t0 = lap("inventory", t0)

    # permanent water --------------------------------------------------------------------------
    numbers["permanent_water"] = permanent_outline(ctx)
    tables["permanent_water"] = {k: numbers["permanent_water"][k] for k in ("path", "sha256")}
    # the JRC flood map's own permanent-water layer is M1's mask; compare where both exist
    numbers["permanent_water"]["source"] = (
        "JRC Global Surface Water v1.4 transitions, classes 1, 2, 7"
    )

    # layer table ------------------------------------------------------------------------------
    numbers["peaks"] = {
        k: {
            "first": str(e.peak_first),
            "last": str(e.peak_last),
            "tag": e.peak_tag,
            "reference_utc": sat.reference_peak(e).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": e.peak_source,
        }
        for k, e in sat.EVENTS.items()
    }
    numbers["layers"] = []
    for lay in layers:
        fl = lay.numbers.get("flexth", {})
        numbers["layers"].append(
            {
                **layer_properties(lay),
                "redistribute": lay.redistribute,
                "outline": lay.numbers.get("outline"),
                "outline_km2": lay.numbers.get("outline_km2"),
                "flood_km2_with_permanent": lay.numbers.get("flood_km2_with_permanent"),
                "flood_share_of_seen": lay.numbers.get("flood_share_of_seen"),
                "flexth": {k: v for k, v in fl.items() if k not in ("stdout_tail",)},
                "depth_raster": bool(fl.get("depth_tif")),
            }
        )
    numbers["failed"] = ctx.failed
    numbers["dem_for_flexth"] = {
        "path": _relative(terrain_path()),
        "sha256": net.sha256(terrain_path()),
        "what": "M5 GLO-30 corrected for trees and buildings, channel not burned",
    }
    numbers["flexth"] = {
        "commit": commit,
        "licence": fx.LICENCE,
        "url": fx.URL,
        "parameters": fparams,
        "called": "from the cache, not vendored",
    }
    numbers["grid"] = {
        "crs": ctx.grid.crs,
        "res_m": ctx.grid.res,
        "width": ctx.grid.width,
        "height": ctx.grid.height,
        "west": ctx.grid.west,
        "north": ctx.grid.north,
        "domain_pixels": int(ctx.domain.sum()),
    }

    # figures ----------------------------------------------------------------------------------
    figs = figures(ctx, layers, rows)
    t0 = lap("figures", t0)

    # checks -----------------------------------------------------------------------------------
    for ev in sat.EVENTS:
        n_rows = numbers["acquisitions"][ev]["rows"]
        extents = [
            lay for lay in layers if lay.event == ev and (lay.numbers.get("flood_km2") or 0) > 0
        ]
        judged = [lay for lay in extents if lay.numbers.get("judged")]
        checks.append(
            Check(
                f"extent_in_domain_{ev}",
                f"{ev}: an acquisition table exists and at least one extent lies in the domain "
                "(count of layers with flood in the domain; benchmark-only layers counted)",
                (n_rows > 0 and len(extents) >= 1),
                value=len(extents),
                threshold=">= 1",
                unit="layers",
                note=f"{n_rows} acquisition rows; judged (cover 20% of the domain or more): "
                + (", ".join(f"{x.id} {x.numbers['domain_share']:.0%}" for x in judged) or "none")
                + "; not judged: "
                + (
                    ", ".join(
                        f"{x.id} {x.numbers['domain_share']:.0%}"
                        for x in extents
                        if x not in judged
                    )
                    or "none"
                ),
            )
        )
    missing = [
        lay.id
        for lay in layers
        if (lay.numbers.get("flood_km2") or 0) > 0
        and not lay.numbers.get("flexth", {}).get("depth_tif")
    ]
    checks.append(
        Check(
            "depth_raster_per_extent",
            "every extent with flood in the domain has a FLEXTH depth raster over the recorded DEM "
            "(count of extents without one)",
            not missing,
            value=len(missing),
            threshold=0,
            unit="extents",
            note=", ".join(missing) or f"DEM: {numbers['dem_for_flexth']['path']}",
        )
    )
    pw = numbers["permanent_water"]
    checks.append(
        Check(
            "permanent_water_published",
            "the permanent-water mask is written as an outline under site/ (bytes)",
            pw["bytes"] > 0,
            value=pw["bytes"],
            threshold="> 0",
            unit="bytes",
            note=f"{pw['path']}, {pw['area_km2']} km², {pw['share_of_domain']:.1%} of the domain",
        )
    )
    stray = [
        str(p.relative_to(paths.ROOT))
        for p in DATA.rglob("*")
        if p.is_file()
        and "2026" in p.relative_to(DATA).as_posix()
        and ho.HOLDOUT_DIR not in p.parts
    ]
    checks.append(
        Check(
            "holdout_2026_layout",
            "every M6 file about 2026 under site/ lies in a holdout_2026 folder (FR-16; files "
            "outside)",
            not stray,
            value=len(stray),
            threshold=0,
            unit="files",
            note=", ".join(stray),
        )
    )
    leaked = [
        lay.id for lay in layers if lay.benchmark and (lay.numbers.get("outline") or {}).get("path")
    ]
    leaked += [f for f in figs if "gfd" in f.lower()]
    checks.append(
        Check(
            "benchmark_not_shipped",
            "no benchmark-only layer (Global Flood Database, CC BY-NC 4.0) is written under "
            "site/ or "
            "docs/ (files leaked)",
            not leaked,
            value=len(leaked),
            threshold=0,
            unit="files",
        )
    )
    sizes = [(lay.numbers.get("outline") or {}).get("bytes") or 0 for lay in layers]
    checks.append(
        Check(
            "outlines_small",
            "the largest committed outline is small enough to commit (bytes)",
            max(sizes, default=0) <= OUTLINE_MAX_BYTES,
            value=max(sizes, default=0),
            threshold=OUTLINE_MAX_BYTES,
            unit="bytes",
            proposed=True,
        )
    )

    # inputs -----------------------------------------------------------------------------------
    files = [
        mf.gsw_path(),
        mf.unosat_2013_path(),
        mf.unosat_2026_path(),
        mf.gfd_path(),
        terrain_path(),
    ]
    for ids in LANDSAT_PASSES.values():
        for i in ids:
            files += list(mf.landsat_paths(i).values())
    for item in gfm_items(domain_ll, live=False):
        files += list(mf.gfm_paths(item).values())
    result, _ = ems.activation(ems.folder(), live=False)
    files.append(ems.folder() / f"activation_{ems.CODE}.json")
    for p in ems.products(result, EMS_AOIS):
        if p.delivered and p.path(ems.folder()).exists():
            files.append(p.path(ems.folder()))
    for pth in sorted((mf.folder()).glob("catalogue/*.json")) + sorted(
        mf.holdout_folder().glob("catalogue/*.json")
    ):
        if not pth.name.endswith(".json.json"):
            files.append(pth)
    files.append(mf.folder() / "flexth" / "FLEXTH.py")
    for pth in files:
        if pth.exists():
            inputs.append(_input(pth, fx.URL if pth.name == "FLEXTH.py" else ""))

    numbers["cut"] = [
        {
            "what": "own NISAR water maps",
            "why": "the plan's first cut; NISAR GCOV needs an account (NASA Earthdata Login)",
        },
        {
            "what": "own Sentinel-2 water maps",
            "why": "the plan's first cut; scenes of 9 to 24 Jan 2026 are mostly cloudy (catalogue)",
        },
        {
            "what": "MODIS for 2013 (own maps)",
            "why": "the plan's second cut; the Global Flood Database's MODIS extent (DFO 4023) "
            "is kept, benchmark-only",
        },
        {
            "what": "MODIS for 2000 (own maps)",
            "why": "daily MOD09GQ needs an account; the open 8-day composite mixes dates across "
            "the peak",
        },
    ]
    numbers["timing_s"] = timing
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    numbers["peak_rss_mb"] = peak_rss_mb()
    notes += ctx.notes
    notes += [
        "Sources are kept apart: one layer per source and acquisition, each with its own data "
        "card; "
        "nothing is merged (requirements section 8, rule 3).",
        "Permanent water (JRC Global Surface Water, classes 1, 2, 7) is removed from every extent "
        "before the areas, outlines and FLEXTH; FLEXTH also receives it as permanent_water.tif.",
        "Domain share is the share of the M5 domain's pixels where the source looked (its "
        "footprint "
        "minus areas it could not analyse, cloud or radar exclusion); below 20% an extent is 'not "
        "judged' (requirements section 8).",
        "FLEXTH is run over each layer's coverage in the domain plus 5 km; outside the domain and "
        "outside the coverage is no-data (exclusion.tif), and the DEM is not defined outside the "
        "domain, so FLEXTH never propagates beyond the domain.",
        "2026 layers, outlines, tables and depth rasters lie under holdout_2026 (cache and site); "
        "tuning code may not read them (FR-16; tests/flood/test_m6_holdout.py). The scorer and the "
        "page may.",
        "Peak dates are inferred from press and situation reports (parameters peak_window_*); none "
        "is a gauge record. Days from the peak carry about half a day plus the sources' "
        "disagreement (one day for 2000).",
        "Model and agents: the inventory sources were found and their licence pages read by Sonnet "
        "subagents on 16 Dec 2026; every claim used here was checked against the files read.",
    ]
    return Record(
        id=RECORD_ID,
        stage="M6",
        title="Mozambique: satellite inventory, truth set and depth from extents (2000, 2013, "
        "2026)",
        inputs=inputs,
        parameters=parameters(fparams, commit),
        numbers=numbers,
        tables=tables,
        checks=checks,
        figures=figs,
        notes=notes,
    )


# ---------------------------------------------------------------------------- report
def _fmt(v: Any) -> str:
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def _cell(v: Any) -> str:
    return _fmt(v).replace("|", "/").replace("\n", " ")


def report(doc: dict[str, Any]) -> str:
    """The MZ6 report, every number read from the record ``doc``."""
    n = doc["numbers"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    L = [
        "# MZ6. Satellite inventory, truth set and depth from extents at Chókwè (stage M6)",
        "",
        f"Generated from `site/flood/tests/records/m6.json` ({doc['created_at']}); do not edit.",
        "",
        f"> {DISCLAIMER}",
        "",
        f"**Verdict: {verdict}.** Requirements FR-11, FR-12 and FR-16; plan M6 steps 1 to 9.",
        "",
        "> **Hold-out (FR-16).** Every 2026 layer, outline, table, figure and depth raster lies "
        "under a `holdout_2026` folder; this report and the record name 2026 numbers because "
        "they are not tuning code. Tuning code (M8) may not read them: "
        "`tests/flood/test_m6_holdout.py`.",
        "",
        "## Checks",
        "",
        "| Check | Verdict | Value | Threshold | Note |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in doc["checks"]:
        v = {True: "pass", False: "fail", None: "not judged"}[c["passed"]]
        th = c["threshold"] if c["threshold"] is not None else "–"
        L.append(
            f"| {c['name']} | {v} | {_cell(c['value'])} {c.get('unit', '')} | {_cell(th)} | "
            f"{_cell(c.get('note', ''))[:300]} |"
        )
    L += [
        "",
        "## 1. Reported peaks",
        "",
        "| Event | Peak window | Reference (UTC) | Tag | Source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for k, p in n["peaks"].items():
        win = p["first"] if p["first"] == p["last"] else f"{p['first']} to {p['last']}"
        L.append(f"| {k} | {win} | {p['reference_utc']} | {p['tag']} | {_cell(p['source'])} |")
    L += ["", "## 2. Acquisition tables (FR-11, plan steps 1 and 2)", ""]
    for ev, a in n["acquisitions"].items():
        tab = doc["tables"][f"acquisitions_{ev}"]
        L.append(
            f"- **{ev}**: {a['rows']} rows, {a['used']} of them (scenes or products) used in an "
            f"extent; table "
            f"`{tab['path']}`. Sources: {', '.join(a['sources'])}."
        )
        if a["needs_account"]:
            L.append(f"  - Not open without an account: {'; '.join(a['needs_account'])}.")
    L += [""]
    for f in doc["figures"]:
        if "acquisitions" in f:
            L.append(f"![{Path(f).stem}](../figures/{f.split('docs/flood/figures/', 1)[1]})")
            L.append("")
    L += [
        "## 3. Extents (one layer per source and acquisition; never merged)",
        "",
        "| Event | Layer | Source | Sensor | Acquired (UTC) | Days from peak | Domain seen | "
        "Judged | "
        "Flood km² (no permanent water) | Kind | Licence | Outline committed |",
        "| --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |",
    ]
    for lay in n["layers"]:
        out = lay.get("outline") or {}
        committed = (
            f"`{out['path']}` ({out['bytes']:,} B)"
            if out.get("path")
            else f"no: {out.get('why', '')}"
        )
        when = lay["acquired_utc"] or (
            f"{lay['span'][0]} to {lay['span'][1]}" if lay.get("span") else "–"
        )
        L.append(
            f"| {lay['event']} | {lay['id']} | {_cell(lay['source'])} | {_cell(lay['sensor'])} | "
            f"{when} | "
            f"{_fmt(lay['days_from_peak'])} | {_fmt(lay['domain_share'])} | "
            f"{_fmt(lay['judged'])} | "
            f"{_fmt(lay['flood_km2_in_domain'])} | {lay['kind']} | {_cell(lay['licence'])} | "
            f"{committed} |"
        )
    L += [
        "",
        "Times: "
        + "; ".join(sorted({f"{lay['id']}: {lay['time_note']}" for lay in n["layers"]}))
        + ".",
        "",
    ]
    for f in doc["figures"]:
        if "extents" in f:
            L += [f"![{Path(f).stem}](../figures/{f.split('docs/flood/figures/', 1)[1]})", ""]
    if n.get("failed"):
        L += ["Layers that could not be built:", ""]
        L += [f"- {x['layer']}: {x['why']}" for x in n["failed"]]
        L += [""]
    L += [
        "## 4. Permanent-water mask (plan step 7)",
        "",
        f"- {n['permanent_water']['source']}; {n['permanent_water']['area_km2']} km², "
        f"{n['permanent_water']['share_of_domain']:.1%} of the domain.",
        f"- Published: `{n['permanent_water']['path']}`. Licence: free of charge, without "
        "restriction of use (Copernicus programme); attribution 'Source: EC JRC/Google'.",
        "",
    ]
    for f in doc["figures"]:
        if "permanent" in f:
            L += [f"![{Path(f).stem}](../figures/{f.split('docs/flood/figures/', 1)[1]})", ""]
    fx_ = n["flexth"]
    L += [
        "## 5. Depth from extents: FLEXTH (FR-12, plan step 8)",
        "",
        f"- Code: {fx_['url']} at commit `{fx_['commit']}`, {fx_['licence']}; {fx_['called']}.",
        f"- DEM: {n['dem_for_flexth']['what']} (`{n['dem_for_flexth']['path']}`, sha256 "
        f"{n['dem_for_flexth']['sha256'][:16]}...).",
        "- Parameters: the script's defaults, unchanged: "
        + ", ".join(f"{k} = {v}" for k, v in fx_["parameters"].items())
        + ".",
        "",
        "| Event | Layer | Seconds | Window px | Observed depth median (m) | p95 (m) | max (m) | "
        "Share at 10 cm (WD*) | Enhanced extent km² | Depth raster |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for lay in n["layers"]:
        f_ = lay.get("flexth") or {}
        od = f_.get("observed_depth") or {}
        if f_.get("depth_tif"):
            L.append(
                f"| {lay['event']} | {lay['id']} | {_fmt(f_.get('seconds'))} | "
                f"{f_.get('window_pixels')} | "
                f"{_fmt(od.get('median_m'))} | {_fmt(od.get('p95_m'))} | {_fmt(od.get('max_m'))} | "
                f"{_fmt(f_.get('share_at_wd_star'))} | {_fmt(f_.get('enhanced_km2_in_domain'))} "
                f"| `{f_['depth_tif']}` |"
            )
        else:
            L.append(
                f"| {lay['event']} | {lay['id']} | – | – | – | – | – | – | – | none: "
                f"{_cell(f_.get('error', ''))} |"
            )
    L += [""]
    for f in doc["figures"]:
        if "depth" in f:
            L += [f"![{Path(f).stem}](../figures/{f.split('docs/flood/figures/', 1)[1]})", ""]
    L += [
        "## 6. FR-16: the 2026 hold-out (plan step 9)",
        "",
        "- Tuning code is any module matching `flood_lab/mozambique/tuning*.py`, "
        "`flood_lab/mozambique/tune_*.py` or `flood_lab/checks/m8_*.py` (`mozambique.holdout`).",
        "- Static test: such a module may not import a module that reads 2026 truth (EMS, M3, M6, "
        "the page), name a hold-out path, or contain the year 2026. Today no tuning module exists, "
        "so the test over the real tree passes vacuously; its scanner is tested on planted "
        "violations.",
        "- Runtime guard: `holdout.tuning_guard()` makes any open of a file under a hold-out root "
        "raise `PermissionError`; M8 runs its tuning inside it. Tested on a temporary hold-out.",
        "- Layout test: every M6 file about 2026 under `site/` lies in `holdout_2026`.",
        "- The scorer (M3, M9) and the page code read 2026 extents outside the guard; that is "
        "allowed and is how M3 already works.",
        "",
    ]
    L += ["## 7. Cut", ""] + [f"- {c['what']}: {c['why']}." for c in n["cut"]] + [""]
    L += ["## Parameters", "", "| Name | Value | Tag | Source |", "| --- | --- | --- | --- |"]
    for p in doc["parameters"]:
        L.append(f"| {p['name']} | {_cell(p['value'])} | {p['tag']} | {_cell(p['source'])} |")
    L += ["", "## Notes", ""] + [f"- {_cell(x)}" for x in doc["notes"][1:]]
    L += [
        "",
        f"Run time {n['seconds']} s, peak memory {n['peak_rss_mb']} MB; steps {n['timing_s']}.",
        "",
    ]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="download what is not held")
    parser.add_argument("--fetch-only", action="store_true", help="download, then stop")
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    parser.add_argument("--no-flexth", action="store_true", help="skip the FLEXTH runs")
    args = parser.parse_args(argv)
    domain = domain_polygon()
    if args.fetch or args.fetch_only:
        fetch(live=True, domain=domain)
    if args.fetch_only:
        return 0
    record = build(args, domain)
    path = record.write(args.records)
    if args.records == paths.RECORDS:
        from lab_common.io import write_text_atomic

        write_text_atomic(REPORT, report(json.loads(path.read_text(encoding="utf-8"))))
    print(
        json.dumps(
            {
                "record": str(path),
                "passed": record.passed,
                "checks": {c.name: c.passed for c in record.checks},
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
