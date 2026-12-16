"""M5 check: the Chókwè model domain, corrected terrain, channel and structures.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.m5_domain_terrain [--fetch]

Mozambique stage M5 (docs/flood/mozambique_implementation_plan.md; requirements FR-9, FR-10).

1. Domain (``mozambique.domain``): Combomune and the Massingir tailwater down to below Chókwè and
   Guijá, cut at right angles to the river by nearest centreline node, on the JRC 3 arc-second
   grid. Xai-Xai is outside by the owner's decision of 16 Dec 2026 (Q6 deferred to M8).
2. Terrain (``mozambique.terrain``): GLO-30 at 1 arc-second, corrected for trees and buildings
   with ESA WorldCover 2021 and the GLAD 2020 forest height; corrected minus uncorrected is
   reported over the domain.
3. Channel (``mozambique.channel``, ``mozambique.sword``): SWORD v16 centreline and widths; the
   2-year flow from the GEOGLOWS v2 retrospective simulation (the median of the annual maxima);
   depth by gradually varied flow under the bank height; the bed burned into the terrain.
4. Structures (``mozambique.structures``): OpenStreetMap through Overpass, the DEM embankment
   detector, reconciliation, crest levels from DEM profiles (placeholders) and a decision for
   each (FR-10).
5. Step 7 of the plan (old channels after Spaliviero et al. 2014) is cut: the paper is not in
   the project's literature list and was not obtained.
6. Step 9: FABDEM, benchmark-only, is compared with the corrected terrain; its numbers are in
   the record and its figure stays in the cache, never in ``docs/`` or ``site/``.

Writes ``site/flood/tests/records/m5.json``, tables under ``site/flood/data/mozambique/``
(``m5_*``), figures under ``docs/flood/figures/m5/`` and the report
``docs/flood/reports/MZ5-domain-terrain-structures.md`` (generated from the record).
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
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy import ndimage

from flood_lab import cache, net, paths
from flood_lab.mozambique import channel as ch
from flood_lab.mozambique import domain as dm
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import jrc_files
from flood_lab.mozambique import m5_fetch as mf
from flood_lab.mozambique import structures as st
from flood_lab.mozambique import sword as sw
from flood_lab.mozambique import terrain as tr
from flood_lab.mozambique import terrain_fill as tf
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.reference import jrc_maps

RECORD_ID = "m5"
REPORT = paths.DOCS / "reports" / "MZ5-domain-terrain-structures.md"
TABLE_DIR = paths.ROOT / "site" / "flood" / "data" / "mozambique"
FIGURES = paths.DOCS / "figures" / "m5"
TESTS = paths.ROOT / "tests" / "flood" / "test_m5_domain.py"
EARTH_RADIUS_KM = 6371.0088
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)

#: the box everything is fetched for (west, south, east, north); the domain lies inside it
BOX = (32.0, -25.3, 33.6, -23.3)
#: SWORD v16 reaches the two paths start from: the first Limpopo reach in the box upstream of
#: Combomune, and the Massingir reservoir reach on the Olifants (Elefantes) above the dam
LIMPOPO_START = 12450100111
OLIFANTS_START = 12440300043
#: the downstream end: the last main-stem node west of the M3 Chókwè box's east edge
DOWNSTREAM_LON = 33.5
XAI_XAI = (33.65, -25.05)  # Wikidata Q318299 (precision one arc-minute)
#: domain: the largest JRC map, and the buffer around centreline and wet area
DOMAIN_PERIOD = 500
BUFFER_M = 2000.0
#: wet pixels further than this from the centreline (straight line) are left out: they flood up
#: tributaries from the tributaries' own flow, which is not modelled
WET_REACH_M = 25000.0
#: terrain correction
SHARE_MIN = 0.5
GROW_PX = 1
SEARCH_PX = 100
BUILT_MAX_M = 10.0
GLAD_CODES_ABOVE = 60.0
#: channel
MANNING_CHANNEL = 0.035
MAX_DEPTH_M = 30.0
BANK_FROM_M = 30.0
BANK_TO_M = 120.0
BANK_WINDOW_NODES = 11
BANK_MEAN_NODES = 101
#: SWORD max_width smoothed by a running median over this many nodes (about 5 km)
WIDTH_WINDOW_NODES = 25
#: the energy equation is solved on every this many nodes (about 1 km)
SOLVE_EVERY = 5
MIN_SLOPE = 2e-5
#: places whose GEOGLOWS reach gives the 2-year flow: the reaches found on a small grid around
#: the place's centreline node are tried, and the one with the largest mean flow is taken
Q_SEARCH_NODES = 12
Q_RADIUS_DEG = 0.03
Q_GRID_DEG = 0.015
#: structures
WINDOW_PX = 21
REL_MIN_M = 1.0
MIN_LENGTH_M = 1000.0
MIN_ELONGATION = 4.0
TOL_PX = 2.0
MATCH_SHARE = 0.5
STEP_M = 250.0
CREST_HALF_M = 45.0
PLAIN_FROM_M = 150.0
PLAIN_TO_M = 400.0
DIKE_MIN_M = 0.5
ROAD_MIN_M = 1.0
FALLBACK_DIKE_M = 2.0
#: profiles across the channel at these places, shown in the cross-profile figure
CHANNEL_STATIONS = ("Combomune", "tailwater", "Macarretane barrage", "Chókwè", "downstream end")


def _relative(path: Path) -> str:
    for base, prefix in ((paths.ROOT, ""), (cache.root().resolve(), "$FLOOD_CACHE/")):
        try:
            return prefix + str(path.resolve().relative_to(base))
        except ValueError:
            continue
    return f"(outside the repository and cache) {path.name}"


def _input(path: Path, url: str) -> Input:
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url)


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024, 1)


def out_folder() -> Path:
    return mf.folder() / "out"


def glo30_paths() -> list[Path]:
    return [cache.root() / "mozambique" / "glo30" / f"{n}.tif" for n in tf.tiles_for(BOX)]


def worldcover_paths() -> list[Path]:
    return [
        mf.folder() / "worldcover" / f"ESA_WorldCover_10m_2021_v200_{t}_Map.tif"
        for t in tr.worldcover_tiles(BOX)
    ]


def glad_paths() -> list[Path]:
    return [mf.folder() / "glad" / f"2020_{t}.tif" for t in tr.glad_tiles(BOX)]


def sword_zip() -> Path:
    return mf.folder() / "sword" / "SWORD_v16_gpkg.zip"


def osm_path() -> Path:
    return mf.folder() / "osm" / "structures.json"


def fabdem_zip() -> Path:
    return mf.benchmark_folder() / "fabdem" / "S30E030-S20E040_FABDEM_V1-2.zip"


# ---------------------------------------------------------------------------- fetch
def fetch(live: bool) -> None:
    for p in glo30_paths():
        net.fetch(tf.TILE_URL.format(name=p.stem), p, live=live)
    for t, p in zip(tr.worldcover_tiles(BOX), worldcover_paths(), strict=True):
        net.fetch(tr.WORLDCOVER_URL.format(tile=t), p, live=live, timeout=600)
    for t, p in zip(tr.glad_tiles(BOX), glad_paths(), strict=True):
        net.fetch(tr.GLAD_HEIGHT_URL.format(tile=t), p, live=live, timeout=600)
    net.fetch(mf.SWORD_URL, sword_zip(), live=live, timeout=3600)
    mf.overpass(st.query(BOX), osm_path(), live=live, url=st.OVERPASS_URL)
    net.fetch(mf.FABDEM_URL, fabdem_zip(), live=live, timeout=3600)


# ---------------------------------------------------------------------------- network
def network() -> dict[str, Any]:
    """The two SWORD paths and the kept parts (domain statement steps 1 and 2)."""
    reaches, nodes = sw.read(sword_zip(), BOX)
    lim_ids = sw.path(reaches, LIMPOPO_START)
    oli_all = sw.path(reaches, OLIFANTS_START)
    confluence = next(r for r in oli_all if r in lim_ids)
    oli_ids = oli_all[: oli_all.index(confluence)]
    lim = sw.nodes_along(nodes, reaches, lim_ids)
    oli = sw.nodes_along(nodes, reaches, oli_ids)
    combomune = dm.point("Combomune")
    i0 = dm.snap(combomune.lon, combomune.lat, lim.lon, lim.lat)
    west = np.nonzero(lim.lon < DOWNSTREAM_LON)[0]
    i1 = int(west[west > i0].max())
    dam = np.nonzero(oli.reach_type == sw.DAM)[0]
    massingir = dm.point("Massingir Dam")
    j_dam = int(
        dam[np.argmin(np.hypot(oli.lon[dam] - massingir.lon, oli.lat[dam] - massingir.lat))]
    )
    j0 = j_dam + int(np.argmax(oli.reach_type[j_dam:] != sw.DAM))
    lim_keep = np.zeros(len(lim), bool)
    lim_keep[i0 : i1 + 1] = True
    oli_keep = np.zeros(len(oli), bool)
    oli_keep[j0:] = True
    conf_index = int(np.nonzero(lim.reach_id == confluence)[0][0])
    return {
        "reaches": reaches,
        "lim": lim,
        "oli": oli,
        "lim_keep": lim_keep,
        "oli_keep": oli_keep,
        "i0": i0,
        "i1": i1,
        "j0": j0,
        "j_dam": j_dam,
        "confluence_reach": confluence,
        "confluence_index": conf_index,
        "lim_reaches": lim_ids,
        "oli_reaches": oli_ids,
    }


# ---------------------------------------------------------------------------- domain
def build_domain(net_: dict[str, Any]) -> dict[str, Any]:
    from flood_lab.page_mozambique import TILES, Mosaic

    mosaic = Mosaic(jrc_files.folder(), TILES)
    try:
        c0, c1 = math.floor(mosaic.col(BOX[0])), math.ceil(mosaic.col(BOX[2]))
        r0, r1 = math.floor(mosaic.row(BOX[3])), math.ceil(mosaic.row(BOX[1]))
        depths, water = mosaic.read(c0, r0, c1, r1)
        grid = ex.Grid(
            west=mosaic.left + c0 * mosaic.dx,
            north=mosaic.top - r0 * mosaic.dy,
            dx=mosaic.dx,
            dy=mosaic.dy,
            height=r1 - r0,
            width=c1 - c0,
            cell=1,
        )
    finally:
        mosaic.close()
    k = jrc_maps.PERIODS.index(DOMAIN_PERIOD)
    wet = np.isfinite(depths[k]) & (np.nan_to_num(depths[k]) > 0)
    sampling = tf.pixel_metres(grid, EARTH_RADIUS_KM)
    lim, oli = net_["lim"], net_["oli"]
    lon = np.concatenate([lim.lon, oli.lon])
    lat = np.concatenate([lim.lat, oli.lat])
    keep = np.concatenate([net_["lim_keep"], net_["oli_keep"]])
    rc = np.column_stack([grid.row_of(lat), grid.col_of(lon)])
    line = np.zeros(wet.shape, bool)
    for part, kp in ((lim, net_["lim_keep"]), (oli, net_["oli_keep"])):
        rows = (grid.north - part.lat[kp]) / grid.dy
        cols = (part.lon[kp] - grid.west) / grid.dx
        pts = st.resample_line(rows, cols, 0.5)
        r, c = np.floor(pts[:, 0]).astype(int), np.floor(pts[:, 1]).astype(int)
        ok = (r >= 0) & (r < line.shape[0]) & (c >= 0) & (c < line.shape[1])
        line[r[ok], c[ok]] = True
    from scipy import ndimage

    dist = ndimage.distance_transform_edt(~line, sampling=sampling)
    near = dist <= BUFFER_M
    labels, _ = ndimage.label(wet, structure=np.ones((3, 3), bool))
    touching = np.unique(labels[near & wet])
    wet_part = np.isin(labels, touching[touching > 0]) & (dist <= WET_REACH_M)
    seed = wet_part | near
    grown = ndimage.distance_transform_edt(~seed, sampling=sampling) <= BUFFER_M
    cut = dm.segment_mask(grown, rc, keep, sampling)
    mask = dm.largest_part(cut)
    poly = dm.polygon(mask, grid.transform())
    return {
        "grid": grid,
        "mask": mask,
        "polygon": poly,
        "wet": wet,
        "water": water,
        "depths": depths,
        "area_km2": dm.geodesic_km2(poly),
        "wet_in_domain_km2": None,
    }


# ---------------------------------------------------------------------------- terrain grid
def terrain_grid(poly: Any) -> ex.Grid:
    """The GLO-30 pixel grid (1 arc-second, edges half a second off the whole seconds, as the
    tiles' pixel-is-point layout puts them) covering the domain plus 0.01 degrees."""
    import rasterio

    with rasterio.open(glo30_paths()[0]) as src:
        left0, top0, d = src.transform.c, src.transform.f, src.transform.a
    w, s, e, n = poly.bounds
    w, s, e, n = w - 0.01, s - 0.01, e + 0.01, n + 0.01
    c0 = math.floor((w - left0) / d)
    c1 = math.ceil((e - left0) / d)
    r0 = math.floor((top0 - n) / d)
    r1 = math.ceil((top0 - s) / d)
    return ex.Grid(
        west=left0 + c0 * d, north=top0 - r0 * d, dx=d, dy=d, height=r1 - r0, width=c1 - c0, cell=1
    )


def mask_on(mask: np.ndarray, src: ex.Grid, dst: ex.Grid) -> np.ndarray:
    from rasterio.warp import Resampling, reproject

    out = np.zeros((dst.height, dst.width), np.uint8)
    reproject(
        mask.astype(np.uint8),
        out,
        src_transform=src.transform(),
        src_crs="EPSG:4326",
        dst_transform=dst.transform(),
        dst_crs="EPSG:4326",
        resampling=Resampling.nearest,
    )
    return out.astype(bool)


def fabdem_on(grid: ex.Grid) -> tuple[np.ndarray, list[str]]:
    """FABDEM on the grid (benchmark-only), read from inside the archive."""
    members = []
    for n in tf.tiles_for(BOX):
        m = re.search(r"_(S|N)(\d\d)_00_(E|W)(\d\d\d)_00_", n)
        if m is None:
            raise ValueError(f"unexpected GLO-30 tile name {n}")
        members.append(f"{m.group(1)}{m.group(2)}{m.group(3)}{m.group(4)}_FABDEM_V1-2.tif")
    # GDAL paths as text: a Path would fold the double slash of /vsizip//Users/...
    vsi = [f"/vsizip/{fabdem_zip()}/{m}" for m in members]
    return tf.on_grid(vsi, grid), members


def write_tif(path: Path, data: np.ndarray, grid: ex.Grid) -> None:
    import rasterio

    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part.tif")
    with rasterio.open(
        part,
        "w",
        driver="GTiff",
        height=grid.height,
        width=grid.width,
        count=1,
        dtype=data.dtype,
        crs="EPSG:4326",
        transform=grid.transform(),
        compress="deflate",
        tiled=True,
        nodata=np.nan if data.dtype.kind == "f" else None,
    ) as dst:
        dst.write(data, 1)
    os.replace(part, path)


def traced_mask(grid: ex.Grid) -> np.ndarray:
    """Pixels on traced OSM structures (no rivers), grown by one pixel (terrain step 5)."""
    from scipy import ndimage as nd

    doc = json.loads(osm_path().read_text(encoding="utf-8"))
    out = np.zeros((grid.height, grid.width), bool)
    for s in st.parse(doc):
        if s.kind == "river":
            continue
        rows, cols = rc_of(grid, s.lon, s.lat)
        pts = st.resample_line(rows, cols, 0.5)
        r, c = np.floor(pts[:, 0]).astype(int), np.floor(pts[:, 1]).astype(int)
        ok = (r >= 0) & (r < grid.height) & (c >= 0) & (c < grid.width)
        out[r[ok], c[ok]] = True
    return nd.binary_dilation(out, np.ones((3, 3), bool))


# ---------------------------------------------------------------------------- channel
def rc_of(grid: ex.Grid, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return (grid.north - lat) / grid.dy, (lon - grid.west) / grid.dx


def bank_heights(
    z: np.ndarray, rows: np.ndarray, cols: np.ndarray, half_px: np.ndarray, pixel_m: float
) -> np.ndarray:
    """The low bank beside each node: the median terrain from ``BANK_FROM_M`` to ``BANK_TO_M``
    beyond the half width on each side, at right angles to the line; the lower side."""
    out = np.full(rows.size, np.nan)
    for k in range(rows.size):
        a, b = max(0, k - 1), min(rows.size - 1, k + 1)
        d = np.array([rows[b] - rows[a], cols[b] - cols[a]])
        norm = math.hypot(*d)
        if norm == 0:
            continue
        nr, nc = -d[1] / norm, d[0] / norm
        t = np.arange(half_px[k] + BANK_FROM_M / pixel_m, half_px[k] + BANK_TO_M / pixel_m, 0.5)
        sides = [st.sample(z, rows[k] + s * t * nr, cols[k] + s * t * nc) for s in (-1, 1)]
        meds = [float(np.nanmedian(v)) for v in sides if np.isfinite(v).any()]
        if meds:
            out[k] = min(meds)
    return out


def fill_gaps(v: np.ndarray) -> tuple[np.ndarray, int]:
    bad = ~np.isfinite(v) | (v <= 0)
    if bad.all():
        raise ValueError("no usable value")
    x = np.arange(v.size)
    out = v.copy()
    out[bad] = np.interp(x[bad], x[~bad], v[~bad])
    return out, int(bad.sum())


def q2_for(
    points: dict[str, tuple[float, float, list[tuple[float, float]]]], *, live: bool
) -> dict[str, Any]:
    """GEOGLOWS reach and 2-year flow for each named place: the reaches nearest the candidate
    node points are looked up, the one with the largest mean flow is taken (a small tributary
    near the main stem has a mean of a few m³/s), and its daily series gives the annual maxima."""
    import csv as _csv
    from datetime import date

    out: dict[str, Any] = {}
    for key, (_lon, _lat, candidates) in points.items():
        tried = {}
        for lon, lat in candidates:
            rid = mf.river_id(lat, lon, live=live)
            if rid not in tried:
                tried[rid] = mf.mean_flow(rid, live=live)
        rid = max(tried, key=tried.get)
        path = mf.daily(rid, live=live)
        days, flows = [], []
        with path.open(encoding="utf-8") as fh:
            rows = _csv.reader(fh)
            next(rows)
            for t, q in rows:
                days.append(date.fromisoformat(t[:10]))
                flows.append(float(q) if q else math.nan)
        maxima = ch.annual_maxima(days, flows)
        held = net.held(path) or {}
        out[key] = {
            "river_id": rid,
            "candidates_mean_m3s": {str(k): round(v, 2) for k, v in tried.items()},
            "first_day": str(days[0]),
            "last_day": str(days[-1]),
            "years": len(maxima),
            "first_year": min(maxima),
            "last_year": max(maxima),
            "q2_median_m3s": round(ch.median_flow(maxima.values()), 1),
            "q2_gumbel_m3s": round(ch.gumbel_flow(maxima.values(), 2), 1),
            "mean_flow_m3s": round(tried[rid], 1),
            "maxima": {str(k): round(v, 1) for k, v in maxima.items()},
            "retrieved_at": held.get("retrieved_at", ""),
            "path": path,
            "url": held.get("url", ""),
        }
    return out


def candidates_near(line: sw.Line, i: int) -> list[tuple[float, float]]:
    """Points on a grid of ``Q_GRID_DEG`` steps within ``Q_RADIUS_DEG`` of node ``i``: the
    GEOGLOWS and SWORD centrelines do not coincide, and the reach nearest a SWORD node is often a
    small side stream."""
    steps = np.arange(-Q_RADIUS_DEG, Q_RADIUS_DEG + 1e-9, Q_GRID_DEG)
    return [
        (round(float(line.lon[i] + a), 5), round(float(line.lat[i] + b), 5))
        for a in steps
        for b in steps
    ]


def build_channel(
    net_: dict[str, Any], grid: ex.Grid, z: np.ndarray, flows: dict[str, Any]
) -> dict[str, Any]:
    dy, dx = tf.pixel_metres(grid, EARTH_RADIUS_KM)
    pixel_m = math.sqrt(dx * dy)
    lim = net_["lim"].take(np.nonzero(net_["lim_keep"])[0])
    oli = net_["oli"].take(np.nonzero(net_["oli_keep"])[0])
    conf = int(np.nonzero(lim.reach_id == net_["confluence_reach"])[0][0])
    q_up = flows["limpopo_combomune"]["q2_median_m3s"]
    q_down = flows["limpopo_below_confluence"]["q2_median_m3s"]
    q_ele = flows["elefantes_tailwater"]["q2_median_m3s"]
    out = {}
    for name, line, q in (
        ("limpopo", lim, np.where(np.arange(len(lim)) < conf, q_up, q_down)),
        ("elefantes", oli, np.full(len(oli), q_ele)),
    ):
        raw_width, filled_w = fill_gaps(line.max_width.copy())
        width = ndimage.median_filter(raw_width, size=WIDTH_WINDOW_NODES, mode="nearest")
        rows, cols = rc_of(grid, line.lon, line.lat)
        half = width / 2.0 / pixel_m
        bank_raw = bank_heights(z, rows, cols, half, pixel_m)
        bank_raw, filled_b = fill_gaps(bank_raw)
        x = ch.chainage(line.lon, line.lat, EARTH_RADIUS_KM)
        spacing = float(np.median(np.diff(x)))
        surface = ch.bank_profile(
            bank_raw,
            median_window=BANK_WINDOW_NODES,
            mean_window=BANK_MEAN_NODES,
            min_drop=MIN_SLOPE * spacing,
        )
        # solved on every SOLVE_EVERY-th node (and the last), interpolated between
        at = np.unique(np.r_[np.arange(0, x.size, SOLVE_EVERY), x.size - 1])
        res = ch.gvf_depths(
            x[at],
            surface[at],
            width[at],
            q[at],
            MANNING_CHANNEL,
            min_slope=MIN_SLOPE,
            max_depth=MAX_DEPTH_M,
        )
        depth = np.interp(x, x[at], res.depth)
        critical = np.zeros(x.size, bool)
        capped = np.zeros(x.size, bool)
        critical[at], capped[at] = res.critical, res.capped
        bed = surface - depth
        out[name] = {
            "line": line,
            "rows": rows,
            "cols": cols,
            "half_px": half,
            "width": width,
            "bank_raw": bank_raw,
            "surface": surface,
            "depth": depth,
            "bed": bed,
            "critical": critical,
            "capped": capped,
            "chainage": x,
            "q": q,
            "solved_nodes": int(at.size),
            "raw_width": raw_width,
            "wetted_width": line.width,
            "filled_width": filled_w,
            "filled_bank": filled_b,
            "iterations": res.iterations,
            "converged": res.converged,
            "confluence_index": conf if name == "limpopo" else None,
            "spacing_m": spacing,
        }
    burned = z.copy()
    mask = np.zeros(z.shape, bool)
    for c in out.values():
        burned, m = ch.burn(burned, c["rows"], c["cols"], c["half_px"], c["bed"])
        mask |= m
    ends = [
        (int(out["limpopo"]["rows"][0]), int(out["limpopo"]["cols"][0])),
        (int(out["limpopo"]["rows"][-1]), int(out["limpopo"]["cols"][-1])),
        (int(out["elefantes"]["rows"][0]), int(out["elefantes"]["cols"][0])),
    ]
    return {
        "lines": out,
        "burned": burned,
        "mask": mask,
        "ends": ends,
        "pixel_m": pixel_m,
        "connected": ch.connects(mask, ends),
    }


# ---------------------------------------------------------------------------- structures
def macarretane_trace(net_: dict[str, Any]) -> st.Structure | None:
    """The barrage as a line across the river at the SWORD dam reach, if OSM has none: through
    the reach's middle node, at right angles to the river, as long as the reach's largest
    maximum width."""
    lim = net_["lim"]
    idx = np.nonzero(lim.reach_type == sw.DAM)[0]
    if idx.size == 0:
        return None
    k = int(idx[idx.size // 2])
    a, b = max(0, k - 2), min(len(lim) - 1, k + 2)
    dlon = (lim.lon[b] - lim.lon[a]) * math.cos(math.radians(lim.lat[k]))
    dlat = lim.lat[b] - lim.lat[a]
    norm = math.hypot(dlon, dlat)
    nlon, nlat = -dlat / norm, dlon / norm
    half_deg = float(lim.max_width[idx].max()) / 2.0 / 111195.0
    lon = np.array(
        [
            lim.lon[k] - nlon * half_deg / math.cos(math.radians(lim.lat[k])),
            lim.lon[k] + nlon * half_deg / math.cos(math.radians(lim.lat[k])),
        ]
    )
    lat = np.array([lim.lat[k] - nlat * half_deg, lim.lat[k] + nlat * half_deg])
    return st.Structure(
        f"sword-dam-{int(lim.reach_id[k])}",
        "dam_or_weir",
        "Macarretane barrage (traced from SWORD)",
        lon,
        lat,
        {},
        source="SWORD v16 dam reach, traced across the river",
    )


def build_structures(
    net_: dict[str, Any], grid: ex.Grid, z: np.ndarray, domain: np.ndarray, poly: Any
) -> dict[str, Any]:
    import shapely

    doc = json.loads(osm_path().read_text(encoding="utf-8"))
    items = st.parse(doc)
    rivers = [s for s in items if s.kind == "river"]
    items = [s for s in items if s.kind != "river"]
    inside = [
        s
        for s in items
        if shapely.intersects(poly, shapely.LineString(np.column_stack([s.lon, s.lat])))
    ]
    barrage = dm.point("Macarretane barrage")
    has_barrage = any(
        s.kind == "dam_or_weir" and min(np.hypot(s.lon - barrage.lon, s.lat - barrage.lat)) < 0.02
        for s in inside
    )
    traced_barrage = None
    if not has_barrage:
        traced_barrage = macarretane_trace(net_)
        if traced_barrage is not None:
            inside.append(traced_barrage)
    dy, dx = tf.pixel_metres(grid, EARTH_RADIUS_KM)
    pixel_m = math.sqrt(dx * dy)
    ridges = st.ridges(
        z,
        domain & np.isfinite(z),
        pixel_m=pixel_m,
        window_px=WINDOW_PX,
        rel_min=REL_MIN_M,
        min_length_m=MIN_LENGTH_M,
        min_elongation=MIN_ELONGATION,
    )
    dense = []
    for s in inside:
        rows, cols = rc_of(grid, s.lon, s.lat)
        pts = st.resample_line(rows, cols, 1.0)
        r, c = np.floor(pts[:, 0]).astype(int), np.floor(pts[:, 1]).astype(int)
        ok = (r >= 0) & (r < z.shape[0]) & (c >= 0) & (c < z.shape[1])
        ok[ok] &= domain[r[ok], c[ok]]
        dense.append(pts[ok])
    per_line, explained = st.reconcile(dense, ridges.labels, tol_px=TOL_PX, match_share=MATCH_SHARE)
    rows_out = []
    profiles: dict[str, list[dict[str, Any]]] = {}
    for s, pts, pl in zip(inside, dense, per_line, strict=True):
        prof = st.crest_along(
            z,
            pts,
            pixel_m=pixel_m,
            step_m=STEP_M,
            crest_half_m=CREST_HALF_M,
            plain_from_m=PLAIN_FROM_M,
            plain_to_m=PLAIN_TO_M,
        )
        if s.kind == "dam_or_weir" and not prof and len(pts) >= 1:
            # a short weir: one profile along its own line through its middle
            prof = st.crest_along(
                z,
                st.resample_line(*np.array(rc_of(grid, s.lon, s.lat)), 0.5),
                pixel_m=pixel_m,
                step_m=pixel_m,
                crest_half_m=CREST_HALF_M,
                plain_from_m=PLAIN_FROM_M,
                plain_to_m=PLAIN_TO_M,
            )[:1]
        summ = st.summary(prof)
        found = pl["share"] >= MATCH_SHARE
        height = summ.get("height_m")
        rows_out.append(
            {
                "id": s.id,
                "source": s.source,
                "kind": s.kind,
                "name": s.name,
                "osm_tags": ";".join(
                    f"{k}={v}"
                    for k, v in sorted(s.tags.items())
                    if k
                    in (
                        "man_made",
                        "waterway",
                        "highway",
                        "railway",
                        "embankment",
                        "bridge",
                        "surface",
                        "ref",
                    )
                ),
                "length_in_domain_m": round(len(pts) * pixel_m, 0),
                "found_by": "both" if found else "traced only",
                "dem_match_share": pl["share"],
                "profiles": summ.get("profiles", 0),
                "crest_m": summ.get("crest_m"),
                "height_m": height,
                "height_low_side_m": summ.get("height_low_side_m"),
                "height_p25_m": summ.get("height_p25_m"),
                "height_p75_m": summ.get("height_p75_m"),
                "crest_tag": "P" if summ.get("crest_m") is not None else "",
                "decision": st.decide(
                    s.kind, height, dike_min=DIKE_MIN_M, road_min=ROAD_MIN_M, found_by_dem=found
                ),
            }
        )
        profiles[s.id] = prof
    for cand in ridges.candidates:
        lab = cand["label"]
        if explained.get(lab):
            continue
        rr, cc = np.nonzero(ridges.labels == lab)
        lon = grid.west + (cc.mean() + 0.5) * grid.dx
        lat = grid.north - (rr.mean() + 0.5) * grid.dy
        crest = float(np.nanmax(z[rr, cc]))
        rows_out.append(
            {
                "id": f"dem-{lab}",
                "source": "DEM embankment detector",
                "kind": "dem_ridge",
                "name": f"ridge at {lon:.4f} E {abs(lat):.4f} S",
                "osm_tags": "",
                "length_in_domain_m": cand["length_m"],
                "found_by": "DEM only",
                "dem_match_share": None,
                "profiles": 0,
                "crest_m": round(crest, 2),
                "height_m": cand["median_relative_m"],
                "height_low_side_m": None,
                "height_p25_m": None,
                "height_p75_m": None,
                "crest_tag": "P",
                "decision": "listed for review against imagery; not in the model",
            }
        )
    return {
        "rows": rows_out,
        "profiles": profiles,
        "ridges": ridges,
        "rivers": len(rivers),
        "osm_ways": len(doc.get("elements", [])),
        "traced_barrage": traced_barrage,
        "inside": inside,
        "dense": dense,
        "pixel_m": pixel_m,
    }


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


def figures(ctx: dict[str, Any]) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = _tokens()
    out = []
    grid, dom = ctx["tgrid"], ctx["tmask"]
    ext = [
        grid.west,
        grid.west + grid.width * grid.dx,
        grid.north - grid.height * grid.dy,
        grid.north,
    ]

    # 1. domain
    fig, ax = plt.subplots(figsize=(7, 7.5))
    d = ctx["domain"]
    g = d["grid"]
    gext = [g.west, g.west + g.width * g.dx, g.north - g.height * g.dy, g.north]
    ax.imshow(
        np.where(d["wet"], 1.0, np.nan),
        extent=gext,
        cmap="Blues",
        vmin=0,
        vmax=2,
        interpolation="nearest",
    )
    x, y = d["polygon"].exterior.xy
    ax.plot(x, y, color=t["--ink"], lw=1.2, label="domain")
    for name, c in ctx["channel"]["lines"].items():
        ax.plot(
            c["line"].lon,
            c["line"].lat,
            color=t["--c4"],
            lw=1.0,
            label="centreline (SWORD)" if name == "limpopo" else None,
        )
    for p in dm.POINTS:
        ax.plot(p.lon, p.lat, "o", ms=4, color=t["--report"])
        ax.annotate(p.name, (p.lon, p.lat), xytext=(4, 4), textcoords="offset points", fontsize=8)
    from flood_lab.page_mozambique import CHOKWE

    w_, s_, e_, n_ = CHOKWE
    ax.plot(
        [w_, e_, e_, w_, w_],
        [s_, s_, n_, n_, s_],
        ls="--",
        lw=0.8,
        color=t["--ink-2"],
        label="M3 Chókwè box",
    )
    ax.set_xlim(BOX[0], BOX[2])
    ax.set_ylim(BOX[1], BOX[3])
    ax.set_aspect(1 / math.cos(math.radians(-24.2)))
    ax.set_title(
        f"M5 domain, {d['area_km2']:.0f} km² (blue: JRC 1-in-{DOMAIN_PERIOD}-year extent)",
        fontsize=9,
    )
    ax.legend(fontsize=7, loc="upper right")
    out.append(_save(fig, FIGURES / "m5_domain.png"))
    plt.close(fig)

    # 2. corrected minus uncorrected
    diff = np.where(dom, ctx["corrected"] - ctx["dsm"], np.nan)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 5.5), gridspec_kw={"width_ratios": [3, 2]})
    im = a1.imshow(diff, extent=ext, cmap="viridis", vmin=-15, vmax=0, interpolation="nearest")
    fig.colorbar(im, ax=a1, shrink=0.7, label="corrected minus GLO-30 (m)")
    a1.set_aspect(1 / math.cos(math.radians(-24.2)))
    a1.set_title("Terrain correction over the domain", fontsize=9)
    v = diff[np.isfinite(diff) & (diff < 0)]
    a2.hist(v, bins=60, color=t["--c3"])
    a2.set_yscale("log")
    a2.set_xlabel("change where lowered (m)")
    a2.set_ylabel("pixels")
    a2.set_title(
        f"{v.size:,} of {int(np.isfinite(diff).sum()):,} domain pixels lowered", fontsize=9
    )
    out.append(_save(fig, FIGURES / "m5_terrain_difference.png"))
    plt.close(fig)

    # 3. long profiles
    fig, axes = plt.subplots(
        2, 2, figsize=(12, 7), sharex="col", gridspec_kw={"height_ratios": [3, 1]}
    )
    for j, (name, c) in enumerate(ctx["channel"]["lines"].items()):
        km = c["chainage"] / 1000.0
        ax = axes[0, j]
        ax.plot(km, c["bank_raw"], lw=0.6, color=t["--mute"], label="low bank (DEM)")
        ax.plot(km, c["surface"], lw=1.2, color=t["--c2"], label="bankfull surface")
        ax.plot(km, c["bed"], lw=1.2, color=t["--c4"], label="bed (GVF depth)")
        flag = c["critical"] | c["capped"]
        if flag.any():
            ax.plot(
                km[flag], c["bed"][flag], "x", color=t["--report"], ms=4, label="critical or capped"
            )
        ax.set_ylabel("m (GLO-30 heights)")
        ax.set_title(
            f"{name.capitalize()}: bankfull flow "
            f"{'/'.join(f'{v:.0f}' for v in sorted(set(c['q'].tolist())))} m³/s",
            fontsize=9,
        )
        ax.legend(fontsize=7)
        axes[1, j].plot(km, c["raw_width"], lw=0.4, color=t["--mute"], label="SWORD max_width")
        axes[1, j].plot(km, c["width"], lw=1.0, color=t["--ink-2"], label="used (5 km median)")
        axes[1, j].plot(
            km, c["wetted_width"], lw=0.6, color=t["--c1"], label="SWORD width (wetted)"
        )
        axes[1, j].legend(fontsize=6)
        axes[1, j].set_ylabel("width (m)")
        axes[1, j].set_xlabel("km downstream")
    out.append(_save(fig, FIGURES / "m5_channel_profile.png"))
    plt.close(fig)

    # 4. cross-profiles: the channel at the stations and the structures carried as weirs
    panels = ctx["cross_profiles"]
    n = len(panels)
    cols = 3
    rows_ = math.ceil(n / cols)
    fig, axes = plt.subplots(rows_, cols, figsize=(12, 3.0 * rows_), squeeze=False)
    for ax, p in zip(axes.ravel(), panels, strict=False):
        ax.plot(p["offset_m"], p["dsm"], lw=0.7, color=t["--mute"], label="GLO-30")
        ax.plot(p["offset_m"], p["corrected"], lw=1.0, color=t["--c2"], label="corrected")
        ax.plot(p["offset_m"], p["burned"], lw=1.0, color=t["--c4"], ls="--", label="with channel")
        if p.get("crest") is not None:
            ax.axhline(p["crest"], color=t["--report"], lw=0.6, ls=":", label="crest (P)")
        ax.set_title(p["title"], fontsize=8)
        ax.tick_params(labelsize=7)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    axes[0, 0].legend(fontsize=6)
    fig.supxlabel("offset across the line (m)", fontsize=8)
    fig.supylabel("height (m)", fontsize=8)
    fig.tight_layout()
    out.append(_save(fig, FIGURES / "m5_cross_profiles.png"))
    plt.close(fig)

    # 5. structures
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.imshow(
        np.where(dom, ctx["corrected"], np.nan), extent=ext, cmap="Greys_r", interpolation="nearest"
    )
    colours = {
        "line weir": t["--report"],
        "fallback": t["--c4"],
        "excluded": t["--mute"],
        "listed": t["--c2"],
        "not a": t["--mute"],
    }
    drawn = set()
    s_ = ctx["structures"]
    for row, s in zip(s_["rows"], s_["inside"], strict=False):
        key = next(k for k in colours if row["decision"].startswith(k))
        ax.plot(
            s.lon,
            s.lat,
            color=colours[key],
            lw=1.0 if key != "excluded" else 0.5,
            label=key if key not in drawn else None,
        )
        drawn.add(key)
    lab = s_["ridges"].labels
    only = [int(r["id"][4:]) for r in s_["rows"] if r["found_by"] == "DEM only"]
    if only:
        rr, cc = np.nonzero(np.isin(lab, only))
        ax.plot(
            grid.west + (cc + 0.5) * grid.dx,
            grid.north - (rr + 0.5) * grid.dy,
            ",",
            color=colours["listed"],
            label="DEM only (listed)",
        )
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_aspect(1 / math.cos(math.radians(-24.2)))
    ax.legend(fontsize=7, loc="upper right")
    ax.set_title("Structures by decision on the corrected terrain", fontsize=9)
    out.append(_save(fig, FIGURES / "m5_structures.png"))
    plt.close(fig)

    # 6. structure table (counts by kind and decision)
    counts: dict[tuple[str, str], int] = {}
    for r in s_["rows"]:
        k = (r["kind"], r["decision"])
        counts[k] = counts.get(k, 0) + 1
    cells = [[k, d, str(v)] for (k, d), v in sorted(counts.items())]
    fig, ax = plt.subplots(figsize=(11, 0.35 * len(cells) + 1))
    ax.axis("off")
    tab = ax.table(
        cellText=cells,
        colLabels=["kind", "decision", "count"],
        loc="center",
        cellLoc="left",
        colWidths=[0.15, 0.75, 0.1],
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(8)
    ax.set_title("M5 structure table: counts by kind and decision", fontsize=9)
    out.append(_save(fig, FIGURES / "m5_structure_table.png"))
    plt.close(fig)

    # 7. annual maxima and the 2-year flow
    fl = ctx["flows"]
    fig, axes = plt.subplots(1, len(fl), figsize=(12, 3.2), sharey=False)
    for ax, (k, f) in zip(axes, fl.items(), strict=True):
        years = [int(y) for y in f["maxima"]]
        ax.plot(years, list(f["maxima"].values()), ".", ms=3, color=t["--ink-2"])
        ax.axhline(
            f["q2_median_m3s"],
            color=t["--report"],
            lw=1,
            label=f"median {f['q2_median_m3s']:.0f} m³/s",
        )
        ax.set_title(f"{k} (GEOGLOWS {f['river_id']})", fontsize=8)
        ax.legend(fontsize=7)
        ax.tick_params(labelsize=7)
    axes[0].set_ylabel("annual maximum daily flow (m³/s)", fontsize=8)
    out.append(_save(fig, FIGURES / "m5_q2.png"))
    plt.close(fig)
    return out


def benchmark_figure(ctx: dict[str, Any]) -> str:
    """Corrected terrain minus FABDEM: written to the cache only (benchmark-only data)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    grid, dom = ctx["tgrid"], ctx["tmask"]
    ext = [
        grid.west,
        grid.west + grid.width * grid.dx,
        grid.north - grid.height * grid.dy,
        grid.north,
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    for ax, (title, a) in zip(
        axes,
        (("GLO-30 minus FABDEM", ctx["dsm"]), ("corrected minus FABDEM", ctx["corrected"])),
        strict=True,
    ):
        im = ax.imshow(
            np.where(dom, a - ctx["fabdem"], np.nan),
            extent=ext,
            cmap="RdBu_r",
            vmin=-10,
            vmax=10,
            interpolation="nearest",
        )
        ax.set_title(title + " (benchmark-only, not shipped)", fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.6)
    path = mf.benchmark_folder() / "m5_fabdem_difference.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100, bbox_inches="tight")
    plt.close(fig)
    return _relative(path)


def cross_profiles(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    """Profiles across the channel at the stations and across each structure carried as a weir
    (or carried in the fallback), at the profile nearest its middle."""
    pixel_m = ctx["channel"]["pixel_m"]
    out = []
    lines = ctx["channel"]["lines"]
    lim, ele = lines["limpopo"], lines["elefantes"]
    stations = {
        "Combomune": (lim, 0),
        "tailwater": (ele, 0),
        "downstream end": (lim, len(lim["rows"]) - 1),
    }
    for name in ("Macarretane barrage", "Chókwè"):
        p = dm.point(name)
        stations[name] = (lim, dm.snap(p.lon, p.lat, lim["line"].lon, lim["line"].lat))
    for name in CHANNEL_STATIONS:
        c, k = stations[name]
        a, b = max(0, k - 1), min(len(c["rows"]) - 1, k + 1)
        d = np.array([c["rows"][b] - c["rows"][a], c["cols"][b] - c["cols"][a]])
        d /= math.hypot(*d)
        half = (c["width"][k] / 2 + 1500.0) / pixel_m
        prof = {}
        for key in ("dsm", "corrected", "burned"):
            off, v = st.profile_across(ctx[key], c["rows"][k], c["cols"][k], d[0], d[1], half, 0.5)
            prof[key] = v
        out.append(
            {
                "title": f"Channel at {name} (width {c['width'][k]:.0f} m, depth "
                f"{c['depth'][k]:.1f} m)",
                "offset_m": off * pixel_m,
                **prof,
            }
        )
    s_ = ctx["structures"]
    shown = [
        (r, s, pts)
        for r, s, pts in zip(s_["rows"], s_["inside"], s_["dense"], strict=False)
        if r["decision"].startswith(("line weir", "fallback")) and len(pts) >= 3
    ]
    shown.sort(key=lambda x: -(x[0]["length_in_domain_m"] or 0))
    for r, _s, pts in shown[:9]:
        k = len(pts) // 2
        a, b = pts[max(0, k - 2)], pts[min(len(pts) - 1, k + 2)]
        d = (b - a) / max(math.hypot(*(b - a)), 1e-9)
        prof = {}
        for key in ("dsm", "corrected", "burned"):
            off, v = st.profile_across(
                ctx[key], pts[k][0], pts[k][1], d[0], d[1], PLAIN_TO_M / pixel_m, 0.5
            )
            prof[key] = v
        label = r["name"] or r["id"]
        out.append(
            {
                "title": f"{r['kind']}: {label[:40]} (height {r['height_m']} m)",
                "offset_m": off * pixel_m,
                "crest": r["crest_m"],
                **prof,
            }
        )
    return out


# ---------------------------------------------------------------------------- tables
def write_csv(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    from lab_common.io import write_text_atomic

    write_text_atomic(path, buf.getvalue())
    return {
        "path": str(path.relative_to(paths.ROOT)),
        "rows": len(rows),
        "sha256": net.sha256(path),
    }


def channel_rows(lines: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for name, c in lines.items():
        for k in range(len(c["rows"])):
            rows.append(
                {
                    "river": name,
                    "node_id": int(c["line"].node_id[k]),
                    "reach_id": int(c["line"].reach_id[k]),
                    "lon": round(float(c["line"].lon[k]), 5),
                    "lat": round(float(c["line"].lat[k]), 5),
                    "chainage_m": round(float(c["chainage"][k]), 0),
                    "width_m": round(float(c["width"][k]), 1),
                    "bank_dem_m": round(float(c["bank_raw"][k]), 2),
                    "bankfull_surface_m": round(float(c["surface"][k]), 2),
                    "depth_m": round(float(c["depth"][k]), 2),
                    "bed_m": round(float(c["bed"][k]), 2),
                    "flow_m3s": round(float(c["q"][k]), 1),
                    "flag": "critical"
                    if c["critical"][k]
                    else ("capped" if c["capped"][k] else ""),
                }
            )
    return rows


# ---------------------------------------------------------------------------- the record
def run_tests() -> dict[str, Any]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(  # noqa: S603  a fixed command
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(TESTS)],
        capture_output=True,
        text=True,
        cwd=paths.ROOT,
        env=env,
        check=False,
    )
    tail = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    summary = tail[-1] if tail else done.stdout[-200:]
    counts = {w: int(n) for n, w in re.findall(r"(\d+) (passed|failed|error)", summary)}
    return {
        "returncode": done.returncode,
        "summary": summary,
        "passed": counts.get("passed", 0),
        "failed": counts.get("failed", 0) + counts.get("error", 0),
    }


def parameters() -> list[Parameter]:
    P = Parameter
    return [
        P(
            "domain_period",
            DOMAIN_PERIOD,
            "I",
            "the largest JRC map, so the domain holds every mapped extent",
        ),
        P("buffer_m", BUFFER_M, "P", "margin around the centreline and the wet area; not tuned"),
        P(
            "wet_reach_m",
            WET_REACH_M,
            "P",
            "wet pixels kept up to this distance from the centreline",
        ),
        P(
            "downstream_lon",
            DOWNSTREAM_LON,
            "I",
            "east edge of the M3 Chókwè box (page_mozambique"
            ".CHOKWE), so the scored footprint lies inside the domain",
        ),
        P("limpopo_start_reach", LIMPOPO_START, "S", "SWORD v16 reach upstream of Combomune"),
        P("olifants_start_reach", OLIFANTS_START, "S", "SWORD v16 Massingir reservoir reach"),
        P(
            "worldcover_share_min",
            SHARE_MIN,
            "P",
            "share of 10 m pixels of a class for a 30 m pixel to be corrected",
        ),
        P("grow_px", GROW_PX, "P", "pixels added around corrected areas for their edges"),
        P("fill_search_px", SEARCH_PX, "P", "largest inverse-distance search, about 3 km"),
        P("built_max_m", BUILT_MAX_M, "P", "largest lowering of a built-up pixel"),
        P(
            "keep_traced",
            "OSM roads, railways, canals, dams and weirs, grown by 1 pixel",
            "I",
            "WorldCover counts roads as built-up; correcting them removes embankments",
        ),
        P(
            "glad_codes_above",
            GLAD_CODES_ABOVE,
            "S",
            "GLAD forest height: values 0 to 60 m, "
            "101 to 103 water, snow, no data (glad.umd.edu/dataset/gedi)",
        ),
        P(
            "manning_channel",
            MANNING_CHANNEL,
            "P",
            "channel roughness; no source read; M8 tunes channel depth within a logged range",
        ),
        P("max_depth_m", MAX_DEPTH_M, "P", "cap on the solved depth"),
        P("bank_band_m", [BANK_FROM_M, BANK_TO_M], "P", "band beyond the half width read as bank"),
        P(
            "bank_window_nodes",
            BANK_WINDOW_NODES,
            "P",
            "running median over SWORD nodes (about 200 m apart)",
        ),
        P(
            "bank_mean_nodes",
            BANK_MEAN_NODES,
            "P",
            "running mean after the non-increasing fit, "
            "about 20 km: shorter windows leave flat steps where the uniform-flow depth runs to "
            "the cap",
        ),
        P(
            "width_source",
            "SWORD max_width",
            "I",
            "bank-to-bank width including bars and "
            "islands, nearer the bankfull channel of a sand-bed river than the wetted width at "
            "mean flow (SWORD width, also reported)",
        ),
        P("width_window_nodes", WIDTH_WINDOW_NODES, "P", "running median of the width, about 5 km"),
        P("solve_every_nodes", SOLVE_EVERY, "P", "energy equation solved about every 1 km"),
        P("min_slope", MIN_SLOPE, "P", "smallest bankfull surface slope kept"),
        P(
            "q2_rule",
            "median of annual maxima of daily flow, hydrological year from 1 October",
            "I",
            "the 2-year flow is exceeded in half the years; wet season Nov to Mar",
        ),
        P("detector_window_px", WINDOW_PX, "P", "white top-hat window, about 600 m"),
        P("detector_rel_min_m", REL_MIN_M, "P", "smallest relative elevation of a ridge pixel"),
        P("detector_min_length_m", MIN_LENGTH_M, "P", "shortest candidate"),
        P(
            "detector_min_elongation",
            MIN_ELONGATION,
            "P",
            "least ratio of spreads along and across",
        ),
        P("reconcile_tol_px", TOL_PX, "P", "about 60 m"),
        P(
            "reconcile_match_share",
            MATCH_SHARE,
            "P",
            "share of a line near a candidate to count as found by both",
        ),
        P("profile_step_m", STEP_M, "P", ""),
        P("crest_half_m", CREST_HALF_M, "P", "crest searched within this of the line"),
        P("plain_band_m", [PLAIN_FROM_M, PLAIN_TO_M], "P", "floodplain level band each side"),
        P("dike_min_m", DIKE_MIN_M, "P", "least height for a dike or canal bank to be carried"),
        P("road_min_m", ROAD_MIN_M, "P", "least height for a road or railway to be carried"),
        P("fallback_dike_m", FALLBACK_DIKE_M, "S", "plan M5 fallback: a uniform 2 m dike"),
    ]


def build(args: argparse.Namespace) -> Record:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    not_obtained: list[dict[str, str]] = []
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []
    figs: list[str] = []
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
            "the M5 synthetic tests pass (tests/flood/test_m5_domain.py: domain "
            "cut, terrain correction bounds, 2-year flow, normal and gradually varied flow depth, "
            "burning and continuity, Overpass parsing, ridge detector, reconciliation, crest "
            "profiles, decisions); counted: tests failed, with pytest's exit code 0",
            tests["returncode"] == 0 and tests["failed"] == 0 and tests["passed"] > 0,
            value=tests["failed"],
            threshold=0,
            unit="tests failed",
            note=tests["summary"],
        )
    )
    t0 = time.perf_counter()

    # network and domain -----------------------------------------------------------------------
    net_ = network()
    domain = build_domain(net_)
    t0 = lap("domain", t0)
    poly = domain["polygon"]
    import shapely

    lim, oli = net_["lim"], net_["oli"]
    ends = {
        "upstream_limpopo": {
            "place": "Combomune",
            "node_id": int(lim.node_id[net_["i0"]]),
            "lon": float(lim.lon[net_["i0"]]),
            "lat": float(lim.lat[net_["i0"]]),
        },
        "upstream_elefantes": {
            "place": "Massingir tailwater (first node below the SWORD dam reach)",
            "node_id": int(oli.node_id[net_["j0"]]),
            "lon": float(oli.lon[net_["j0"]]),
            "lat": float(oli.lat[net_["j0"]]),
        },
        "downstream": {
            "place": f"last main-stem node west of {DOWNSTREAM_LON} E",
            "node_id": int(lim.node_id[net_["i1"]]),
            "lon": float(lim.lon[net_["i1"]]),
            "lat": float(lim.lat[net_["i1"]]),
        },
    }
    covers = {
        p.name: bool(shapely.contains(poly, shapely.Point(p.lon, p.lat)))
        for p in dm.POINTS
        if p.name not in ("Massingir Dam", "Combomune")
    }
    for k, e in ends.items():
        covers[k] = bool(shapely.intersects(poly.buffer(0.002), shapely.Point(e["lon"], e["lat"])))
    xai = bool(shapely.contains(poly, shapely.Point(*XAI_XAI)))
    numbers["domain"] = {
        "area_km2": round(domain["area_km2"], 1),
        "bounds": dm.bounds_of(poly),
        "ends": ends,
        "contains": covers,
        "contains_xai_xai": xai,
        "points": [
            {
                "name": p.name,
                "lon": p.lon,
                "lat": p.lat,
                "role": p.role,
                "tag": p.tag,
                "source": p.source,
            }
            for p in dm.POINTS
        ],
        "jrc_grid": {
            "west": domain["grid"].west,
            "north": domain["grid"].north,
            "pixels": [domain["grid"].height, domain["grid"].width],
        },
        "sword_reaches": {
            "limpopo": net_["lim_reaches"],
            "elefantes": net_["oli_reaches"],
            "confluence": net_["confluence_reach"],
        },
        "decision": "default domain of requirements section 7 kept; Xai-Xai not included "
        "(owner, 16 Dec 2026); Q6 stays open, deferred to M8",
    }
    checks.append(
        Check(
            "domain_recorded",
            "the domain polygon holds Chókwè, Guijá and the Macarretane barrage, "
            "both upstream ends (Combomune and the Massingir tailwater, as snapped to the "
            "centreline) "
            "and the downstream end, and not Xai-Xai (count of places missed, Xai-Xai counted "
            "as missed when inside)",
            all(covers.values()) and not xai,
            value=sum(not v for v in covers.values()) + int(xai),
            threshold=0,
            unit="places",
            note=f"{domain['area_km2']:.0f} km², bounds {dm.bounds_of(poly)}",
        )
    )
    simple = poly.simplify(0.002, preserve_topology=True)
    from lab_common.io import write_text_atomic

    geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "name": "M5 Chókwè model domain",
                    "area_km2": round(domain["area_km2"], 1),
                    "licence": "derived from JRC flood maps 2.1.2 (ODbL per publisher README) "
                    "and SWORD v16 "
                    "(CC BY 4.0); see docs/flood/reports/MZ5-domain-terrain-structures.md",
                },
                "geometry": shapely.geometry.mapping(simple),
            }
        ],
    }
    gpath = TABLE_DIR / "m5_domain.geojson"
    write_text_atomic(
        gpath,
        json.dumps(geo, indent=None, separators=(",", ":"), default=lambda v: round(v, 5)) + "\n",
    )
    tables["domain_geojson"] = {
        "path": str(gpath.relative_to(paths.ROOT)),
        "sha256": net.sha256(gpath),
    }

    # terrain ----------------------------------------------------------------------------------
    grid = terrain_grid(poly)
    dsm = tf.on_grid(glo30_paths(), grid)
    tree = tr.share_on_grid(worldcover_paths(), grid, [tr.TREE])
    built = tr.share_on_grid(worldcover_paths(), grid, [tr.BUILT])
    canopy = tr.height_on_grid(glad_paths(), grid, nodata_above=GLAD_CODES_ABOVE)
    t0 = lap("terrain_read", t0)
    keep = traced_mask(grid)
    corrected, masks = tr.correct_surface(
        dsm,
        tree,
        built,
        canopy,
        share_min=SHARE_MIN,
        grow=GROW_PX,
        search_px=SEARCH_PX,
        built_max=BUILT_MAX_M,
        keep=keep,
    )
    t0 = lap("terrain_correct", t0)
    tmask = mask_on(domain["mask"], domain["grid"], grid) & np.isfinite(dsm)
    dy, dx = tf.pixel_metres(grid, EARTH_RADIUS_KM)
    lat_rows = grid.row_lat(np.arange(grid.height))
    pix_km2 = (dy * dx / 1e6) * (
        np.cos(np.radians(lat_rows))
        / math.cos(math.radians(grid.north - grid.height * grid.dy / 2))
    )[:, None]
    wet100 = mask_on(
        np.isfinite(domain["depths"][jrc_maps.PERIODS.index(100)]), domain["grid"], grid
    )
    numbers["terrain"] = {
        "grid": {
            "west": grid.west,
            "north": grid.north,
            "d_deg": grid.dx,
            "pixels": [grid.height, grid.width],
            "pixel_m_ns_ew": [round(dy, 2), round(dx, 2)],
        },
        "corrected_minus_glo30": {
            "domain": tr.difference_stats(corrected, dsm, tmask, pix_km2),
            "domain_tree": tr.difference_stats(corrected, dsm, tmask & masks["tree"], pix_km2),
            "domain_built": tr.difference_stats(corrected, dsm, tmask & masks["built"], pix_km2),
            "jrc_rp100_extent": tr.difference_stats(corrected, dsm, tmask & wet100, pix_km2),
        },
        "masked_share_of_domain": {
            k: round(float((masks[k] & tmask).sum() / tmask.sum()), 4)
            for k in ("tree", "built", "target", "unreached")
        },
        "kept_traced_share_of_domain": round(float((keep & tmask).sum() / tmask.sum()), 4),
        "lowered_share_of_domain": round(float((masks["lowered"] & tmask).sum() / tmask.sum()), 4),
        "canopy_mean_m_where_tree": round(float(np.nanmean(canopy[masks["tree"] & tmask])), 2)
        if (masks["tree"] & tmask).any()
        else None,
        "glo30_missing_in_domain": int(
            domain["mask"].sum()
            and (~np.isfinite(dsm) & mask_on(domain["mask"], domain["grid"], grid)).sum()
        ),
    }
    bounded = bool(np.all(corrected[np.isfinite(dsm)] <= dsm[np.isfinite(dsm)] + 1e-4))
    lowered = numbers["terrain"]["corrected_minus_glo30"]["domain"]["changed_pixels"]
    checks.append(
        Check(
            "terrain_corrected",
            "the vegetation and building correction lowers some domain pixels "
            "and raises none (pixels lowered; 0 would mean no correction)",
            lowered > 0 and bounded,
            value=lowered,
            threshold="> 0, and no pixel raised",
            unit="pixels",
            note=f"mean change over the domain "
            f"{numbers['terrain']['corrected_minus_glo30']['domain']['mean_m']} m",
        )
    )

    # benchmark (step 9) ---------------------------------------------------------------------
    if fabdem_zip().exists():
        fab, members = fabdem_on(grid)
        numbers["benchmark_fabdem"] = {
            "members": members,
            "archive_sha256": (net.held(fabdem_zip()) or {}).get("sha256"),
            "glo30_minus_fabdem": tr.difference_stats(dsm, fab, tmask, pix_km2),
            "corrected_minus_fabdem": tr.difference_stats(corrected, fab, tmask, pix_km2),
            "corrected_minus_fabdem_rp100": tr.difference_stats(
                corrected, fab, tmask & wet100, pix_km2
            ),
            "glo30_minus_fabdem_rp100": tr.difference_stats(dsm, fab, tmask & wet100, pix_km2),
            "figure_in_cache": None,
            "shipped": False,
        }
    else:
        fab = None
        not_obtained.append({"what": "FABDEM (step 9 benchmark)", "why": "archive not held"})
    t0 = lap("benchmark", t0)

    # flows ----------------------------------------------------------------------------------
    mac = dm.point("Macarretane barrage")
    i_mac = dm.snap(mac.lon, mac.lat, lim.lon, lim.lat)
    flow_points = {
        "limpopo_combomune": (0, 0, candidates_near(lim, net_["i0"])),
        "elefantes_tailwater": (0, 0, candidates_near(oli, net_["j0"] + Q_SEARCH_NODES)),
        "limpopo_below_confluence": (0, 0, candidates_near(lim, i_mac)),
    }
    flows = q2_for(flow_points, live=args.fetch)
    for f in flows.values():
        inputs.append(_input(f["path"], f["url"]))
        f["path"] = _relative(f["path"])
    numbers["flows"] = {
        k: {kk: vv for kk, vv in v.items() if kk != "maxima"} for k, v in flows.items()
    }
    numbers["flows_source"] = (
        "GEOGLOWS ECMWF Streamflow Service, v2 retrospective simulation "
        "(REST API v2, service version 2.3.0), CC BY 4.0; not GloFAS, so "
        "Q13 is not touched"
    )
    t0 = lap("flows", t0)

    # channel --------------------------------------------------------------------------------
    chan = build_channel(net_, grid, corrected, flows)
    t0 = lap("channel", t0)
    lines = chan["lines"]
    numbers["channel"] = {}
    for name, c in lines.items():
        numbers["channel"][name] = {
            "nodes": len(c["rows"]),
            "length_km": round(float(c["chainage"][-1]) / 1000, 1),
            "solved_nodes": c["solved_nodes"],
            "nodes_width_42": int((c["wetted_width"] == 42.0).sum()),
            "nodes_max_width_42": int((c["raw_width"] == 42.0).sum()),
            "wetted_width_median_m": round(float(np.median(c["wetted_width"])), 0),
            "width_m": {
                "min": round(float(c["width"].min()), 0),
                "median": round(float(np.median(c["width"])), 0),
                "max": round(float(c["width"].max()), 0),
            },
            "depth_m": {
                "min": round(float(c["depth"].min()), 2),
                "median": round(float(np.median(c["depth"])), 2),
                "max": round(float(c["depth"].max()), 2),
            },
            "flows_m3s": sorted({round(float(v), 1) for v in c["q"]}),
            "critical_nodes": int(c["critical"].sum()),
            "capped_nodes": int(c["capped"].sum()),
            "width_filled_nodes": c["filled_width"],
            "bank_filled_nodes": c["filled_bank"],
            "gvf_iterations": c["iterations"],
            "gvf_converged": c["converged"],
            "node_spacing_m": round(c["spacing_m"], 1),
            "surface_drop_m": round(float(c["surface"][0] - c["surface"][-1]), 2),
        }
    total_km = sum(v["length_km"] for v in numbers["channel"].values())
    numbers["channel"]["centreline_km"] = round(total_km, 1)
    numbers["channel"]["burned_pixels"] = int(chan["mask"].sum())
    checks.append(
        Check(
            "channel_continuous",
            "the burned channel joins Combomune, the Massingir tailwater and "
            "the downstream end in one 8-connected part (1 = joined)",
            chan["connected"],
            value=int(chan["connected"]),
            threshold=1,
            unit="",
            note=f"centreline {total_km:.1f} km, {chan['mask'].sum():,} pixels burned",
        )
    )
    flagged = sum(int(c["critical"].sum() + c["capped"].sum()) for c in lines.values())
    nodes_n = sum(c["solved_nodes"] for c in lines.values())
    checks.append(
        Check(
            "channel_depth_solved",
            "share of solved nodes (about 1 km apart) where the gradually "
            "varied flow depth is subcritical and below the cap (flagged: Froude 1 or more, or "
            "capped)",
            flagged / nodes_n <= 0.1,
            value=round(flagged / nodes_n, 3),
            threshold=0.1,
            proposed=True,
            unit="share of nodes",
            note=f"{flagged} of {nodes_n} nodes flagged",
        )
    )

    # structures -----------------------------------------------------------------------------
    sres = build_structures(net_, grid, corrected, tmask, poly)
    t0 = lap("structures", t0)
    rows = sres["rows"]
    sum_by: dict[str, dict[str, int]] = {}
    for r in rows:
        sum_by.setdefault(r["found_by"], {}).setdefault(r["decision"], 0)
        sum_by[r["found_by"]][r["decision"]] += 1
    dikes = [r for r in rows if r["kind"] == "dike"]
    fallback = not any(r["decision"].startswith("line weir") for r in dikes)
    numbers["structures"] = {
        "osm_elements": sres["osm_ways"],
        "osm_rivers_dropped": sres["rivers"],
        "rows": len(rows),
        "by_kind": {
            k: sum(1 for r in rows if r["kind"] == k) for k in sorted({r["kind"] for r in rows})
        },
        "by_found_and_decision": sum_by,
        "dem_candidates": len(sres["ridges"].candidates),
        "traced_dikes": len(dikes),
        "barrage": next(
            (
                {k: r[k] for k in ("id", "source", "crest_m", "height_m", "decision")}
                for r in rows
                if r["kind"] == "dam_or_weir"
                and (
                    "Macarretane" in r["name"]
                    or r["id"].startswith("sword-dam")
                    or r["id"] == "osm-way-44166539"
                )
            ),
            None,
        ),
        "fallback_variants": fallback,
        "carried_as_weirs": sum(1 for r in rows if r["decision"].startswith("line weir")),
    }
    missing = [r["id"] for r in rows if not r["source"] or not r["decision"]]
    checks.append(
        Check(
            "structures_have_source_and_decision",
            "every structure in the table has a source and a decision (FR-10; rows missing either)",
            not missing,
            value=len(missing),
            threshold=0,
            unit="rows",
            note=f"{len(rows)} rows",
        )
    )
    weirs = [r for r in rows if r["decision"].startswith("line weir")]
    below = [r["id"] for r in weirs if (r["height_m"] or 0) <= 0]
    checks.append(
        Check(
            "weirs_above_floodplain",
            "every structure carried as a line weir stands above the "
            "floodplain on both sides in the DEM profiles (median crest minus the higher side; "
            "rows "
            "at or below 0 m)",
            not below and bool(weirs),
            value=len(below),
            threshold=0,
            unit="rows",
            note=f"{len(weirs)} carried as weirs",
        )
    )
    if dikes:
        visible = [r for r in dikes if (r["height_m"] or 0) >= DIKE_MIN_M]
        checks.append(
            Check(
                "dikes_above_floodplain",
                "traced dikes stand at least the dike threshold above the "
                "floodplain in the profiles (share visible)",
                len(visible) == len(dikes),
                value=round(len(visible) / len(dikes), 3),
                threshold=1.0,
                unit="share",
                note="fallback variants carried for dikes not visible" if fallback else "",
            )
        )
    else:
        checks.append(
            Check(
                "dikes_above_floodplain",
                "traced dikes stand above the floodplain in the profiles",
                None,
                threshold="not judged: no dike is traced in OpenStreetMap inside the domain",
                note="plan fallback taken: two variants, without dikes and with a uniform 2 m dike "
                "along lines to be set in M8; DEM-only ridges are listed for review",
            )
        )

    # tables -------------------------------------------------------------------------------------
    tables["structures"] = write_csv(TABLE_DIR / "m5_structures.csv", rows)
    tables["channel_nodes"] = write_csv(TABLE_DIR / "m5_channel_nodes.csv", channel_rows(lines))
    out_folder().mkdir(parents=True, exist_ok=True)
    rasters = {}
    for name, arr in (("glo30", dsm), ("corrected", corrected), ("burned", chan["burned"])):
        p = out_folder() / f"m5_terrain_{name}.tif"
        write_tif(p, np.where(tmask, arr, np.nan).astype(np.float32), grid)
        rasters[name] = {"path": _relative(p), "sha256": net.sha256(p)}
    p = out_folder() / "m5_domain_mask.tif"
    write_tif(p, tmask.astype(np.uint8), grid)
    rasters["domain_mask"] = {"path": _relative(p), "sha256": net.sha256(p)}
    tables["rasters_in_cache"] = rasters
    sgeo = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    k: r[k] for k in ("id", "kind", "name", "decision", "crest_m", "height_m")
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": np.column_stack([s.lon, s.lat]).round(6).tolist(),
                },
            }
            for r, s in zip(rows, sres["inside"], strict=False)
        ],
    }
    p = out_folder() / "m5_structures.geojson"
    net.write_json(p, sgeo)
    tables["structure_lines_in_cache"] = {
        "path": _relative(p),
        "note": "OSM geometry (ODbL), kept in the cache for M8",
    }

    # figures ----------------------------------------------------------------------------------
    ctx = {
        "tgrid": grid,
        "tmask": tmask,
        "domain": domain,
        "dsm": dsm,
        "corrected": corrected,
        "burned": chan["burned"],
        "channel": chan,
        "structures": sres,
        "flows": flows,
        "fabdem": fab,
    }
    ctx["cross_profiles"] = cross_profiles(ctx)
    figs = figures(ctx)
    if fab is not None:
        numbers["benchmark_fabdem"]["figure_in_cache"] = benchmark_figure(ctx)
    t0 = lap("figures", t0)
    leaked = [f for f in figs if "fabdem" in f.lower()]
    checks.append(
        Check(
            "benchmark_not_shipped",
            "no FABDEM file, figure or table is written under docs/ or site/ (files leaked)",
            not leaked,
            value=len(leaked),
            threshold=0,
            unit="files",
        )
    )

    # inputs -----------------------------------------------------------------------------------
    for pth in glo30_paths():
        inputs.append(_input(pth, tf.TILE_URL.format(name=pth.stem)))
    for pth in worldcover_paths():
        inputs.append(_input(pth, (net.held(pth) or {}).get("url", "")))
    for pth in glad_paths():
        inputs.append(_input(pth, (net.held(pth) or {}).get("url", "")))
    inputs.append(_input(sword_zip(), mf.SWORD_URL))
    inputs.append(_input(osm_path(), st.OVERPASS_URL))
    from flood_lab.page_mozambique import TILES

    for t in TILES:
        if t == "ID153_S20_E30":
            for per in (DOMAIN_PERIOD, 100):
                name = jrc_maps.depth_name(t, per)
                inputs.append(_input(jrc_files.folder() / name, f"{jrc_maps.BASE}/{name}"))
    osm_held = net.held(osm_path()) or {}
    numbers["osm"] = {
        "osm_base": osm_held.get("osm_base"),
        "retrieved_at": osm_held.get("retrieved_at"),
        "copyright": osm_held.get("copyright"),
    }
    numbers["cut"] = [
        {
            "step": 7,
            "what": "old channels after Spaliviero et al. 2014",
            "why": "cut line taken first: the paper is not in the project's literature list "
            "(docs/research/mozambique-flood-literature.md) and was not obtained; mapping "
            "its channels needs the paper's figures",
        },
    ]
    numbers["imagery"] = (
        "no imagery was traced: OSM holds the Macarretane barrage, the "
        "canals and the roads; no dike is mapped in OSM inside the domain, so "
        "the plan's fallback is taken and DEM-only ridges are listed for a "
        "review against imagery"
    )
    numbers["not_obtained"] = not_obtained
    numbers["timing_s"] = timing
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    numbers["peak_rss_mb"] = peak_rss_mb()
    notes += [
        "Crest levels are read from GLO-30 after the correction (30 m pixels): every crest level "
        "is a placeholder, not a survey; narrow crests are averaged down.",
        "Widths are SWORD max_width (bars and islands included) smoothed over about 5 km; on "
        "much of the Limpopo they are close to the wetted width at mean flow, and many nodes "
        "carry exactly 42 m (numbers.channel.*.nodes_width_42), which the SWORD product "
        "description does not explain. With the GEOGLOWS 2-year flow in channels this narrow "
        "the gradually varied flow depths are large (numbers.channel); they are an upper "
        "estimate tied to the width and the placeholder roughness. M8 tunes channel depth "
        "within a logged range.",
        "GEOGLOWS v2 routes runoff without reservoirs: the Elefantes flow below Massingir is "
        "unregulated in the simulation.",
        "The structure table and the domain polygon derive from OpenStreetMap (ODbL) and the JRC "
        "maps (ODbL per the publisher README; CC BY 4.0 on the JRC catalogue): they are shared "
        "under ODbL with attribution.",
        "FABDEM (CC BY-NC-SA 4.0) is benchmark-only (requirements section 6): its comparison "
        "numbers are in this record, its figure stays in the cache. The M5 brief allowed FABDEM "
        "as the correction; requirements section 6 lists it as non-commercial and benchmark-only, "
        "so the requirements were followed and the correction is built from WorldCover and GLAD. "
        "Share-alike: any terrain or map adapted from FABDEM would have to be released under CC "
        "BY-NC-SA 4.0 (non-commercial, same licence), which is why no FABDEM-derived raster or "
        "figure is committed.",
        "Neal et al. 2021 was read at abstract level; the full text refused automated access "
        "(HTTP 403 on Wiley and the University of Bristol portal).",
    ]
    return Record(
        id=RECORD_ID,
        stage="M5",
        title="Mozambique: Chókwè domain, corrected terrain, channel and structures",
        inputs=inputs,
        parameters=parameters(),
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
    if isinstance(v, float):
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def report(doc: dict[str, Any]) -> str:
    """The MZ5 report, every number read from the record ``doc``."""
    n = doc["numbers"]
    d = n["domain"]
    tt = n["terrain"]["corrected_minus_glo30"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    L = [
        "# MZ5. Chókwè domain, corrected terrain, channel and structures (stage M5)",
        "",
        f"Generated from `site/flood/tests/records/m5.json` ({doc['created_at']}); do not edit.",
        "",
        f"> {DISCLAIMER}",
        "",
        f"**Verdict: {verdict}.** Requirements FR-9 and FR-10; plan M5 steps 1 to 9.",
        "",
        "## Checks",
        "",
        "| Check | Verdict | Value | Threshold |",
        "| --- | --- | --- | --- |",
    ]
    for c in doc["checks"]:
        v = {True: "pass", False: "fail", None: "not judged"}[c["passed"]]
        th = c["threshold"] if c["threshold"] is not None else "–"
        L.append(f"| {c['name']} | {v} | {_fmt(c['value'])} {c.get('unit', '')} | {th} |")
    L += [
        "",
        "## 1. Domain",
        "",
        f"- Decision: {d['decision']}.",
        f"- Area {d['area_km2']:,.0f} km²; bounds (W, S, E, N) {d['bounds']}.",
    ]
    for k, e in d["ends"].items():
        L.append(
            f"- {k}: {e['place']}, SWORD node {e['node_id']} at {e['lon']:.4f} E "
            f"{abs(e['lat']):.4f} S."
        )
    L.append(f"- Xai-Xai inside: {d['contains_xai_xai']}.")
    L += [
        "",
        "| Place | Lon | Lat | Role | Tag | Source |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    L += [
        f"| {p['name']} | {p['lon']:.4f} | {p['lat']:.4f} | {p['role']} | {p['tag']} | "
        f"{p['source']} |"
        for p in d["points"]
    ]
    L += [
        "",
        "![domain](../figures/m5/m5_domain.png)",
        "",
        "## 2. Terrain",
        "",
        "GLO-30 corrected for trees and buildings with ESA WorldCover 2021 and the GLAD 2020 "
        "forest height (statement in `src/flood_lab/mozambique/terrain.py`). FABDEM is "
        "benchmark-only here (requirements section 6) and is not the terrain.",
        "",
        "Corrected minus uncorrected (m):",
        "",
        "| Area | Pixels | km² | Mean | p5 | Median | p95 | Min | Share changed | Mean where "
        "changed |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for k, s in tt.items():
        if not s.get("pixels"):
            L.append(f"| {k} | 0 | | | | | | | | |")
            continue
        p = s["percentiles_m"]
        L.append(
            f"| {k} | {s['pixels']:,} | {s['area_km2']:,} | {s['mean_m']} | {p['5']} | "
            f"{p['50']} | {p['95']} | {s['min_m']} | {s['changed_share']} | "
            f"{s['mean_where_changed_m']} |"
        )
    L += [
        "",
        f"Shares of the domain: {n['terrain']['masked_share_of_domain']}; lowered "
        f"{n['terrain']['lowered_share_of_domain']}. Mean GLAD canopy height on tree pixels: "
        f"{n['terrain']['canopy_mean_m_where_tree']} m.",
        "",
        "![terrain](../figures/m5/m5_terrain_difference.png)",
        "",
    ]
    if "benchmark_fabdem" in n:
        b = n["benchmark_fabdem"]
        L += [
            "### Step 9: FABDEM benchmark (not shipped)",
            "",
            "| Comparison | Mean | RMSE | p5 | p95 |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for k in (
            "glo30_minus_fabdem",
            "corrected_minus_fabdem",
            "glo30_minus_fabdem_rp100",
            "corrected_minus_fabdem_rp100",
        ):
            s = b[k]
            L.append(
                f"| {k} | {s['mean_m']} | {s['rmse_m']} | {s['percentiles_m']['5']} | "
                f"{s['percentiles_m']['95']} |"
            )
        L += ["", f"Figure kept in the cache only: `{b['figure_in_cache']}`.", ""]
    L += [
        "## 3. Channel",
        "",
        f"Flow source: {n['flows_source']}.",
        "",
        "| Place | GEOGLOWS river id | Years | 2-year flow, median (m³/s) | Gumbel 2-year | "
        "Mean flow | Retrieved |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for k, f in n["flows"].items():
        L.append(
            f"| {k} | {f['river_id']} | {f['years']} ({f['first_year']} to "
            f"{f['last_year']}) | {f['q2_median_m3s']} | {f['q2_gumbel_m3s']} | "
            f"{f['mean_flow_m3s']} | {f['retrieved_at']} |"
        )
    L += [
        "",
        "| River | Nodes | Length km | Width min/median/max m | Depth min/median/max m | "
        "Flows m³/s | Critical | Capped |",
        "| --- | ---: | ---: | --- | --- | --- | ---: | ---: |",
    ]
    for k in ("limpopo", "elefantes"):
        c = n["channel"][k]
        w, dd = c["width_m"], c["depth_m"]
        L.append(
            f"| {k} | {c['nodes']} | {c['length_km']} | {w['min']:.0f} / {w['median']:.0f} "
            f"/ {w['max']:.0f} | {dd['min']} / {dd['median']} / {dd['max']} | "
            f"{c['flows_m3s']} | {c['critical_nodes']} | {c['capped_nodes']} |"
        )
    L += [
        "",
        f"Centreline {n['channel']['centreline_km']} km; "
        f"{n['channel']['burned_pixels']:,} pixels burned.",
        "",
        "![channel](../figures/m5/m5_channel_profile.png)",
        "",
        "![q2](../figures/m5/m5_q2.png)",
        "",
        "## 4. Structures (FR-10)",
        "",
        f"OSM: {n['structures']['osm_elements']} ways returned (OSM base "
        f"{n['osm']['osm_base']}), {n['structures']['osm_rivers_dropped']} river centrelines "
        f"dropped; {n['structures']['rows']} rows in the table; "
        f"{n['structures']['dem_candidates']} DEM candidates.",
        "",
        "| Found by | Decision | Count |",
        "| --- | --- | ---: |",
    ]
    for fb, dec in n["structures"]["by_found_and_decision"].items():
        for k, v in sorted(dec.items()):
            L.append(f"| {fb} | {k} | {v} |")
    L += [
        "",
        f"By kind: {n['structures']['by_kind']}.",
        "",
        f"Macarretane barrage: {n['structures']['barrage']}.",
        "",
        f"Dikes traced: {n['structures']['traced_dikes']}; fallback variants (without dikes "
        f"and with a uniform {FALLBACK_DIKE_M:.0f} m dike): "
        f"{n['structures']['fallback_variants']}.",
        "",
        f"Imagery: {n['imagery']}.",
        "",
        f"Table: `{doc['tables']['structures']['path']}`.",
        "",
        "![structures](../figures/m5/m5_structures.png)",
        "",
        "![table](../figures/m5/m5_structure_table.png)",
        "",
        "![profiles](../figures/m5/m5_cross_profiles.png)",
        "",
        "## Cut",
        "",
    ]
    L += [f"- Step {c['step']} ({c['what']}): {c['why']}." for c in n["cut"]]
    L += ["", "## Not obtained", ""]
    L += [f"- {x['what']}: {x['why']}" for x in n["not_obtained"]] or ["- none"]
    L += [
        "",
        "## Open questions",
        "",
        "- Q6 (domain to Xai-Xai): open, deferred to M8 by the owner (16 Dec 2026).",
        "- Q13 (GloFAS v4.0 or v5.0 for 2026): open, due before the M8 freeze; M5 sized the "
        "channel with GEOGLOWS v2 and does not answer it.",
        "- Dike lines: none in OSM; a source for the Chókwè dike alignment (imagery tracing, "
        "ARA-Sul or the irrigation scheme) is needed before M8 replaces the fallback.",
        "",
        "## Parameters",
        "",
        "| Name | Value | Tag | Source |",
        "| --- | --- | --- | --- |",
    ]
    L += [f"| {p['name']} | {p['value']} | {p['tag']} | {p['source']} |" for p in doc["parameters"]]
    L += [
        "",
        "## Notes",
        "",
        *[f"- {x}" for x in doc["notes"][1:]],
        "",
        f"Run time {n['seconds']} s, peak memory {n['peak_rss_mb']} MB; steps {n['timing_s']}.",
        "",
    ]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="download what is not held")
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    args = parser.parse_args(argv)
    if args.fetch:
        fetch(live=True)
    record = build(args)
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
