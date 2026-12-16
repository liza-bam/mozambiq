"""M3 check: the JRC flood maps scored against the Copernicus EMS extents of January 2026 at Chókwè.

    uv run --extra flood python -m flood_lab.checks.m3_chokwe_score [--fetch]

Mozambique stage M3 (docs/flood/mozambique_implementation_plan.md; requirements FR-7, section 8).

1. The scoring toolkit (``flood_lab.scoring``) is tested on synthetic fields first
   (``tests/flood/test_m3_scoring.py``); this check runs those tests and records the result.
2. EMSR857: the activation and the product zips of AOI 01 "Chibabel" and AOI 06 "Palmeira" are
   held in the cache (``mozambique.ems``; ``--fetch`` downloads what is missing). Each product is
   one truth source, scored on its own; none is merged with another.
3. Everything is on the JRC 3 arc-second grid over the Chókwè box (``page_mozambique.CHOKWE``,
   every pixel the box touches). A pixel counts (is valid) when it lies wholly inside the
   product's area of interest and post-event image footprint and outside any "not analysed"
   part (all sub-pixels), is not JRC permanent water and has terrain. Truth: at least half of
   the pixel inside the observed flood. The service's modelled flood is not truth.
4. The seven JRC return periods are scored with all depths and with the spurious-depth mask
   applied; hit rate, false alarm ratio, critical success index (CSI) and bias, each with a 95%
   interval from a spatial block bootstrap of 1,000 resamples. The terrain-fill baseline
   (``mozambique.terrain_fill``) is scored on the same pixels, and the best-matching return period
   is compared with it by paired bootstrap.
5. Fractions skill score at windows of 1 to 64 pixels, skilful scale marked.
6. Figures: CSI against return period, the map of hits, misses and false alarms, the mask.

Scores carry no pass or fail (requirements section 8, "Scope A score"); the checks are about
completeness and correctness. Writes ``site/flood/tests/records/m3.json``, the score table under
``site/flood/data/mozambique/`` and the report ``docs/flood/reports/MZ3-chokwe-score.md``.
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

from flood_lab import cache, net, paths
from flood_lab import scoring as sc
from flood_lab.mozambique import ems, jrc_files
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import terrain_fill as tf
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.reference import jrc_maps

RECORD_ID = "m3"
REPORT = paths.DOCS / "reports" / "MZ3-chokwe-score.md"
TABLE_DIR = paths.ROOT / "site" / "flood" / "data" / "mozambique"
FIGURES = paths.DOCS / "figures" / "m3"
TESTS = paths.ROOT / "tests" / "flood" / "test_m3_scoring.py"
#: the FR-7 truth source: AOI 01 delineation of 18 Jan 2026 (M0 inventory section 4)
PRIMARY = 2216
AOIS = (1, 6)
PERIODS = jrc_maps.PERIODS
VARIANTS = ("all_depths", "spurious_masked")
#: spatial block bootstrap (requirements section 8 rule 6: 1,000 resamples)
RESAMPLES = 1000
BLOCK = 32
BLOCK_SENSITIVITY = (8, 16, 32, 64)
SEED = 857
#: sub-pixels per side when burning polygons onto the JRC grid
SUPERSAMPLE = 3
TRUTH_SHARE = 0.5
#: FSS windows in pixels (requirements: 1 to 64; plan cut drops those above 16)
WINDOWS = (1, 2, 4, 8, 16, 32, 64)
#: the published CSI range quoted beside the score, no threshold (requirements section 8)
CSI_RANGE = (0.45, 0.7)
#: lags in pixels for the error correlation used to judge the block size
LAGS = (1, 2, 4, 8, 16, 32, 64)
#: a product's flooded area summed here against the figure the dashboard API states for it
AREA_TOLERANCE = 0.02
#: a product is scored when this many valid pixels lie in the box
MIN_VALID = 1000
CACHE_LIMIT = 5 * 1024**3
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
MAP_TOKENS = {"hit": "--c3", "miss": "--report", "false_alarm": "--c1", "water": "--mute",
              "dry": "--rule"}  # fmt: skip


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


def folder_bytes(root: Path) -> int:
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) if root.exists() else 0


def dem_folder() -> Path:
    return cache.root() / "mozambique" / "glo30"


# ---------------------------------------------------------------------------- set-up
def box_window(mosaic: Any) -> tuple[int, int, int, int]:
    """Mosaic columns and rows of every pixel the Chókwè box touches (``box_grid``'s rule)."""
    from flood_lab.page_mozambique import CHOKWE

    west, south, east, north = CHOKWE
    edge = 1e-9
    c0, c1 = math.floor(mosaic.col(west) + edge), math.ceil(mosaic.col(east) - edge)
    r0, r1 = math.floor(mosaic.row(north) + edge), math.ceil(mosaic.row(south) - edge)
    return c0, r0, c1, r1


def setup() -> dict[str, Any]:
    from flood_lab.checks.m2_exposure import read_mask
    from flood_lab.page_mozambique import TILES, Mosaic

    root = jrc_files.folder()
    mosaic = Mosaic(root, TILES)
    spurious = {
        t: jrc_maps.Tiff(root / "Spurious_Depths" / f"{t}_spurious_depth_areas.tif") for t in TILES
    }
    for t, tiff in spurious.items():
        if not tiff.same_grid(mosaic.depth[t][0]):
            raise ValueError(f"{t}: spurious-depth mask not on the depth grid")
    c0, r0, c1, r1 = box_window(mosaic)
    depths, water = mosaic.read(c0, r0, c1, r1)
    spur = read_mask(mosaic, spurious, c0, r0, c1, r1)
    grid = ex.Grid(west=mosaic.left + c0 * mosaic.dx, north=mosaic.top - r0 * mosaic.dy,
                   dx=mosaic.dx, dy=mosaic.dy, height=r1 - r0, width=c1 - c0, cell=1)  # fmt: skip
    tiles = [t for t in TILES if mosaic.depth[t][0].window(_bounds(grid)) is not None]
    return {"mosaic": mosaic, "grid": grid, "window": (c0, r0, c1, r1), "depths": depths,
            "water": water, "spurious": spur, "jrc_root": root, "tiles": tiles}  # fmt: skip


def _bounds(grid: ex.Grid) -> tuple[float, float, float, float]:
    return (grid.west, grid.north - grid.height * grid.dy, grid.west + grid.width * grid.dx,
            grid.north)  # fmt: skip


def fetch(live: bool) -> tuple[dict[str, Any], dict[str, Any], list[ems.Product]]:
    """The activation and every delivered product of AOIs 01 and 06; GLO-30 tiles of the box."""
    from flood_lab.page_mozambique import CHOKWE

    root = ems.folder()
    result, sidecar = ems.activation(root, live=live)
    found = ems.products(result, AOIS)
    for p in found:
        if p.delivered:
            net.fetch(p.url, p.path(root), live=live, timeout=600)
    for name in tf.tiles_for(CHOKWE):
        net.fetch(tf.TILE_URL.format(name=name), dem_folder() / f"{name}.tif", live=live,
                  timeout=600)  # fmt: skip
    return result, sidecar, found


# ---------------------------------------------------------------------------- one truth source
def stated_area_ha(result: dict[str, Any], product_id: int) -> float | None:
    """The flooded area the dashboard API states for a product ("Flooded area", hectares)."""
    for aoi in result["aois"]:
        for p in aoi["products"]:
            if int(p["id"]) == product_id:
                stats = (p.get("stats") or {}).get("Flooded area") or {}
                for entry in stats.values():
                    if entry.get("unit") == "ha" and entry.get("affected") not in (None, "NA"):
                        return float(entry["affected"])
    return None


def geodesic_ha(geometry: Any) -> float:
    from pyproj import Geod

    if geometry.is_empty:
        return 0.0
    area, _ = Geod(ellps="WGS84").geometry_area_perimeter(geometry)
    return abs(area) / 1e4


def truth_on_grid(layers: ems.Layers, grid: ex.Grid, water: np.ndarray, terrain: np.ndarray
                  ) -> dict[str, np.ndarray]:  # fmt: skip
    """Valid pixels, truth and the exclusion classes of one product (module docstring, step 3)."""
    import shapely

    mapped = shapely.intersection(layers.aoi, layers.post_footprint)
    analysed = shapely.difference(mapped, layers.not_analysed)
    k = SUPERSAMPLE
    share_mapped = ems.shares(mapped, grid, k)
    share_analysed = ems.shares(analysed, grid, k)
    truth_share = ems.shares(layers.observed, grid, k)
    modelled_share = ems.shares(layers.modelled, grid, k)
    whole = share_analysed >= 1.0
    has_terrain = np.isfinite(terrain)
    valid = whole & ~water & has_terrain
    truth = (truth_share >= TRUTH_SHARE) & valid
    return {
        "valid": valid,
        "truth": truth,
        "mapped_any": share_mapped > 0,
        "not_analysed": (share_mapped > 0) & (share_analysed < share_mapped),
        "partial": (share_analysed > 0) & ~whole,
        "whole": whole,
        "water_excluded": whole & water,
        "no_terrain": whole & ~water & ~has_terrain,
        "modelled_only": (modelled_share >= TRUTH_SHARE) & valid & ~truth,
        "modelled_or_observed": ((modelled_share >= TRUTH_SHARE) & valid) | truth,
    }


def error_correlation(model: np.ndarray, truth: np.ndarray, valid: np.ndarray) -> dict[str, float]:
    """Correlation of the error indicator (model differs from truth) between valid pixels
    ``lag`` apart along rows and columns, averaged over both directions."""
    err = (model != truth).astype(float)
    out = {}
    for lag in LAGS:
        values = []
        for a, b, va, vb in (
            (err[:, :-lag], err[:, lag:], valid[:, :-lag], valid[:, lag:]),
            (err[:-lag], err[lag:], valid[:-lag], valid[lag:]),
        ):
            both = va & vb
            if both.sum() > 2:
                x, y = a[both], b[both]
                if x.std() > 0 and y.std() > 0:
                    values.append(float(np.corrcoef(x, y)[0, 1]))
        out[str(lag)] = float(np.mean(values)) if values else float("nan")
    return out


def jrc_models(depths: np.ndarray, spurious: np.ndarray) -> dict[tuple[int, str], np.ndarray]:
    out = {}
    for k, p in enumerate(PERIODS):
        wet = np.isfinite(depths[k]) & (np.nan_to_num(depths[k]) > 0)
        out[(p, "all_depths")] = wet
        out[(p, "spurious_masked")] = wet & ~spurious
    return out


def score_product(truth: dict[str, np.ndarray], models: dict[tuple[int, str], np.ndarray],
                  hand: np.ndarray, block: int = BLOCK) -> dict[str, Any]:  # fmt: skip
    """Every JRC map and the terrain fill on one truth source, with the paired bootstrap."""
    valid, observed = truth["valid"], truth["truth"]
    boot = sc.Bootstrap(block=block, resamples=RESAMPLES, seed=SEED, valid=valid)
    rows = {}
    raw = {}
    for (period, variant), model in models.items():
        result = boot.score(model, observed)
        raw[(period, variant)] = result
        rows[f"{variant}/{period}"] = sc.public(result)
    target = int(observed.sum())
    level, achieved = tf.level_for_area(hand, valid, target)
    fill = tf.flooded(hand, level)
    fill_result = boot.score(fill, observed)
    best = {}
    for variant in sorted({v for _, v in models}, key=VARIANTS.index):
        period = max(PERIODS, key=lambda p: (raw[(p, variant)]["scores"]["csi"], -p))
        best[variant] = {
            "period": period,
            "csi": raw[(period, variant)]["scores"]["csi"],
            "paired_against_terrain_fill": boot.paired(raw[(period, variant)], fill_result),
        }
    return {
        "blocks": boot.blocks,
        "rows": rows,
        "terrain_fill": {
            **sc.public(fill_result),
            "level_m": level,
            "flooded_pixels": achieved,
            "target_pixels": target,
        },  # fmt: skip
        "best": best,
        "_fill": fill,
        "_boot": boot,
    }


def fss_rows(boot: sc.Bootstrap, models: dict[str, np.ndarray], observed: np.ndarray
             ) -> dict[str, Any]:  # fmt: skip
    base = float(observed[boot.valid].mean())
    out: dict[str, Any] = {"base_rate": base, "threshold": sc.skilful_threshold(base),
                           "models": {}}  # fmt: skip
    for name, model in models.items():
        values = {str(n): boot.fss(model, observed, n) for n in WINDOWS}
        out["models"][name] = {
            "by_window": values,
            "skilful_window": sc.skilful_window(
                WINDOWS, [values[str(n)]["fss"] for n in WINDOWS], base
            ),  # fmt: skip
        }
    return out


# ---------------------------------------------------------------------------- figures
def _palette(names: list[str]) -> list[tuple[int, int, int, int]]:
    from flood_lab.page_mozambique import TOKENS, rgb, token_colours

    tokens = token_colours(TOKENS.read_text(encoding="utf-8"), [MAP_TOKENS[n] for n in names])
    return [(0, 0, 0, 0), *[(*rgb(tokens[MAP_TOKENS[n]]), 255) for n in names]]


def _crop(valid_any: np.ndarray, pad: int = 10) -> tuple[slice, slice]:
    rows, cols = np.nonzero(valid_any)
    r0, r1 = max(0, rows.min() - pad), min(valid_any.shape[0], rows.max() + pad + 1)
    c0, c1 = max(0, cols.min() - pad), min(valid_any.shape[1], cols.max() + pad + 1)
    return slice(r0, r1), slice(c0, c1)


def write_png(path: Path, index: np.ndarray, names: list[str]) -> dict[str, Any]:
    from flood_lab.page_mozambique import png_indexed

    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".tmp")
    part.write_bytes(png_indexed(index, _palette(names)))
    os.replace(part, path)
    return {"path": _relative(path), "sha256": net.sha256(path), "bytes": path.stat().st_size,
            "pixels": list(index.shape)}  # fmt: skip


def outcome_map(model: np.ndarray, truth: dict[str, np.ndarray], water: np.ndarray,
                crop: tuple[slice, slice]) -> np.ndarray:  # fmt: skip
    """0 outside the scored pixels, 1 hit, 2 miss, 3 false alarm, 4 permanent water, 5 dry."""
    valid, observed = truth["valid"], truth["truth"]
    out = np.zeros(valid.shape, np.uint8)
    out[truth["whole"] & water] = 4
    out[valid & ~model & ~observed] = 5
    out[valid & model & observed] = 1
    out[valid & ~model & observed] = 2
    out[valid & model & ~observed] = 3
    return out[crop]


def mask_map(truth: dict[str, np.ndarray], crop: tuple[slice, slice]) -> np.ndarray:
    """0 outside the mapped area, 1 scored (valid), 2 permanent water, 3 not analysed or edge."""
    out = np.zeros(truth["valid"].shape, np.uint8)
    out[truth["partial"] | truth["not_analysed"] | truth["no_terrain"]] = 3
    out[truth["water_excluded"]] = 2
    out[truth["valid"]] = 1
    return out[crop]


def csi_svg(rows: dict[str, Any], fill: dict[str, Any], title: str) -> str:
    """CSI against return period, with intervals (one line when the spurious-depth mask changes
    nothing, else one per variant); the terrain fill as a dashed line and its interval. Colours
    from site/shared/tokens.css (--c3, --report, --mute, --ink-2, --rule)."""
    from flood_lab.page_mozambique import TOKENS, token_colours

    names = ["--c3", "--report", "--mute", "--ink", "--ink-2", "--rule", "--surface"]
    t = token_colours(TOKENS.read_text(encoding="utf-8"), names)
    w, h, left, right, top, bottom = 640, 360, 56, 150, 36, 48
    pw, ph = w - left - right, h - top - bottom
    highs = [r["intervals"]["csi"]["high"] or 0 for r in rows.values()]
    ymax = min(1.0, math.ceil((max(highs + [fill["intervals"]["csi"]["high"] or 0]) + 0.05) * 10)
               / 10)  # fmt: skip

    def x(i: int, offset: float = 0.0) -> float:
        return left + (i + 0.5 + offset) * pw / len(PERIODS)

    def y(v: float) -> float:
        return top + ph * (1 - v / ymax)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" '
             f'height="{h}" font-family="Inter, Helvetica, Arial, sans-serif" font-size="12">',
             f'<rect width="{w}" height="{h}" fill="{t["--surface"]}"/>',
             f'<text x="{left}" y="20" fill="{t["--ink"]}" font-size="13">'
             f"{title}</text>"]  # fmt: skip
    for k in range(int(round(ymax * 10)) + 1):
        v = k / 10
        parts.append(f'<line x1="{left}" x2="{left + pw}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
                     f'stroke="{t["--rule"]}" stroke-width="1"/>')  # fmt: skip
        parts.append(f'<text x="{left - 8}" y="{y(v) + 4:.1f}" text-anchor="end" '
                     f'fill="{t["--ink-2"]}">{v:.1f}</text>')  # fmt: skip
    f = fill["intervals"]["csi"]
    parts.append(f'<rect x="{left}" width="{pw}" y="{y(f["high"]):.1f}" '
                 f'height="{y(f["low"]) - y(f["high"]):.1f}" fill="{t["--mute"]}" '
                 f'fill-opacity="0.15"/>')  # fmt: skip
    yf = y(fill["scores"]["csi"])
    parts.append(f'<line x1="{left}" x2="{left + pw}" y1="{yf:.1f}" y2="{yf:.1f}" '
                 f'stroke="{t["--mute"]}" stroke-width="2" stroke-dasharray="6 4"/>')  # fmt: skip
    parts.append(f'<text x="{left + pw + 8}" y="{yf + 4:.1f}" fill="{t["--ink-2"]}">'
                 f'terrain fill</text>')  # fmt: skip
    same = all(rows[f"all_depths/{p}"]["counts"] == rows[f"spurious_masked/{p}"]["counts"]
               for p in PERIODS)  # fmt: skip
    series = [("all_depths", t["--c3"], 0.0, "JRC map" if same else "JRC, all depths")]
    if not same:
        series = [("all_depths", t["--c3"], -0.12, "JRC, all depths"),
                  ("spurious_masked", t["--report"], 0.12, "JRC, spurious masked")]  # fmt: skip
    for variant, colour, offset, label in series:
        pts = []
        for i, p in enumerate(PERIODS):
            r = rows[f"{variant}/{p}"]
            ci = r["intervals"]["csi"]
            cx, cy = x(i, offset), y(r["scores"]["csi"])
            pts.append((cx, cy))
            parts.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{y(ci["high"]):.1f}" '
                         f'y2="{y(ci["low"]):.1f}" stroke="{colour}" '
                         'stroke-width="2"/>')  # fmt: skip
        path = " ".join(f"{'M' if i == 0 else 'L'}{a:.1f},{b:.1f}" for i, (a, b) in enumerate(pts))
        parts.append(f'<path d="{path}" fill="none" stroke="{colour}" stroke-width="2"/>')
        for cx, cy in pts:
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="{colour}" '
                         f'stroke="{t["--surface"]}" stroke-width="2"/>')  # fmt: skip
        parts.append(f'<text x="{left + pw + 8}" y="{pts[-1][1] + 4:.1f}" '
                     f'fill="{t["--ink"]}">{label}</text>')  # fmt: skip
    for i, p in enumerate(PERIODS):
        parts.append(f'<text x="{x(i):.1f}" y="{top + ph + 18}" text-anchor="middle" '
                     f'fill="{t["--ink-2"]}">{p}</text>')  # fmt: skip
    parts.append(f'<text x="{left + pw / 2:.1f}" y="{h - 10}" text-anchor="middle" '
                 f'fill="{t["--ink-2"]}">JRC return period (years)</text>')  # fmt: skip
    parts.append(f'<text x="14" y="{top + ph / 2:.1f}" fill="{t["--ink-2"]}" '
                 f'transform="rotate(-90 14 {top + ph / 2:.1f})" text-anchor="middle">CSI, 95% '
                 f'interval</text>')  # fmt: skip
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------------------- the record
def run_tests() -> dict[str, Any]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(  # noqa: S603  a fixed command
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(TESTS)],
        capture_output=True, text=True, cwd=paths.ROOT, env=env, check=False,
    )  # fmt: skip
    tail = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    summary = tail[-1] if tail else done.stdout[-200:]
    counts = {w: int(n) for n, w in re.findall(r"(\d+) (passed|failed|error)", summary)}
    return {"returncode": done.returncode, "summary": summary, "passed": counts.get("passed", 0),
            "failed": counts.get("failed", 0) + counts.get("error", 0)}  # fmt: skip


def product_entry(p: ems.Product, root: Path) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": p.id, "aoi": p.aoi, "aoi_name": p.aoi_name, "type": p.kind,
        "monitoring": p.monitoring, "version": p.version, "status": p.status,
        "reason": p.reason, "label": p.label, "url": p.url,
        "images": [dict(i) for i in p.images],
    }  # fmt: skip
    if p.delivered and net.held(p.path(root)):
        held = net.held(p.path(root)) or {}
        entry.update({"sha256": held["sha256"], "bytes": held["bytes"],
                      "retrieved_at": held["retrieved_at"]})  # fmt: skip
    return entry


def build(args: argparse.Namespace) -> Record:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    not_obtained: list[dict[str, str]] = []
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []
    figures: list[str] = []

    # tests ------------------------------------------------------------------------------------
    tests = run_tests()
    numbers["synthetic_tests"] = tests
    checks.append(Check(
        "synthetic_tests", "the scoring toolkit's synthetic tests with answers worked by hand "
        "pass (tests/flood/test_m3_scoring.py: contingency scores, masks, block and paired "
        "bootstrap, fractions skill score); counted: tests failed, with pytest's exit code 0",
        tests["returncode"] == 0 and tests["failed"] == 0 and tests["passed"] > 0,
        value=tests["failed"], threshold=0, unit="tests failed", note=tests["summary"],
    ))  # fmt: skip

    # products ---------------------------------------------------------------------------------
    ctx = setup()
    grid: ex.Grid = ctx["grid"]
    result, act_sidecar, found = fetch(live=False)
    root = ems.folder()
    inputs.append(_input(root / f"activation_{ems.CODE}.json", ems.ACTIVATION_URL))
    numbers["activation"] = {
        k: result.get(k)
        for k in ("code", "name", "eventTime", "activationTime", "gdacsId", "closed")
    }
    numbers["activation"]["retrieved_at"] = act_sidecar["retrieved_at"]
    numbers["products"] = [product_entry(p, root) for p in found]
    for p in found:
        if p.delivered:
            inputs.append(_input(p.path(root), p.url))
        else:
            not_obtained.append(
                {
                    "what": f"product {p.label}",
                    "why": f"not delivered (status {p.status}): {p.reason}",
                }
            )
    dem_paths = [dem_folder() / f"{n}.tif" for n in tf.tiles_for(_box())]
    for path in dem_paths:
        inputs.append(_input(path, tf.TILE_URL.format(name=path.stem)))
    for t in ctx["tiles"]:
        for p in PERIODS:
            name = jrc_maps.depth_name(t, p)
            inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))
        for folder_name, suffix in (("Permanent_WaterBodies", "permanent_water"),
                                    ("Spurious_Depths", "spurious_depth_areas")):  # fmt: skip
            name = f"{folder_name}/{t}_{suffix}.tif"
            inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))

    import shapely

    box = shapely.box(*_box())
    aoi_box = {}
    for number in AOIS:
        extent = ems.aoi_extent(result, number)
        aoi_box[str(number)] = {
            "aoi_area_deg2": extent.area,
            "share_of_box": extent.intersection(box).area / box.area,
            "share_of_aoi_in_box": extent.intersection(box).area / extent.area,
        }
    numbers["aoi_against_box"] = aoi_box

    # grid and terrain -------------------------------------------------------------------------
    terrain = tf.on_grid(dem_paths, grid)
    water, spurious, depths = ctx["water"], ctx["spurious"], ctx["depths"]
    numbers["grid"] = {"west": grid.west, "north": grid.north, "dx": grid.dx, "dy": grid.dy,
                       "pixels": [grid.height, grid.width], "mosaic_window": ctx["window"],
                       "jrc_tiles": ctx["tiles"]}  # fmt: skip
    numbers["box_pixels"] = {
        "permanent_water": int(water.sum()), "spurious": int(spurious.sum()),
        "terrain_missing": int((~np.isfinite(terrain)).sum()),
        "jrc_zero_depths": {str(p): int((depths[k] == 0).sum()) for k, p in enumerate(PERIODS)},
        "jrc_wet": {str(p): int(np.isfinite(depths[k]).sum()) for k, p in enumerate(PERIODS)},
    }  # fmt: skip
    from flood_lab.page_mozambique import EARTH_RADIUS_KM, _row_areas

    sampling = tf.pixel_metres(grid, EARTH_RADIUS_KM)
    hand = tf.height_above_river(terrain, water, sampling)
    row_km2 = _row_areas(ctx["mosaic"], ctx["window"][1], ctx["window"][3])[:, None]
    numbers["terrain"] = {"pixel_metres_ns_ew": list(sampling),
                          "min_m": float(np.nanmin(terrain)), "max_m": float(np.nanmax(terrain)),
                          "river_cells": int(water.sum())}  # fmt: skip
    aligned = all(
        abs(v - round(v)) < 1e-6
        for v in ((grid.west - ctx["mosaic"].left) / grid.dx, (ctx["mosaic"].top - grid.north)
                  / grid.dy)
    ) and depths.shape[1:] == water.shape == spurious.shape == terrain.shape  # fmt: skip
    checks.append(Check(
        "grid_alignment", "the box grid starts on a whole JRC pixel and the JRC depths, permanent "
        "water, spurious-depth mask, terrain and every truth raster share its shape (1 = holds)",
        aligned, value=int(aligned), threshold=1, unit="",
        note=f"{grid.height} x {grid.width} pixels of {grid.dx * 3600:.4f} arc-seconds",
    ))  # fmt: skip

    # score each product -----------------------------------------------------------------------
    models = jrc_models(depths, spurious)
    per: dict[str, Any] = {}
    masks: dict[str, Any] = {}
    areas: dict[str, Any] = {}
    kept: dict[int, Any] = {}
    for p in found:
        if not (p.delivered and net.held(p.path(root))):
            continue
        layers = ems.read(p.path(root))
        truth = truth_on_grid(layers, grid, water, terrain)
        valid = truth["valid"]
        stated = stated_area_ha(result, p.id)
        summed = geodesic_ha(shapely.union(layers.observed, layers.modelled))
        areas[str(p.id)] = {"stated_ha": stated, "observed_or_modelled_ha": summed,
                            "observed_ha": geodesic_ha(layers.observed),
                            "modelled_ha": geodesic_ha(layers.modelled),
                            "relative_difference": None if not stated else
                            abs(summed - stated) / stated}  # fmt: skip
        masks[str(p.id)] = {
            "label": p.label,
            "valid_pixels": int(valid.sum()),
            "valid_km2": float((valid * row_km2).sum()),
            "observed_flooded_pixels": int(truth["truth"].sum()),
            "observed_flooded_km2": float((truth["truth"] * row_km2).sum()),
            "excluded_permanent_water": int(truth["water_excluded"].sum()),
            "excluded_partly_mapped_edge": int(truth["partial"].sum()),
            "excluded_not_analysed": int(truth["not_analysed"].sum()),
            "excluded_no_terrain": int(truth["no_terrain"].sum()),
            "service_modelled_not_observed": int(truth["modelled_only"].sum()),
            "observed_features": layers.observed_features,
            "observed_attributes": layers.observed_attributes,
            "post_event_sources": [s for s in layers.sources
                                   if s.get("eventphase") == "Post-event"],
            "depth_layer": ems.describe_depth(p.path(root), layers.depth_member),
            "layers_in_zip": sorted({n.rsplit("_v", 1)[0].split("_")[-1] for n in layers.members
                                     if n.endswith(".json")}),
        }  # fmt: skip
        if valid.sum() < MIN_VALID:
            masks[str(p.id)]["scored"] = False
            notes.append(f"Product {p.label}: {int(valid.sum())} valid pixels in the box, under "
                         f"{MIN_VALID}; not scored.")  # fmt: skip
            continue
        masks[str(p.id)]["scored"] = True
        out = score_product(truth, models, hand)
        kept[p.id] = (truth, out)
        per[str(p.id)] = {k: v for k, v in out.items() if not k.startswith("_")}
        per[str(p.id)]["label"] = p.label
        per[str(p.id)]["acquired"] = p.first_image
        per[str(p.id)]["sensors"] = sorted({i["sensorName"] for i in p.images})
        del layers
    numbers["masks"] = masks
    numbers["area_against_api"] = areas
    tables["scores"] = per

    delivered_01 = [p for p in found if p.aoi == 1 and p.delivered]
    scored_01 = [p for p in delivered_01 if str(p.id) in per]
    checks.append(Check(
        "products_found", "every delivered product of AOI 01 is held, read and scored on its own "
        "(the delineation 2216 among them); AOI 06 products are read and scored where they reach "
        "the box", PRIMARY in kept and len(scored_01) == len(delivered_01),
        value=len(scored_01), threshold=len(delivered_01), unit="AOI 01 products",
    ))  # fmt: skip
    worst = max((a["relative_difference"] for a in areas.values()
                 if a["relative_difference"] is not None), default=None)  # fmt: skip
    checks.append(Check(
        "products_read_correctly", "each product's flood polygons (observed and the service's "
        "modelled ones, as a union), summed on the ellipsoid over the whole AOI, match the "
        "flooded area the dashboard API states for that product within 2% (products with a "
        "stated area)", None if worst is None else worst <= AREA_TOLERANCE,
        value={k: round(v["relative_difference"], 5) for k, v in areas.items()
               if v["relative_difference"] is not None},
        threshold={k: AREA_TOLERANCE for k, v in areas.items()
                   if v["relative_difference"] is not None},
        unit="relative difference",
    ))  # fmt: skip

    # the headline product ---------------------------------------------------------------------
    outputs: dict[str, Any] = {}
    if PRIMARY in kept:
        truth, out = kept[PRIMARY]
        boot: sc.Bootstrap = out["_boot"]
        best_p = out["best"]["all_depths"]["period"]
        best_model = models[(best_p, "all_depths")]
        numbers["error_correlation"] = error_correlation(best_model, truth["truth"], truth["valid"])
        sens = {}
        for block in BLOCK_SENSITIVITY:
            b = sc.Bootstrap(block=block, resamples=RESAMPLES, seed=SEED, valid=truth["valid"])
            r = b.score(best_model, truth["truth"])["intervals"]["csi"]
            sens[str(block)] = {"blocks": b.blocks, **r}
        numbers["block_sensitivity"] = {"period": best_p, "variant": "all_depths", **sens}
        modelled_truth = truth["modelled_or_observed"]
        alt = {"truth": modelled_truth, "valid": truth["valid"]}
        alt_models = {(p, "all_depths"): models[(p, "all_depths")] for p in PERIODS}
        alt_out = score_product(alt, alt_models, hand)
        tables["sensitivity_modelled_2216"] = {
            "what": "2216 scored against the service's modelled flood joined to the observed "
            "one; not an observed source, so not a truth source: sensitivity only",
            "rows": alt_out["rows"], "terrain_fill": alt_out["terrain_fill"],
            "best": alt_out["best"]["all_depths"],
            "flooded_pixels": int(modelled_truth.sum()),
        }  # fmt: skip
        del alt_out
        tables["fss"] = {
            str(pid): fss_rows(o["_boot"], {f"jrc_{o_best}": models[(o_best, "all_depths")],
                                            "terrain_fill": o["_fill"]}, t["truth"])
            for pid, (t, o) in kept.items()
            for o_best in [o["best"]["all_depths"]["period"]]
        }  # fmt: skip
        FIGURES.mkdir(parents=True, exist_ok=True)
        crop = _crop(truth["mapped_any"])
        outputs["outcome_map"] = write_png(
            FIGURES / "m3_outcomes_2216.png",
            outcome_map(best_model, truth, water, crop),
            ["hit", "miss", "false_alarm", "water", "dry"],
        )
        outputs["mask_map"] = write_png(
            FIGURES / "m3_mask_2216.png", mask_map(truth, crop), ["hit", "water", "miss"]
        )
        from lab_common.io import write_text_atomic

        svg_path = FIGURES / "m3_csi_by_period_2216.svg"
        write_text_atomic(svg_path, csi_svg(per[str(PRIMARY)]["rows"],
                                            per[str(PRIMARY)]["terrain_fill"],
                                            "CSI against EMSR857 delineation 2216 (18 Jan 2026), "
                                            "Chókwè box"))  # fmt: skip
        outputs["csi_plot"] = {"path": _relative(svg_path), "sha256": net.sha256(svg_path),
                               "bytes": svg_path.stat().st_size}  # fmt: skip
        r0 = ctx["window"][1]
        c0 = ctx["window"][0]
        numbers["figure_crop"] = {
            "rows": [crop[0].start, crop[0].stop], "cols": [crop[1].start, crop[1].stop],
            "bounds": [ctx["mosaic"].left + (c0 + crop[1].start) * grid.dx,
                       ctx["mosaic"].top - (r0 + crop[0].stop) * grid.dy,
                       ctx["mosaic"].left + (c0 + crop[1].stop) * grid.dx,
                       ctx["mosaic"].top - (r0 + crop[0].start) * grid.dy],
        }  # fmt: skip
        figures = [outputs[k]["path"] for k in ("csi_plot", "outcome_map", "mask_map")]
        del boot
    checks.append(Check(
        "intervals_computed", "every score of every scored product carries a 95% interval from "
        f"{RESAMPLES} block resamples, and the paired bootstrap against the terrain fill ran "
        "(count of scored rows with both interval ends)",
        all(r["intervals"]["csi"]["low"] is not None for s in per.values()
            for r in s["rows"].values()) and bool(per),
        value=sum(r["intervals"]["csi"]["low"] is not None for s in per.values()
                  for r in s["rows"].values()),
        threshold=len(per) * len(PERIODS) * len(VARIANTS), unit="rows",
    ))  # fmt: skip
    checks.append(Check(
        "masks_published", "the mask of the FR-7 product is published as a figure and every "
        "product's exclusion counts are in the record (1 = holds)",
        "mask_map" in outputs and bool(masks), value=int("mask_map" in outputs and bool(masks)),
        threshold=1,
    ))  # fmt: skip
    fss_done = PRIMARY in kept and all(str(n) in v["by_window"] for v in
                                       tables["fss"][str(PRIMARY)]["models"].values()
                                       for n in WINDOWS)  # fmt: skip
    checks.append(Check(
        "fss_windows", "fractions skill score computed at windows of 1 to 64 pixels for the "
        "best JRC map and the terrain fill against 2216 (1 = holds)", fss_done,
        value=int(fss_done), threshold=1,
    ))  # fmt: skip

    # score table ------------------------------------------------------------------------------
    rows = table_rows(per)
    outputs.update(write_table(rows, args.table_dir))
    numbers["outputs"] = outputs
    ems_bytes = folder_bytes(root)
    dem_bytes = folder_bytes(dem_folder())
    numbers["cache_bytes"] = {"ems": ems_bytes, "glo30": dem_bytes, "total": ems_bytes + dem_bytes}
    checks.append(Check(
        "cache_limit", "the cache M3 adds (EMS products and GLO-30 tiles) stays under 5 GiB",
        ems_bytes + dem_bytes < CACHE_LIMIT, value=ems_bytes + dem_bytes,
        threshold=CACHE_LIMIT, unit="bytes",
    ))  # fmt: skip
    numbers["peak_rss_mb"] = peak_rss_mb()
    checks.append(Check(
        "memory_limit", "peak memory of the run stays under 8 GiB", numbers["peak_rss_mb"] < 8192,
        value=numbers["peak_rss_mb"], threshold=8192, unit="MB",
    ))  # fmt: skip

    parameters = [
        Parameter("truth_primary", PRIMARY, "S", "requirements FR-7; M0 inventory section 4"),
        Parameter("truth_layer", "observedEventA only; modelledEventA never truth", "I",
                  "the zip's own det_method: 'Semi-automatic extraction' against 'Modelling'"),
        Parameter("valid_rule", "whole pixel inside AOI and post-event footprint, outside 'Not "
                  "Analysed', not JRC permanent water, terrain held", "I",
                  "requirements section 8 rule 4 (masking); whole-pixel rule a choice of M3"),
        Parameter("truth_share", TRUTH_SHARE, "I", "majority of the pixel's sub-pixels"),
        Parameter("supersample", SUPERSAMPLE, "I", "3 x 3 sub-pixels of 1 arc-second, the "
                  "GLO-30 spacing"),
        Parameter("jrc_flooded", "a depth held (finite, over 0 m)", "S",
                  "M1 statement: the publisher's depth files"),
        Parameter("return_periods", list(PERIODS), "S", "requirements FR-2, FR-7"),
        Parameter("resamples", RESAMPLES, "S", "requirements section 8 rule 6"),
        Parameter("interval", "95%, percentile", "S", "requirements section 8 rule 6 (95%); "
                  "percentile method I"),
        Parameter("block_pixels", BLOCK, "I", "about 2.7 x 2.9 km; chosen against the error "
                  "correlation in numbers.error_correlation and checked in "
                  "numbers.block_sensitivity"),
        Parameter("seed", SEED, "I", "any fixed seed; repeatable resamples"),
        Parameter("river_cells", "JRC permanent water pixels in the box", "I",
                  "the publisher's mask; holds the Limpopo, Changane and the Chókwè canals"),
        Parameter("nearest_rule", "straight line in metres on the pixel grid", "I",
                  "scipy distance transform; along-flow distance needs a flow grid (M5)"),
        Parameter("terrain", "GLO-30 as published, averaged to 3 arc-seconds", "S",
                  "requirements FR-7 and plan M3 step 5 (uncorrected)"),
        Parameter("water_level_rule", "lowest level flooding at least the observed valid "
                  "pixels", "S", "requirements FR-7"),
        Parameter("fss_windows", list(WINDOWS), "S", "requirements section 8 rule 5"),
        Parameter("fss_skilful", "FSS >= 0.5 + f0 / 2", "I",
                  "Roberts and Lean (2008), Mon. Wea. Rev. 136, 78-97; not re-read in M3"),
        Parameter("csi_range", list(CSI_RANGE), "S", "requirements section 8, shown with no "
                  "threshold"),
        Parameter("area_tolerance", AREA_TOLERANCE, "I", "reprojection and union of polygons"),
        Parameter("min_valid_pixels", MIN_VALID, "I", "about 8 km²; below it a score is noise"),
    ]  # fmt: skip
    notes += [
        "Scope A score (FR-7): reported with no pass or fail; it is the baseline. CSI is shown "
        f"beside the published range of {CSI_RANGE[0]} to {CSI_RANGE[1]} for global models on "
        "large African rivers, with no threshold.",
        "The best-matching return period is chosen against the same extent it is scored on, "
        "which favours the JRC map (requirements section 8, baseline).",
        "The terrain-fill water level is set from the observed flooded area of the same "
        "product, so its bias is 1 by construction and the comparison favours it on area.",
        "Satellite extents are snapshots at overpass time and miss water under vegetation and "
        "between buildings; 2216 is from 18 Jan 2026 14:55 UTC, two to three days after the "
        "peak of 15 to 16 Jan.",
        "The JRC maps assume no flood protection and cover rivers draining 500 km² or more.",
        "No product zip has a hydrography or reference-water layer; only the JRC permanent-water "
        "mask is excluded. No product marks cloud or radar shadow; 'Not Analysed - No data' "
        "parts are excluded where a product has them.",
        "AOI 01 covers part of the Chókwè box only (numbers.aoi_against_box), not the whole box "
        "as the M0 inventory wrote: the score is for the Limpopo corridor from Macarretane "
        "downstream.",
    ]
    numbers["not_obtained"] = not_obtained
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    return Record(
        id=RECORD_ID, stage="M3", title="Mozambique: JRC flood maps scored against EMSR857 at "
        "Chókwè", inputs=inputs, parameters=parameters, numbers=numbers, tables=tables,
        checks=checks, figures=figures, notes=notes,
    )  # fmt: skip


def _box() -> tuple[float, float, float, float]:
    from flood_lab.page_mozambique import CHOKWE

    return CHOKWE


def table_rows(per: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for pid, s in per.items():
        entries = [(f"jrc_{v}", p, s["rows"][f"{v}/{p}"]) for v in VARIANTS for p in PERIODS]
        entries.append(("terrain_fill", "", s["terrain_fill"]))
        for model, period, r in entries:
            row = {"product": int(pid), "label": s["label"], "acquired": s["acquired"],
                   "model": model, "return_period": period}  # fmt: skip
            row.update(r["counts"])
            for name in sc.SCORES:
                row[name] = _round(r["scores"][name])
                row[f"{name}_low"] = _round(r["intervals"][name]["low"])
                row[f"{name}_high"] = _round(r["intervals"][name]["high"])
            rows.append(row)
    return rows


def _round(x: float | None) -> float | None:
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


def write_table(rows: list[dict[str, Any]], folder: Path) -> dict[str, Any]:
    from lab_common.io import write_json_atomic, write_text_atomic

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    csv_path, json_path = folder / "chokwe_scores.csv", folder / "chokwe_scores.json"
    write_text_atomic(csv_path, buffer.getvalue())
    meta = {"disclaimer": DISCLAIMER, "record": "site/flood/tests/records/m3.json",
            "intervals": f"95%, spatial block bootstrap, {RESAMPLES} resamples, blocks of "
            f"{BLOCK} pixels", "pass_fail": "none (Scope A baseline)"}  # fmt: skip
    write_json_atomic(json_path, {**meta, "rows": rows}, indent=1, sort_keys=True)
    return {p.name: {"path": _relative(p), "sha256": net.sha256(p), "bytes": p.stat().st_size}
            for p in (csv_path, json_path)}  # fmt: skip


# ---------------------------------------------------------------------------- the report
def _ci(r: dict[str, Any], name: str) -> str:
    v, ci = r["scores"][name], r["intervals"][name]
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    if ci["low"] is None:
        return f"{v:.3f}"
    return f"{v:.3f} ({ci['low']:.3f} to {ci['high']:.3f})"


def _product_section(s: dict[str, Any], same: bool, *, heading: str) -> list[str]:
    variants = ("all_depths",) if same else VARIANTS
    lines = [
        f"{heading} {s['label']} ({s['acquired'].replace('T', ' ')} UTC; "
        f"{', '.join(s['sensors'])}; {s['blocks']} blocks)",
        "",
        "Value (95% interval).",
        "",
        "| Model | Return period | CSI | Hit rate | False alarm ratio | Bias |",
        "| --- | ---: | --- | --- | --- | --- |",
    ]
    for v in variants:
        name = "JRC" if same else f"JRC, {v.replace('_', ' ')}"
        for p in PERIODS:
            r = s["rows"][f"{v}/{p}"]
            mark = " **best**" if s["best"][v]["period"] == p else ""
            lines.append(f"| {name} | {p}{mark} | {_ci(r, 'csi')} | {_ci(r, 'hit_rate')} | "
                         f"{_ci(r, 'false_alarm_ratio')} | {_ci(r, 'bias')} |")  # fmt: skip
    f = s["terrain_fill"]
    lines += [
        f"| Terrain fill (level {f['level_m']:.2f} m) | | {_ci(f, 'csi')} | "
        f"{_ci(f, 'hit_rate')} | {_ci(f, 'false_alarm_ratio')} | {_ci(f, 'bias')} |",
        "",
    ]
    for v in variants:
        pb = s["best"][v]["paired_against_terrain_fill"]
        ci = pb["interval"]
        name = "" if same else f" ({v.replace('_', ' ')})"
        lines.append(
            f"- Paired bootstrap, JRC {s['best'][v]['period']} years{name} minus terrain fill: "
            f"CSI difference {pb['csi_difference']:+.3f} (95% interval {ci['low']:+.3f} to "
            f"{ci['high']:+.3f}); JRC higher in {pb['share_a_better']:.1%} of resamples."
        )
    return [*lines, ""]


def report(doc: dict[str, Any]) -> str:
    """The MZ3 report, every number read from the record ``doc``."""
    from flood_lab.records import condition_line

    numbers, tables = doc["numbers"], doc["tables"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    scores = tables.get("scores", {})
    lines = [
        "# MZ3. JRC flood maps scored against EMSR857 at Chókwè (stage M3)",
        "",
        f"Generated by `python -m flood_lab.checks.m3_chokwe_score` from the record "
        f"`site/flood/tests/records/m3.json` (written {doc['created_at']}); every number below "
        f"is read from it. Verdict of the checks: **{verdict}**. The scores themselves carry no "
        f"pass or fail: this is the Scope A baseline (requirements FR-7, section 8).",
        "",
        DISCLAIMER,
        "",
        "## Checks",
        "",
        *[
            f"- {condition_line(c)}"
            + (f". {c['note'].strip()}" if c.get("note") and c["passed"] is not None else "")
            for c in doc["checks"]
        ],
        "",
        "## Truth sources",
        "",
        "Each EMSR857 product is one truth source, scored on its own and never merged.",
        "",
        "| Product | Images (UTC) | Sensors | Version | Valid pixels | Valid km² | Observed "
        "flooded km² | Scored |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    masks = numbers.get("masks", {})
    for p in numbers.get("products", []):
        m = masks.get(str(p["id"]))
        times = ", ".join(i["acquisitionTime"].replace("T", " ") for i in p["images"])
        sensors = ", ".join(sorted({i["sensorName"] for i in p["images"]}))
        if m:
            lines.append(
                f"| {p['label']} | {times} | {sensors} | {p['version']} | "
                f"{m['valid_pixels']:,} | {m['valid_km2']:,.1f} | "
                f"{m['observed_flooded_km2']:,.1f} | {'yes' if m['scored'] else 'no'} |"
            )
        else:
            lines.append(f"| {p['label']} | {times} | {sensors} | {p['version']} | | | | no "
                         f"({p['status']}: {p['reason'] or 'not held'}) |")  # fmt: skip
    best_all = {pid: s["best"]["all_depths"]["period"] for pid, s in scores.items()}
    same = all(
        s["rows"][f"all_depths/{p}"]["counts"] == s["rows"][f"spurious_masked/{p}"]["counts"]
        for s in scores.values() for p in PERIODS
    )  # fmt: skip
    primary = scores.get(str(PRIMARY))
    if primary:
        b = primary["best"]["all_depths"]
        lines += [
            "",
            "## FR-7 score: delineation 2216",
            "",
            f"Best-matching return period by CSI: **{b['period']} years** (CSI {b['csi']:.3f}). "
            f"Published range for global models on large African rivers: {CSI_RANGE[0]} to "
            f"{CSI_RANGE[1]} (no threshold).",
        ]
        if b["period"] == min(PERIODS):
            over = all(primary["rows"][f"all_depths/{p}"]["scores"]["bias"] > 1 for p in PERIODS)
            lines += ["", f"The best match is the shortest return period published "
                      f"({min(PERIODS)} years), the edge of the range"
                      + (": CSI falls as the period rises, and every JRC map floods more than "
                         "2216 shows (bias over 1)." if over else ".")]  # fmt: skip
        if same:
            lines += [
                "",
                "The spurious-depth mask changes no scored pixel (it holds "
                f"{numbers.get('box_pixels', {}).get('spurious', 0):,} pixels in the Chókwè "
                "box), so the masked variant equals the all-depths one and only the latter is "
                "shown here; both are in the record and the score table.",
            ]
        lines += ["", "![CSI against return period](../figures/m3/m3_csi_by_period_2216.svg)",
                  ""]  # fmt: skip
        lines += _product_section(primary, same, heading="###")
    others = [s for pid, s in scores.items() if pid != str(PRIMARY)]
    if others:
        lines += ["## Other EMSR857 products, each scored on its own", ""]
        for s in others:
            lines += _product_section(s, same, heading="###")
    alt = tables.get("sensitivity_modelled_2216")
    if alt:
        f = alt["terrain_fill"]
        lines += ["## Sensitivity: the service's modelled flood (not truth)", "",
                  f"The dashboard's flooded area for each delineation is the union of the observed "
                  f"and the service's modelled polygons (product checks below). Scored against "
                  f"that union for 2216 ({alt['flooded_pixels']:,} flooded valid pixels; not an "
                  f"observed source, so this is not a score), the best JRC return period "
                  f"is {alt['best']['period']} years, CSI {alt['best']['csi']:.3f}; terrain fill "
                  f"CSI {_ci(f, 'csi')}.", "",
                  "| Return period | CSI | Bias |", "| ---: | --- | --- |"]  # fmt: skip
        for p in PERIODS:
            r = alt["rows"][f"all_depths/{p}"]
            lines.append(f"| {p} | {_ci(r, 'csi')} | {_ci(r, 'bias')} |")
        lines.append("")
    fss = tables.get("fss", {})
    if fss:
        lines += ["## Fractions skill score", "",
                  "Skilful when FSS reaches 0.5 + f0/2 (f0: observed flooded share of valid "
                  "pixels). Windows in JRC pixels of about 90 m.", ""]  # fmt: skip
        for pid, f in fss.items():
            label = scores[pid]["label"]
            lines += [f"**{label}**: f0 {f['base_rate']:.3f}, skilful from FSS "
                      f"{f['threshold']:.3f}.", "",
                      "| Model | " + " | ".join(f"{n} px" for n in WINDOWS) + " | Skilful from |",
                      "| --- | " + " | ".join("---:" for _ in WINDOWS) + " | ---: |"]  # fmt: skip
            for name, m in f["models"].items():
                cells = [f"{m['by_window'][str(n)]['fss']:.3f}" for n in WINDOWS]
                w = m["skilful_window"]
                lines.append(f"| {name.replace('_', ' ')} | " + " | ".join(cells)
                             + f" | {w if w is not None else 'none'} |")  # fmt: skip
            lines.append("")
    if "outcome_map" in numbers.get("outputs", {}):
        b = numbers["figure_crop"]["bounds"]
        lines += [
            "## Maps",
            "",
            f"Hits, misses and false alarms of the JRC map at "
            f"{best_all.get(str(PRIMARY))} years (all depths) against 2216; dark blue hit, "
            "orange miss (observed, not mapped), light blue false alarm (mapped, not observed), "
            "grey permanent water (excluded), pale grey dry in both; transparent outside the "
            f"scored area. Extent {b[0]:.4f} to {b[2]:.4f} E, {b[1]:.4f} to {b[3]:.4f} "
            "(north up, one PNG pixel per JRC pixel).",
            "",
            "![Hits, misses and false alarms](../figures/m3/m3_outcomes_2216.png)",
            "",
            "Mask of 2216: dark blue scored, grey permanent water, orange left out (partly "
            "mapped edge pixels, not analysed, or no terrain).",
            "",
            "![Mask](../figures/m3/m3_mask_2216.png)",
            "",
        ]
    lines += ["## Masks and exclusions (pixels)", "",
              "| Product | Valid | Permanent water | Partly mapped edge | Not analysed | No "
              "terrain | Service-modelled, not observed |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]  # fmt: skip
    for m in masks.values():
        lines.append(f"| {m['label']} | {m['valid_pixels']:,} | "
                     f"{m['excluded_permanent_water']:,} | {m['excluded_partly_mapped_edge']:,} "
                     f"| {m['excluded_not_analysed']:,} | {m['excluded_no_terrain']:,} | "
                     f"{m['service_modelled_not_observed']:,} |")  # fmt: skip
    corr = numbers.get("error_correlation")
    if corr:
        sens = numbers["block_sensitivity"]
        lines += [
            "",
            "## Block size",
            "",
            "Correlation of the error indicator (JRC best map differs from 2216) between "
            "valid pixels a lag apart: "
            + ", ".join(f"{k} px {v:.2f}" for k, v in corr.items())
            + ".",
            "",
            f"CSI interval of the best map ({sens['period']} years) by block size:",
            "",
            "| Block (px) | Blocks | CSI low | CSI high |",
            "| ---: | ---: | ---: | ---: |",
        ]
        for k in map(str, BLOCK_SENSITIVITY):
            s = sens[k]
            lines.append(f"| {k} | {s['blocks']} | {s['low']:.3f} | {s['high']:.3f} |")
    lines += ["", "## Product checks", ""]
    for pid, a in numbers.get("area_against_api", {}).items():
        stated = "not stated" if a["stated_ha"] is None else f"{a['stated_ha']:,.1f} ha"
        lines.append(f"- {pid}: observed polygons {a['observed_ha']:,.1f} ha, the service's "
                     f"modelled polygons {a['modelled_ha']:,.1f} ha, their union "
                     f"{a['observed_or_modelled_ha']:,.1f} ha; the dashboard API states "
                     f"{stated}.")  # fmt: skip
    aoi = numbers.get("aoi_against_box", {})
    for k, v in aoi.items():
        lines.append(
            f"- AOI {int(k):02d} (dashboard extent): {v['share_of_box']:.1%} of the "
            f"Chókwè box; {v['share_of_aoi_in_box']:.1%} of the AOI lies in the box."
        )
    depth = masks.get(str(PRIMARY), {}).get("depth_layer", {})
    if depth:
        lines.append(f"- 2216 flood-depth raster `{depth['member']}`: {depth['dtype']}, "
                     f"{depth['shape'][0]} x {depth['shape'][1]} pixels, {depth['crs']}, values "
                     f"{depth['min']} to {depth['max']} ({depth['units'] or 'no unit stated'}); "
                     "not used for the extent score.")  # fmt: skip
    cache_b = numbers.get("cache_bytes", {})
    lines += ["", "## Volumes", "",
              f"- Cache added: EMS {cache_b.get('ems', 0) / 1e6:,.1f} MB, GLO-30 "
              f"{cache_b.get('glo30', 0) / 1e6:,.1f} MB; peak memory {numbers.get('peak_rss_mb')} "
              f"MB; run time {numbers.get('seconds')} s."]  # fmt: skip
    out = numbers.get("outputs", {})
    if out:
        lines += ["", "## Outputs", ""]
        lines += [f"- `{v['path']}` ({v['bytes']:,} bytes, sha256 {v['sha256'][:12]}…)"
                  for v in out.values()]  # fmt: skip
    lines += ["", "## Not obtained", ""]
    lines += [f"- {x['what']}: {x['why']}" for x in numbers.get("not_obtained", [])] or ["- none"]
    lines += ["", "## Notes", "", *[f"- {n}" for n in doc["notes"][1:]], ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="download what is not held")
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    parser.add_argument("--table-dir", type=Path, default=TABLE_DIR)
    args = parser.parse_args(argv)
    if args.fetch:
        fetch(live=True)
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
