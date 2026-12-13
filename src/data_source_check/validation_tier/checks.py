"""The validation-tier checks of the source values (plan-validation-tier.md §3 and §4).

Every check is a pure function of arrays or frames that returns a ``Result``: its kind (an
*invariant* must flag nothing; a *screen* lists what deserves a look and has no pass mark; a
*comparison* gives numbers beside outside evidence), its rule, its threshold with its tag
([S] taken from a cited source, [P] a placeholder chosen by us), how many items it examined, how
many it flagged, and the flagged items with the values behind each flag, largest first. Nothing
here reads a file or decides whether a source is fit for a use: that judgement is Yuri's.

Thresholds are module constants, written down before the first run (12 December 2026). A change
is a new version of the check, with its reason (plan §3).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

#: flagged items kept in a record, largest first; the count is always the full count
KEEP = 100
MAD_SCALE = 1.4826  # the MAD of a normal sample times this estimates its standard deviation
EARTH_RADIUS_KM = 6371.0088  # IUGG mean Earth radius, for great-circle distances

# --- [S] WMO, Records of Weather and Climate Extremes, table as of 31 July 2025
# (docs/validation/references/wmo-extremes-2025/): world records
WMO_HIGHEST_C = 56.7  # Furnace Creek, 10 July 1913
WMO_LOWEST_C = -89.2  # Vostok, 21 July 1983
WMO_RAIN_24H_MM = 1825.0  # greatest 24-hr rainfall, Foc-Foc, La Réunion, 7-8 January 1966
WMO_RAIN_60MIN_MM = 305.0  # greatest 60-min rainfall, Holt, Missouri, 22 June 1947
WMO_SLP_LOWEST_HPA = 870.0  # lowest sea-level pressure (excluding tornadoes), Typhoon Tip, 1979
WMO_SLP_HIGHEST_HPA = 1089.1  # highest sea-level pressure (station above 750 m), Tosontsengel, 2004
WMO_GUST_MS = 113.2  # maximum gust, Barrow Island, 10 April 1996
WMO_SOURCE = "WMO Records of Weather and Climate Extremes, table as of 31 July 2025"

# --- [P] placeholders (plan §4, accepted as a start by Yuri on 12 December 2026)
JRC_CEILING_M = 15.0
JRC_SPIKE_M = 3.0
NEX_PR_EXTREME_MM = 500.0
NEX_JUMP_C = 25.0
ROBUST_Z = 4.0
STUCK_HOURS = 24.0
NEIGHBOUR_KM = 100.0
IBTRACS_SPEED_KMH = 120.0
IBTRACS_AGENCY_KM = 200.0
# --- [P] set by the drafting agent on 12 December 2026, before the first run: the plan left
# the per-element step values open. GHCNH_STEP and GAP_HOURS reviewed and accepted as a start by
# Yuri on 13 December 2026 (V12 decision 5); they stay [P], and a change is a new version of the
# check (plan §7). The counts below are still the drafting agent's, not reviewed.
GHCNH_STEP = {"temperature": 10.0, "dew_point_temperature": 10.0, "sea_level_pressure": 10.0}
GAP_HOURS = 3.0  # two reports further apart than this are not consecutive (step, stuck sensor)
MIN_NEIGHBOURS = 3  # a robust z needs this many other stations
MIN_MODELS = 5  # a robust z needs this many other models


@dataclass
class Result:
    """One check run once. ``flagged_items`` holds at most ``KEEP`` items, largest first."""

    check: str
    kind: str  # "invariant", "screen" or "comparison"
    category: str  # C3S category (core.records.CATEGORIES)
    rule: str
    threshold: str
    tag: str = ""  # "S", "P" or "" (no threshold)
    unit: str = ""
    examined: int = 0
    examined_what: str = ""
    flagged: int = 0
    flagged_items: list[dict[str, Any]] = field(default_factory=list)
    numbers: dict[str, Any] = field(default_factory=dict)
    checked: bool = True
    note: str = ""

    def examples(self, k: int = 3) -> list[dict[str, Any]]:
        return self.flagged_items[:k]


def merge(parts: Sequence[Result]) -> Result:
    """One result from the same check run on parts (tiles): counts added, items merged largest
    first, numbers summed where they are counts, and the largest of the "largest"/"deepest"."""
    first = parts[0]
    items = [item for p in parts for item in p.flagged_items]
    numbers: dict[str, Any] = {}
    for p in parts:
        for key, value in p.numbers.items():
            if key not in numbers:
                numbers[key] = value
            elif isinstance(value, int | float) and not isinstance(value, bool) and isinstance(
                    numbers[key], int | float):  # fmt: skip
                if key.startswith(("largest", "deepest", "highest")):
                    numbers[key] = max(numbers[key], value)
                elif key.startswith("lowest"):
                    numbers[key] = min(numbers[key], value)
                else:
                    numbers[key] = numbers[key] + value
    return Result(
        first.check, first.kind, first.category, first.rule, first.threshold, first.tag,
        first.unit, examined=sum(p.examined for p in parts), examined_what=first.examined_what,
        flagged=sum(p.flagged for p in parts), flagged_items=_items(items), numbers=numbers,
        checked=all(p.checked for p in parts), note=first.note,
    )  # fmt: skip


def not_checked(check: str, kind: str, category: str, rule: str, threshold: str, tag: str,
                why: str) -> Result:  # fmt: skip
    return Result(check, kind, category, rule, threshold, tag, checked=False, note=why)


def plain(value: Any) -> Any:
    """A JSON-safe scalar: numpy types unwrapped, floats rounded to 6 places, NaN as None."""
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return None if not math.isfinite(value) else round(value, 6)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, list | tuple):
        return [plain(v) for v in value]
    return value


def _items(rows: list[dict[str, Any]], size_key: str = "size") -> list[dict[str, Any]]:
    """Largest first (stable), cut at ``KEEP``, every value JSON-safe."""
    rows = sorted(rows, key=lambda r: -(r.get(size_key) or 0.0))
    return [{k: plain(v) for k, v in r.items()} for r in rows[:KEEP]]


def _top(size: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Indices of ``mask`` ordered by ``size`` (largest first, stable), at most ``KEEP``."""
    where = np.flatnonzero(mask)
    order = np.argsort(-size[where], kind="stable")
    return where[order[:KEEP]]


def robust_z(x: float, others: np.ndarray) -> float | None:
    """(x - median) / (1.4826 MAD) of ``others``; None when their MAD is 0."""
    med = float(np.median(others))
    mad = float(np.median(np.abs(others - med))) * MAD_SCALE
    return None if mad == 0 else (x - med) / mad


def great_circle_km(lat1: Any, lon1: Any, lat2: Any, lon2: Any) -> np.ndarray:
    """Haversine distance on a sphere of the IUGG mean radius, in km."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


# =============================================================================== JRC flood maps
@dataclass(frozen=True)
class Grid:
    """Where a window of a publisher's raster lies: its first pixel and the pixel size."""

    tile: str = ""
    left: float = 0.0  # west edge of column 0 of the file, degrees
    top: float = 0.0  # north edge of row 0 of the file, degrees
    dx: float = 1.0
    dy: float = 1.0
    c0: int = 0  # first column and row of the window in the file
    r0: int = 0

    def where(self, row: int, col: int) -> dict[str, Any]:
        r, c = self.r0 + row, self.c0 + col
        return {
            "tile": self.tile, "row": r, "column": c,
            "lon": round(self.left + (c + 0.5) * self.dx, 5),
            "lat": round(self.top - (r + 0.5) * self.dy, 5),
        }  # fmt: skip


def _depth_list(stack: np.ndarray, row: int, col: int) -> list[float | None]:
    return [None if np.isnan(v) else round(float(v), 3) for v in stack[:, row, col]]


def jrc_masks(stack: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Wet pixels (a depth at one return period or more) and pixels whose depth falls as the
    return period rises, a missing depth read as 0 m (crc-sdk's reading since 1.1.0)."""
    wet = (~np.isnan(stack)).any(axis=0)
    zeroed = np.nan_to_num(stack, nan=0.0)
    falls = (np.diff(zeroed, axis=0) < 0).any(axis=0) & wet
    return wet, falls


def jrc_monotone_publisher(stack: np.ndarray, periods: Sequence[int], grid: Grid) -> Result:
    """Invariant: the publisher's depth does not fall from one return period to the next.

    ``stack`` is (return periods, rows, columns), in metres, NaN where the publisher gives no
    depth. A missing depth at a wet pixel is read as 0 m, as crc-sdk reads it.
    """
    wet, falls = jrc_masks(stack)
    zeroed = np.nan_to_num(stack, nan=0.0)
    drop = np.clip(-np.diff(zeroed, axis=0), 0.0, None).max(axis=0) if len(periods) > 1 else (
        np.zeros(wet.shape))  # fmt: skip
    rows = []
    flat_drop = drop.reshape(-1)
    for i in _top(flat_drop, falls.reshape(-1)):
        r, c = divmod(int(i), stack.shape[2])
        rows.append(grid.where(r, c) | {"size": float(flat_drop[i]),
                                         "depths_m": _depth_list(stack, r, c)})  # fmt: skip
    return Result(
        "monotone[publisher]", "invariant", "consistency",
        "At each wet pixel of the publisher's files, depth does not fall as the return period "
        "rises (a return period without a depth read as 0 m).",
        "0 pixels", "", "m", examined=int(wet.sum()), examined_what="wet pixels",
        flagged=int(falls.sum()), flagged_items=_items(rows),
        numbers={"return_periods": list(periods), "largest_drop_m": plain(
            float(flat_drop[falls.reshape(-1)].max()) if falls.any() else 0.0)},
    )  # fmt: skip


def jrc_monotone_delivered(values: np.ndarray, lengths: np.ndarray,
                           support_ids: Sequence[str] = ()) -> Result:  # fmt: skip
    """Invariant: in each curve crc-sdk delivers, depth does not fall as probability rises.

    ``values`` are the knots of every row, flat, in crc-sdk's order (non-exceedance probability
    rising); ``lengths`` the number of knots per row.
    """
    values = np.asarray(values, float)
    lengths = np.asarray(lengths, np.int64)
    starts = np.concatenate([[0], np.cumsum(lengths)[:-1]]).astype(np.int64)
    step = np.diff(values)
    same_row = np.ones(len(step), bool)
    ends = (starts + lengths - 1)[lengths > 0]
    same_row[ends[ends < len(step)]] = False
    falling = (step < 0) & same_row
    row_of = np.repeat(np.arange(len(lengths)), lengths)[:-1] if len(values) else np.zeros(0, int)
    bad_rows = np.unique(row_of[falling])
    drop = np.zeros(len(lengths))
    np.maximum.at(drop, row_of[falling], -step[falling])
    rows = []
    for i in _top(drop, np.isin(np.arange(len(lengths)), bad_rows)):
        s, n = int(starts[i]), int(lengths[i])
        rows.append({"row": int(i), "support_id": support_ids[i] if len(support_ids) else "",
                     "size": float(drop[i]),
                     "depths_m": [round(float(v), 3) for v in values[s:s + n]]})  # fmt: skip
    return Result(
        "monotone[delivered]", "invariant", "consistency",
        "In each curve crc-sdk delivers, depth does not fall as the probability rises.",
        "0 rows", "", "m", examined=int(len(lengths)), examined_what="rows delivered by crc-sdk",
        flagged=int(len(bad_rows)), flagged_items=_items(rows),
    )  # fmt: skip


def jrc_ceiling(stack: np.ndarray, periods: Sequence[int], grid: Grid,
                deliverable: np.ndarray | None = None,
                limit: float = JRC_CEILING_M) -> Result:  # fmt: skip
    """Screen: a wet pixel whose depth exceeds ``limit`` at any return period."""
    wet = (~np.isnan(stack)).any(axis=0)
    peak = np.where(wet, np.nanmax(np.where(np.isnan(stack), -np.inf, stack), axis=0), 0.0)
    over = wet & (peak > limit)
    rows = []
    flat = peak.reshape(-1)
    for i in _top(flat, over.reshape(-1)):
        r, c = divmod(int(i), stack.shape[2])
        extra = {} if deliverable is None else {"delivered_by_crc_sdk": bool(deliverable[r, c])}
        rows.append(grid.where(r, c) | {"size": float(flat[i]), "depths_m": _depth_list(
            stack, r, c)} | extra)  # fmt: skip
    numbers: dict[str, Any] = {
        "return_periods": list(periods),
        "deepest_m": plain(float(peak[wet].max()) if wet.any() else None),
    }
    if deliverable is not None:
        numbers["flagged_delivered_by_crc_sdk"] = int((over & deliverable).sum())
    return Result(
        "ceiling", "screen", "extremes",
        f"A wet pixel deeper than {limit:g} m at any return period.",
        f"{limit:g} m", "P", "m", examined=int(wet.sum()), examined_what="wet pixels",
        flagged=int(over.sum()), flagged_items=_items(rows), numbers=numbers,
    )  # fmt: skip


def neighbour_max(depth: np.ndarray) -> np.ndarray:
    """The largest of the 8 neighbours of each pixel, a dry neighbour as 0 m; NaN on the border
    of the window, whose neighbours are not all known."""
    filled = np.nan_to_num(depth, nan=0.0)
    h, w = filled.shape
    out = np.full((h, w), np.nan, dtype=filled.dtype)
    if h < 3 or w < 3:
        return out
    inner = np.full((h - 2, w - 2), -np.inf, dtype=filled.dtype)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr or dc:
                np.maximum(inner, filled[1 + dr : h - 1 + dr, 1 + dc : w - 1 + dc], out=inner)
    out[1:-1, 1:-1] = inner
    return out


def jrc_spike(
    stack: np.ndarray,
    periods: Sequence[int],
    grid: Grid,
    deliverable: np.ndarray | None = None,
    limit: float = JRC_SPIKE_M,
) -> Result:
    """Screen: a wet pixel more than ``limit`` above the deepest of its 8 neighbours, at some
    return period (an isolated spike). Pixels on the window's border are not examined."""
    n, h, w = stack.shape
    flagged = np.zeros((h, w), bool)
    excess = np.full((h, w), -np.inf)
    at_period = np.zeros((h, w), np.int64)
    examined = np.zeros((h, w), bool)
    for k in range(n):
        depth = stack[k]
        near = neighbour_max(depth)
        here = ~np.isnan(depth) & ~np.isnan(near)
        examined |= here
        gap = np.where(here, np.nan_to_num(depth, nan=0.0) - np.nan_to_num(near, nan=0.0), -np.inf)
        better = gap > excess
        excess = np.where(better, gap, excess)
        at_period = np.where(better, k, at_period)
        flagged |= here & (gap > limit)
    rows = []
    flat = excess.reshape(-1)
    for i in _top(flat, flagged.reshape(-1)):
        r, c = divmod(int(i), w)
        k = int(at_period[r, c])
        nb = float(stack[k, r, c]) - float(flat[i])
        extra = {} if deliverable is None else {"delivered_by_crc_sdk": bool(deliverable[r, c])}
        rows.append(grid.where(r, c) | {
            "size": float(flat[i]), "return_period": int(periods[k]),
            "depth_m": round(float(stack[k, r, c]), 3), "neighbours_max_m": round(nb, 3),
        } | extra)  # fmt: skip
    numbers: dict[str, Any] = {"return_periods": list(periods)}
    if deliverable is not None:
        numbers["flagged_delivered_by_crc_sdk"] = int((flagged & deliverable).sum())
    return Result(
        "spike", "screen", "extremes",
        f"A wet pixel more than {limit:g} m deeper than the deepest of its 8 neighbours (a dry "
        "neighbour counts as 0 m) at some return period; border pixels of the box not examined.",
        f"{limit:g} m above the neighbours' maximum", "P", "m",
        examined=int(examined.sum()), examined_what="wet pixels inside the box's border",
        flagged=int(flagged.sum()), flagged_items=_items(rows), numbers=numbers,
    )  # fmt: skip


def fema_overlap(area: str, numbers: Sequence[Sequence[Any]], source: str) -> Result:
    """Comparison: the V8.3 numbers of GloFAS's 100-year map against FEMA's 1% zone, carried
    as they were recorded, with the two shares; no pass mark."""
    table = {str(k): v for k, v in numbers}
    keep = {k: v for k, v in table.items() if "share" in k.lower() or "both" in k.lower()
            or "zone" in k.lower() or "flooded" in k.lower()}  # fmt: skip
    return Result(
        "fema-overlap", "comparison", "validation",
        "Agreement of the publisher's 100-year map with FEMA's 1 percent annual chance zone "
        "(A zones), pixel by pixel; the share of overlap is reported, with no pass mark.",
        "none (no pass mark)", "", "%", examined=0, examined_what="",
        flagged=0, numbers={"area": area, "from": source, **keep},
    )  # fmt: skip


# =============================================================================== NEX-GDDP-CMIP6
@dataclass(frozen=True)
class Cells:
    """Labels of a (days, rows, columns) block: the date of each day and each cell's centre."""

    dates: Sequence[str]
    lats: Sequence[float]
    lons: Sequence[float]

    def where(self, day: int, row: int, col: int) -> dict[str, Any]:
        def label(v: Any) -> Any:
            return round(float(v), 3) if isinstance(v, int | float | np.number) else v

        return {"date": self.dates[day], "lat": label(self.lats[row]),
                "lon": label(self.lons[col])}  # fmt: skip


def _cell_rows(cells: Cells, size: np.ndarray, mask: np.ndarray,
               values: dict[str, np.ndarray]) -> list[dict[str, Any]]:  # fmt: skip
    shape = mask.shape
    rows = []
    for i in _top(size.reshape(-1), mask.reshape(-1)):
        d, r, c = np.unravel_index(int(i), shape)
        rows.append(cells.where(d, r, c) | {"size": float(size.reshape(-1)[i])}
                    | {k: round(float(v[d, r, c]), 3) for k, v in values.items()})  # fmt: skip
    return rows


def nex_tmax_ge_tmin(tasmax_c: np.ndarray, tasmin_c: np.ndarray, cells: Cells) -> Result:
    """Invariant: ``tasmax`` at or above ``tasmin`` on each day and cell (°C)."""
    both = ~np.isnan(tasmax_c) & ~np.isnan(tasmin_c)
    bad = both & (tasmax_c < tasmin_c)
    size = np.where(bad, tasmin_c - tasmax_c, 0.0)
    rows = _cell_rows(cells, size, bad, {"tasmax_c": tasmax_c, "tasmin_c": tasmin_c})
    return Result(
        "tasmax-at-least-tasmin", "invariant", "consistency",
        "tasmax is at or above tasmin on each day and cell.", "0 cell-days", "", "°C",
        examined=int(both.sum()), examined_what="cell-days with both values",
        flagged=int(bad.sum()), flagged_items=_items(rows),
    )  # fmt: skip


def nex_pr_nonnegative(pr_mm: np.ndarray, cells: Cells) -> Result:
    """Invariant: daily precipitation at or above 0 (mm/day)."""
    ok = ~np.isnan(pr_mm)
    bad = ok & (pr_mm < 0)
    rows = _cell_rows(cells, np.where(bad, -pr_mm, 0.0), bad, {"pr_mm_day": pr_mm})
    return Result(
        "pr-not-negative", "invariant", "consistency", "Daily pr is at or above 0.",
        "0 cell-days", "", "mm/day", examined=int(ok.sum()), examined_what="cell-days",
        flagged=int(bad.sum()), flagged_items=_items(rows),
    )  # fmt: skip


def in_range(name: str, values: np.ndarray, low: float, high: float, unit: str, cells: Cells,
             what: str = "cell-days", source: str = WMO_SOURCE) -> Result:  # fmt: skip
    """Invariant: every value within the physical range [low, high], [S] from ``source``."""
    ok = ~np.isnan(values)
    bad = ok & ((values < low) | (values > high))
    size = np.where(values > high, values - high, low - values)
    rows = _cell_rows(cells, np.where(bad, size, 0.0), bad, {"value": values})
    return Result(
        f"range[{name}]", "invariant", "extremes",
        f"{name} lies within the world records, {low:g} to {high:g} {unit} ({source}).",
        f"{low:g} to {high:g} {unit}", "S", unit, examined=int(ok.sum()), examined_what=what,
        flagged=int(bad.sum()), flagged_items=_items(rows),
        numbers={"lowest": plain(float(np.nanmin(values))) if ok.any() else None,
                 "highest": plain(float(np.nanmax(values))) if ok.any() else None},
    )  # fmt: skip


def nex_pr_extreme(pr_mm: np.ndarray, cells: Cells, limit: float = NEX_PR_EXTREME_MM) -> Result:
    """Screen: daily precipitation above ``limit`` mm/day."""
    ok = ~np.isnan(pr_mm)
    over = ok & (pr_mm > limit)
    rows = _cell_rows(cells, np.where(over, pr_mm, 0.0), over, {"pr_mm_day": pr_mm})
    return Result(
        "pr-extreme", "screen", "extremes", f"Daily pr above {limit:g} mm/day.",
        f"{limit:g} mm/day", "P", "mm/day", examined=int(ok.sum()), examined_what="cell-days",
        flagged=int(over.sum()), flagged_items=_items(rows),
        numbers={"largest_mm_day": plain(float(np.nanmax(pr_mm))) if ok.any() else None},
    )  # fmt: skip


def nex_tasmax_jump(tasmax_c: np.ndarray, cells: Cells, limit: float = NEX_JUMP_C) -> Result:
    """Screen: |tasmax(day) - tasmax(day before)| above ``limit`` °C at a cell. The flagged day
    is the second of the two."""
    step = np.abs(np.diff(tasmax_c, axis=0))
    ok = ~np.isnan(step)
    over = ok & (step > limit)
    pad = np.zeros((1, *tasmax_c.shape[1:]), bool)
    mask = np.concatenate([pad, over])
    size = np.concatenate([np.zeros(pad.shape), np.where(over, step, 0.0)])
    before = np.concatenate([np.full(pad.shape, np.nan), tasmax_c[:-1]])
    rows = _cell_rows(cells, size, mask, {"tasmax_c": tasmax_c, "day_before_c": before})
    return Result(
        "tasmax-jump", "screen", "consistency",
        f"tasmax changes by more than {limit:g} °C from one day to the next at a cell.",
        f"{limit:g} °C", "P", "°C", examined=int(ok.sum()), examined_what="pairs of days",
        flagged=int(over.sum()), flagged_items=_items(rows),
        numbers={"largest_c": plain(float(step[ok].max())) if ok.any() else None},
    )  # fmt: skip


def nex_ensemble_outlier(frame: pd.DataFrame, limit: float = ROBUST_Z,
                         min_models: int = MIN_MODELS) -> Result:  # fmt: skip
    """Screen: one model's annual maximum far from the other models' at a cell and year.

    ``frame`` has columns model, cell, year, value. For each model the robust z-score is taken
    against the other models (leave one out); |z| above ``limit`` is flagged. A cell-year with
    fewer than ``min_models`` other models, or whose others share one value, is not examined.
    """
    rows, examined, thin, flat = [], 0, 0, 0
    for (cell, year), part in frame.groupby(["cell", "year"], sort=True):
        x = part["value"].to_numpy(float)
        models = part["model"].to_numpy()
        for i in range(len(x)):
            others = np.delete(x, i)
            others = others[~np.isnan(others)]
            if np.isnan(x[i]) or len(others) < min_models:
                thin += 1
                continue
            z = robust_z(float(x[i]), others)
            if z is None:
                flat += 1
                continue
            examined += 1
            if abs(z) > limit:
                rows.append({"model": models[i], "cell": cell, "year": int(year),
                             "value": float(x[i]), "others_median": float(np.median(others)),
                             "z": z, "size": abs(z)})  # fmt: skip
    return Result(
        "ensemble-outlier", "screen", "uncertainty",
        f"One model's annual maximum at a cell and year with a robust z-score beyond {limit:g} "
        f"against the other models (median, 1.4826 MAD; at least {min_models} others).",
        f"|z| > {limit:g}", "P", "", examined=examined, examined_what="model-cell-years",
        flagged=len(rows), flagged_items=_items(rows),
        numbers={"too_few_models": thin, "others_mad_zero": flat},
    )  # fmt: skip


# =============================================================================== GHCNh
def _report_rows(frame: pd.DataFrame, mask: np.ndarray, size: np.ndarray,
                 cols: Sequence[str]) -> list[dict[str, Any]]:  # fmt: skip
    rows = []
    sub = frame.loc[mask]
    sizes = size[mask]
    order = np.argsort(-sizes, kind="stable")[:KEEP]
    for j in order:
        rec = sub.iloc[int(j)]
        rows.append({"size": float(sizes[j])} | {c: plain(rec[c]) for c in cols if c in sub})
    return rows


def station_range(frame: pd.DataFrame, element: str, low: float, high: float, unit: str,
                  source: str = WMO_SOURCE) -> Result:  # fmt: skip
    """Invariant: every reported value of ``element`` within [low, high], [S] from ``source``.

    ``frame`` has columns station, time, value and optionally quality, accepted.
    """
    v = frame["value"].to_numpy(float)
    ok = ~np.isnan(v)
    bad = ok & ((v < low) | (v > high))
    size = np.where(v > high, v - high, low - v)
    rows = _report_rows(frame, bad, np.where(bad, size, 0.0),
                        ("station", "time", "value", "quality", "accepted"))  # fmt: skip
    numbers: dict[str, Any] = {
        "lowest": plain(float(v[ok].min())) if ok.any() else None,
        "highest": plain(float(v[ok].max())) if ok.any() else None,
    }
    if "accepted" in frame:
        numbers["flagged_accepted_by_crc_sdk_rules"] = int((bad & frame["accepted"]).sum())
    return Result(
        f"range[{element}]", "invariant", "extremes",
        f"Each reported {element} lies within {low:g} to {high:g} {unit} ({source}).",
        f"{low:g} to {high:g} {unit}", "S", unit, examined=int(ok.sum()),
        examined_what="reports with a value", flagged=int(bad.sum()), flagged_items=_items(rows),
        numbers=numbers,
    )  # fmt: skip


def _consecutive(frame: pd.DataFrame) -> pd.DataFrame:
    """Reports with a value, ordered by station and time, with the previous report's value and
    the hours since it (NaN at a station's first report)."""
    f = frame.dropna(subset=["value"]).sort_values(["station", "time"], kind="stable")
    f = f.reset_index(drop=True)
    same = f["station"].eq(f["station"].shift())
    f["previous"] = f["value"].shift().where(same)
    f["hours"] = ((f["time"] - f["time"].shift()).dt.total_seconds() / 3600.0).where(same)
    return f


def station_step(frame: pd.DataFrame, element: str, limit: float, unit: str,
                 gap_hours: float = GAP_HOURS) -> Result:  # fmt: skip
    """Screen: |value - previous value| above ``limit`` between consecutive reports of a station
    at most ``gap_hours`` apart."""
    f = _consecutive(frame)
    pair = f["hours"].notna() & (f["hours"] <= gap_hours)
    step = (f["value"] - f["previous"]).abs().to_numpy(float)
    over = pair.to_numpy() & (step > limit)
    rows = _report_rows(f, over, np.where(over, step, 0.0),
                        ("station", "time", "value", "previous", "hours", "quality"))  # fmt: skip
    return Result(
        f"step[{element}]", "screen", "consistency",
        f"{element} changes by more than {limit:g} {unit} between consecutive reports of a "
        f"station at most {gap_hours:g} h apart.",
        f"{limit:g} {unit} within {gap_hours:g} h", "P", unit, examined=int(pair.sum()),
        examined_what="pairs of consecutive reports", flagged=int(over.sum()),
        flagged_items=_items(rows),
    )  # fmt: skip


def station_stuck(frame: pd.DataFrame, hours: float = STUCK_HOURS,
                  gap_hours: float = GAP_HOURS) -> Result:  # fmt: skip
    """Screen: a run of consecutive reports of one station with the same temperature spanning
    at least ``hours`` from first to last; a gap above ``gap_hours`` ends a run."""
    f = _consecutive(frame)
    new = ~(f["previous"].eq(f["value"]) & (f["hours"] <= gap_hours))
    run = new.cumsum()
    g = f.groupby(run, sort=False)
    runs = pd.DataFrame({
        "station": g["station"].first(), "start": g["time"].first(), "end": g["time"].last(),
        "value": g["value"].first(), "reports": g.size(),
    })  # fmt: skip
    runs["span_h"] = (runs["end"] - runs["start"]).dt.total_seconds() / 3600.0
    long = runs[runs["span_h"] >= hours]
    rows = [{"size": float(r.span_h), "station": r.station, "start": r.start, "end": r.end,
             "value": float(r.value), "reports": int(r.reports), "span_h": float(r.span_h)}
            for r in long.itertuples()]  # fmt: skip
    return Result(
        "stuck[temperature]", "screen", "consistency",
        f"The same temperature in consecutive reports of a station for {hours:g} h or more "
        f"(a gap above {gap_hours:g} h ends a run).",
        f"{hours:g} h", "P", "h", examined=int(len(runs)),
        examined_what="runs of one repeated value (a single report is a run of one)",
        flagged=int(len(long)), flagged_items=_items(rows),
        numbers={"longest_h": plain(float(runs["span_h"].max())) if len(runs) else None},
    )  # fmt: skip


def station_neighbour_outlier(frame: pd.DataFrame, radius_km: float = NEIGHBOUR_KM,
                              limit: float = ROBUST_Z,
                              min_neighbours: int = MIN_NEIGHBOURS) -> Result:  # fmt: skip
    """Screen: a station's annual maximum far above its neighbours' in the same year.

    ``frame`` has columns station, year, lat, lon, value. The robust z-score is taken against the
    other stations within ``radius_km`` that have a value that year; z above ``limit`` flags.
    """
    rows, examined, thin, flat = [], 0, 0, 0
    for year, part in frame.dropna(subset=["value"]).groupby("year", sort=True):
        lat, lon = part["lat"].to_numpy(float), part["lon"].to_numpy(float)
        x, names = part["value"].to_numpy(float), part["station"].to_numpy()
        for i in range(len(x)):
            d = great_circle_km(lat[i], lon[i], lat, lon)
            near = (d <= radius_km) & (np.arange(len(x)) != i)
            if near.sum() < min_neighbours:
                thin += 1
                continue
            z = robust_z(float(x[i]), x[near])
            if z is None:
                flat += 1
                continue
            examined += 1
            if z > limit:
                rows.append({"station": names[i], "year": int(year), "value": float(x[i]),
                             "neighbours": int(near.sum()),
                             "neighbours_median": float(np.median(x[near])), "z": z,
                             "size": z})  # fmt: skip
    return Result(
        "neighbour-outlier[temperature_max]", "screen", "extremes",
        f"A station's annual maximum with a robust z-score above {limit:g} against the other "
        f"stations within {radius_km:g} km in the same year (median, 1.4826 MAD; at least "
        f"{min_neighbours} others).",
        f"z > {limit:g} within {radius_km:g} km", "P", "°C", examined=examined,
        examined_what="station-years with enough neighbours", flagged=len(rows),
        flagged_items=_items(rows),
        numbers={"too_few_neighbours": thin, "neighbours_mad_zero": flat},
    )  # fmt: skip


# =============================================================================== IBTrACS
def track_speed(frame: pd.DataFrame, limit: float = IBTRACS_SPEED_KMH) -> Result:
    """Screen: the movement between two consecutive fixes of one storm by one agency implies a
    speed above ``limit`` km/h. ``frame``: sid, agency, time, lat, lon (one agency's own
    positions)."""
    f = frame.dropna(subset=["lat", "lon"]).sort_values(["agency", "sid", "time"], kind="stable")
    f = f.reset_index(drop=True)
    same = f["sid"].eq(f["sid"].shift()) & f["agency"].eq(f["agency"].shift())
    hours = ((f["time"] - f["time"].shift()).dt.total_seconds() / 3600.0).where(same)
    km = great_circle_km(f["lat"].shift(), f["lon"].shift(), f["lat"], f["lon"])
    km = np.where(same, km, np.nan)
    pair = same.to_numpy() & (hours.to_numpy() > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        speed = np.where(pair, km / hours.to_numpy(), np.nan)
    over = pair & (speed > limit)
    f["km"], f["hours"], f["speed_kmh"] = km, hours, speed
    f["previous_lat"], f["previous_lon"] = f["lat"].shift(), f["lon"].shift()
    rows = _report_rows(f, over, np.where(over, speed, 0.0),
                        ("sid", "name", "agency", "time", "lat", "lon", "previous_lat",
                         "previous_lon", "km", "hours", "speed_kmh"))  # fmt: skip
    not_forward = same.to_numpy() & ~(hours.to_numpy() > 0)
    return Result(
        "track-speed", "screen", "consistency",
        f"Two consecutive fixes of one storm by one agency imply more than {limit:g} km/h "
        "(great-circle distance over the time between them).",
        f"{limit:g} km/h", "P", "km/h", examined=int(pair.sum()),
        examined_what="pairs of consecutive fixes", flagged=int(over.sum()),
        flagged_items=_items(rows),
        numbers={"pairs_not_forward_in_time": int(not_forward.sum()),
                 "by_agency": {a: int(n) for a, n in
                               pd.Series(f["agency"][over]).value_counts().sort_index().items()}},
    )  # fmt: skip


def agency_spread(frame: pd.DataFrame, limit: float = IBTRACS_AGENCY_KM) -> Result:
    """Screen: two agencies' positions for one storm and time more than ``limit`` km apart.

    ``frame``: sid, time, agency, lat, lon, one row per agency position. Every pair of agencies at
    a storm and time is measured; the time is flagged once, with its widest pair.
    """
    f = frame.dropna(subset=["lat", "lon"])
    rows, examined, flagged = [], 0, 0
    for (sid, time), part in f.groupby(["sid", "time"], sort=False):
        if len(part) < 2:
            continue
        examined += 1
        lat, lon = part["lat"].to_numpy(float), part["lon"].to_numpy(float)
        d = great_circle_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])
        i, j = np.unravel_index(int(np.argmax(d)), d.shape)
        if d[i, j] > limit:
            flagged += 1
            ag = part["agency"].to_numpy()
            rows.append({"sid": sid, "name": part["name"].iloc[0] if "name" in part else "",
                         "time": time, "agencies": [ag[i], ag[j]], "size": float(d[i, j]),
                         "km": float(d[i, j]), "positions": [[lat[i], lon[i]], [lat[j], lon[j]]],
                         "agencies_at_time": int(len(part))})  # fmt: skip
    return Result(
        "agency-spread", "screen", "consistency",
        f"Two agencies' positions for one storm and time more than {limit:g} km apart.",
        f"{limit:g} km", "P", "km", examined=examined,
        examined_what="storm-times with two or more agency positions", flagged=flagged,
        flagged_items=_items(rows),
    )  # fmt: skip
