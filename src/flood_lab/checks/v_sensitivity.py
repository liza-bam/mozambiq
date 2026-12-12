"""B2b: what-if analysis of the citywide flood release (plan-validation-tier.md §5.4, §5.5).

    uv run --extra flood python -m flood_lab.checks.v_sensitivity --release <folder> [--out <dir>]

Unlike B2a (``v_plausibility``), which reads the release as a user would, B2b re-runs the
builder's engine (``flood_lab.citywide.engine`` and ``measures``) with one assumption changed at a
time. It never changes the release or the builder's defaults: every alternative is a modified copy
of the curves, the records or the frequency set, built here. Each engine route is first shown to
reproduce the release's own columns (the ``route_*`` checks) before its alternative is read.

Items (the brief of stage B2b):

1. Basement fill above the first floor: the current rule (``risk.measures.basement_fill`` on the
   basement curve) against "fill-N" [P] (the same rule on the class's no-basement curve), with the
   break-even at the annuity factor of ``meta.json``; Canarsie and BIN 3251923 shown under both.
2. Storm tide in the buildings with a loss per year and zero damage at 10, 100 and 500 years: the
   smallest return period with damage on the engine's own per-building curve.
3. Two tiers (§5.5): Brooklyn's detailed EAL against the screening rain EAL.
4. Neighbourhood robust z-score on wet buildings only (B2a's screen redone).
5. Sensitivity table (§5.4): one assumption at a time, city totals and the rank correlation of
   neighbourhood totals against the baseline.

Writes the record ``site/flood/tests/records/v-sensitivity.json``, CSVs and a short summary under
``data/cache/flood/validation/b2b/`` (git-ignored). Nothing here says "valid": the judgement is
Yuri's (plan §3).
"""

from __future__ import annotations

import argparse
import copy
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.checks import v_plausibility as vp
from flood_lab.records import Check, Input, Parameter, Record, sha256_file
from lab_common.io import write_text_atomic

RECORD_ID = "v-sensitivity"
STAGE = "B2b"
TABLE = vp.TABLE
META = vp.META
CARD = vp.CARD
OUT = paths.CACHE / "validation" / "b2b"
MD_NAME = "v_sensitivity_summary.md"

#: tier ratio: outside this factor either way a building is listed [P] (plan §5.5)
TIER_FACTOR = 10.0
#: tier ratio: share within this factor is reported (brief of B2b) [P]
TIER_NEAR = 2.0
#: robust z-score limit (B2a) [P] and the scale of the MAD [S]
Z_LIMIT = vp.Z_LIMIT
MAD_SCALE = vp.MAD_SCALE
#: an NTA with fewer wet buildings than this is not screened [P]
MIN_WET = 10
#: zero-damage anchor AEPs tried against the baseline's 0.5 [P]
ANCHORS = (1.0 / 3.0, 1.0)
#: the example building of B2a §2.1
EXAMPLE_BIN = "3251923"
#: the Canarsie figure shown in the demo and W5 (break-even median, fill, low end)
CANARSIE_DEMO_USD = 8041.0
CANARSIE_NTA = "BK1803"
CANARSIE_NAME = "Canarsie"
#: a route reproduces the release when the largest difference is at most this (ratios)
ROUTE_ATOL = 1e-12
#: still-water grid: the return periods shown in the table and the grid's last one, years
SHOWN_CAP_Y = 500.0
QUANTILES = (0.05, 0.25, 0.5, 0.75, 0.95)


# --- small helpers -------------------------------------------------------------------------------


def _f(x: Any) -> float | None:
    """A float for the record, None where not finite."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def quantiles(x: np.ndarray, qs: tuple[float, ...] = QUANTILES) -> dict[str, float | None]:
    v = np.asarray(x, float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return {f"q{int(round(q * 100)):02d}": None for q in qs}
    return {f"q{int(round(q * 100)):02d}": float(np.quantile(v, q)) for q in qs}


def spearman(a: np.ndarray, b: np.ndarray) -> float | None:
    """Spearman rank correlation (average ranks, Pearson of the ranks) over pairs where both are
    finite; None with fewer than 3 pairs or a constant side."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 3:
        return None
    ra = pd.Series(a[ok]).rank(method="average").to_numpy()
    rb = pd.Series(b[ok]).rank(method="average").to_numpy()
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


# --- 1. basement fill: fill-N (pure) -------------------------------------------------------------


def n_key(key: str) -> str | None:
    """The no-basement twin of a lookup key ending in B (``R3A1B`` -> ``R3A1N``); else None."""
    return key[:-1] + "N" if key.endswith("B") else None


def fill_n_points(n_points: list[list[float]]) -> list[tuple[float, float]]:
    """Fill-N [P]: a filled basement building takes its class's no-basement curve with the fill
    rule (0 below the first floor, the curve from the floor up): ``risk.measures.basement_fill``
    applied to the N curve."""
    from flood_lab.risk import measures as fm

    return fm.basement_fill(n_points)


FILL_N_PREFIX = "fillN-"


def fill_n_curves(curves: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """A copy of ``curves.json`` in which every basement key (ending B) of ``lut`` points to a new
    curve ``fillN-<N id>``: its N twin's points through ``fill_n_points``. Returns the copy and
    counts: keys rewritten, keys whose B and N ids are the same (fill-N equals the current rule
    there), and B keys without an N twin (left on the current rule's input, the B curve)."""
    out = copy.deepcopy(curves)
    same, missing, pairs = [], [], {}
    for key, bid in curves["lut"].items():
        nk = n_key(key)
        if nk is None:
            continue
        nid = curves["lut"].get(nk)
        if nid is None:
            missing.append(key)
            continue
        new = f"{FILL_N_PREFIX}{nid}"
        if new not in out["curves"]:
            c = curves["curves"][str(nid)]
            pts = [[float(x), float(r)] for x, r in zip(c["depth_m"], c["ratio"], strict=True)]
            filled = fill_n_points(pts)
            out["curves"][new] = {
                **{k: v for k, v in c.items() if k not in ("depth_m", "ratio")},
                "depth_m": [float(x) for x, _ in filled],
                "ratio": [float(r) for _, r in filled],
                "description": f"fill-N: curve {nid} with no damage below the first floor",
            }
        out["lut"][key] = new
        pairs[key] = (str(bid), str(nid))
        if str(bid) == str(nid):
            same.append(key)
    return out, {"rewritten": pairs, "same_id": same, "no_n_twin": missing}


def break_even_stats(be: np.ndarray) -> dict[str, Any]:
    """Count, count above 0, and quartiles over the buildings with a break-even above 0 (as
    ``meta.json``'s median does)."""
    be = np.asarray(be, float)
    pos = be[np.isfinite(be) & (be > 0)]
    q = quantiles(pos, (0.25, 0.5, 0.75))
    return {
        "with_figure": int(np.isfinite(be).sum()),
        "positive": int(pos.size),
        "q25_usd": q["q25"],
        "median_usd": q["q50"],
        "q75_usd": q["q75"],
    }


# --- 2. storm tide: first damage (pure) ----------------------------------------------------------


def zero_damage_depth(points: list[list[float]]) -> float:
    """The depth on the ground up to which a ground curve (``ground_points``) gives 0: the last
    point of its leading run of zero ratios; inf if every ratio is 0."""
    last = None
    for d, r in points:
        if r > 0:
            break
        last = d
    else:
        return float("inf")
    return float("-inf") if last is None else float(last)


def first_damage(grid_y: np.ndarray, damage: np.ndarray) -> float | None:
    """The smallest return period of the grid with damage above 0; None if none."""
    hit = np.flatnonzero(np.asarray(damage, float) > 0)
    return float(np.asarray(grid_y, float)[hit[0]]) if hit.size else None


def onset_return_period(grid_y: np.ndarray, depth: np.ndarray, d0: float) -> float | None:
    """The return period where the depth-frequency curve (linear in non-exceedance between the
    grid's knots, as CRC reads it) first exceeds ``d0``; None if it never does."""
    g = np.asarray(grid_y, float)
    d = np.asarray(depth, float)
    above = np.flatnonzero(d > d0)
    if above.size == 0:
        return None
    k = int(above[0])
    if k == 0:
        return float(g[0])
    u0, u1 = 1 - 1 / g[k - 1], 1 - 1 / g[k]
    t = (d0 - d[k - 1]) / (d[k] - d[k - 1])
    u = u0 + t * (u1 - u0)
    return float(1 / (1 - u)) if u < 1 else float("inf")


def classify_first(t: float | None, cap_y: float, shown_cap: float = SHOWN_CAP_Y) -> str:
    if t is None:
        return "no damage on the grid"
    if t <= shown_cap:
        return f"damage at or before {shown_cap:g} y"
    if t <= cap_y:
        return f"first damage in ({shown_cap:g}, {cap_y:g}] y"
    return f"first damage beyond {cap_y:g} y"


# --- 3. two tiers (pure) -------------------------------------------------------------------------


def tier_stats(
    detailed: np.ndarray,
    screening: np.ndarray,
    factor: float = TIER_FACTOR,
    near: float = TIER_NEAR,
) -> dict[str, Any]:
    """Ratio detailed / screening over pairs where both are above 0; counts where one is 0 and the
    other not; Spearman over every pair where both are finite."""
    d = np.asarray(detailed, float)
    s = np.asarray(screening, float)
    fin = np.isfinite(d) & np.isfinite(s)
    both = fin & (d > 0) & (s > 0)
    r = np.full(d.shape, np.nan)
    r[both] = d[both] / s[both]
    rv = r[both]
    return {
        "pairs_finite": int(fin.sum()),
        "screening_missing": int((np.isfinite(d) & ~np.isfinite(s)).sum()),
        "both_positive": int(both.sum()),
        "both_zero": int((fin & (d == 0) & (s == 0)).sum()),
        "detailed_only": int((fin & (d > 0) & (s == 0)).sum()),
        "screening_only": int((fin & (d == 0) & (s > 0)).sum()),
        "ratio_quantiles": quantiles(rv),
        f"share_within_{near:g}x": float(np.mean((rv >= 1 / near) & (rv <= near)))
        if rv.size
        else None,
        f"share_within_{factor:g}x": float(np.mean((rv >= 1 / factor) & (rv <= factor)))
        if rv.size
        else None,
        f"outside_{factor:g}x": int(((rv < 1 / factor) | (rv > factor)).sum()),
        f"above_{factor:g}x": int((rv > factor).sum()),
        f"below_1_over_{factor:g}x": int((rv < 1 / factor).sum()),
        "spearman": spearman(d[fin], s[fin]),
        "spearman_both_positive": spearman(d[both], s[both]),
        "detailed_usd_where_screening_zero": float(d[fin & (s == 0)].sum()),
        "detailed_usd_where_both_positive": float(d[both].sum()),
        "screening_usd_where_both_positive": float(s[both].sum()),
        "ratio": r,
    }


# --- 4. neighbourhood screen on wet buildings (pure) ---------------------------------------------


def wet_z(df: pd.DataFrame, col: str, min_wet: int = MIN_WET) -> dict[str, Any]:
    """B2a's robust z-score within each NTA, on buildings with ``col`` above 0 only; an NTA with
    fewer than ``min_wet`` such buildings is not screened and listed."""
    d = df.reset_index(drop=True)
    v = pd.to_numeric(d[col], errors="coerce").to_numpy(float)
    g = d["nta2020"].fillna("").astype(str).to_numpy()
    wet = np.isfinite(v) & (v > 0) & (g != "")
    counts = pd.Series(g[wet]).value_counts()
    small = sorted(counts[counts < min_wet].index.tolist())
    screened = wet & ~np.isin(g, small)
    vals = np.where(screened, v, np.nan)
    z, stats = vp.robust_z(vals, np.where(screened, g, ""))
    hit = ~np.isnan(z) & (np.abs(z) > Z_LIMIT)
    return {
        "col": col,
        "wet": int(wet.sum()),
        "ntas_wet": int(counts.size),
        "ntas_not_screened": small,
        "buildings_not_screened_small_nta": int((wet & np.isin(g, small)).sum()),
        "screened": int(screened.sum()),
        "flagged": int(hit.sum()),
        **stats,
        "z": z,
        "hit": hit,
    }


# --- 5. sensitivity helpers (pure) ---------------------------------------------------------------


def nta_totals(nta: np.ndarray, usd: np.ndarray) -> pd.Series:
    s = pd.Series(np.nan_to_num(np.asarray(usd, float)), index=np.asarray(nta, object))
    s = s[s.index != ""]
    return s.groupby(level=0).sum().sort_index()


def compare_totals(
    nta: np.ndarray, base: np.ndarray, alt: np.ndarray
) -> dict[str, float | int | None]:
    b, a = float(np.nansum(base)), float(np.nansum(alt))
    tb, ta = nta_totals(nta, base), nta_totals(nta, alt)
    return {
        "baseline_usd": b,
        "alternative_usd": a,
        "change_pct": (a / b - 1) * 100 if b else None,
        "nta_spearman": spearman(tb.to_numpy(), ta.reindex(tb.index).to_numpy()),
        "ntas": int(tb.size),
    }


# --- engine runs ---------------------------------------------------------------------------------


def joined(recs: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """The release's rows in the order of the page records (one row per BIN both sides)."""
    if recs["bin"].duplicated().any() or table["bin"].duplicated().any():
        raise ValueError("BIN repeats in the records or the release")
    t = table.set_index("bin").reindex(recs["bin"].astype(str).to_numpy())
    if t.index.isna().any() or len(t) != len(recs):
        raise ValueError("records and release do not hold the same BINs")
    return t.reset_index().set_index(recs.index)


def _maxdiff(a: np.ndarray, b: np.ndarray) -> tuple[float, int]:
    """Largest absolute difference where both are finite, and the count where only one is."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    nan_mismatch = int((np.isfinite(a) != np.isfinite(b)).sum())
    ok = np.isfinite(a) & np.isfinite(b)
    return (float(np.max(np.abs(a[ok] - b[ok]))) if ok.any() else 0.0), nan_mismatch


def run_fill(
    recs: pd.DataFrame, rel: pd.DataFrame, curves: dict[str, Any], factor: float
) -> dict[str, Any]:
    from flood_lab.citywide import engine, measures
    from flood_lab.risk import measures as fm

    scope = measures.applies(recs)["fill"]
    sub = recs[scope]
    r = rel[scope]
    value = r["value_usd"].to_numpy(float)
    before = {e: r[f"rain_eal_ratio_{e}"].to_numpy(float) for e in ("low", "high")}
    cur_curves = measures.modified_curves(curves, fm.basement_fill)
    n_curves, info = fill_n_curves(curves)
    out: dict[str, Any] = {"applies": int(scope.sum())}
    avoided: dict[str, dict[str, np.ndarray]] = {}
    for rule, mc in (("current", cur_curves), ("fill_n", n_curves)):
        storm = engine.rain_per_storm(sub, mc)
        after = engine.rain_per_year(storm, (engine.BASELINE,), carry_damage=True)
        avoided[rule] = {
            e: measures.avoided(before[e], after[f"rain_eal_ratio_{e}"].to_numpy(float))
            for e in ("low", "high")
        }
        avoided[rule]["damage_carried"] = after["rain_damage_carried"].to_numpy(bool)
        if rule == "fill_n":
            out["fill_n_curve_ids"] = sorted(
                {c for c in storm["curve_id"] if str(c).startswith(FILL_N_PREFIX)}
            )
            soid = storm["soid"].astype(str).to_numpy()
    # route check: the current rule against the release's columns
    route = {}
    for e in ("low", "high"):
        rel_col = r[f"measure_fill_avoided_eal_ratio_{e}"].to_numpy(float)
        route[e] = _maxdiff(avoided["current"][e], rel_col)
    out["route_current_vs_release"] = {
        e: {"max_abs_diff": d, "nan_mismatch": n} for e, (d, n) in route.items()
    }
    # B and N the same id: by the lookup key the building uses
    same = np.isin(soid, info["same_id"])
    out["same_b_and_n_curve"] = int(same.sum())
    out["same_b_and_n_keys"] = sorted(info["same_id"])
    out["b_keys_rewritten"] = len(info["rewritten"])
    out["b_keys_without_n_twin"] = info["no_n_twin"]
    rows = {}
    for rule in ("current", "fill_n"):
        a = avoided[rule]
        res: dict[str, Any] = {}
        for e in ("low", "high"):
            usd = a[e] * value
            be = usd * factor
            res[e] = {
                "avoided_usd_total": float(np.nansum(usd)),
                "avoided_ratio_zero": int((a[e] == 0).sum()),
                "avoided_ratio_negative": int((a[e] < 0).sum()),
                "most_negative_ratio": _f(np.nanmin(a[e])) if (a[e] < 0).any() else None,
                "with_figure": int(np.isfinite(a[e]).sum()),
                "break_even": break_even_stats(be),
            }
            rows[(rule, e)] = (a[e], usd, be)
        res["high_zero_low_positive"] = int(((a["high"] == 0) & (a["low"] > 0)).sum())
        res["high_below_low"] = int((a["high"] < a["low"]).sum())
        res["damage_carried"] = int(a["damage_carried"].sum())
        out[rule] = res
    changed = np.zeros(len(sub), bool)
    for e in ("low", "high"):
        x, y = avoided["current"][e], avoided["fill_n"][e]
        changed |= np.isfinite(x) & np.isfinite(y) & (np.abs(x - y) > ROUTE_ATOL)
    out["buildings_changed"] = int(changed.sum())
    out["changed_where_same_curve"] = int((changed & same).sum())
    # BIN 3251923 and Canarsie
    bins = r["bin"].astype(str).to_numpy()
    ex = np.flatnonzero(bins == EXAMPLE_BIN)
    if ex.size:
        i = int(ex[0])
        out["example"] = {
            "bin": EXAMPLE_BIN,
            "occupancy": r["occupancy"].iat[i],
            "ffh_m": _f(r["ffh_m"].iat[i]),
            "value_usd": _f(value[i]),
            "lookup_key": soid[i],
            "curves": info["rewritten"].get(soid[i]),
            "rain_eal_ratio": {e: _f(before[e][i]) for e in ("low", "high")},
            **{
                rule: {
                    e: {
                        "avoided_ratio": _f(rows[(rule, e)][0][i]),
                        "avoided_usd": _f(rows[(rule, e)][1][i]),
                        "break_even_usd": _f(rows[(rule, e)][2][i]),
                    }
                    for e in ("low", "high")
                }
                for rule in ("current", "fill_n")
            },
        }
    name = r["nta2020_name"].fillna("").astype(str)
    code = r["nta2020"].fillna("").astype(str).to_numpy()
    can = {}
    rel_be = r["measure_fill_break_even_usd"].to_numpy(float)
    rel_av = r["measure_fill_avoided_eal_usd"].to_numpy(float)
    demo = (code == CANARSIE_NTA) & (rel_av > 0)
    can["release_demo_filter"] = {
        "nta": CANARSIE_NTA,
        "rule": "release table: measure_fill_applies and measure_fill_avoided_eal_usd > 0, "
        "median of measure_fill_break_even_usd (the W5 notebook's cell)",
        "homes": int(demo.sum()),
        "median_break_even_usd": _f(np.median(rel_be[demo])) if demo.any() else None,
    }
    for label, mask in (
        (f"nta {CANARSIE_NTA}", code == CANARSIE_NTA),
        (f"name contains {CANARSIE_NAME}", name.str.contains(CANARSIE_NAME).to_numpy()),
    ):
        part = {"in_scope": int(mask.sum()), "ntas": sorted(set(code[mask]))}
        for rule in ("current", "fill_n"):
            for e in ("low", "high"):
                be = rows[(rule, e)][2]
                part[f"{rule}_{e}"] = break_even_stats(np.where(mask, be, np.nan))
        can[label] = part
    cur_med = can[f"nta {CANARSIE_NTA}"]["current_low"]["median_usd"]
    can["reproduces_demo"] = cur_med is not None and round(cur_med) == CANARSIE_DEMO_USD
    out["canarsie"] = can
    detail = pd.DataFrame(
        {
            "bin": bins,
            "nta2020": code,
            "occupancy": r["occupancy"].to_numpy(),
            "lookup_key": soid,
            "ffh_m": r["ffh_m"].to_numpy(float),
            "value_usd": value,
            "rain_eal_ratio_low": before["low"],
            "rain_eal_ratio_high": before["high"],
            **{
                f"{rule}_avoided_ratio_{e}": rows[(rule, e)][0]
                for rule in ("current", "fill_n")
                for e in ("low", "high")
            },
            **{
                f"{rule}_break_even_usd_{e}": rows[(rule, e)][2]
                for rule in ("current", "fill_n")
                for e in ("low", "high")
            },
            "same_b_and_n_curve": same,
            "changed": changed,
        }
    )
    return {"numbers": out, "detail": detail}


def run_coast(recs: pd.DataFrame, rel: pd.DataFrame, folder: Path | None = None) -> dict[str, Any]:
    """Item 2: per building of B2a's 6,448, the engine's own coastal curve read at every grid
    knot (central level)."""
    from flood_lab.citywide import engine
    from flood_lab.coastal.buildings_loss import ground_points
    from flood_lab.risk import coastal_crc, crc_adapter

    folder = engine.MINE if folder is None else folder
    eal = rel["coast_eal_ratio"].to_numpy(float)
    shown = np.column_stack([rel[f"coast_ratio_{t}"].to_numpy(float) for t in (10, 100, 500)])
    sel = np.isfinite(eal) & (eal > 0) & (shown == 0).all(axis=1)
    sub = recs[sel]
    curves = engine.read_curves(folder)
    meta = engine.read_meta(folder)["coastal"]
    grid = np.asarray(meta["grid_y"], float)
    cap = float(grid[-1])
    u = 1.0 - 1.0 / grid
    picked = engine.pick(sub, curves, coastal=True)
    ground = engine.ground_m(sub)
    ffh = engine.ffh_m(sub)
    bs = sub["bs"].fillna("").to_numpy(object)
    ddf = picked["ddf"].to_numpy(object)
    sp = sub["sp"].to_numpy(object)
    docs = engine.read_save_points(sp, folder)
    rows = []
    rel_eal = eal[sel]
    for j in range(len(sub)):
        pts = engine._points(curves, ddf[j])
        depth = np.maximum(np.asarray(docs[sp[j]]["central"], float) - ground[j], 0.0)
        g = ground_points(pts, ffh[j], bs[j], engine.WET_M)
        impact = crc_adapter.impact({"id": "building", "datum": "above ground", "points": g})
        dmg = coastal_crc.evaluate(impact, depth)
        mine = coastal_crc.grid_ground_expectation(g, u, depth)
        t_first = first_damage(grid, dmg)
        d0 = zero_damage_depth(g)
        rows.append(
            {
                "bin": str(sub["bin"].iat[j]),
                "coast_eal_ratio_release": rel_eal[j],
                "coast_eal_ratio_engine": mine,
                "first_damage_grid_y": t_first,
                "onset_y": onset_return_period(grid, depth, d0),
                "zero_damage_depth_m": d0,
                "depth_500_m": float(depth[list(grid).index(SHOWN_CAP_Y)]),
                "depth_cap_m": float(depth[-1]),
                "damage_cap": float(dmg[-1]),
                "category": classify_first(t_first, cap),
            }
        )
    d = pd.DataFrame(rows)
    diff, nan_mis = _maxdiff(d["coast_eal_ratio_engine"], d["coast_eal_ratio_release"])
    cats = {str(k): int(v) for k, v in d["category"].value_counts().items()}
    conf = d["category"] == f"first damage in ({SHOWN_CAP_Y:g}, {cap:g}] y"
    numbers = {
        "buildings": int(sel.sum()),
        "grid_first_y": float(grid[0]),
        "grid_last_y": cap,
        "grid_knots_above_500": [float(t) for t in grid if t > SHOWN_CAP_Y],
        "route_eal_vs_release": {"max_abs_diff": diff, "nan_mismatch": nan_mis},
        "categories": cats,
        "confirmed_500_to_cap": int(conf.sum()),
        "first_damage_grid_y_counts": {
            f"{k:g}": int(v)
            for k, v in d["first_damage_grid_y"].dropna().value_counts().sort_index().items()
        },
        "onset_y_quantiles": quantiles(d["onset_y"].to_numpy(float)),
        "largest_eal_ratio": _f(d["coast_eal_ratio_release"].max()),
        "completion": "the last knot's depth held to non-exceedance 1 "
        "(coastal_crc.completed_from_supplied): beyond the cap the depth does not grow",
    }
    return {"numbers": numbers, "detail": d}


def run_tiers(rel: pd.DataFrame) -> dict[str, Any]:
    both = rel["tier"] == "both"
    t = rel[both].reset_index(drop=True)
    det = t["detailed_eal_usd"].to_numpy(float)
    out: dict[str, Any] = {"rows": int(both.sum())}
    ratios = {}
    for end in ("high", "low"):
        s = tier_stats(det, t[f"rain_eal_{end}_usd"].to_numpy(float))
        ratios[end] = s.pop("ratio")
        out[end] = s
    out["screening_coast_positive"] = int((t["coast_eal_usd"].fillna(0) > 0).sum())
    r_hi, r_lo = ratios["high"], ratios["low"]
    out_mask = np.isfinite(r_hi) & ((r_hi > TIER_FACTOR) | (r_hi < 1 / TIER_FACTOR))
    out_mask |= np.isfinite(r_lo) & ((r_lo > TIER_FACTOR) | (r_lo < 1 / TIER_FACTOR))
    cols = [
        "bin",
        "nta2020",
        "occupancy",
        "storeys",
        "basement",
        "ffh_m",
        "curve_id",
        "value_usd",
        "detailed_value_usd",
        "detailed_eal_usd",
        "rain_eal_low_usd",
        "rain_eal_high_usd",
        "coast_eal_usd",
        *[f"rain_{s}_class" for s in ("limited_current", "moderate_current", "extreme_2080")],
    ]
    listed = t.loc[out_mask, cols].copy()
    listed["ratio_to_high"] = r_hi[out_mask]
    listed["ratio_to_low"] = r_lo[out_mask]
    listed["value_ratio"] = listed["detailed_value_usd"] / listed["value_usd"]
    out["outside_factor_either_end"] = int(out_mask.sum())
    vr = listed["value_ratio"].to_numpy(float)
    out["listed_value_ratio_quantiles"] = quantiles(vr)
    allvr = (t["detailed_value_usd"] / t["value_usd"]).to_numpy(float)
    out["all_value_ratio_quantiles"] = quantiles(allvr)
    out["totals_usd"] = {
        "detailed_eal": float(np.nansum(det)),
        "rain_eal_low": float(t["rain_eal_low_usd"].sum()),
        "rain_eal_high": float(t["rain_eal_high_usd"].sum()),
    }
    return {"numbers": out, "detail": listed.sort_values("ratio_to_high")}


def run_wet_z(rel: pd.DataFrame) -> dict[str, Any]:
    out, frames = {}, []
    for col in ("rain_eal_high_usd", "coast_eal_usd"):
        res = wet_z(rel, col)
        z, hit = res.pop("z"), res.pop("hit")
        out[col] = res
        d = rel.reset_index(drop=True)
        f = d.loc[hit, ["bin", "nta2020", "nta2020_name", col, "value_usd", "occupancy"]].copy()
        f.insert(0, "column", col)
        f["robust_z"] = z[hit]
        frames.append(f)
    return {"numbers": out, "detail": pd.concat(frames, ignore_index=True)}


def anchor_set(aep: float):
    from flood_lab.citywide import engine

    base = engine.BASELINE
    pts = (
        engine.Point("anchor", float(aep), "P", f"B2b sensitivity: anchor at AEP {aep:g}"),
        *base.points[1:],
    )
    return engine.FrequencySet(f"anchor_{aep:.4g}", pts)


def run_sensitivity(
    recs: pd.DataFrame, rel: pd.DataFrame, curves: dict[str, Any], maps_root: Path | None
) -> dict:
    from flood_lab.assets.exposures import ONE_TO_THREE_FAMILY
    from flood_lab.citywide import engine

    value = rel["value_usd"].to_numpy(float)
    nta = rel["nta2020"].fillna("").astype(str).to_numpy(object)
    storm = engine.rain_per_storm(recs, curves)
    year = engine.rain_per_year(storm)
    route = {
        c: _maxdiff(year[c].to_numpy(float), rel[c].to_numpy(float))
        for c in (
            "rain_eal_ratio_low",
            "rain_eal_ratio_high",
            "rain_eal_ratio_low_atlas14",
            "rain_eal_ratio_high_atlas14",
            "rain_eal_ratio_high_class2_3ft",
        )
    }
    base = {e: rel[f"rain_eal_{e}_usd"].to_numpy(float) for e in ("low", "high")}
    rows: list[dict[str, Any]] = []

    def add(key: str, label: str, alt: dict[str, np.ndarray | None], how: str, note: str = ""):
        row: dict[str, Any] = {"id": key, "assumption": label, "how": how, "run": True}
        for e in ("low", "high"):
            a = alt.get(e)
            if a is None:
                row[e] = None
                continue
            row[e] = compare_totals(nta, base[e], a)
        row["note"] = note
        rows.append(row)

    add(
        "a_class2_high_3ft",
        "class-2 high end 0.9144 m instead of 0.6096 m",
        {"low": base["low"], "high": rel["rain_eal_high_class2_3ft_usd"].to_numpy(float)},
        "release column rain_eal_high_class2_3ft_usd (low end unchanged by construction)",
    )
    add(
        "b_atlas14",
        "Atlas 14 frequencies instead of the City's",
        {
            "low": rel["rain_eal_low_atlas14_usd"].to_numpy(float),
            "high": rel["rain_eal_high_atlas14_usd"].to_numpy(float),
        },
        "release columns rain_eal_*_atlas14_usd",
    )
    for aep in ANCHORS:
        try:
            y = engine.rain_per_year(storm, (anchor_set(aep),))
        except Exception as exc:  # noqa: BLE001 - reported, not hidden
            rows.append(
                {
                    "id": f"c_anchor_{aep:.4g}",
                    "assumption": f"zero-damage anchor at AEP {aep:.4g} instead of 0.5",
                    "run": False,
                    "note": f"the engine refused: {type(exc).__name__}: {exc}",
                }
            )
            continue
        add(
            f"c_anchor_{aep:.4g}",
            f"zero-damage anchor at AEP {aep:.4g} instead of 0.5",
            {e: y[f"rain_eal_ratio_{e}"].to_numpy(float) * value for e in ("low", "high")},
            "engine.rain_per_year with a frequency set whose anchor AEP is changed",
        )
    # (d) basement code outside 1-3 family
    cls = recs["cls"].fillna("").astype(str).str.strip().to_numpy(object)
    one3 = np.isin(cls, ONE_TO_THREE_FAMILY)
    bsp = recs["bsp"].fillna("").astype(str).to_numpy(object)
    bs = recs["bs"].fillna("").astype(str).to_numpy(object)
    literal = (bsp != "") & ~one3 & (bs == "Y")
    d_counts = {
        "pluto_code_used": int((bsp != "").sum()),
        "pluto_code_outside_1_3_family": int(((bsp != "") & ~one3).sum()),
        "pluto_code_outside_1_3_family_with_basement": int(literal.sum()),
        "city_flag_basement_outside_1_3_family": int(((bsp == "") & ~one3 & (bs == "Y")).sum()),
        "city_flag_basement_outside_1_3_family_with_rain_loss": int(
            ((bsp == "") & ~one3 & (bs == "Y") & (np.nan_to_num(base["high"]) > 0)).sum()
        ),
    }
    if literal.any():
        r2 = recs.copy()
        r2.loc[literal, "bs"] = "N"
        y = engine.rain_per_year(engine.rain_per_storm(r2, curves), (engine.BASELINE,))
        add(
            "d_pluto_basement_outside_1_3",
            "PLUTO basement code outside 1-3 family read as no basement",
            {e: y[f"rain_eal_ratio_{e}"].to_numpy(float) * value for e in ("low", "high")},
            "records with bs set to N, through the engine",
        )
    else:
        rows.append(
            {
                "id": "d_pluto_basement_outside_1_3",
                "assumption": "PLUTO basement code outside 1-3 family read as no basement",
                "run": False,
                "note": "touches 0 buildings: rule A-5 (assets.exposures.pluto_basement) uses the "
                "PLUTO code only on single-building lots of a 1-3 family class; elsewhere the "
                "city's subgrade flag decides",
            }
        )
    variant = (bsp == "") & ~one3 & (bs == "Y")
    if variant.any():
        r2 = recs.copy()
        r2.loc[variant, "bs"] = "N"
        y = engine.rain_per_year(engine.rain_per_storm(r2, curves), (engine.BASELINE,))
        add(
            "d_variant_city_flag_outside_1_3",
            "variant (not the plan's wording): a basement from the city's subgrade flag outside "
            "1-3 family classes read as no basement",
            {e: y[f"rain_eal_ratio_{e}"].to_numpy(float) * value for e in ("low", "high")},
            "records with bs set to N, through the engine",
            "the closest reading of the data card's 'unverified outside 1-3 family' that touches "
            "buildings; class from the record's PLUTO building class",
        )
    radius = run_radius(recs, rel, curves, maps_root)
    for r_m, alt in radius["alternatives"].items():
        if alt is None:
            continue
        add(
            f"e_radius_{r_m:g}m",
            f"search radius {r_m:g} m instead of 10 m (rule M-2, NEAR_M)",
            alt,
            "page_mine.classes_near on the flood map polygons at the release's points, the "
            "records' classes replaced, through the engine",
            radius["notes"].get(r_m, ""),
        )
    if radius.get("not_run"):
        rows.append(
            {
                "id": "e_radius",
                "assumption": "the 10 m search radius (rule M-2, NEAR_M; the plan says M-1)",
                "run": False,
                "note": radius["not_run"],
            }
        )
    return {
        "numbers": {
            "route_vs_release": {
                c: {"max_abs_diff": d, "nan_mismatch": n} for c, (d, n) in route.items()
            },
            "basement_counts": d_counts,
            "baseline_usd": {e: float(np.nansum(base[e])) for e in ("low", "high")},
            "radius": radius["numbers"],
        },
        "rows": rows,
    }


#: search radii tried against the page's 10 m (rule M-2, ``page_mine.NEAR_M``) [P]; a radius
#: below 10 m only shrinks the set of wet buildings, all of which have a page record; a larger one
#: would wet buildings that have no record (no curve inputs), so it is not run
RADII_M = (0.0, 5.0)


def run_radius(
    recs: pd.DataFrame, rel: pd.DataFrame, curves: dict[str, Any], maps_root: Path | None
) -> dict[str, Any]:
    """Classes of every record redone at other search radii from the flood map polygons in the
    cache (``page_mine.classes_near``, the page's own rule), first at 10 m to show the route gives
    the records' classes; then rain EAL in dollars through the engine."""
    import geopandas as gpd

    from flood_lab import page_mine
    from flood_lab.citywide import engine
    from flood_lab.curves.readers import FOOT_M
    from flood_lab.sources import nyc_flood_maps

    out: dict[str, Any] = {"alternatives": {}, "notes": {}, "numbers": {}}
    if maps_root is None:
        out["not_run"] = "no cache folder with the City's stormwater flood maps was given"
        return out
    if not (Path(maps_root) / nyc_flood_maps.SOURCE_ID).is_dir():
        out["not_run"] = f"no {nyc_flood_maps.SOURCE_ID} folder in {maps_root}"
        return out
    try:
        paths_ = {
            sid: nyc_flood_maps.source_path(nyc_flood_maps.SCENARIOS[sid], maps_root)
            for sid in page_mine.SCENARIO_ORDER
        }
    except (FileNotFoundError, OSError) as exc:
        out["not_run"] = f"flood map polygons not found in {maps_root}: {exc}"
        return out
    lat = rel["lat"].to_numpy(float)
    lon = rel["lon"].to_numpy(float)
    pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326)
    pts = pts.to_crs(nyc_flood_maps.SOURCE_CRS).values
    radii = (page_mine.NEAR_M, *RADII_M)
    cls = {r: np.zeros((len(recs), len(page_mine.SCENARIO_ORDER)), int) for r in radii}
    tid = {r: np.zeros((len(recs), len(page_mine.SCENARIO_ORDER)), int) for r in radii}
    for k, sid in enumerate(page_mine.SCENARIO_ORDER):
        poly = nyc_flood_maps.read_polygons(paths_[sid])
        for r in radii:
            c, t = page_mine.classes_near(pts, poly, r / FOOT_M)
            cls[r][:, k], tid[r][:, k] = c, t.astype(int)
    mapped = np.column_stack([recs[f"c_{k}"].to_numpy(int) for k in range(len(engine.SCENARIOS))])
    tidal = np.column_stack(
        [recs[f"t_{k}"].fillna(0).to_numpy(int) for k in range(len(engine.SCENARIOS))]
    )
    out["numbers"]["route_10m_class_mismatch"] = int((cls[page_mine.NEAR_M] != mapped).sum())
    out["numbers"]["route_10m_tidal_mismatch"] = int((tid[page_mine.NEAR_M] != tidal).sum())
    out["numbers"]["polygons_from"] = str(maps_root)
    value = rel["value_usd"].to_numpy(float)
    wet = {}
    for r in radii:
        wet[f"{r:g}m"] = {
            sid: int((cls[r][:, k] > 0).sum()) for k, sid in enumerate(page_mine.SCENARIO_ORDER)
        }
    out["numbers"]["wet_records_by_scenario"] = wet
    for r in RADII_M:
        r2 = recs.copy()
        for k in range(len(engine.SCENARIOS)):
            r2[f"c_{k}"] = cls[r][:, k]
            r2[f"t_{k}"] = tid[r][:, k]
        y = engine.rain_per_year(engine.rain_per_storm(r2, curves), (engine.BASELINE,))
        out["alternatives"][r] = {
            e: y[f"rain_eal_ratio_{e}"].to_numpy(float) * value for e in ("low", "high")
        }
        out["notes"][r] = (
            f"wet records by scenario at {r:g} m: {wet[f'{r:g}m']} (10 m: {wet['10m']})"
        )
    out["numbers"]["larger_radius"] = (
        "not run: a radius above 10 m would wet buildings that have no page record (records are "
        "written only for buildings wet within 10 m, in the study area or in the coastal area)"
    )
    return out


# --- record --------------------------------------------------------------------------------------


def _route_ok(route: dict[str, Any]) -> bool:
    return all(v["max_abs_diff"] <= ROUTE_ATOL and v["nan_mismatch"] == 0 for v in route.values())


def checks(res: dict[str, Any]) -> list[Check]:
    fill = res["fill"]["numbers"]
    coast = res["coast"]["numbers"]
    sens = res["sensitivity"]["numbers"]
    tiers = res["tiers"]["numbers"]
    wz = res["wet_z"]["numbers"]
    out = [
        Check(
            "route_rain_vs_release",
            "The engine run here gives the release's rain EAL ratios (low, high, Atlas 14, class 2 "
            "at 3 ft) for every building",
            _route_ok(sens["route_vs_release"]),
            value=max(v["max_abs_diff"] for v in sens["route_vs_release"].values()),
            threshold=ROUTE_ATOL,
            unit="ratio",
        ),
        Check(
            "route_fill_vs_release",
            "The current fill rule run here gives the release's avoided ratios (low, high)",
            _route_ok(fill["route_current_vs_release"]),
            value=max(v["max_abs_diff"] for v in fill["route_current_vs_release"].values()),
            threshold=ROUTE_ATOL,
            unit="ratio",
        ),
        Check(
            "route_canarsie_demo",
            f"The current rule gives Canarsie's ({CANARSIE_NTA}) median fill break-even of the "
            f"demo, ${CANARSIE_DEMO_USD:,.0f}",
            bool(fill["canarsie"]["reproduces_demo"]),
            value=fill["canarsie"][f"nta {CANARSIE_NTA}"]["current_low"]["median_usd"],
            threshold=CANARSIE_DEMO_USD,
            unit="USD",
        ),
        Check(
            "route_coast_vs_release",
            "The storm-tide EAL recomputed here from the per-building curve equals the release's",
            _route_ok({"c": coast["route_eal_vs_release"]}),
            value=coast["route_eal_vs_release"]["max_abs_diff"],
            threshold=ROUTE_ATOL,
            unit="ratio",
        ),
        Check(
            "fill_n_high_zero",
            "Fill-N [P]: buildings whose avoided ratio at the high end is 0 (current rule: "
            f"{fill['current']['high']['avoided_ratio_zero']:,})",
            None,
            value=fill["fill_n"]["high"]["avoided_ratio_zero"],
            proposed=True,
            note="what-if; no pass mark",
            unit="buildings",
        ),
        Check(
            "coast_first_damage_beyond_500",
            "Storm tide: of the buildings with a loss per year and zero damage at 10, 100 and "
            "500 years, those whose first damage on the grid lies in (500 y, the grid's cap]",
            None,
            value=coast["confirmed_500_to_cap"],
            note=f"of {coast['buildings']:,}; categories {coast['categories']}",
            unit="buildings",
        ),
        Check(
            "tiers_outside_factor",
            "Two tiers: buildings whose detailed / screening rain EAL lies outside a factor of "
            f"{TIER_FACTOR:g} at either end",
            None,
            value=tiers["outside_factor_either_end"],
            threshold=f"screen, no pass mark; factor {TIER_FACTOR:g} [P]",
            proposed=True,
            unit="buildings",
        ),
    ]
    for col, w in wz.items():
        out.append(
            Check(
                f"wet_z_{col}",
                f"Within each NTA, wet buildings ({col} > 0) whose robust z-score is above "
                f"{Z_LIMIT:g}; NTAs with fewer than {MIN_WET} wet buildings not screened",
                None,
                value=w["flagged"],
                threshold=f"screen, no pass mark; |z| > {Z_LIMIT:g} [P]",
                proposed=True,
                note=f"{w['screened']:,} screened of {w['wet']:,} wet; "
                f"{len(w['ntas_not_screened'])} NTAs not screened",
                unit="buildings",
            )
        )
    for row in res["sensitivity"]["rows"]:
        if not row.get("run"):
            out.append(
                Check(
                    f"sens_{row['id']}",
                    f"Sensitivity: {row['assumption']}",
                    None,
                    threshold="not run",
                    note=row["note"],
                )
            )
            continue
        hi = row["high"]
        out.append(
            Check(
                f"sens_{row['id']}",
                f"Sensitivity: {row['assumption']} (change of the city rain total, high end, %)",
                None,
                value=hi["change_pct"],
                note=f"NTA rank correlation with the baseline {hi['nta_spearman']}; {row['how']}",
                unit="%",
            )
        )
    return out


def markdown(res: dict[str, Any], release: str) -> str:
    fill = res["fill"]["numbers"]
    coast = res["coast"]["numbers"]
    tiers = res["tiers"]["numbers"]
    wz = res["wet_z"]["numbers"]
    lines = [
        f"# B2b what-if analysis of {release}",
        "",
        "Generated by `python -m flood_lab.checks.v_sensitivity`; the record "
        f"`site/flood/tests/records/{RECORD_ID}.json` holds the same numbers.",
        "",
        "## 1. Basement fill",
        "",
        "| Rule | End | Avoided $/yr | Avoided 0 | Negative | Break-even > 0 | Q25 | Median "
        "| Q75 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rule in ("current", "fill_n"):
        for e in ("low", "high"):
            x = fill[rule][e]
            b = x["break_even"]
            lines.append(
                f"| {rule} | {e} | {x['avoided_usd_total']:,.0f} | {x['avoided_ratio_zero']:,} | "
                f"{x['avoided_ratio_negative']:,} | {b['positive']:,} | {b['q25_usd'] or 0:,.0f} "
                f"| {b['median_usd'] or 0:,.0f} | {b['q75_usd'] or 0:,.0f} |"
            )
    lines += [
        "",
        f"In scope {fill['applies']:,}; changed by fill-N {fill['buildings_changed']:,}; same B "
        f"and N curve {fill['same_b_and_n_curve']:,}.",
        "",
        "## 2. Storm tide",
        "",
        f"{coast['buildings']:,} buildings; categories {coast['categories']}.",
        "",
        "## 3. Two tiers",
        "",
        f"{tiers['rows']:,} rows; outside a factor of {TIER_FACTOR:g}: "
        f"{tiers['outside_factor_either_end']:,}; Spearman high {tiers['high']['spearman']}, "
        f"low {tiers['low']['spearman']}.",
        "",
        "## 4. Wet-only neighbourhood screen",
        "",
    ]
    for col, w in wz.items():
        lines.append(f"- {col}: {w['flagged']:,} flagged of {w['screened']:,} screened")
    lines += ["", "## 5. Sensitivity", "", "| Assumption | Low % | High % | NTA rho high |"]
    lines += ["| --- | ---: | ---: | ---: |"]
    for row in res["sensitivity"]["rows"]:
        if not row.get("run"):
            lines.append(f"| {row['assumption']} | not run | | |")
            continue
        lo, hi = row["low"], row["high"]
        lines.append(
            f"| {row['assumption']} | {lo['change_pct']:.2f} | {hi['change_pct']:.2f} | "
            f"{hi['nta_spearman']:.4f} |"
        )
    return "\n".join(lines) + "\n"


def _jsonable(x: Any) -> Any:
    return json.loads(json.dumps(x, default=lambda v: _f(v) if np.isscalar(v) else str(v)))


def build_record(res: dict[str, Any], meta: dict[str, Any], release_dir: Path) -> Record:
    inputs = []
    for name in (TABLE, META, CARD):
        p = release_dir / name
        if p.is_file():
            inputs.append(
                Input(
                    f"{meta.get('release', release_dir.name)}/{name}",
                    sha256_file(p),
                    p.stat().st_size,
                )
            )
    params = [
        Parameter("tier_factor", TIER_FACTOR, "P", "plan-validation-tier.md §5.5"),
        Parameter("tier_near", TIER_NEAR, "P", "brief of stage B2b"),
        Parameter("robust_z_limit", Z_LIMIT, "P", "plan-validation-tier.md §5.3"),
        Parameter("mad_scale", MAD_SCALE, "S", "normal-consistency constant of the MAD"),
        Parameter("min_wet_per_nta", MIN_WET, "P", "brief of stage B2b"),
        Parameter("anchor_aeps", list(ANCHORS), "P", "brief of stage B2b"),
        Parameter("route_atol", ROUTE_ATOL, "P", "brief of stage B2b"),
        Parameter(
            "fill_annuity_factor",
            meta["measures"]["fill"]["annuity_factor"],
            "P",
            "meta.json measures.fill (7% [S], life 30 y [P])",
        ),
        Parameter("fill_n_rule", "basement_fill on the N curve", "P", "brief of stage B2b"),
    ]
    numbers = {
        "release": meta.get("release"),
        "release_commit": meta.get("commit"),
        "release_versions": meta.get("versions"),
        "checker_commit": vp._commit(),
        "fill": res["fill"]["numbers"],
        "coast_first_damage": res["coast"]["numbers"],
        "tiers": res["tiers"]["numbers"],
        "wet_z": res["wet_z"]["numbers"],
        "sensitivity": res["sensitivity"]["numbers"],
        "timing_s": res["timing_s"],
    }
    listed = res["tiers"]["detail"]
    tables = {
        "sensitivity": res["sensitivity"]["rows"],
        "tiers_outside_factor": listed.head(50).to_dict("records"),
    }
    return Record(
        id=RECORD_ID,
        stage=STAGE,
        title=f"What-if analysis of the citywide flood release {meta.get('release', '')} (B2b)",
        inputs=inputs,
        parameters=params,
        numbers=_jsonable(numbers),
        tables=_jsonable(tables),
        checks=checks(res),
        notes=[
            "Re-runs the builder's engine with one assumption changed; never changes the release "
            "or the builder's defaults.",
            "Each route is first shown to give the release's own columns (route_* checks).",
            "The detailed tier (Brooklyn F4/F6) is a different model: 150 catalogue storms run "
            "through a 2D model, depths at the walls; the screening figure reads the City's "
            "depth classes at three frequencies. Their ratio is a comparison, not an error.",
            "Fill-N is a what-if [P], not a rule of the release.",
            "The judgement is Yuri's.",
        ],
    )


def run(
    release: Path, maps_root: Path | None = None
) -> tuple[dict[str, Any], dict[str, Any], pd.DataFrame]:
    from flood_lab.citywide import engine

    meta = json.loads((release / META).read_text(encoding="utf-8"))
    table = pd.read_parquet(release / TABLE)
    table["bin"] = table["bin"].astype(str)
    t0 = time.time()
    recs = engine.read_records()
    curves = engine.read_curves()
    rel = joined(recs, table)
    timing = {}
    res: dict[str, Any] = {}
    factor = float(meta["measures"]["fill"]["annuity_factor"])
    res["fill"] = run_fill(recs, rel, curves, factor)
    timing["fill"] = round(time.time() - t0, 1)
    res["coast"] = run_coast(recs, rel)
    timing["coast"] = round(time.time() - t0 - sum(timing.values()), 1)
    res["tiers"] = run_tiers(rel)
    res["wet_z"] = run_wet_z(rel)
    res["sensitivity"] = run_sensitivity(recs, rel, curves, maps_root)
    timing["sensitivity"] = round(time.time() - t0 - sum(timing.values()), 1)
    res["timing_s"] = timing
    return res, meta, table


def _csv(path: Path, df: pd.DataFrame) -> None:
    write_text_atomic(path, df.to_csv(index=False))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", type=Path, required=True, help="release folder")
    ap.add_argument("--out", type=Path, default=OUT, help="folder for the CSVs and summary")
    ap.add_argument("--records", type=Path, default=paths.RECORDS, help="folder for the record")
    ap.add_argument(
        "--maps-cache",
        type=Path,
        default=None,
        help="flood cache folder holding the City's stormwater flood maps (for the search radius); "
        "default: the flood cache ($FLOOD_CACHE or data/cache/flood)",
    )
    args = ap.parse_args(argv)
    from flood_lab import cache

    maps_root = args.maps_cache or cache.root()
    res, meta, _ = run(args.release, maps_root)
    _csv(args.out / "fill.csv", res["fill"]["detail"])
    _csv(args.out / "coast_first_damage.csv", res["coast"]["detail"])
    _csv(args.out / "tiers_outside_factor.csv", res["tiers"]["detail"])
    _csv(args.out / "wet_z_flagged.csv", res["wet_z"]["detail"])
    release = str(meta.get("release", args.release.name))
    write_text_atomic(args.out / MD_NAME, markdown(res, release))
    record = build_record(res, meta, args.release)
    path = record.write(args.records)
    print(json.dumps(record.numbers, indent=1)[:20000])
    print(json.dumps(record.tables["sensitivity"], indent=1))
    print(f"record {path}\nfolder {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
