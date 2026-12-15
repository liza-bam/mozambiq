"""M2 check: countrywide flood exposure of Mozambique by province, return period and depth band.

    uv run --extra flood python -m flood_lab.checks.m2_exposure [--fetch ghsl,buildings,worldcover]
        [--rice PATH --rice-classes 1] [--no-tally]

Mozambique stage M2 (docs/flood/mozambique_implementation_plan.md; requirements FR-5, FR-6).

1. Exposure on the JRC pixel grid (``mozambique.exposure``, statement there): GHSL 2025 people,
   Google Open Buildings v3 centroids, ESA WorldCover 2021 cropland in hectares; each source is
   fetched chunk by chunk and its raw files deleted (``mozambique.exposure_sources``).
2. Hazard: the publisher's JRC 2.1.2 depth files for the three tiles meeting the country, read
   directly from the cache (``page_mozambique.Mosaic``), not through crc-sdk: M1 showed crc-sdk
   reads the same files identically (counts on every piece compared; pixel by pixel on the Chókwè
   box) and a country read through it takes about 205 minutes (M1 record, ``timing``). The
   permanent-water and spurious-depth masks are the publisher's (M1 step 5, finding CRC-019).
3. Counts per province x return period x depth band: people, buildings, cropland hectares, with
   all depths and with the spurious-depth mask applied; permanent water excluded.
4. Coverage check (footprints per person), population total against INE's projection, the rice
   screen (depth only), the province table (CSV, JSON) and a national 1 km GeoTIFF.

Writes ``site/flood/tests/records/m2.json`` and the report ``docs/flood/reports/MZ2-exposure.md``
(generated from the record). Nothing is typed: what could not be computed is listed under
``not_obtained``.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net, paths
from flood_lab.mozambique import boundary as boundary_mod
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import exposure_sources as srcs
from flood_lab.mozambique import jrc_files
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.reference import jrc_maps

RECORD_ID = "m2"
REPORT = paths.DOCS / "reports" / "MZ2-exposure.md"
#: the province table (CSV and JSON), committed; the 1 km layer stays in the cache
TABLE_DIR = paths.ROOT / "site" / "flood" / "data" / "mozambique"
LAYER_NAME = "exposure_1km.tif"
PMTILES_NAME = "people_in_water_rp100.pmtiles"
#: display classes of people in water per 1 km cell (PLACEHOLDER: chosen for display, M4 decides)
PMTILES_EDGES = (10.0, 100.0, 1000.0)
PMTILES_ZOOMS = (4, 5, 6, 7, 8, 9)
M1_RECORD = paths.RECORDS / "m1.json"
#: rows of 1 km cells read at a time
STRIP_CELLS = 24
HEADLINE_PERIOD = 100
#: FR-5: population total within 5% of INE's projection for the same year
POPULATION_TOLERANCE = 0.05
#: INE, "Projecções da População 2017-2050", national file, sheet "Quadro resumo", row 2025,
#: column Total / Total (read 15 Dec 2026 from the Wayback copy; data card
#: ine-mozambique-projections)
INE_2025 = 34_090_466
INE_URL = (
    "http://web.archive.org/web/20220805150431id_/http://www.ine.gov.mz/iv-rgph-2017/"
    "projeccoes-da-populacao-2017-2050/mocambique-publicacao-1.xls"
)
INE_PAGE = "http://www.ine.gov.mz/iv-rgph-2017/projeccoes-da-populacao-2017-2050"
#: province sums against the ADM0 figure, and wet pixels against M1's reader
SUM_TOLERANCE = 0.005
WET_TOLERANCE = 0.001
#: rice screen: depth taken as full submergence. PLACEHOLDER: no sourced value was read.
RICE_DEPTH_M = 1.0
RICE_DEFAULT = "worldcover-cropland"
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
CROPLAND_LABEL = "cropland, rice not separated"


def _relative(path: Path) -> str:
    for base, prefix in ((paths.ROOT, ""), (cache.root().resolve(), "$FLOOD_CACHE/")):
        try:
            return prefix + str(path.resolve().relative_to(base))
        except ValueError:
            continue
    return f"(outside the repository and cache) {path.name}"


def _input(path: Path, url: str) -> Input:
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url)


def ine_path() -> Path:
    return cache.root() / "mozambique" / "ine" / "mocambique-publicacao-1.xls"


def peak_rss_mb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024, 1)


# ---------------------------------------------------------------------------- set-up
def setup() -> dict[str, Any]:
    """Boundaries, the JRC mosaic, its masks and the exposure grid."""
    from flood_lab.page_mozambique import CELL, TILES, Mosaic

    found = boundary_mod.load(live=False)
    root = jrc_files.folder()
    mosaic = Mosaic(root, TILES)
    spurious = {
        t: jrc_maps.Tiff(root / "Spurious_Depths" / f"{t}_spurious_depth_areas.tif") for t in TILES
    }
    for t, tiff in spurious.items():
        if not tiff.same_grid(mosaic.depth[t][0]):
            raise ValueError(f"{t}: spurious-depth mask not on the depth grid")
    grid, c0, r0 = ex.grid_for(mosaic, found.adm0.bounds, CELL)
    return {"boundary": found, "mosaic": mosaic, "spurious": spurious, "grid": grid,
            "c0": c0, "r0": r0, "tiles": TILES, "jrc_root": root}  # fmt: skip


def read_mask(mosaic: Any, tiffs: dict[str, Any], c0: int, r0: int, c1: int, r1: int) -> np.ndarray:
    """A publisher mask over a mosaic window (statement rule 6)."""
    out = np.zeros((r1 - r0, c1 - c0), dtype=bool)
    for tile, tiff in tiffs.items():
        tc, tr = mosaic.offset[tile]
        a0, a1 = max(c0, tc), min(c1, tc + tiff.width)
        b0, b1 = max(r0, tr), min(r1, tr + tiff.height)
        if a0 >= a1 or b0 >= b1:
            continue
        raw = tiff.read((a0 - tc, b0 - tr, a1 - tc, b1 - tr))
        out[b0 - r0 : b1 - r0, a0 - c0 : a1 - c0] = jrc_maps._mask(raw, tiff.nodata)
    return out


def fetch(names: list[str], ctx: dict[str, Any]) -> None:
    grid, adm0 = ctx["grid"], ctx["boundary"].adm0
    for name in names:
        if name == "ghsl":
            srcs.run_ghsl(grid, adm0.bounds)
        elif name == "buildings":
            srcs.run_buildings(grid, adm0)
        elif name == "worldcover":
            srcs.run_worldcover(grid, adm0)
        else:
            raise SystemExit(f"unknown source {name}")


# ---------------------------------------------------------------------------- the tally
def tally(ctx: dict[str, Any], layers: dict[str, np.ndarray | None], regions: list[Any],
          rice: np.ndarray | None) -> dict[str, Any]:  # fmt: skip
    """Run the strips; returns the tally and the 1 km layers."""
    grid: ex.Grid = ctx["grid"]
    mosaic = ctx["mosaic"]
    region = ex.rasterize_regions(grid, regions)
    adm0 = ex.rasterize_regions(grid, [ctx["boundary"].adm0]).astype(bool)
    t = ex.Tally(len(regions), jrc_maps.PERIODS, RICE_DEPTH_M)
    ch, cw = grid.cells
    names = [*ex.METRICS, "rice"]
    cells = np.zeros((len(names), len(jrc_maps.PERIODS), ch, cw), dtype=np.float32)
    cell_totals = np.zeros((len(ex.METRICS), ch, cw), dtype=np.float32)
    step = STRIP_CELLS * grid.cell
    c0, r0 = ctx["c0"], ctx["r0"]
    for top in range(0, grid.height, step):
        bottom = min(grid.height, top + step)
        depths, water = mosaic.read(c0, r0 + top, c0 + grid.width, r0 + bottom)
        spur = read_mask(mosaic, ctx["spurious"], c0, r0 + top, c0 + grid.width, r0 + bottom)
        metrics = []
        for name in ex.METRICS:
            held = layers.get(name)
            block = held[top:bottom] if held is not None else None
            metrics.append(
                block.astype(np.float32)
                if block is not None
                else np.zeros((bottom - top, grid.width), np.float32)
            )
        rice_block = metrics[2] if rice is None else rice[top:bottom].astype(np.float32)
        out = t.add(depths, water, spur, region[top:bottom], adm0[top:bottom], metrics, rice_block)
        j0, j1 = top // grid.cell, bottom // grid.cell
        for n, name in enumerate(names):
            cells[n, :, j0:j1] = ex.to_cells(out[name], grid.cell)
        for m in range(len(ex.METRICS)):
            cell_totals[m, j0:j1] = ex.to_cells(metrics[m], grid.cell)
        del depths, water, spur, out, metrics
    return {"tally": t, "cells": cells, "cell_totals": cell_totals, "names": names}


# ---------------------------------------------------------------------------- outputs
def province_rows(t: ex.Tally, names: list[str], *, buildings_ok: dict[str, bool]) -> list[dict]:
    rows = []
    for r, name in [*enumerate(names, start=1), (0, "Mozambique (ADM0)")]:
        for k, period in enumerate(t.periods):
            for b, band in enumerate(ex.BAND_LABELS):
                for v, variant in enumerate(ex.VARIANTS):
                    vals = t.national[k, b, :, v] if r == 0 else t.flooded[r, k, b, :, v]
                    rows.append({
                        "province": name, "return_period": period, "depth_band": band,
                        "variant": variant,
                        "people": round(float(vals[0]), 1),
                        "buildings": int(round(float(vals[1]))),
                        "cropland_ha": round(float(vals[2]), 2),
                        "buildings_footprints_complete": buildings_ok.get(name, True),
                    })  # fmt: skip
    return rows


def write_table(rows: list[dict], folder: Path, meta: dict[str, Any]) -> dict[str, Any]:
    from lab_common.io import write_json_atomic, write_text_atomic

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    csv_path, json_path = folder / "province_exposure.csv", folder / "province_exposure.json"
    write_text_atomic(csv_path, buffer.getvalue())
    write_json_atomic(json_path, {**meta, "rows": rows}, indent=1, sort_keys=True)
    return {p.name: {"path": _relative(p), "sha256": net.sha256(p), "bytes": p.stat().st_size}
            for p in (csv_path, json_path)}  # fmt: skip


def write_layer(path: Path, grid: ex.Grid, run: dict[str, Any]) -> dict[str, Any]:
    """The national 1 km layer: one band per metric and return period (in water, all depths,
    permanent water excluded), the rice screen per period, and the totals per cell."""
    import rasterio
    from affine import Affine

    ch, cw = grid.cells
    bands, descriptions = [], []
    for n, name in enumerate(run["names"]):
        for k, period in enumerate(jrc_maps.PERIODS):
            bands.append(run["cells"][n, k])
            label = "rice_screen_ha" if name == "rice" else name
            descriptions.append(f"{label}_in_water_rp{period}")
    for m, name in enumerate(ex.METRICS):
        bands.append(run["cell_totals"][m])
        descriptions.append(f"{name}_total")
    transform = Affine(grid.dx * grid.cell, 0, grid.west, 0, -grid.dy * grid.cell, grid.north)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".tmp.tif")
    profile = {"driver": "GTiff", "height": ch, "width": cw, "count": len(bands),
               "dtype": "float32", "crs": "EPSG:4326", "transform": transform,
               "compress": "deflate", "predictor": 3, "tiled": True, "blockxsize": 256,
               "blockysize": 256}  # fmt: skip
    with rasterio.open(part, "w", **profile) as target:
        for i, (band, text) in enumerate(zip(bands, descriptions, strict=True), start=1):
            target.write(band, i)
            target.set_band_description(i, text)
        target.update_tags(note=DISCLAIMER, rule="see flood_lab.mozambique.exposure")
    os.replace(part, path)
    return {"path": _relative(path), "sha256": net.sha256(path), "bytes": path.stat().st_size,
            "bands": descriptions, "cells": [ch, cw],
            "cell_deg": [grid.dx * grid.cell, grid.dy * grid.cell]}  # fmt: skip


def write_pmtiles(path: Path, grid: ex.Grid, run: dict[str, Any]) -> dict[str, Any]:
    """People in water at ``HEADLINE_PERIOD`` (all depths) per 1 km cell as raster PMTiles,
    coloured ``--c1`` to ``--c4`` from ``site/shared/tokens.css``."""
    from flood_lab.mozambique import pmtiles_layer
    from flood_lab.page_mozambique import CLASS_TOKENS, TOKENS, rgb, token_colours

    k = jrc_maps.PERIODS.index(HEADLINE_PERIOD)
    people = run["cells"][run["names"].index("people"), k]
    classes = pmtiles_layer.classify(people, PMTILES_EDGES)
    colours = token_colours(TOKENS.read_text(encoding="utf-8"), CLASS_TOKENS)
    palette = [(0, 0, 0, 0), *[(*rgb(colours[t]), 255) for t in CLASS_TOKENS]]
    labels = ["under 10", "10 to 100", "100 to 1,000", "1,000 and over"]
    meta = {"name": f"people in water at {HEADLINE_PERIOD} years per 1 km cell",
            "classes": labels, "edges": list(PMTILES_EDGES), "disclaimer": DISCLAIMER,
            "attribution": "JRC GloFAS flood maps 2.1.2; GHSL GHS-POP 2025 R2023A"}  # fmt: skip
    done = pmtiles_layer.write(path, grid, classes, palette, PMTILES_ZOOMS, meta)
    return {"path": _relative(path), "sha256": net.sha256(path), "bytes": path.stat().st_size,
            **done, "classes": labels}  # fmt: skip


# ---------------------------------------------------------------------------- the record
def _ledger_summary(agg: srcs.Aggregate | None) -> dict[str, Any]:
    if agg is None:
        return {}
    chunks = agg.ledger["chunks"]
    held = [c for c in chunks.values() if "missing" not in c]
    return {
        "chunks": len(chunks),
        "chunks_read": len(held),
        "chunks_missing_on_server": sorted(k for k, c in chunks.items() if "missing" in c),
        "bytes_downloaded": sum(int(c.get("bytes", 0)) for c in held),
        "peak_cache_bytes": agg.ledger.get("peak_cache_bytes", 0),
        "ledger": chunks,
    }


def _load(root: Path, name: str, grid: ex.Grid, dtype: str) -> srcs.Aggregate | None:
    return srcs.Aggregate(root, name, grid, dtype) if (root / f"{name}.npz").exists() else None


def build(args: argparse.Namespace) -> Record:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    not_obtained: list[dict[str, str]] = []
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []

    ctx = setup()
    grid: ex.Grid = ctx["grid"]
    found = ctx["boundary"]
    province_names = list(found.adm1)
    inputs.append(_input(Path(found.source["file"]["path"]), found.source["file"]["url"]))
    for tile in ctx["tiles"]:
        for p in jrc_maps.PERIODS:
            name = jrc_maps.depth_name(tile, p)
            inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))
        for folder_name, suffix in (("Permanent_WaterBodies", "permanent_water"),
                                    ("Spurious_Depths", "spurious_depth_areas")):  # fmt: skip
            name = f"{folder_name}/{tile}_{suffix}.tif"
            inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))
    for path, url in ((ine_path(), INE_URL),
                      (cache.root() / "mozambique" / "ghsl" / "copyright.txt",
                       f"{srcs.GHSL_BASE}/copyright.txt")):  # fmt: skip
        if path.exists():
            inputs.append(_input(path, url))
        else:
            not_obtained.append({"what": path.name, "why": "not held in the cache"})
    numbers["grid"] = {"west": grid.west, "north": grid.north, "dx": grid.dx, "dy": grid.dy,
                       "pixels": [grid.height, grid.width], "cell_pixels": grid.cell,
                       "cells": list(grid.cells)}  # fmt: skip

    root = srcs.folder()
    aggs = {
        "ghsl": _load(root, "ghsl", grid, "float32"),
        "buildings": _load(root, "buildings", grid, "uint16"),
        "worldcover": _load(root, "worldcover", grid, "float32"),
    }
    expected = {
        "ghsl": srcs.ghsl_tiles(found.adm0.bounds),
        "worldcover": srcs.wc_tiles(found.adm0),
    }
    try:
        tiles_idx, _ = srcs.ob_index(root, live=False)
        expected["buildings"] = srcs.ob_cells(found.adm0, tiles_idx)
    except FileNotFoundError as error:
        not_obtained.append({"what": "Open Buildings tile index", "why": str(error)})
        expected["buildings"] = []
    complete: dict[str, bool] = {}
    for name, agg in aggs.items():
        numbers[f"source_{name}"] = _ledger_summary(agg)
        done = set(agg.ledger["chunks"]) if agg else set()
        missing = [c for c in expected[name] if c not in done]
        complete[name] = bool(expected[name]) and not missing
        if missing:
            not_obtained.append({"what": f"{name}: {len(missing)} of {len(expected[name])} "
                                 "chunks", "why": f"not aggregated: {missing}"})  # fmt: skip
    checks.append(Check(
        "sources_complete", "every chunk of each source meeting ADM0 was aggregated (GHSL tiles, "
        "Open Buildings S2 cells, WorldCover tiles; a WorldCover tile the server does not hold "
        "counts as read)",
        all(complete.values()) if all(aggs.values()) else None,
        value={k: len(numbers[f"source_{k}"].get("ledger", {})) for k in aggs},
        threshold={k: len(v) for k, v in expected.items()},
        unit="chunks", note="" if all(aggs.values()) else
        "sources not aggregated: " + ", ".join(k for k, v in aggs.items() if v is None),
    ))  # fmt: skip
    peak_cache = max([a.ledger.get("peak_cache_bytes", 0) for a in aggs.values() if a] + [0])
    numbers["peak_cache_bytes"] = peak_cache
    numbers["bytes_downloaded"] = sum(
        numbers[f"source_{k}"].get("bytes_downloaded", 0) for k in aggs
    )
    checks.append(Check(
        "cache_limit", "the Mozambique cache (M1's JRC files included) stayed under 12 GiB while "
        "a raw chunk was held", peak_cache < srcs.CACHE_LIMIT if peak_cache else None,
        value=peak_cache if peak_cache else None,
        threshold=srcs.CACHE_LIMIT if peak_cache else "", unit="bytes",
        note="" if peak_cache else "no chunk downloaded in the ledgers",
    ))  # fmt: skip

    rice_source = RICE_DEFAULT
    rice_values = None
    if args.rice:
        rice_agg = srcs.run_rice_file(grid, Path(args.rice), tuple(args.rice_classes))
        rice_values = rice_agg.values
        rice_source = f"file {Path(args.rice).name} classes {args.rice_classes}"
    rice_label = CROPLAND_LABEL if rice_values is None else f"rice ({rice_source})"

    if aggs["ghsl"] is None and aggs["buildings"] is None and aggs["worldcover"] is None:
        raise SystemExit("no source aggregated: run with --fetch first")
    layers = {
        "people": aggs["ghsl"].values if aggs["ghsl"] else None,
        "buildings": aggs["buildings"].values if aggs["buildings"] else None,
        "cropland_ha": aggs["worldcover"].values if aggs["worldcover"] else None,
    }
    regions = [found.adm1[n] for n in province_names]
    run = tally(ctx, layers, regions, rice_values)
    t: ex.Tally = run["tally"]
    numbers["peak_rss_mb"] = peak_rss_mb()

    # totals and sums -------------------------------------------------------------------------
    totals = {n: dict(zip(ex.METRICS, map(float, t.totals[i + 1]), strict=True))
              for i, n in enumerate(province_names)}  # fmt: skip
    national = dict(zip(ex.METRICS, map(float, t.national_totals), strict=True))
    numbers["totals_by_province"] = totals
    numbers["totals_national_adm0"] = national
    numbers["totals_outside_provinces"] = dict(zip(ex.METRICS, map(float, t.totals[0]),
                                                   strict=True))  # fmt: skip
    numbers["in_permanent_water_national"] = dict(
        zip(ex.METRICS, map(float, t.in_permanent_water[1:].sum(axis=0)), strict=True)
    )
    diffs = {}
    for m, metric in enumerate(ex.METRICS):
        diffs[f"total_{metric}"] = ex.relative_difference(float(t.totals[1:, m].sum()),
                                                          national[metric])  # fmt: skip
        flooded = t.flooded[1:, :, :, m, :].sum(axis=0)  # period, band, variant
        nat = t.national[:, :, m, :]
        worst = max((ex.relative_difference(float(a), float(b))
                     for a, b in zip(flooded.ravel(), nat.ravel(), strict=True)
                     if b >= 1.0), default=0.0)  # fmt: skip
        diffs[f"flooded_{metric}_worst"] = worst
    numbers["province_sum_against_adm0"] = diffs
    checks.append(Check(
        "provinces_sum_to_national", "the 11 provinces' sums (ADM1 raster) equal the national "
        "figure (separate ADM0 raster) within 0.5%, for totals and for every period, band and "
        "variant in water (cells with at least one unit)",
        all(v <= SUM_TOLERANCE for v in diffs.values()), value=diffs, threshold=SUM_TOLERANCE,
        unit="relative difference",
    ))  # fmt: skip

    # wet pixels against M1 ------------------------------------------------------------------
    if M1_RECORD.exists():
        m1 = json.loads(M1_RECORD.read_text(encoding="utf-8"))
        theirs = m1["numbers"]["reader_country"]["with_depth"]
        ours = {str(p): int(n) for p, n in zip(t.periods, t.wet_pixels_adm0, strict=True)}
        rel = {p: ex.relative_difference(ours[p], theirs[p]) for p in ours}
        numbers["wet_pixels_adm0"] = {"m2_raster_rule": ours, "m1_reader": theirs}
        checks.append(Check(
            "wet_pixels_match_m1", "pixels with a depth inside ADM0, per return period, equal "
            "M1's reader (centre-in-ADM0 by shapely) within 0.1%; M2 uses GDAL's rasterize "
            "(centre rule), so edge pixels may differ", max(rel.values()) <= WET_TOLERANCE,
            value=rel, threshold=WET_TOLERANCE, unit="relative difference",
        ))  # fmt: skip
    else:
        checks.append(Check("wet_pixels_match_m1", "as named", None, note="no M1 record"))

    # population against INE -----------------------------------------------------------------
    people = national["people"]
    ine_rel = ex.relative_difference(people, INE_2025)
    numbers["population_check"] = {"ghsl_2025_adm0": people, "ine_2025_projection": INE_2025,
                                   "relative_difference": ine_rel, "ine_url": INE_URL,
                                   "ine_page": INE_PAGE}  # fmt: skip
    checks.append(Check(
        "population_total", "GHSL 2025 people inside ADM0 within 5% of INE's 2025 projection "
        f"({INE_2025:,}; Projecções da População 2017-2050, Quadro resumo)",
        ine_rel <= POPULATION_TOLERANCE if layers["people"] is not None else None,
        value=ine_rel if layers["people"] is not None else None,
        threshold=POPULATION_TOLERANCE if layers["people"] is not None else "",
        unit="relative difference",
        note="" if layers["people"] is not None else "GHSL not aggregated",
    ))  # fmt: skip

    # coverage --------------------------------------------------------------------------------
    flags: dict[str, Any] = {}
    if layers["buildings"] is not None and layers["people"] is not None:
        flags = ex.coverage_flags({n: totals[n]["buildings"] for n in province_names},
                                  {n: totals[n]["people"] for n in province_names})  # fmt: skip
        flags["national_per_person"] = national["buildings"] / national["people"]
        numbers["coverage"] = flags
    checks.append(Check(
        "coverage_reported", "footprints per person computed for every province and those under "
        "half the median of the provinces flagged (plan M2 step 4; reported, not a pass/fail on "
        "the data)", True if flags else None,
        value=len(flags.get("flagged", [])) if flags else None,
        threshold=f"flagged when under {flags['limit']:.4f} footprints per person"
        if flags else "", unit="provinces flagged",
        note=("flagged: " + (", ".join(flags["flagged"]) or "none")) if flags else
        "buildings or people not aggregated",
    ))  # fmt: skip
    buildings_ok = {n: n not in flags.get("flagged", []) for n in province_names}

    # tables ----------------------------------------------------------------------------------
    rows = province_rows(t, province_names, buildings_ok=buildings_ok)
    tables["province_rp100"] = headline(t, province_names, HEADLINE_PERIOD)
    tables["national_by_period"] = {
        str(p): {v: dict(zip(ex.METRICS, map(float, t.national[k, :, :, i].sum(axis=0)),
                             strict=True)) for i, v in enumerate(ex.VARIANTS)}
        for k, p in enumerate(t.periods)
    }  # fmt: skip
    tables["rice_screen"] = {
        "label": rice_label, "source": rice_source, "depth_m": RICE_DEPTH_M,
        "duration": "not available: the published maps carry no duration; depth-only screen",
        "hectares_total": {n: float(t.rice_total[i + 1]) for i, n in enumerate(province_names)},
        "hectares_at_or_over_depth": {
            n: {str(p): {v: float(t.rice[i + 1, k, j]) for j, v in enumerate(ex.VARIANTS)}
                for k, p in enumerate(t.periods)} for i, n in enumerate(province_names)
        },
        "cells_flagged_by_period": {
            str(p): int((run["cells"][3, k] > 0).sum()) for k, p in enumerate(t.periods)
        },
    }  # fmt: skip
    meta = {
        "disclaimer": DISCLAIMER,
        "rule": "flood_lab.mozambique.exposure (statement)",
        "variants": {
            "all_depths": "every publisher depth",
            "spurious_masked": "pixels in the spurious-depth mask left out",
        },
        "permanent_water": "excluded",
        "cropland": CROPLAND_LABEL,
        "buildings_footprints_complete": "false where the coverage check flags the province",
    }
    outputs = write_table(rows, args.table_dir, meta)
    outputs["layer"] = write_layer(srcs.folder() / LAYER_NAME, grid, run)
    outputs["pmtiles"] = write_pmtiles(srcs.folder() / PMTILES_NAME, grid, run)
    numbers["outputs"] = outputs
    checks.append(Check(
        "outputs_written", "province table (CSV and JSON), the national 1 km GeoTIFF and the "
        "PMTiles display layer written", True, value=len(rows), threshold=(
            len(province_names) + 1) * len(t.periods) * len(ex.BAND_LABELS) * len(ex.VARIANTS),
        unit="table rows",
    ))  # fmt: skip
    checks.append(Check(
        "rice_screen", "depth-only screen produced for every province and period, labelled with "
        "what it ran on, and duration stated as not available (1 = holds)",
        bool(tables["rice_screen"]["hectares_at_or_over_depth"]),
        value={"labelled": 1, "duration_stated": 1}, threshold={"labelled": 1,
                                                               "duration_stated": 1},
        note=f"ran on {rice_label}" + (f" (WorldCover class 40) at a placeholder depth of "
        f"{RICE_DEPTH_M} m: no open rice map was found, so this is not a rice result"
        if rice_values is None else f" at a placeholder depth of {RICE_DEPTH_M} m"),
    ))  # fmt: skip
    checks.append(Check(
        "nirandjan_cross_check", "infrastructure exposure for Gaza and Chókwè against the "
        "Nirandjan database (FR-6)", None,
        note="not done, cut first (plan M2 cut line)",
    ))  # fmt: skip

    parameters = [
        Parameter("return_periods", list(jrc_maps.PERIODS), "S", "requirements FR-2, M1 record"),
        Parameter("depth_band_edges_m", list(ex.BAND_EDGES), "S", "requirements FR-5"),
        Parameter("cell_pixels", grid.cell, "S", "page_mozambique.CELL (the page's 1 km grid)"),
        Parameter("assignment_rule", "source pixel centre or building centroid in JRC pixel",
                  "I", "a choice of this stage (statement rules 2 and 3)"),
        Parameter("region_rule", "pixel centre in polygon (GDAL rasterize)", "I",
                  "follows M1's centre-in-ADM0 rule"),
        Parameter("permanent_water", "excluded from counts in water", "S",
                  "plan M2; publisher's Permanent_WaterBodies mask"),
        Parameter("spurious_mask", "counts with and without", "S", "requirements FR-3, plan M2"),
        Parameter("worldcover_cropland_class", list(srcs.WC_CROPLAND), "S",
                  "ESA WorldCover 2021 v200 product user manual, class 40 cropland"),
        Parameter("buildings_confidence", "all points in the v3 files", "I",
                  "no threshold applied; minimum confidence seen is in the ledger"),
        Parameter("population_tolerance", POPULATION_TOLERANCE, "S", "requirements FR-5"),
        Parameter("ine_2025", INE_2025, "S", f"INE projections, Quadro resumo, {INE_URL}"),
        Parameter("coverage_limit", "half the median of the provinces' footprints per person",
                  "S", "plan M2 step 4 (median over provinces: I)"),
        Parameter("sum_tolerance", SUM_TOLERANCE, "I", "edge pixels of two rasterizations"),
        Parameter("wet_tolerance", WET_TOLERANCE, "I", "edge pixels of two boundary rules"),
        Parameter("pmtiles_display_edges", list(PMTILES_EDGES), "P",
                  "display classes of people in water per cell; M4 decides"),
        Parameter("rice_depth_m", RICE_DEPTH_M, "P", "placeholder: no sourced full-submergence "
                  "depth was read; an FR-5 band edge"),
        Parameter("rice_source", rice_source, "P" if rice_values is None else "I",
                  "no open rice map covering Mozambique found; cropland stands in"),
    ]  # fmt: skip
    notes += [
        "Hazard read directly from the publisher's JRC 2.1.2 files held in the cache, not through "
        "crc-sdk: M1 showed crc-sdk reads these files identically and a country read through it "
        "takes about 205 minutes.",
        "Every count is per JRC pixel of about 90 m: a pixel's whole exposure counts as in water "
        "when the map gives it a depth. Regional screening, not a building-level result.",
        "Buildings are Google Open Buildings v3 centroids (all confidences); footprints are "
        "machine-detected and incomplete where the coverage check flags a province.",
        f"Rice screen: {CROPLAND_LABEL}; depth only, duration not available; the "
        f"{RICE_DEPTH_M} m depth is a placeholder [P].",
        "Outputs: the province table (CSV, JSON) is committed; the 1 km GeoTIFF (every metric and "
        "period, for analysis) and a raster PMTiles of people in water at 100 years (FR-8, for "
        "the M4 page; display classes are placeholders) stay in the cache with their checksums "
        "in this record. No page under site/ was changed.",
        "Licences: GHSL's copyright.txt gives CC BY 4.0 while the M0 reading of the GHSL page "
        "gives 'reuse authorised with proper acknowledgment': differs, not resolved (data card "
        "ghsl-pop-2025). Open Buildings CC BY 4.0 taken (CC BY 4.0 or ODbL). WorldCover CC BY 4.0.",
        "INE's figure was read from the Wayback Machine's copy (5 Aug 2022) of INE's own file; "
        "ine.gov.mz did not answer on 15 Dec 2026.",
        "Nirandjan cross-check (FR-6): not done, cut first.",
    ]
    numbers["not_obtained"] = not_obtained
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    return Record(
        id=RECORD_ID, stage="M2",
        title="Mozambique: flood exposure by province, return period and depth band",
        inputs=inputs, parameters=parameters, numbers=numbers, tables=tables, checks=checks,
        notes=notes,
    )  # fmt: skip


def headline(t: ex.Tally, names: list[str], period: int) -> dict[str, Any]:
    """In water at ``period`` by province: all bands summed, both variants, with the bands."""
    k = t.periods.index(period)
    out = {}
    for i, name in [*((i + 1, n) for i, n in enumerate(names)), (0, "Mozambique (ADM0)")]:
        block = t.national[k] if i == 0 else t.flooded[i, k]  # band, metric, variant
        out[name] = {
            v: {"total": dict(zip(ex.METRICS, map(float, block[:, :, j].sum(axis=0)),
                                  strict=True)),
                "bands": {b: dict(zip(ex.METRICS, map(float, block[bi, :, j]), strict=True))
                          for bi, b in enumerate(ex.BAND_LABELS)}}
            for j, v in enumerate(ex.VARIANTS)
        }  # fmt: skip
    return out


# ---------------------------------------------------------------------------- the report
def _f(x: float, digits: int = 0) -> str:
    return f"{x:,.{digits}f}"


def report(doc: dict[str, Any]) -> str:
    """The MZ2 report, every number read from the record ``doc``."""
    from flood_lab.records import condition_line

    numbers, tables = doc["numbers"], doc["tables"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    lines = [
        "# MZ2. Flood exposure of Mozambique by province (stage M2)",
        "",
        f"Generated by `python -m flood_lab.checks.m2_exposure` from the record "
        f"`site/flood/tests/records/m2.json` (written {doc['created_at']}); every number below "
        f"is read from it. Verdict: **{verdict}**.",
        "",
        DISCLAIMER,
        "",
        "Regional screening: every count is per JRC pixel of about 90 m, and a pixel's whole "
        "exposure counts as in water when the published map gives it a depth. The maps assume no "
        "flood protection and cover rivers draining 500 km² or more.",
        "",
        "## Checks",
        "",
        *[
            f"- {condition_line(c)}"
            + (f". {c['note'].strip()}" if c.get("note") and c["passed"] is not None else "")
            for c in doc["checks"]
        ],
        "",
    ]
    head = tables.get("province_rp100", {})
    if head:
        lines += [
            f"## In water at {HEADLINE_PERIOD} years, by province",
            "",
            "Permanent water excluded. All depths / with the spurious-depth mask applied.",
            "",
            "| Province | People | Buildings | Cropland (ha) | People (masked) | "
            "Buildings (masked) | Cropland (ha, masked) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for name, v in head.items():
            a, m = v["all_depths"]["total"], v["spurious_masked"]["total"]
            lines.append(
                f"| {name} | {_f(a['people'])} | {_f(a['buildings'])} | {_f(a['cropland_ha'])} "
                f"| {_f(m['people'])} | {_f(m['buildings'])} | {_f(m['cropland_ha'])} |"
            )
        nat = head.get("Mozambique (ADM0)", {}).get("all_depths", {}).get("bands", {})
        lines += [
            "",
            "National, all depths, by depth band:",
            "",
            "| Band | People | Buildings | Cropland (ha) |",
            "| --- | ---: | ---: | ---: |",
        ]
        lines += [f"| {b} | {_f(x['people'])} | {_f(x['buildings'])} | {_f(x['cropland_ha'])} |"
                  for b, x in nat.items()]  # fmt: skip
    by_period = tables.get("national_by_period", {})
    if by_period:
        lines += ["", "## National, by return period (all depths)", "",
                  "| Return period | People | Buildings | Cropland (ha) |",
                  "| ---: | ---: | ---: | ---: |"]  # fmt: skip
        for p, v in sorted(by_period.items(), key=lambda kv: int(kv[0])):
            a = v["all_depths"]
            lines.append(f"| {p} | {_f(a['people'])} | {_f(a['buildings'])} | "
                         f"{_f(a['cropland_ha'])} |")  # fmt: skip
    pop = numbers.get("population_check")
    if pop:
        lines += ["", "## Population total", "",
                  f"- GHSL 2025 inside ADM0: {_f(pop['ghsl_2025_adm0'])}; INE's 2025 projection: "
                  f"{_f(pop['ine_2025_projection'])}; relative difference "
                  f"{pop['relative_difference']:.4f}.",
                  f"- INE source: {pop['ine_page']} (file read from "
                  f"{pop['ine_url']})."]  # fmt: skip
    cov = numbers.get("coverage")
    if cov:
        lines += ["", "## Coverage of building footprints", "",
                  f"Median of the provinces: {cov['median']:.4f} footprints per person; flagged "
                  f"under {cov['limit']:.4f}: {', '.join(cov['flagged']) or 'none'}. National: "
                  f"{cov['national_per_person']:.4f}.", "",
                  "| Province | Footprints per person |", "| --- | ---: |"]  # fmt: skip
        lines += [f"| {k} | {v:.4f} |" for k, v in cov["per_person"].items()]
    rice = tables.get("rice_screen")
    if rice:
        k = str(HEADLINE_PERIOD)
        lines += ["", "## Rice screen (depth only)", "",
                  f"- Screened on: **{rice['label']}**. Depth taken as full submergence: "
                  f"{rice['depth_m']} m (placeholder [P]). Duration: {rice['duration']}.",
                  f"- 1 km cells with screened hectares at or over that depth, at {k} years: "
                  f"{_f(rice['cells_flagged_by_period'][k])}.", "",
                  "| Province | Hectares screened | At or over the depth, 100 years |",
                  "| --- | ---: | ---: |"]  # fmt: skip
        for name, total in rice["hectares_total"].items():
            deep = rice["hectares_at_or_over_depth"][name][k]["all_depths"]
            lines.append(f"| {name} | {_f(total)} | {_f(deep)} |")
    lines += ["", "## Sources and volumes", ""]
    for name in ("ghsl", "buildings", "worldcover"):
        s = numbers.get(f"source_{name}") or {}
        if s:
            lines.append(f"- {name}: {s['chunks_read']} chunks read "
                         f"({_f(s['bytes_downloaded'] / 1e6, 1)} MB), "
                         f"{len(s['chunks_missing_on_server'])} not on the server.")  # fmt: skip
    lines += [
        f"- Downloaded in all: {_f(numbers.get('bytes_downloaded', 0) / 1e9, 2)} GB; peak size "
        f"of the Mozambique cache: {_f(numbers.get('peak_cache_bytes', 0) / 1e9, 2)} GB; peak "
        f"memory of the tally run: {numbers.get('peak_rss_mb')} MB; run time "
        f"{numbers.get('seconds')} s.",
    ]
    out = numbers.get("outputs", {})
    if out:
        lines += ["", "## Outputs", ""]
        lines += [f"- `{v['path']}` ({_f(v['bytes'])} bytes, sha256 {v['sha256'][:12]}…)"
                  for v in out.values()]  # fmt: skip
    lines += ["", "## Not obtained", ""]
    lines += [f"- {x['what']}: {x['why']}" for x in numbers.get("not_obtained", [])] or ["- none"]
    lines += ["", "## Notes", "", *[f"- {n}" for n in doc["notes"][1:]], ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", default="", help="comma list: ghsl,buildings,worldcover")
    parser.add_argument("--no-tally", action="store_true", help="fetch only")
    parser.add_argument("--rice", help="a rice mask GeoTIFF in EPSG:4326 (pluggable input)")
    parser.add_argument("--rice-classes", type=int, nargs="+", default=[1])
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    parser.add_argument("--table-dir", type=Path, default=TABLE_DIR)
    args = parser.parse_args(argv)
    if args.fetch:
        fetch([s for s in args.fetch.split(",") if s], setup())
    if args.no_tally:
        return 0
    record = build(args)
    path = record.write(args.records)
    if args.records == paths.RECORDS:
        from lab_common.io import write_text_atomic

        write_text_atomic(REPORT, report(json.loads(path.read_text(encoding="utf-8"))))
    print(json.dumps({"record": str(path), "passed": record.passed,
                      "checks": {c.name: c.passed for c in record.checks}}, indent=1))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
