"""The map layers of the Mozambique story, version 2 ("a story told with maps").

Design: ``docs/flood/work-items/mozambique-story-maps-design.md`` §3 (layers G9 to G15 refined).
Called by ``flood_lab.page_mozambique`` (``build``); reads the stage M2 cache
(``$FLOOD_CACHE/mozambique/m2/ghsl.npz`` and ``worldcover.npz``, the people and cropland hectares
per JRC pixel), the JRC mosaic and its masks, COD-AB's ADM0, ADM1 and ADM2, and the M2 record.

Transformation statement:

1. Grid and rules: M2's own (``mozambique.exposure``, statement there): the JRC 3 arc-second grid
   cut to the page's 1 km cells over ADM0; a pixel is in the country when its centre lies inside
   ADM0 (GDAL rasterize, as M2), in a province or district likewise; "in flooded land" at return
   period T when the publisher gives a depth, the pixel is outside the permanent-water mask and
   outside the spurious-depth mask (M2's ``spurious_masked`` variant, ``VARIANT``). Every layer
   and every total is clipped to the country this way before drawing or summing (design §1.1):
   the national sums equal the M2 record's ``tables.national_by_period.<T>.spurious_masked``
   (checked at build; ``TOLERANCE``).
2. Population: GHSL people per 1 km cell inside ADM0, over the cell's area (the sum of its pixels'
   areas on the sphere), classed at ``POP_EDGES`` people per km².
3. Cells of about 20 km: ``BIG`` x ``BIG`` cells of 1 km, aligned to the 1 km grid's north-west
   corner. People in flooded land per period and cropland hectares in flooded land at 100 years
   are summed into them; a cell under ``PEOPLE_MIN`` people (``CROP_MIN_HA`` hectares) is not
   drawn, and what it held is written as ``dropped``. Each drawn cell is a point at the cell's
   centre carrying its sum, rounded to a whole number.
4. Rice screen: M2's, unchanged: cropland hectares in flooded land where the depth is at least the
   record's ``tables.rice_screen.depth_m`` (a placeholder depth in M2). WorldCover does not
   separate rice: the screen is cropland under deep water, not a map of rice fields. Drawn per
   1 km cell as hectares, classed at ``CROP_EDGES``.
5. Hot spots: the 20 km cells at 100 years ranked by people in flooded land, largest first; a cell
   is taken when no cell already taken lies in the same province (the province that holds most of
   the cell's people in flooded land), until ``HOTSPOTS`` are taken. The lab has no river-basin
   layer, so the province stands in for the design's "at most one per river basin". Each hot spot
   is named from COD-AB: the district (ADM2) and province (ADM1) holding most of its people in
   flooded land. Ties are broken by the cell's row, then column, so the rule is reproducible.
6. Hot-spot images: a window of the cell and ``MARGIN`` cells around it, at 90 m: the depth class
   at 100 years (``page_mozambique.classify``) where no one lives in flooded land, permanent water
   in its own colour, and the pixel's people per km² class (``POP_EDGES``) where someone lives in
   flooded land. Pixels outside ADM0 are transparent.
7. Observed floods: an event's observed water (``observedEventA`` of its EMS product) rasterized
   by pixel centre at ``OBS_DEG`` (about 30 m; the radar's own pixel is 15 m), not smoothed; a
   pixel on the edge of the water (a 4-neighbour outside it) gets the line colour. The coverage
   edge is the product's area of interest within its post-event image footprint, as a line.
"""

from __future__ import annotations

import json
import math
import zipfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache

VARIANT = "spurious_masked"
#: 1 km cells per side of a big cell (about 20 km)
BIG = 20
PEOPLE_MIN = 200.0
CROP_MIN_HA = 40.0
#: people per km² (population and hot-spot classes): index 1 from the first edge up
POP_EDGES = (1.0, 10.0, 50.0, 250.0, 1000.0)
POP_LABELS = ("1 to 10", "10 to 50", "50 to 250", "250 to 1,000", "1,000 and over")
PEOPLE_TOKENS = ("--people-0", "--people-1", "--people-2", "--people-3", "--people-4")
#: hectares of rice screen per 1 km cell (about 84 ha)
CROP_EDGES = (1.0, 10.0, 25.0, 50.0)
CROP_LABELS = ("1 to 10 ha", "10 to 25 ha", "25 to 50 ha", "50 ha and over")
CROP_TOKENS = ("--crop-0", "--crop-1", "--crop-2", "--crop-3")
HOTSPOTS = 3
HOTSPOT_PERIOD = 100
MARGIN = 1
#: relative difference allowed between a clipped total here and the M2 record's
TOLERANCE = 1e-6
#: observed-water raster step: 1 arc-second
OBS_DEG = 1.0 / 3600.0
#: 2026 at Chókwè: EMSR857 product 2216 (stage M3's truth)
EMS_2216 = Path("ems") / "products" / "EMSR857" / "AOI01" / "DEL_PRODUCT"
EMS_2216_ZIP = "EMSR857_AOI01_DEL_PRODUCT_v1.zip"


# ---------------------------------------------------------------------------- inputs
def m2_folder() -> Path:
    return cache.root() / "mozambique" / "m2"


def npz_memmap(path: Path, member: str = "grid") -> np.ndarray:
    """An array of an uncompressed ``.npz`` mapped from disk, not read into memory."""
    with zipfile.ZipFile(path) as z:
        info = z.getinfo(f"{member}.npy")
        if info.compress_type != zipfile.ZIP_STORED:
            raise ValueError(f"{path.name}: {member} is compressed; cannot map it")
        offset = info.header_offset
    with path.open("rb") as f:
        f.seek(offset)
        local = f.read(30)
        name_len, extra_len = (
            int.from_bytes(local[26:28], "little"),
            int.from_bytes(local[28:30], "little"),
        )
        f.seek(offset + 30 + name_len + extra_len)
        version = np.lib.format.read_magic(f)
        reader = (
            np.lib.format.read_array_header_1_0
            if version == (1, 0)
            else np.lib.format.read_array_header_2_0
        )
        shape, fortran, dtype = reader(f)
        start = f.tell()
    return np.memmap(path, dtype=dtype, mode="r", offset=start, shape=shape,
                     order="F" if fortran else "C")  # fmt: skip


def classify_edges(values: np.ndarray, edges: Sequence[float]) -> np.ndarray:
    """Class index per value: 0 under the first edge (or not finite), k from edge k-1 up."""
    v = np.nan_to_num(np.asarray(values, dtype=np.float64), nan=-1.0)
    return np.digitize(v, edges, right=False).astype(np.uint8)


def big_cells(values: np.ndarray, big: int = BIG) -> np.ndarray:
    """Sums of ``big`` x ``big`` blocks of the last two axes, padded with zeros at the south and
    east edges."""
    *lead, h, w = values.shape
    ph, pw = (-h) % big, (-w) % big
    pad = [(0, 0)] * len(lead) + [(0, ph), (0, pw)]
    v = np.pad(values, pad)
    H, W = v.shape[-2] // big, v.shape[-1] // big
    return v.reshape(*lead, H, big, W, big).sum(axis=(-3, -1))


# ---------------------------------------------------------------------------- the country pass
def country_pass(found: Any, adm2: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """1 km and 20 km sums over the country (statement steps 1 to 4)."""
    from flood_lab.checks import m2_exposure as m2x
    from flood_lab.mozambique import exposure as ex
    from flood_lab.reference.jrc_maps import PERIODS

    ctx = m2x.setup()
    try:
        grid: ex.Grid = ctx["grid"]
        mosaic = ctx["mosaic"]
        people = npz_memmap(m2_folder() / "ghsl.npz")
        crop = npz_memmap(m2_folder() / "worldcover.npz")
        if people.shape != (grid.height, grid.width) or crop.shape != people.shape:
            raise ValueError("M2 cache grids differ from the exposure grid")
        provinces = list(found.adm1)
        districts = list(adm2)
        rice_depth = float(record["tables"]["rice_screen"]["depth_m"])
        k100 = list(PERIODS).index(HOTSPOT_PERIOD)
        ch, cw = grid.cells
        bh, bw = math.ceil(ch / BIG), math.ceil(cw / BIG)
        n_reg, n_dis = len(provinces) + 1, len(districts) + 1
        people_1km = np.zeros((ch, cw))
        area_1km = np.zeros((ch, cw))
        water_1km = np.zeros((len(PERIODS), ch, cw))
        crop_1km = np.zeros((ch, cw))
        rice_1km = np.zeros((ch, cw))
        by_province = np.zeros((bh * bw, n_reg))
        by_district = np.zeros((bh * bw, n_dis))
        province_people = np.zeros(n_reg)
        step = m2x.STRIP_CELLS * grid.cell
        c0, r0 = ctx["c0"], ctx["r0"]
        for top in range(0, grid.height, step):
            bottom = min(grid.height, top + step)
            strip = ex.Grid(grid.west, grid.north - top * grid.dy, grid.dx, grid.dy,
                            bottom - top, grid.width, grid.cell)  # fmt: skip
            adm0 = ex.rasterize_regions(strip, [found.adm0]).astype(bool)
            region = ex.rasterize_regions(strip, [found.adm1[n] for n in provinces])
            district = _rasterize_many(strip, [adm2[n] for n in districts])
            depths, water = mosaic.read(c0, r0 + top, c0 + grid.width, r0 + bottom)
            spur = m2x.read_mask(mosaic, ctx["spurious"], c0, r0 + top, c0 + grid.width,
                                 r0 + bottom)  # fmt: skip
            p = np.asarray(people[top:bottom], dtype=np.float64)
            c = np.asarray(crop[top:bottom], dtype=np.float64)
            j0, j1 = top // grid.cell, bottom // grid.cell
            row_km2 = ex.row_area_km2(strip.north - np.arange(strip.height) * grid.dy,
                                      grid.dy, grid.dx)  # fmt: skip
            people_1km[j0:j1] = ex.to_cells(np.where(adm0, p, 0.0), grid.cell)
            area_1km[j0:j1] = ex.to_cells(np.where(adm0, row_km2[:, None], 0.0), grid.cell)
            for k in range(len(PERIODS)):
                d = depths[k]
                flooded = ~np.isnan(d) & ~water & ~spur & adm0
                pw = np.where(flooded, p, 0.0)
                water_1km[k, j0:j1] = ex.to_cells(pw, grid.cell)
                if k == k100:
                    crop_1km[j0:j1] = ex.to_cells(np.where(flooded, c, 0.0), grid.cell)
                    deep = flooded & (np.nan_to_num(d, nan=-1.0) >= rice_depth)
                    rice_1km[j0:j1] = ex.to_cells(np.where(deep, c, 0.0), grid.cell)
                    # big cell of every pixel, for the province and district of each big cell
                    rows = (np.arange(top, bottom) // (grid.cell * BIG))[:, None]
                    cols = (np.arange(grid.width) // (grid.cell * BIG))[None, :]
                    big = (rows * bw + cols)[flooded]
                    w = p[flooded]
                    by_province += np.bincount(
                        big * n_reg + region[flooded].astype(np.int64),
                        weights=w,
                        minlength=bh * bw * n_reg,
                    ).reshape(bh * bw, n_reg)
                    by_district += np.bincount(
                        big * n_dis + district[flooded].astype(np.int64),
                        weights=w,
                        minlength=bh * bw * n_dis,
                    ).reshape(bh * bw, n_dis)
                    # the province tally by M2's own rule (province raster, not ADM0)
                    f_reg = ~np.isnan(d) & ~water & ~spur
                    province_people += np.bincount(
                        region[f_reg].astype(np.int64), weights=p[f_reg], minlength=n_reg
                    )
            del depths, water, spur, p, c
        return {
            "grid": grid,
            "periods": list(PERIODS),
            "people_1km": people_1km,
            "area_1km": area_1km,
            "water_1km": water_1km,
            "crop_1km": crop_1km,
            "rice_1km": rice_1km,
            "by_province": by_province.reshape(bh, bw, n_reg),
            "by_district": by_district.reshape(bh, bw, n_dis),
            "provinces": provinces,
            "districts": districts,
            "district_province": {n: adm2_province(n) for n in districts},
            "province_people": dict(zip(provinces, province_people[1:].tolist(), strict=True)),
            "rice_depth_m": rice_depth,
            "ctx": ctx,
        }
    except BaseException:
        ctx["mosaic"].close()
        raise


def adm2_province(key: str) -> str:
    """The province part of an ADM2 key ``"<district> | <province>"``."""
    return key.split(" | ", 1)[1]


def _rasterize_many(grid: Any, shapes: Sequence[Any]) -> np.ndarray:
    """Like ``exposure.rasterize_regions`` for more than 255 regions (uint16)."""
    from rasterio import features

    pairs = [(shape, k + 1) for k, shape in enumerate(shapes)]
    return features.rasterize(pairs, out_shape=(grid.height, grid.width),
                              transform=grid.transform(), fill=0, all_touched=False,
                              dtype="uint16")  # fmt: skip


def load_adm2(path: Path | None = None) -> dict[str, Any]:
    """COD-AB districts keyed ``"<adm2_name> | <adm1_name>"`` (names as published)."""
    import pyogrio
    import shapely

    from flood_lab.mozambique import boundary as bnd

    if path is None:
        package = json.loads((bnd.folder() / "package_show.json").read_text(encoding="utf-8"))
        path = bnd.folder() / Path(bnd.pick_resource(package["result"])["url"]).name
    layer = bnd._layer(bnd.layer_names(path), 2)
    meta, _, geometry, fields = pyogrio.raw.read(bnd._vsi(path), layer=layer,
                                                 columns=["adm2_name", "adm1_name"])  # fmt: skip
    cols = list(meta["fields"])
    out: dict[str, Any] = {}
    for name, prov, g in zip(fields[cols.index("adm2_name")], fields[cols.index("adm1_name")],
                             shapely.from_wkb(geometry), strict=True):  # fmt: skip
        key = f"{name} | {prov}"
        g = shapely.make_valid(g)
        out[key] = g if key not in out else shapely.union_all([out[key], g])
    return dict(sorted(out.items()))


# ---------------------------------------------------------------------------- checks against M2
def check_totals(run: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """Clipped totals against the M2 record (statement step 1); raises when one differs."""
    nat = record["tables"]["national_by_period"]
    out: dict[str, Any] = {"variant": VARIANT, "tolerance": TOLERANCE, "people_in_water": {}}
    for k, p in enumerate(run["periods"]):
        ours = float(run["water_1km"][k].sum())
        theirs = float(nat[str(p)][VARIANT]["people"])
        _close(ours, theirs, f"people in flooded land, {p} years")
        out["people_in_water"][str(p)] = {"here": ours, "record": theirs}
    crop_here = float(run["crop_1km"].sum())
    crop_rec = float(nat[str(HOTSPOT_PERIOD)][VARIANT]["cropland_ha"])
    _close(crop_here, crop_rec, f"cropland in flooded land, {HOTSPOT_PERIOD} years")
    out["cropland_ha_in_water"] = {"here": crop_here, "record": crop_rec}
    pop_here = float(run["people_1km"].sum())
    pop_rec = float(record["numbers"]["totals_national_adm0"]["people"])
    _close(pop_here, pop_rec, "population inside ADM0")
    out["people_total"] = {"here": pop_here, "record": pop_rec}
    table = record["tables"]["province_rp100"]
    for name, here in run["province_people"].items():
        _close(here, float(table[name][VARIANT]["total"]["people"]), f"province {name}")
    rice = record["tables"]["rice_screen"]["hectares_at_or_over_depth"]
    rice_rec = sum(float(v[str(HOTSPOT_PERIOD)][VARIANT]) for v in rice.values())
    out["rice_screen_ha"] = {
        "here": float(run["rice_1km"].sum()),
        "record_province_sum": rice_rec,
        "note": "the record gives the screen by province only (province raster); here it is "
        "clipped to ADM0, so the two differ by the pixels in ADM0 but in no province",
    }
    return out


def _close(a: float, b: float, what: str) -> None:
    if abs(a - b) > TOLERANCE * max(abs(b), 1.0):
        raise ValueError(f"{what}: {a} here, {b} in the M2 record (clipped to ADM0)")


# ---------------------------------------------------------------------------- cells and hot spots
def cell_points(sums: np.ndarray, grid: Any, minimum: float, key: str) -> dict[str, Any]:
    """GeoJSON points of the big cells of ``sums`` (statement step 3) and what was dropped."""
    size_lon, size_lat = BIG * grid.cell * grid.dx, BIG * grid.cell * grid.dy
    features, dropped, dropped_n = [], 0.0, 0
    rows, cols = np.nonzero(sums > 0)
    order = sorted(zip(rows.tolist(), cols.tolist(), strict=True),
                   key=lambda rc: (-sums[rc], rc))  # fmt: skip
    for r, c in order:
        v = float(sums[r, c])
        if v < minimum:
            dropped += v
            dropped_n += 1
            continue
        lon = grid.west + (c + 0.5) * size_lon
        lat = grid.north - (r + 0.5) * size_lat
        features.append({
            "type": "Feature",
            "properties": {"id": f"r{r}c{c}", key: round(v)},
            "geometry": {"type": "Point", "coordinates": [round(lon, 4), round(lat, 4)]},
        })  # fmt: skip
    return {
        "geojson": {"type": "FeatureCollection", "features": features},
        "cells": len(features),
        "shown": sum(f["properties"][key] for f in features),
        "dropped": dropped,
        "dropped_cells": dropped_n,
        "total": float(sums.sum()),
    }


def pick_hotspots(people: np.ndarray, by_province: np.ndarray, provinces: Sequence[str],
                  n: int = HOTSPOTS) -> list[dict[str, Any]]:  # fmt: skip
    """Statement step 5: the largest big cells, at most one per province."""
    rows, cols = np.nonzero(people > 0)
    order = sorted(zip(rows.tolist(), cols.tolist(), strict=True),
                   key=lambda rc: (-people[rc], rc))  # fmt: skip
    taken: list[dict[str, Any]] = []
    used: set[str] = set()
    for r, c in order:
        shares = by_province[r, c, 1:]
        if shares.sum() <= 0:
            continue
        province = provinces[int(np.argmax(shares))]
        if province in used:
            continue
        used.add(province)
        taken.append({"row": r, "col": c, "province": province, "people": float(people[r, c])})
        if len(taken) == n:
            break
    return taken


def big_bounds(grid: Any, r: int, c: int, margin: int = 0) -> list[float]:
    """West, south, east, north of big cell (r, c), widened by ``margin`` big cells."""
    size_lon, size_lat = BIG * grid.cell * grid.dx, BIG * grid.cell * grid.dy
    return [
        grid.west + (c - margin) * size_lon,
        grid.north - (r + 1 + margin) * size_lat,
        grid.west + (c + 1 + margin) * size_lon,
        grid.north - (r - margin) * size_lat,
    ]


def hotspot_image(run: dict[str, Any], found: Any, r: int, c: int) -> dict[str, Any]:
    """Statement step 6: the 90 m window of a hot spot, as palette indices (0 none, 1 to 4 the
    depth classes, 5 to 9 the people classes) and its bounds."""
    from flood_lab.checks import m2_exposure as m2x
    from flood_lab.mozambique import exposure as ex
    from flood_lab.page_mozambique import classify

    grid, ctx = run["grid"], run["ctx"]
    span = BIG * grid.cell
    top = max(0, (r - MARGIN) * span)
    bottom = min(grid.height, (r + 1 + MARGIN) * span)
    left = max(0, (c - MARGIN) * span)
    right = min(grid.width, (c + 1 + MARGIN) * span)
    win = ex.Grid(grid.west + left * grid.dx, grid.north - top * grid.dy, grid.dx, grid.dy,
                  bottom - top, right - left, grid.cell)  # fmt: skip
    adm0 = ex.rasterize_regions(win, [found.adm0]).astype(bool)
    c0, r0 = ctx["c0"] + left, ctx["r0"] + top
    depths, water = ctx["mosaic"].read(c0, r0, c0 + win.width, r0 + win.height)
    spur = m2x.read_mask(ctx["mosaic"], ctx["spurious"], c0, r0, c0 + win.width, r0 + win.height)
    k = run["periods"].index(HOTSPOT_PERIOD)
    d = np.where(adm0 & ~water, depths[k], np.nan)
    flooded = ~np.isnan(depths[k]) & ~water & ~spur & adm0
    people = np.asarray(npz_memmap(m2_folder() / "ghsl.npz")[top:bottom, left:right], np.float64)
    crop = np.asarray(npz_memmap(m2_folder() / "worldcover.npz")[top:bottom, left:right],
                      np.float64)  # fmt: skip
    row_km2 = ex.row_area_km2(win.north - np.arange(win.height) * grid.dy, grid.dy, grid.dx)
    pw = np.where(flooded, people, 0.0)
    density = pw / row_km2[:, None]
    pc = classify_edges(np.where(pw > 0, density, np.nan), POP_EDGES)
    index = classify(d)
    index[water & adm0] = 10
    index = np.where(pc > 0, 4 + pc, index).astype(np.uint8)
    # the hot spot's own cell, inside the window
    cr0, cc0 = r * span - top, c * span - left
    cell = (slice(cr0, cr0 + span), slice(cc0, cc0 + span))
    return {
        "index": index,
        "bounds": [
            win.west,
            win.north - win.height * grid.dy,
            win.west + win.width * grid.dx,
            win.north,
        ],  # fmt: skip
        "row_deg": grid.dy,
        "people_in_cell": float(pw[cell].sum()),
        "cropland_ha_in_cell": float(np.where(flooded, crop, 0.0)[cell].sum()),
        "people_in_window": float(pw.sum()),
    }


# ---------------------------------------------------------------------------- observed floods
def observed_raster(geometry: Any, bounds: Sequence[float], step: float = OBS_DEG
                    ) -> dict[str, Any]:  # fmt: skip
    """Statement step 7: 0 outside, 1 inside, 2 on the edge, on a grid of ``step`` degrees
    aligned to whole multiples of ``step``."""
    from affine import Affine
    from rasterio import features

    w, s, e, n = bounds
    west, north = math.floor(w / step) * step, math.ceil(n / step) * step
    width = math.ceil((e - west) / step)
    height = math.ceil((north - s) / step)
    inside = features.rasterize([(geometry, 1)], out_shape=(height, width),
                                transform=Affine(step, 0, west, 0, -step, north), fill=0,
                                all_touched=False, dtype="uint8").astype(bool)  # fmt: skip
    pad = np.pad(inside, 1)
    outside_near = ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    index = inside.astype(np.uint8) + (inside & outside_near).astype(np.uint8)
    return {"index": index, "bounds": [west, north - height * step, west + width * step, north],
            "row_deg": step}  # fmt: skip


def ems_2216() -> Path:
    return cache.root() / "mozambique" / EMS_2216 / EMS_2216_ZIP


def coverage_line(aoi: Any, footprint: Any) -> dict[str, Any]:
    """The edge of what an image covered: the area of interest inside the post-event footprint,
    as GeoJSON lines (statement step 7)."""
    import shapely

    shape = shapely.set_precision(shapely.make_valid(aoi.intersection(footprint)), 1e-5)
    return {"type": "Feature", "properties": {"kind": "coverage"},
            "geometry": shape.boundary.__geo_interface__}  # fmt: skip


# ---------------------------------------------------------------------------- rice check
def rice_check(rice_path: Path, landcover_path: Path, run: dict[str, Any], box: Any
               ) -> dict[str, Any]:  # fmt: skip
    """Design §8: M2's rice screen inside the Chókwè irrigation scheme against FAO's rice map.

    The scheme is the FAO land-cover map's study area: a JRC pixel is in it when half or more of
    the 10 m land-cover pixels whose centres it holds carry a class (not nodata). FAO's rice
    pixels go to the JRC pixel holding their centre, as hectares on the sphere (M2's rule 3).
    """
    import rasterio

    from flood_lab.checks import m2_exposure as m2x
    from flood_lab.mozambique import exposure as ex

    grid, ctx = run["grid"], run["ctx"]
    with rasterio.open(landcover_path) as src:
        lc = src.read(1)
        lc_t, lc_nodata = src.transform, src.nodata
    with rasterio.open(rice_path) as src:
        rc = src.read(1)
        rc_t, rc_nodata = src.transform, src.nodata
    w = min(lc_t.c, rc_t.c)
    n = max(lc_t.f, rc_t.f)
    e = max(lc_t.c + lc.shape[1] * lc_t.a, rc_t.c + rc.shape[1] * rc_t.a)
    s = min(lc_t.f + lc.shape[0] * lc_t.e, rc_t.f + rc.shape[0] * rc_t.e)
    left = math.floor((w - grid.west) / grid.dx)
    right = math.ceil((e - grid.west) / grid.dx)
    top = math.floor((grid.north - n) / grid.dy)
    bottom = math.ceil((grid.north - s) / grid.dy)
    win = ex.Grid(grid.west + left * grid.dx, grid.north - top * grid.dy, grid.dx, grid.dy,
                  bottom - top, right - left, grid.cell)  # fmt: skip
    valid = np.zeros((win.height, win.width))
    held = np.zeros((win.height, win.width))
    ex.add_raster(valid, win, (lc != lc_nodata).astype(np.float32) + 0, lc_t.c, lc_t.f,
                  lc_t.a, -lc_t.e)  # fmt: skip
    ex.add_raster(held, win, np.ones(lc.shape, np.float32), lc_t.c, lc_t.f, lc_t.a, -lc_t.e)
    scheme = (held > 0) & (valid >= 0.5 * held)
    rice_ha_px = ex.class_hectares(np.where(rc == rc_nodata, 0, rc).astype(np.int16), [1],
                                   rc_t.f, rc_t.a, -rc_t.e)  # fmt: skip
    fao = np.zeros((win.height, win.width))
    outside = ex.add_raster(fao, win, rice_ha_px, rc_t.c, rc_t.f, rc_t.a, -rc_t.e)
    adm0 = ex.rasterize_regions(win, [box]).astype(bool)
    c0, r0 = ctx["c0"] + left, ctx["r0"] + top
    depths, water = ctx["mosaic"].read(c0, r0, c0 + win.width, r0 + win.height)
    spur = m2x.read_mask(ctx["mosaic"], ctx["spurious"], c0, r0, c0 + win.width, r0 + win.height)
    k = run["periods"].index(HOTSPOT_PERIOD)
    d = depths[k]
    flooded = ~np.isnan(d) & ~water & ~spur & adm0
    screen_px = flooded & (np.nan_to_num(d, nan=-1.0) >= run["rice_depth_m"])
    crop = np.asarray(npz_memmap(m2_folder() / "worldcover.npz")[top:bottom, left:right],
                      np.float64)  # fmt: skip
    inside = scheme & adm0
    fao_in = float(fao[inside].sum())
    screen = np.where(screen_px & inside, crop, 0.0)
    screen_ha = float(screen.sum())
    cropland_ha = float(crop[inside].sum())
    fao_on_screen = float(fao[inside & screen_px & (crop > 0)].sum())
    screen_on_fao = float(screen[fao > 0].sum())
    fao_on_crop = float(fao[inside & (crop > 0)].sum())
    km2 = ex.row_area_km2(win.north - np.arange(win.height) * grid.dy, grid.dy, grid.dx)
    return {
        "scheme_km2": float((inside * km2[:, None]).sum()),
        "fao_rice_ha": fao_in,
        "fao_rice_ha_outside_window": outside,
        "m2_cropland_ha": cropland_ha,
        "m2_screen_ha": screen_ha,
        "fao_rice_ha_on_screen_pixels": fao_on_screen,
        "fao_rice_ha_on_cropland_pixels": fao_on_crop,
        "screen_ha_on_fao_rice_pixels": screen_on_fao,
        "share_of_fao_rice_flagged": fao_on_screen / fao_in if fao_in else None,
        "share_of_screen_on_fao_rice": screen_on_fao / screen_ha if screen_ha else None,
        "share_of_fao_rice_on_cropland": fao_on_crop / fao_in if fao_in else None,
        "screen_over_fao": screen_ha / fao_in if fao_in else None,
    }


def window_flooded(run: dict[str, Any], found: Any, box: Sequence[float]) -> dict[str, Any]:
    """Depth at 100 years, flooded pixels (statement step 1) and cropland hectares over every
    mosaic pixel ``box`` touches (the rule of ``page_mozambique.box_grid``)."""
    from flood_lab.checks import m2_exposure as m2x
    from flood_lab.mozambique import exposure as ex

    grid, ctx = run["grid"], run["ctx"]
    mosaic = ctx["mosaic"]
    west, south, east, north = box
    edge = 1e-9
    c0, c1 = math.floor(mosaic.col(west) + edge), math.ceil(mosaic.col(east) - edge)
    r0, r1 = math.floor(mosaic.row(north) + edge), math.ceil(mosaic.row(south) - edge)
    left, top = c0 - ctx["c0"], r0 - ctx["r0"]
    win = ex.Grid(grid.west + left * grid.dx, grid.north - top * grid.dy, grid.dx, grid.dy,
                  r1 - r0, c1 - c0, grid.cell)  # fmt: skip
    adm0 = ex.rasterize_regions(win, [found.adm0]).astype(bool)
    depths, water = mosaic.read(c0, r0, c1, r1)
    spur = m2x.read_mask(mosaic, ctx["spurious"], c0, r0, c1, r1)
    k = run["periods"].index(HOTSPOT_PERIOD)
    d = depths[k]
    flooded = ~np.isnan(d) & ~water & ~spur & adm0
    crop = np.asarray(npz_memmap(m2_folder() / "worldcover.npz")[top : top + win.height,
                      left : left + win.width], np.float64)  # fmt: skip
    people = np.asarray(npz_memmap(m2_folder() / "ghsl.npz")[top : top + win.height,
                        left : left + win.width], np.float64)  # fmt: skip
    km2 = ex.row_area_km2(win.north - np.arange(win.height) * grid.dy, grid.dy, grid.dx)
    return {"depth": d, "flooded": flooded, "crop_ha": crop, "people": people,
            "water": water & adm0, "adm0": adm0, "pixel_ha": km2[:, None] * 100.0,
            "rice_depth_m": run["rice_depth_m"]}  # fmt: skip


def place_index(w: dict[str, Any]) -> np.ndarray:
    """Statement step 6 for any window: depth classes at 100 years, permanent water (10), and
    people per km² classes (5 to 9) where people live in flooded land."""
    from flood_lab.page_mozambique import classify

    pw = np.where(w["flooded"], w["people"], 0.0)
    density = pw / (w["pixel_ha"] / 100.0)
    pc = classify_edges(np.where(pw > 0, density, np.nan), POP_EDGES)
    index = classify(np.where(w["adm0"] & ~w["water"], w["depth"], np.nan))
    index[w["water"]] = 10
    return np.where(pc > 0, 4 + pc, index).astype(np.uint8)


#: share of a 90 m pixel that is cropland, for the Chókwè rice-screen image
SHARE_EDGES = (1e-9, 0.25, 0.5, 0.75)
SHARE_LABELS = ("under a quarter", "a quarter to half", "half to three quarters",
                "three quarters and over")  # fmt: skip


def chokwe_screen(w: dict[str, Any]) -> np.ndarray:
    """Classes of the rice screen at 90 m: the cropland share of each screened pixel."""
    deep = w["flooded"] & (np.nan_to_num(w["depth"], nan=-1.0) >= w["rice_depth_m"])
    share = np.where(deep & (w["crop_ha"] > 0), w["crop_ha"] / w["pixel_ha"], np.nan)
    return classify_edges(share, SHARE_EDGES)
