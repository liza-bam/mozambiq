"""B3: plausibility checks of the Brooklyn flood study's own outputs, F6 to F9.

    uv run --extra flood python -m flood_lab.checks.v_brooklyn [--site <site/flood/data>]
        [--event-losses <parquet>] [--out <dir>] [--records <dir>]

Plan: ``docs/validation/plan-validation-tier.md`` §3, §5 and §7 (decision 2: Brooklyn's own outputs
get their own checks). The checks read what F6 to F9 published, as a user would: the committed
files under ``site/flood/data/f6`` to ``f9`` (and the asset coordinates in ``assets_oed.csv``),
plus, where it exists, F6's full building event-loss table in the cache
(``data/cache/flood/f6/event_losses_buildings_main.parquet``, not committed). They never import the
code that built those outputs (``flood_lab.risk``, ``flood_lab.triggers``, ``flood_lab.emulator``):
only ``flood_lab.records``, ``flood_lab.paths`` and ``lab_common``. Every rule recomputed here is
written out from ``docs/algorithms.md`` §15–§34 and ``docs/flood/loss-rules.md``.

Every check returns a ``Result``: its kind (an *invariant* must flag nothing; a *screen* lists what
deserves a look and has no pass mark), its rule, its threshold with tag ([P] placeholder, [S]
sourced), how many items it examined and flagged, and the flagged items with the values behind
each flag. A rule the published outputs cannot answer is returned as "not checked" with the reason.

Writes the record ``site/flood/tests/records/v-brooklyn.json``, a CSV of every flagged item and a
short summary (``data/cache/flood/validation/b3/``, git-ignored). A check never says "valid": the
judgement is Yuri's (plan §3).
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.records import Check, Input, Parameter, Record, sha256_file
from lab_common.io import write_text_atomic

RECORD_ID = "v-brooklyn"
STAGE = "B3"
SITE_DATA = paths.SITE / "data"
EVENT_LOSSES = paths.CACHE / "f6" / "event_losses_buildings_main.parquet"
OUT = paths.CACHE / "validation" / "b3"
CSV_NAME = "v_brooklyn_flagged.csv"
MD_NAME = "v_brooklyn_summary.md"

#: published files read (relative to site/flood/data)
FILES = {
    "buildings": "f6/buildings.csv",
    "substations": "f6/substations.csv",
    "sub_events": "f6/substation_event_losses.csv",
    "annual": "f6/annual_losses.csv",
    "metrics6": "f6/metrics.json",
    "oed": "assets_oed.csv",
    "fm8": "f7/buildings_fm8.csv",
    "sub_measures": "f7/substation_measures.csv",
    "avoided": "f7/annual_avoided.csv",
    "metrics7": "f7/metrics.json",
    "results8": "f8/results.json",
    "years_solver": "f8/years_solver.csv",
    "years_extended": "f8/years_extended.csv",
    "years_more_years": "f8/years_more_years.csv",
    "years_emulator_on_runs": "f8/years_emulator_on_runs.csv",
    "day_indices": "f8/day_indices.csv",
    "fused": "f8/fused.csv",
    "day_by_source": "f8/day_by_source.csv",
    "scores9": "f9/scores.json",
    "extended9": "f9/extended.json",
}

#: rules stated by the study (read in loss-rules.md and algorithms.md, not in its code)
DRY_M = 0.05  # BD-6, accepted CH-34
MINUS_4FT_M = -1.2192  # BD-3: the curve's lowest point, -4 ft
RETURN_PERIODS_T = (10, 100, 500)  # per-asset depth and loss columns of F6
FAMILIES = ("low", "high", "williams_min", "bor")  # C-3
FLOOD_P = 0.5  # algorithms.md §34: flood day at fused P >= 0.5
MIN_SHARE = 0.1  # algorithms.md §31: payout at the attachment, share of the limit
INDICES = ("a_share", "b_largest_m2", "c_sensors", "d_peak_1h_mm")
VOTE_SOURCES = ("nfip", "s311", "floodnet", "storm_events", "groundsource")

#: tolerances [P] (brief of stage B3)
RTOL = 1e-9  # recomputed sums and figures, relative
ATOL_USD = 1e-2  # dollars printed to 12 significant digits in the CSVs
RATIO_TOL = 1e-12  # damage ratios: bounds and monotonicity
LOSS_RTOL = 1e-6  # loss = ratio x value, relative
FFH_ROUND_M = 1e-3  # first-floor height is published to the millimetre
AVOIDED_RTOL = 1e-12  # avoided loss below 0 beyond this share of the baseline (B3 brief)
PROB_ATOL = 1e-9  # exceedance probabilities and shares of years
TRIGGER_RTOL = 1e-9  # an index "meets" its attachment within this relative rounding
DAY_RTOL = 1e-5  # f8/day_indices.csv prints indices to 6 significant digits
#: screens [P] (plan §5.3, thresholds accepted as a start on 12 Dec 2026)
TOP_SHARE = 0.001
Z_LIMIT = 4.0
MAD_SCALE = 1.4826
LONE_RADIUS_M = 50.0


@dataclass
class Result:
    """One check's outcome. ``flagged`` has columns item, reason, size (for ordering), values."""

    id: str
    stage: str  # F6, F7, F8 or F9
    kind: str  # "invariant" or "screen"
    rule: str
    threshold: str = ""
    tag: str = ""  # "P", "S" or ""
    n_examined: int = 0
    n_flagged: int = 0
    flagged: pd.DataFrame = field(default_factory=lambda: _empty())
    checked: bool = True
    note: str = ""
    numbers: dict[str, Any] = field(default_factory=dict)

    def examples(self, k: int = 3) -> list[dict[str, Any]]:
        if self.flagged.empty:
            return []
        order = self.flagged.sort_values("size", ascending=False, kind="stable")
        return [
            {"item": r.item, "reason": r.reason, "values": r.values}
            for r in order.head(k).itertuples()
        ]


def _empty() -> pd.DataFrame:
    return pd.DataFrame({"item": [], "reason": [], "size": [], "values": []})


def _plain(x: Any) -> Any:
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def flag_rows(
    df: pd.DataFrame, mask: Any, item: Any, cols: list[str], reason: Any, size: Any = None
) -> pd.DataFrame:
    """The flagged rows of ``df`` under ``mask``: an item label (a column name or an array), a
    reason (text or an array), a size used to order them (larger first) and the values of
    ``cols``."""
    m = np.asarray(mask, bool)
    if not m.any():
        return _empty()
    sub = df.loc[m]
    values = [{k: _plain(v) for k, v in row.items()} for row in sub[cols].to_dict("records")]
    if isinstance(item, str):
        items = sub[item].astype(str).to_numpy()
    else:
        items = np.asarray(item, dtype=object)[m]
    if isinstance(reason, pd.Series | np.ndarray):
        reasons = np.asarray(reason, dtype=object)[m]
    else:
        reasons = np.full(int(m.sum()), reason, dtype=object)
    sizes = np.zeros(int(m.sum())) if size is None else np.asarray(size, float)[m]
    return pd.DataFrame({"item": items, "reason": reasons, "size": sizes, "values": values})


def flag_list(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Flagged items given as dictionaries with item, reason, size and values."""
    if not rows:
        return _empty()
    return pd.DataFrame(
        {
            "item": [str(r["item"]) for r in rows],
            "reason": [r["reason"] for r in rows],
            "size": [float(r.get("size", 0.0)) for r in rows],
            "values": [{k: _plain(v) for k, v in r["values"].items()} for r in rows],
        }
    )


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    frames = [f for f in frames if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else _empty()


def _num(df: pd.DataFrame, col: str) -> np.ndarray:
    return pd.to_numeric(df[col], errors="coerce").to_numpy(float)


def close(a: Any, b: Any, rtol: float = RTOL, atol: float = ATOL_USD) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return np.abs(a - b) <= atol + rtol * np.maximum(np.abs(a), np.abs(b))


def not_checked(id_: str, stage: str, kind: str, rule: str, why: str) -> Result:
    return Result(id=id_, stage=stage, kind=kind, rule=rule, checked=False, note=why)


# --- inputs --------------------------------------------------------------------------------------


@dataclass
class Data:
    """The published outputs of F6 to F9, as read from disk. ``events`` is the cache's building
    event-loss table (None when absent); ``coords`` maps LocNumber to projected x, y (metres)."""

    buildings: pd.DataFrame
    substations: pd.DataFrame
    sub_events: pd.DataFrame
    annual: pd.DataFrame
    metrics6: dict[str, Any]
    fm8: pd.DataFrame
    sub_measures: pd.DataFrame
    avoided: pd.DataFrame
    metrics7: dict[str, Any]
    results8: dict[str, Any]
    years: dict[str, pd.DataFrame]
    day_indices: pd.DataFrame
    fused: pd.DataFrame
    day_by_source: pd.DataFrame
    scores9: dict[str, Any]
    extended9: dict[str, Any]
    events: pd.DataFrame | None = None
    coords: pd.DataFrame | None = None


def load(site: Path = SITE_DATA, event_losses: Path | None = EVENT_LOSSES) -> Data:
    def csv(key: str, **kw: Any) -> pd.DataFrame:
        return pd.read_csv(site / FILES[key], **kw)

    def js(key: str) -> dict[str, Any]:
        return json.loads((site / FILES[key]).read_text(encoding="utf-8"))

    ids = {"LocNumber": str}
    oed = csv("oed", dtype=ids, usecols=["LocNumber", "lab_x_m", "lab_y_m"])
    events = None
    if event_losses is not None and Path(event_losses).is_file():
        events = pd.read_parquet(event_losses)
    return Data(
        buildings=csv("buildings", dtype={**ids, "basement": str, "failure": str}),
        substations=csv("substations", dtype=ids),
        sub_events=csv("sub_events", dtype=ids),
        annual=csv("annual"),
        metrics6=js("metrics6"),
        fm8=csv("fm8", dtype=ids),
        sub_measures=csv("sub_measures", dtype=ids),
        avoided=csv("avoided"),
        metrics7=js("metrics7"),
        results8=js("results8"),
        years={
            s: csv(f"years_{s}") for s in ("solver", "extended", "more_years", "emulator_on_runs")
        },
        day_indices=csv("day_indices"),
        fused=csv("fused"),
        day_by_source=csv("day_by_source"),
        scores9=js("scores9"),
        extended9=js("extended9"),
        events=events,
        coords=oed.rename(columns={"lab_x_m": "x", "lab_y_m": "y"}),
    )


def in_sums(b: pd.DataFrame) -> pd.DataFrame:
    """Buildings in F6's sums: no failure reason and an event-table EAL."""
    fail = b["failure"].fillna("").astype(str)
    return b[(fail == "") & b["eal_event_table"].notna()].reset_index(drop=True)


def joined_events(d: Data) -> pd.DataFrame:
    """The event table with each building's first-floor height, basement and mid value."""
    assert d.events is not None
    cols = ["LocNumber", "ffh_m", "basement", "value_mid_usd_2026"]
    e = d.events.merge(d.buildings[cols], left_on="component_id", right_on="LocNumber", how="left")
    e["clamped"] = np.isclose(e["intensity"].to_numpy(float), MINUS_4FT_M, rtol=0, atol=1e-9)
    e["wall_m"] = e["intensity"] + e["ffh_m"]
    e["item"] = e["component_id"].astype(str) + "|" + e["event_id"].astype(str)
    return e


EVENTS_MISSING = (
    "F6's building event-loss table (cache data/cache/flood/f6/event_losses_buildings_main"
    ".parquet) is not committed and was not found; the published per-building columns do not "
    "carry per-storm depths"
)


# --- F6: losses without hazard (invariants) ------------------------------------------------------


def f6_loss_without_wet_run(d: Data) -> Result:
    b = in_sums(d.buildings)
    eal, eal_p = _num(b, "eal_event_table"), _num(b, "eal_point")
    rr = _num(b, "runs_read")
    hit = ((eal > 0) | (eal_p > 0)) & (rr == 0)
    return Result(
        id="f6_loss_without_wet_run",
        stage="F6",
        kind="invariant",
        rule=(
            "A building in the sums with eal_event_table or eal_point above 0 while runs_read is "
            "0 (no catalogue run brought 0.05 m or more to its walls, BD-6)"
        ),
        threshold="0 flagged",
        n_examined=len(b),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            b,
            hit,
            "LocNumber",
            ["eal_event_table", "eal_point", "runs_read", "runs_no_loss"],
            "loss with no wet run",
            eal,
        ),
    )


def f6_event_loss_dry_wall(d: Data) -> Result:
    rule = (
        "A row of the building event-loss table with loss above 0 while the depth at the wall "
        "(intensity + first-floor height) is under 0.05 m (BD-6), or a row read at the -4 ft "
        "clamp (BD-3) on a building whose basement is not Y"
    )
    if d.events is None:
        return not_checked("f6_event_loss_dry_wall", "F6", "invariant", rule, EVENTS_MISSING)
    e = joined_events(d)
    loss = _num(e, "loss")
    wall = _num(e, "wall_m")
    clamped = e["clamped"].to_numpy(bool)
    bsmt = e["basement"].fillna("").astype(str).to_numpy()
    dry = ~clamped & (wall < DRY_M - FFH_ROUND_M)
    bad_clamp = clamped & (bsmt != "Y")
    hit = (loss > 0) & (dry | bad_clamp)
    reason = np.where(dry, "loss with the wall depth under 0.05 m", "-4 ft read without basement")
    return Result(
        id="f6_event_loss_dry_wall",
        stage="F6",
        kind="invariant",
        rule=rule,
        threshold="0 flagged; wall depth tolerance 1 mm (heights published to the mm) [P]",
        tag="P",
        n_examined=len(e),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            e, hit, "item", ["intensity", "ffh_m", "wall_m", "basement", "loss"], reason, loss
        ),
        numbers={
            "rows_read_at_minus_4ft": int(clamped.sum()),
            "smallest_wall_depth_m_not_clamped": float(np.nanmin(wall[~clamped]))
            if (~clamped).any()
            else None,
        },
    )


def f6_loss_without_any_storm(d: Data) -> Result:
    rule = (
        "A building with eal_event_table above 0 and no row in the event-loss table: every "
        "storm's wall depth below 0.05 m, so it reads as dry in every storm"
    )
    if d.events is None:
        return not_checked("f6_loss_without_any_storm", "F6", "invariant", rule, EVENTS_MISSING)
    b = in_sums(d.buildings)
    present = b["LocNumber"].isin(set(d.events["component_id"].astype(str)))
    eal = _num(b, "eal_event_table")
    hit = (eal > 0) & ~present.to_numpy()
    return Result(
        id="f6_loss_without_any_storm",
        stage="F6",
        kind="invariant",
        rule=rule,
        threshold="0 flagged",
        n_examined=len(b),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            b, hit, "LocNumber", ["eal_event_table", "runs_read"], "loss, never wet", eal
        ),
        numbers={"buildings_with_rows": int(present.sum())},
    )


def f6_loss_at_t_without_depth(d: Data) -> Result:
    frames = []
    n = 0
    for name, df, extra in (
        ("building", in_sums(d.buildings), []),
        ("substation", d.substations.reset_index(drop=True), ["family"]),
    ):
        for t in RETURN_PERIODS_T:
            dep, loss = _num(df, f"depth_{t}y_point"), _num(df, f"loss_{t}y_point")
            hit = (loss > 0) & (dep < DRY_M)
            n += int((~np.isnan(loss)).sum())
            item = df["LocNumber"].astype(str).to_numpy() + f"|{t}y"
            frames.append(
                flag_rows(
                    df,
                    hit,
                    item,
                    [*extra, f"depth_{t}y_point", f"loss_{t}y_point"],
                    f"{name}: loss at 1 in {t} with depth under 0.05 m",
                    loss,
                )
            )
    flagged = _concat(frames)
    return Result(
        id="f6_loss_at_t_without_depth",
        stage="F6",
        kind="invariant",
        rule=(
            "loss_{10,100,500}y_point above 0 while depth_{T}y_point is under 0.05 m (BD-6), "
            "buildings in the sums and every substation row (four families)"
        ),
        threshold="0 flagged",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f6_substation_dry(d: Data) -> Result:
    s = d.sub_events.reset_index(drop=True)
    raw, used = _num(s, "depth_raw_m"), _num(s, "depth_used_m")
    ratio, loss = _num(s, "damage_ratio"), _num(s, "loss_usd_2026")
    expect = np.where(raw >= DRY_M, raw, 0.0)
    wrong_used = ~close(used, expect, rtol=0, atol=1e-12)
    dry_loss = (used < DRY_M) & ((loss > 0) | (ratio > 0))
    hit = wrong_used | dry_loss
    reason = np.where(dry_loss, "substation loss with lead depth under 0.05 m", "depth_used")
    item = s["event_id"].astype(str) + "|" + s["LocNumber"].astype(str) + "|" + s["family"]
    return Result(
        id="f6_substation_dry",
        stage="F6",
        kind="invariant",
        rule=(
            "Substation event rows: depth_used_m equals depth_raw_m when that is 0.05 m or more "
            "and 0 below (BD-6); no ratio or loss above 0 where depth_used_m is under 0.05 m"
        ),
        threshold="0 flagged",
        n_examined=len(s),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            s,
            hit,
            item.to_numpy(),
            ["depth_raw_m", "depth_used_m", "damage_ratio", "loss_usd_2026"],
            reason,
            loss,
        ),
        numbers={"rows_set_dry": int((raw < DRY_M).sum())},
    )


# --- F6: order and bounds (invariants) ------------------------------------------------------------


def f6_ratio_bounds(d: Data) -> Result:
    frames, n = [], 0

    def out_of(df: pd.DataFrame, col: str, item: Any, label: str) -> None:
        nonlocal n
        r = _num(df, col)
        ok = ~np.isnan(r)
        n += int(ok.sum())
        hit = ok & ((r < -RATIO_TOL) | (r > 1 + RATIO_TOL))
        frames.append(flag_rows(df, hit, item, [col], f"{label} outside [0, 1]", np.abs(r)))

    if d.events is not None:
        e = d.events.reset_index(drop=True)
        out_of(e, "damage_ratio", (e["component_id"] + "|" + e["event_id"]).to_numpy(), "event")
    s = d.sub_events.reset_index(drop=True)
    out_of(
        s,
        "damage_ratio",
        (s["event_id"] + "|" + s["LocNumber"] + "|" + s["family"]).to_numpy(),
        "substation event",
    )
    sub = d.substations.reset_index(drop=True)
    for t in RETURN_PERIODS_T:
        out_of(sub, f"ratio_{t}y_point", (sub["LocNumber"] + "|" + sub["family"]).to_numpy(), "T")
    # a building's loss can never exceed its value
    b = in_sums(d.buildings)
    v = _num(b, "value_mid_usd_2026")
    for col in ["eal_event_table", *[f"loss_{t}y_point" for t in RETURN_PERIODS_T]]:
        x = _num(b, col)
        ok = ~np.isnan(x)
        n += int(ok.sum())
        hit = ok & ((x < 0) | (x > v * (1 + RATIO_TOL)))
        frames.append(
            flag_rows(
                b,
                hit,
                "LocNumber",
                [col, "value_mid_usd_2026"],
                f"{col} below 0 or above the value",
                x,
            )
        )
    flagged = _concat(frames)
    return Result(
        id="f6_ratio_bounds",
        stage="F6",
        kind="invariant",
        rule=(
            "Damage ratios in [0, 1] (building event rows, substation event rows, substation "
            "ratio at 1 in T); building EAL and loss at 1 in T between 0 and the building's value"
        ),
        threshold=f"0 flagged; tolerance {RATIO_TOL:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note="" if d.events is not None else "building event rows not read: " + EVENTS_MISSING,
    )


def f6_loss_is_ratio_times_value(d: Data) -> Result:
    frames, n = [], 0
    if d.events is not None:
        e = joined_events(d)
        loss, r, v = _num(e, "loss"), _num(e, "damage_ratio"), _num(e, "value_mid_usd_2026")
        hit = ~close(loss, r * v, rtol=LOSS_RTOL, atol=ATOL_USD)
        n += len(e)
        frames.append(
            flag_rows(
                e,
                hit,
                "item",
                ["loss", "damage_ratio", "value_mid_usd_2026"],
                "building loss differs from ratio x value",
                np.abs(loss - r * v),
            )
        )
    s = d.sub_events.merge(
        d.substations[["LocNumber", "family", "value_mid_usd_2026"]],
        on=["LocNumber", "family"],
        how="left",
    )
    loss, r, v = _num(s, "loss_usd_2026"), _num(s, "damage_ratio"), _num(s, "value_mid_usd_2026")
    hit = ~close(loss, r * v, rtol=LOSS_RTOL, atol=ATOL_USD)
    n += len(s)
    item = (s["event_id"] + "|" + s["LocNumber"] + "|" + s["family"]).to_numpy()
    frames.append(
        flag_rows(
            s,
            hit,
            item,
            ["loss_usd_2026", "damage_ratio", "value_mid_usd_2026"],
            "substation loss differs from ratio x value",
            np.abs(loss - r * v),
        )
    )
    flagged = _concat(frames)
    return Result(
        id="f6_loss_is_ratio_times_value",
        stage="F6",
        kind="invariant",
        rule="Every event row: loss = damage ratio x the asset's mid value (algorithms.md §15)",
        threshold=f"relative {LOSS_RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note="" if d.events is not None else "building rows not read: " + EVENTS_MISSING,
    )


def _monotone_flags(df: pd.DataFrame, key: str, x: str, y: str, label: str) -> pd.DataFrame:
    s = df.sort_values([key, x], kind="stable").reset_index(drop=True)
    same = s[key].to_numpy() == np.roll(s[key].to_numpy(), 1)
    same[0] = False
    dx = s[x].to_numpy(float) - np.roll(s[x].to_numpy(float), 1)
    dy = s[y].to_numpy(float) - np.roll(s[y].to_numpy(float), 1)
    hit = same & (dx > 1e-12) & (dy < -RATIO_TOL)
    prev_x = np.roll(s[x].to_numpy(float), 1)
    prev_y = np.roll(s[y].to_numpy(float), 1)
    s = s.assign(_deeper_by=dx, _prev_depth=prev_x, _prev_ratio=prev_y)
    return flag_rows(
        s,
        hit,
        key,
        [x, y, "_prev_depth", "_prev_ratio"],
        f"{label}: ratio falls as depth rises",
        -dy,
    )


def f6_ratio_monotone_in_depth(d: Data) -> Result:
    frames, n = [], 0
    if d.events is not None:
        e = d.events[["component_id", "intensity", "damage_ratio"]]
        n += len(e)
        frames.append(_monotone_flags(e, "component_id", "intensity", "damage_ratio", "building"))
    s = d.sub_events.assign(key=d.sub_events["LocNumber"] + "|" + d.sub_events["family"])
    n += len(s)
    frames.append(_monotone_flags(s, "key", "depth_used_m", "damage_ratio", "substation"))
    flagged = _concat(frames)
    return Result(
        id="f6_ratio_monotone_in_depth",
        stage="F6",
        kind="invariant",
        rule=(
            "Per asset (and per curve family for substations), the damage ratio does not fall as "
            "the depth read on its curve rises, over the catalogue storms"
        ),
        threshold=f"0 flagged; tolerance {RATIO_TOL:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note="" if d.events is not None else "building rows not read: " + EVENTS_MISSING,
    )


def f6_rarity_order(d: Data) -> Result:
    frames, n = [], 0
    pairs = list(zip(RETURN_PERIODS_T[:-1], RETURN_PERIODS_T[1:], strict=True))
    for name, df, stems in (
        ("building", in_sums(d.buildings), ["depth", "loss"]),
        ("substation", d.substations.reset_index(drop=True), ["depth", "ratio", "loss"]),
    ):
        item = df["LocNumber"].astype(str).to_numpy()
        if name == "substation":
            item = item + "|" + df["family"].astype(str).to_numpy()
        for stem in stems:
            for t1, t2 in pairs:
                a, b = _num(df, f"{stem}_{t1}y_point"), _num(df, f"{stem}_{t2}y_point")
                ok = ~np.isnan(a) & ~np.isnan(b)
                n += int(ok.sum())
                tol = RATIO_TOL if stem != "loss" else ATOL_USD
                hit = ok & (b < a - tol)
                frames.append(
                    flag_rows(
                        df,
                        hit,
                        item,
                        [f"{stem}_{t1}y_point", f"{stem}_{t2}y_point"],
                        f"{name}: {stem} at 1 in {t2} below 1 in {t1}",
                        a - b,
                    )
                )
    flagged = _concat(frames)
    return Result(
        id="f6_rarity_order",
        stage="F6",
        kind="invariant",
        rule=(
            "Per asset, depth, ratio and loss at 1 in 10 <= 1 in 100 <= 1 in 500 (point route; "
            "buildings in the sums and every substation family)"
        ),
        threshold="0 flagged",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def _family_columns(annual: pd.DataFrame) -> list[tuple[str, str, str]]:
    out = []
    for c in annual.columns:
        if "__" in c:
            scen, fam = c.split("__", 1)
            out.append((c, scen, fam))
    return out


def f6_year_table(d: Data) -> Result:
    """EAL = sum over years of loss x mass; mass = weight / M; masses sum to 1 (§15, §16)."""
    a = d.annual
    m = d.metrics6
    big_m = float(m.get("catalogue", {}).get("M_synthetic_years", np.nan))
    mass, w = _num(a, "mass"), _num(a, "weight_years")
    rows: list[dict[str, Any]] = []
    bad_mass = ~close(mass, w / big_m, rtol=RTOL, atol=1e-15)
    for i in np.flatnonzero(bad_mass):
        rows.append(
            {
                "item": a["event_id"].iloc[i],
                "reason": "mass differs from weight / M",
                "values": {"mass": mass[i], "weight_years": w[i], "M": big_m},
            }
        )
    if not close(mass.sum(), 1.0, rtol=0, atol=1e-12):
        rows.append(
            {"item": "mass", "reason": "masses do not sum to 1", "values": {"sum": mass.sum()}}
        )
    n = len(a) + 1
    results = m.get("results", {})
    for col, scen, fam in _family_columns(a):
        published = results.get(scen, {})
        pub = (
            published.get("buildings_eal")
            if fam == "buildings"
            else published.get("families", {}).get(fam, {}).get("eal")
        )
        if pub is None:
            continue
        n += 1
        mine = float(np.sum(_num(a, col) * mass))
        if not close(mine, pub):
            rows.append(
                {
                    "item": col,
                    "reason": "EAL differs from the sum of loss x mass",
                    "size": abs(mine - pub),
                    "values": {"published": pub, "recomputed": mine},
                }
            )
    flagged = flag_list(rows)
    return Result(
        id="f6_year_table",
        stage="F6",
        kind="invariant",
        rule=(
            "annual_losses.csv: mass = weight_years / M (1,000), masses sum to 1, and every "
            "published EAL (metrics.json results, every scenario and family, and buildings) "
            "equals the sum over years of loss x mass (the mean of the year-loss table)"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f6_event_sums(d: Data) -> Result:
    a = d.annual.set_index("event_id")
    rows: list[dict[str, Any]] = []
    n = 0
    if d.events is not None:
        s = d.events.groupby("event_id")["loss"].sum().reindex(a.index).fillna(0.0)
        pub = a["main__buildings"]
        bad = ~close(s.to_numpy(), pub.to_numpy())
        n += len(a)
        for ev in a.index[bad]:
            rows.append(
                {
                    "item": f"{ev}|main__buildings",
                    "reason": "buildings' event losses do not add to the year's total",
                    "size": abs(s[ev] - pub[ev]),
                    "values": {"published": pub[ev], "recomputed": s[ev]},
                }
            )
    for fam in FAMILIES:
        col = f"main__{fam}"
        if col not in a.columns:
            continue
        sub = d.sub_events[d.sub_events["family"] == fam]
        s = sub.groupby("event_id")["loss_usd_2026"].sum().reindex(a.index).fillna(0.0)
        mine = a["main__buildings"] + s
        bad = ~close(mine.to_numpy(), a[col].to_numpy())
        n += len(a)
        for ev in a.index[bad]:
            rows.append(
                {
                    "item": f"{ev}|{col}",
                    "reason": "buildings + substations do not add to the portfolio",
                    "size": abs(mine[ev] - a.loc[ev, col]),
                    "values": {"published": a.loc[ev, col], "recomputed": mine[ev]},
                }
            )
    flagged = flag_list(rows)
    return Result(
        id="f6_event_sums",
        stage="F6",
        kind="invariant",
        rule=(
            "Per catalogue year: the buildings' event losses add to main__buildings, and "
            "main__buildings + the family's substation losses add to main__<family>"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note="" if d.events is not None else "building sums not read: " + EVENTS_MISSING,
    )


def f6_building_eal(d: Data) -> Result:
    b = in_sums(d.buildings)
    rows_total = _num(b, "runs_read") + _num(b, "runs_no_loss") + _num(b, "runs_failed")
    runs = len(d.annual)
    frames = [
        flag_rows(
            b,
            rows_total != runs,
            "LocNumber",
            ["runs_read", "runs_no_loss", "runs_failed"],
            f"runs do not add to {runs}",
            np.abs(rows_total - runs),
        )
    ]
    n = len(b)
    note = ""
    if d.events is not None:
        mass = d.annual.set_index("event_id")["mass"]
        e = d.events.assign(_m=d.events["event_id"].map(mass))
        per = e.assign(_wl=e["_m"] * e["loss"]).groupby("component_id")
        eal = per["_wl"].sum()
        count = per.size()
        mine = b["LocNumber"].map(eal).fillna(0.0).to_numpy()
        cnt = b["LocNumber"].map(count).fillna(0).to_numpy()
        pub = _num(b, "eal_event_table")
        bad = ~close(mine, pub)
        bad_cnt = cnt != _num(b, "runs_read")
        b2 = b.assign(_recomputed_eal=mine, _rows=cnt)
        frames.append(
            flag_rows(
                b2,
                bad,
                "LocNumber",
                ["eal_event_table", "_recomputed_eal"],
                "EAL differs from sum of loss x mass",
                np.abs(mine - pub),
            )
        )
        frames.append(
            flag_rows(
                b2,
                bad_cnt,
                "LocNumber",
                ["runs_read", "_rows"],
                "runs_read differs from the rows",
            )
        )
        n += len(b)
    else:
        note = "per-building EAL not recomputed: " + EVENTS_MISSING
    flagged = _concat(frames)
    return Result(
        id="f6_building_eal",
        stage="F6",
        kind="invariant",
        rule=(
            "Per building in the sums: runs_read + runs_no_loss + runs_failed = the catalogue's "
            "runs; runs_read = its rows in the event-loss table; eal_event_table = the sum over "
            "its rows of loss x the year's mass"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note=note,
    )


def exceedance_flags(
    curve: list[list[float]], losses: np.ndarray, mass: np.ndarray, label: str
) -> list[dict[str, Any]]:
    """Points [x, P(L > x), P(L >= x)]: x rising, both probabilities falling, P(L > x) <=
    P(L >= x), and both equal to the year table's."""
    rows: list[dict[str, Any]] = []
    prev = None
    for k, pt in enumerate(curve):
        x, p_gt, p_ge = (float(v) for v in pt[:3])
        # the year tables print losses to 12 significant digits: match within RTOL + ATOL_USD
        tol = ATOL_USD + RTOL * abs(x)
        mine_gt = float(mass[losses > x + tol].sum())
        mine_ge = float(mass[losses >= x - tol].sum())
        why = []
        if prev is not None:
            if x <= prev[0]:
                why.append("loss not rising")
            if p_gt > prev[1] + PROB_ATOL or p_ge > prev[2] + PROB_ATOL:
                why.append("probability rising")
        if p_gt > p_ge + PROB_ATOL:
            why.append("P(L > x) above P(L >= x)")
        if abs(mine_gt - p_gt) > PROB_ATOL or abs(mine_ge - p_ge) > PROB_ATOL:
            why.append("differs from the year table")
        if why:
            rows.append(
                {
                    "item": f"{label}|point {k}",
                    "reason": "; ".join(why),
                    "values": {
                        "x": x,
                        "p_gt": p_gt,
                        "p_ge": p_ge,
                        "recomputed_p_gt": mine_gt,
                        "recomputed_p_ge": mine_ge,
                    },
                }
            )
        prev = (x, p_gt, p_ge)
    return rows


def f6_exceedance(d: Data) -> Result:
    a = d.annual
    mass = _num(a, "mass")
    rows: list[dict[str, Any]] = []
    n = 0
    for fam, curve in d.metrics6.get("exceedance_main", {}).items():
        col = f"main__{fam}"
        if col not in a.columns:
            continue
        n += len(curve)
        rows += exceedance_flags(curve, _num(a, col), mass, f"f6|{fam}")
    flagged = flag_list(rows)
    return Result(
        id="f6_exceedance",
        stage="F6",
        kind="invariant",
        rule=(
            "metrics.json exceedance_main, points [loss, P(L > x), P(L >= x)]: loss rising, both "
            "probabilities not rising, P(L > x) <= P(L >= x), both recomputed from the year table "
            "(main__<family> with its masses)"
        ),
        threshold=f"probability tolerance {PROB_ATOL:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def var_lower(losses: np.ndarray, mass: np.ndarray, q: float) -> float:
    """CRC's VaR: the smallest loss whose cumulative mass reaches q (algorithms.md §16)."""
    order = np.argsort(losses, kind="stable")
    x, cum = losses[order], np.cumsum(mass[order])
    k = int(np.searchsorted(cum, q - 1e-12, side="left"))
    return float(x[min(k, len(x) - 1)])


def tools_level(values: np.ndarray, weight: np.ndarray, t: float) -> float:
    """The tools' 1 in T: the largest x with P(L >= x) >= 1/T (algorithms.md §16, §31)."""
    total = weight.sum()
    best = -np.inf
    for x in np.unique(values):
        if weight[values >= x].sum() / total >= 1.0 / t - 1e-12:
            best = max(best, float(x))
    return best


def f6_one_in_t(d: Data) -> Result:
    a = d.annual
    mass = _num(a, "mass")
    rows: list[dict[str, Any]] = []
    n = 0
    for fam, levels in d.metrics6.get("loss_by_return_period_main", {}).items():
        col = f"main__{fam}"
        if col not in a.columns:
            continue
        x = _num(a, col)
        for t, v in levels.items():
            tt = float(t)
            mine = {
                "var_crc": var_lower(x, mass, 1 - 1 / tt),
                "one_in_t_tools": tools_level(x, mass, tt),
            }
            for key, val in mine.items():
                if key not in v:
                    continue
                n += 1
                if not close(val, v[key]):
                    rows.append(
                        {
                            "item": f"{fam}|{t}y|{key}",
                            "reason": "1 in T differs from the year table",
                            "size": abs(val - v[key]),
                            "values": {"published": v[key], "recomputed": val},
                        }
                    )
    flagged = flag_list(rows)
    return Result(
        id="f6_one_in_t",
        stage="F6",
        kind="invariant",
        rule=(
            "metrics.json loss_by_return_period_main: CRC's VaR (smallest loss whose cumulative "
            "mass reaches 1 - 1/T) and the tools' 1 in T (largest x with P(L >= x) >= 1/T), "
            "recomputed from the year table"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


# --- F7: measures ---------------------------------------------------------------------------------


def annuity(rate: float, life: float) -> float:
    """Present-value factor A(r, L) = (1 - (1 + r)^-L) / r (algorithms.md §21)."""
    return (1 - (1 + rate) ** -life) / rate


def _fm8_columns(fm8: pd.DataFrame) -> list[tuple[str, float, str]]:
    out = []
    for c in fm8.columns:
        if c.startswith("avoided_FM8_H"):
            h, reading = c[len("avoided_FM8_H") :].split("_")
            out.append((c, float(h), reading))
    return out


def _avoided_columns(av: pd.DataFrame) -> list[tuple[str, str]]:
    """(avoided column, its baseline column) in annual_avoided.csv."""
    out = []
    for c in av.columns:
        parts = c.split("|")
        if parts[-1] != "avoided":
            continue
        if parts[0] == "sub":
            base = "|".join([parts[0], parts[1], parts[2], "baseline"])
        else:
            base = "|".join([parts[0], "baseline", parts[2]])
        out.append((c, base))
    return out


def f7_avoided_nonnegative(d: Data) -> Result:
    frames, n = [], 0
    tiny = 0
    most = 0.0
    fm8 = d.fm8.reset_index(drop=True)
    base = _num(fm8, "eal_baseline")
    for col, _h, _r in _fm8_columns(fm8):
        v = _num(fm8, col)
        tol = AVOIDED_RTOL * np.maximum(np.abs(base), 1.0)
        hit = v < -tol
        tiny += int(((v < 0) & ~hit).sum())
        most = min(most, float(np.nanmin(v)))
        n += len(v)
        frames.append(
            flag_rows(
                fm8.assign(_measure=col),
                hit,
                fm8["LocNumber"].to_numpy() + "|" + col,
                [col, "eal_baseline"],
                "avoided below 0",
                -v,
            )
        )
    sm = d.sub_measures.reset_index(drop=True)
    v, base = _num(sm, "avoided_eal"), _num(sm, "eal_baseline")
    hit = v < -AVOIDED_RTOL * np.maximum(np.abs(base), 1.0)
    tiny += int(((v < 0) & ~hit).sum())
    most = min(most, float(np.nanmin(v)))
    n += len(v)
    item = sm["LocNumber"] + "|" + sm["family"] + "|" + sm["measure"] + "|" + sm["value_level"]
    frames.append(
        flag_rows(sm, hit, item.to_numpy(), ["avoided_eal", "eal_baseline"], "avoided below 0", -v)
    )
    av = d.avoided.reset_index(drop=True).copy()
    for col, bcol in _avoided_columns(av):
        v = _num(av, col)
        b = _num(av, bcol) if bcol in av.columns else np.zeros(len(av))
        hit = v < -AVOIDED_RTOL * np.maximum(np.abs(b), 1.0)
        tiny += int(((v < 0) & ~hit).sum())
        most = min(most, float(np.nanmin(v)))
        n += len(v)
        frames.append(
            flag_rows(
                av.assign(_base=b),
                hit,
                av["event_id"].to_numpy() + "|" + col,
                [col, "_base"],
                "avoided below 0 in a year",
                -v,
            )
        )
    flagged = _concat(frames)
    return Result(
        id="f7_avoided_nonnegative",
        stage="F7",
        kind="invariant",
        rule=(
            "Avoided loss >= 0: every FM8 building column (buildings_fm8.csv), every substation "
            "measure row (substation_measures.csv) and every year of annual_avoided.csv; a value "
            "below 0 by less than 1e-12 of its baseline (at least $1) is rounding, counted apart"
        ),
        threshold="below -1e-12 x max(baseline, $1) [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        numbers={"negative_within_rounding": tiny, "most_negative_usd": most},
    )


def f7_avoided_bounds(d: Data) -> Result:
    frames, n = [], 0
    fm8 = d.fm8.reset_index(drop=True)
    base = _num(fm8, "eal_baseline")
    for col, _h, _r in _fm8_columns(fm8):
        v = _num(fm8, col)
        hit = v > base + ATOL_USD + RTOL * np.abs(base)
        n += len(v)
        frames.append(
            flag_rows(
                fm8,
                hit,
                fm8["LocNumber"].to_numpy() + "|" + col,
                [col, "eal_baseline"],
                "avoided above the baseline",
                v - base,
            )
        )
    sm = d.sub_measures.reset_index(drop=True)
    v, b, m = _num(sm, "avoided_eal"), _num(sm, "eal_baseline"), _num(sm, "eal_measure")
    val = _num(sm, "value_usd_2026")
    above = v > b + ATOL_USD + RTOL * np.abs(b)
    diff = ~close(m, b - v)
    per_val = ~close(_num(sm, "avoided_eal_per_value"), np.where(val > 0, v / val, 0), atol=1e-15)
    item = sm["LocNumber"] + "|" + sm["family"] + "|" + sm["measure"] + "|" + sm["value_level"]
    n += 3 * len(sm)
    reason = np.where(
        above,
        "avoided above the baseline",
        np.where(diff, "eal_measure differs from baseline - avoided", "per-value differs"),
    )
    frames.append(
        flag_rows(
            sm,
            above | diff | per_val,
            item.to_numpy(),
            [
                "eal_baseline",
                "eal_measure",
                "avoided_eal",
                "avoided_eal_per_value",
                "value_usd_2026",
            ],
            reason,
            np.abs(m - (b - v)),
        )
    )
    flagged = _concat(frames)
    return Result(
        id="f7_avoided_bounds",
        stage="F7",
        kind="invariant",
        rule=(
            "Avoided <= the baseline (buildings and substations); eal_measure = eal_baseline - "
            "avoided_eal and avoided_eal_per_value = avoided_eal / value (substation rows)"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f7_break_even(d: Data) -> Result:
    m7 = d.metrics7
    lives = m7.get("lives", {})
    rates = [float(r) for r in m7.get("rates", [])]
    ends = ("main", "low", "high")
    rows: list[dict[str, Any]] = []
    n = 0
    sm = d.sub_measures
    for r in rates:
        for k, end in enumerate(ends):
            col = f"break_even_{r:g}_{end}"
            if col not in sm.columns:
                continue
            life = sm["kind"].map(lambda kind, k=k: lives.get(kind, [np.nan] * 3)[k]).astype(float)
            mine = _num(sm, "avoided_eal") * np.array([annuity(r, x) for x in life])
            pub = _num(sm, col)
            bad = ~close(mine, pub)
            n += len(sm)
            for i in np.flatnonzero(bad):
                row = sm.iloc[i]
                rows.append(
                    {
                        "item": "|".join(
                            [row.LocNumber, row.family, row.measure, row.value_level, col]
                        ),
                        "reason": "break-even differs from avoided x A(r, L)",
                        "size": abs(mine[i] - pub[i]),
                        "values": {
                            "published": pub[i],
                            "recomputed": mine[i],
                            "life_y": life.iloc[i],
                        },
                    }
                )
    fm8_lives = lives.get("FM8", [])
    for key, p in m7.get("fm8", {}).get("portfolio", {}).items():
        for scope in ("all", "nonres"):
            avoided = p.get(f"avoided_eal_{scope}")
            perim = p.get(f"perimeter_{scope}_m")
            for r in rates:
                for k, end in enumerate(ends):
                    pub = p.get(f"break_even_{scope}_{r:g}_{end}")
                    if pub is None or avoided is None or k >= len(fm8_lives):
                        continue
                    mine = avoided * annuity(r, fm8_lives[k])
                    n += 1
                    if not close(mine, pub):
                        rows.append(
                            {
                                "item": f"{key}|{scope}|{r:g}|{end}",
                                "reason": "FM8 break-even differs from avoided x A(r, L)",
                                "size": abs(mine - pub),
                                "values": {"published": pub, "recomputed": mine},
                            }
                        )
                    per_m = p.get(f"break_even_per_m_{scope}_{r:g}_{end}")
                    if per_m is not None and perim:
                        n += 1
                        if not close(pub / perim, per_m, atol=1e-9):
                            rows.append(
                                {
                                    "item": f"{key}|{scope}|{r:g}|{end}|per_m",
                                    "reason": "per metre differs from break-even / perimeter",
                                    "values": {"published": per_m, "recomputed": pub / perim},
                                }
                            )
    for site, grid in m7.get("fm7_grid", {}).items():
        for key, val in grid.get("annuity", {}).items():
            r, life = (float(x) for x in key.split("|"))
            n += 1
            if not close(annuity(r, life), val, atol=1e-12):
                rows.append(
                    {
                        "item": f"{site}|annuity|{key}",
                        "reason": "annuity factor differs from (1 - (1 + r)^-L) / r",
                        "values": {"published": val, "recomputed": annuity(r, life)},
                    }
                )
    flagged = flag_list(rows)
    return Result(
        id="f7_break_even",
        stage="F7",
        kind="invariant",
        rule=(
            "Break-even = avoided EAL x A(r, L), A = (1 - (1 + r)^-L) / r (algorithms.md §21), "
            "with the rates and the lives (main, low, high) stated in f7/metrics.json; FM8 per "
            "metre = break-even / perimeter; the annuity factors of fm7_grid"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        numbers={"rates": rates, "lives": lives},
    )


def f7_sums(d: Data) -> Result:
    fm8 = d.fm8
    rows: list[dict[str, Any]] = []
    n = 0

    def cmp(item: str, pub: Any, mine: float, why: str, atol: float = ATOL_USD) -> None:
        nonlocal n
        if pub is None:
            return
        n += 1
        if not close(mine, pub, atol=atol):
            rows.append(
                {
                    "item": item,
                    "reason": why,
                    "size": abs(mine - float(pub)),
                    "values": {"published": pub, "recomputed": mine},
                }
            )

    nonres = fm8["non_residential"].astype(str).str.lower().eq("true").to_numpy()
    portfolio = d.metrics7.get("fm8", {}).get("portfolio", {})
    for key, p in portfolio.items():
        col = f"avoided_{key}"
        if col not in fm8.columns:
            continue
        v = _num(fm8, col)
        cmp(f"{key}|all", p.get("avoided_eal_all"), float(v.sum()), "avoided differs from the sum")
        cmp(
            f"{key}|nonres",
            p.get("avoided_eal_nonres"),
            float(v[nonres].sum()),
            "non-residential avoided differs from the sum",
        )
        cmp(
            f"{key}|benefit_all",
            p.get("buildings_with_benefit_all"),
            float((v > 0).sum()),
            "count of buildings with a benefit differs",
            atol=0,
        )
        cmp(
            f"{key}|eal_measure_all",
            p.get("eal_measure_all"),
            float(_num(fm8, "eal_baseline").sum() - v.sum()),
            "eal_measure differs from baseline - avoided",
        )
    if portfolio:
        p0 = next(iter(portfolio.values()))
        cmp("eal_baseline", p0.get("eal_baseline"), float(_num(fm8, "eal_baseline").sum()), "sum")
        cmp(
            "eal_baseline_vs_f6",
            d.metrics6.get("results", {}).get("main", {}).get("buildings_eal"),
            float(_num(fm8, "eal_baseline").sum()),
            "F7 baseline differs from F6 buildings EAL",
        )
        cmp(
            "perimeter_all",
            p0.get("perimeter_all_m"),
            float(_num(fm8, "perimeter_m").sum()),
            "sum",
            1e-6,
        )
        cmp("buildings_all", p0.get("buildings_all"), float(len(fm8)), "count", 0)
    av = d.avoided
    mass = _num(av, "mass")
    for col, _b in _avoided_columns(av):
        parts = col.split("|")
        eal = float(np.sum(_num(av, col) * mass))
        if parts[0] == "fm8":
            p = portfolio.get(parts[1], {})
            cmp(col, p.get(f"avoided_eal_{parts[2]}"), eal, "annual avoided x mass differs")
        else:
            sm = d.sub_measures
            hit = sm[
                (sm["LocNumber"] == parts[1])
                & (sm["family"] == parts[2])
                & (sm["measure"] == parts[3])
                & (sm["value_level"] == "mid")
            ]
            if len(hit) == 1:
                cmp(col, float(hit["avoided_eal"].iloc[0]), eal, "annual avoided x mass differs")
    if "fm8|baseline|all" in av.columns:
        f6 = d.annual.set_index("event_id")["main__buildings"]
        mine = av.set_index("event_id")["fm8|baseline|all"]
        for ev in mine.index:
            cmp(f"{ev}|fm8 baseline vs F6", f6.get(ev), float(mine[ev]), "F7 baseline year differs")
    flagged = flag_list(rows)
    return Result(
        id="f7_sums",
        stage="F7",
        kind="invariant",
        rule=(
            "FM8 portfolio figures (avoided, non-residential avoided, buildings with a benefit, "
            "baseline, perimeter, count) equal the sums over buildings_fm8.csv; the baseline "
            "equals F6's buildings EAL year by year; annual_avoided x mass equals each published "
            "avoided EAL (FM8 portfolio; substations at the mid value)"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f7_monotone_in_height(d: Data) -> Result:
    fm8 = d.fm8.reset_index(drop=True)
    cols = _fm8_columns(fm8)
    frames, n = [], 0
    base = np.maximum(np.abs(_num(fm8, "eal_baseline")), 1.0)
    tol = AVOIDED_RTOL * base
    for reading in ("zero", "hold"):
        seq = sorted((h, c) for c, h, r in cols if r == reading and h > 0)
        for (h1, c1), (h2, c2) in zip(seq[:-1], seq[1:], strict=True):
            a, b = _num(fm8, c1), _num(fm8, c2)
            hit = b < a - tol
            n += len(fm8)
            frames.append(
                flag_rows(
                    fm8,
                    hit,
                    fm8["LocNumber"].to_numpy() + f"|{reading}|{h1:g}-{h2:g}",
                    [c1, c2],
                    f"{reading}: avoided falls from H {h1:g} to {h2:g} m",
                    a - b,
                )
            )
    zero = {h: c for c, h, r in cols if r == "zero"}
    for c, h, r in cols:
        if r != "hold" or h not in zero:
            continue
        a, b = _num(fm8, c), _num(fm8, zero[h])
        hit = a > b + tol
        n += len(fm8)
        frames.append(
            flag_rows(
                fm8,
                hit,
                fm8["LocNumber"].to_numpy() + f"|hold>zero|{h:g}",
                [c, zero[h]],
                f"hold avoids more than zero at H {h:g} m",
                a - b,
            )
        )
    sm = d.sub_measures
    fm1 = sm[sm["kind"] == "FM1"].copy()
    fm1["key"] = fm1["LocNumber"] + "|" + fm1["family"] + "|" + fm1["value_level"]
    piv = fm1.pivot_table(index="key", columns="height_m", values="avoided_eal", aggfunc="first")
    hs = sorted(piv.columns)
    for h1, h2 in zip(hs[:-1], hs[1:], strict=True):
        a, b = piv[h1].to_numpy(float), piv[h2].to_numpy(float)
        hit = b < a - ATOL_USD
        n += len(piv)
        pv = piv.reset_index().rename(columns={h1: "_low", h2: "_high"})
        frames.append(
            flag_rows(
                pv,
                hit,
                pv["key"].to_numpy() + f"|FM1 {h1:g}-{h2:g}",
                ["_low", "_high"],
                f"FM1: avoided falls from h {h1:g} to {h2:g} m",
                a - b,
            )
        )
    flagged = _concat(frames)
    return Result(
        id="f7_monotone_in_height",
        stage="F7",
        kind="invariant",
        rule=(
            "Per building, FM8 avoided does not fall as H rises (0.3 to 0.9 m, each reading); the "
            "'hold' reading avoids no more than 'zero' at the same H (it keeps r(0) where 'zero' "
            "gives 0, algorithms.md §20); per substation, family and value, FM1 avoided does not "
            "fall from 0.3 to 0.9 m"
        ),
        threshold="1e-12 x max(baseline, $1) (buildings), $0.01 (substations) [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f7_fill_zero_at_high_end(d: Data) -> Result:
    """The citywide fill question (B2a §2.1, B2b §3) asked of F8 dry floodproofing."""
    fm8 = d.fm8.reset_index(drop=True)
    cols = _fm8_columns(fm8)
    top = max((h for _c, h, r in cols if r == "zero"), default=None)
    if top is None:
        return not_checked(
            "f7_fill_zero_at_high_end", "F7", "screen", "FM8 avoided 0", "no FM8 columns"
        )
    col = f"avoided_FM8_H{top:g}_zero"
    hold = f"avoided_FM8_H{top:g}_hold"
    base = _num(fm8, "eal_baseline")
    tol = AVOIDED_RTOL * np.maximum(np.abs(base), 1.0)
    v = _num(fm8, col)
    hit = (base > 0) & (np.abs(v) <= tol)
    numbers: dict[str, Any] = {
        "buildings_with_baseline_loss": int((base > 0).sum()),
        "avoided_zero_at_top_height_zero_reading": int(hit.sum()),
        "top_height_m": top,
        "baseline_eal_of_flagged_usd": float(base[hit].sum()),
    }
    if hold in fm8.columns:
        vh = _num(fm8, hold)
        numbers["avoided_zero_at_top_height_hold_reading"] = int(
            ((base > 0) & (np.abs(vh) <= tol)).sum()
        )
    nonres = fm8["non_residential"].astype(str).str.lower().eq("true").to_numpy()
    numbers["flagged_non_residential"] = int((hit & nonres).sum())
    cols_out = ["eal_baseline", col, "occupancy", "curve_id", "_ffh_m", "_basement"]
    extra = d.buildings.set_index("LocNumber")
    f = fm8.assign(
        _ffh_m=fm8["LocNumber"].map(extra["ffh_m"]),
        _basement=fm8["LocNumber"].map(extra["basement"]),
    )
    note = ""
    if d.events is not None:
        e = d.events[d.events["loss"] > 0]
        above = e[e["intensity"] >= 0].groupby("component_id").size()
        n_above = f["LocNumber"].map(above).fillna(0).to_numpy()
        f = f.assign(_loss_rows_at_or_above_floor=n_above)
        cols_out.append("_loss_rows_at_or_above_floor")
        numbers["flagged_with_every_loss_below_the_floor"] = int((hit & (n_above == 0)).sum())
        numbers["flagged_with_a_loss_at_or_above_the_floor"] = int((hit & (n_above > 0)).sum())
        # FM8 is overtopped above H: a building whose every loss row lies above H gains nothing
        within = e[(e["intensity"] >= 0) & (e["intensity"] <= top)].groupby("component_id").size()
        n_within = f["LocNumber"].map(within).fillna(0).to_numpy()
        numbers["flagged_with_every_loss_above_the_floor_lies_above_h"] = int(
            (hit & (n_above > 0) & (n_within == 0)).sum()
        )
    else:
        note = "cause not tested against the storms: " + EVENTS_MISSING
    bsmt = f["_basement"].fillna("").astype(str).to_numpy()
    numbers["flagged_with_basement_Y"] = int((hit & (bsmt == "Y")).sum())
    return Result(
        id="f7_fill_zero_at_high_end",
        stage="F7",
        kind="screen",
        rule=(
            f"The citywide fill question (B2a §2.1) asked of FM8: buildings with a baseline loss "
            f"whose avoided loss at the highest H ({top:g} m, 'zero' reading) is 0. FM8 leaves the "
            "curve below the first floor unchanged (algorithms.md §20), so a building whose every "
            "loss is below the floor gains nothing"
        ),
        threshold="|avoided| <= 1e-12 x max(baseline, $1) [P]",
        tag="P",
        n_examined=int((base > 0).sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(f, hit, "LocNumber", cols_out, "FM8 avoids nothing at the top H", base),
        numbers=numbers,
        note=note,
    )


# --- F8: triggers ---------------------------------------------------------------------------------


def payout(index: np.ndarray, attach: float, exhaust: float, limit: float) -> np.ndarray:
    """Algorithms.md §31: 0 below A; L x (0.1 + 0.9 min(1, (I - A)/(E - A))) at or above A."""
    meets = index >= attach - TRIGGER_RTOL * abs(attach)
    if exhaust <= attach:
        return np.where(meets, limit, 0.0)
    frac = np.clip((index - attach) / (exhaust - attach), 0.0, 1.0)
    return np.where(meets, limit * (MIN_SHARE + (1 - MIN_SHARE) * frac), 0.0)


def _set_losses(d: Data, name: str) -> np.ndarray | None:
    """Annual portfolio losses (Nirandjan, mid) aligned with years_<name>.csv, if published."""
    y = d.years[name]
    if name == "solver":
        loss = d.annual.set_index("event_id")["main__low"]
        return y["label"].map(loss).to_numpy(float)
    e9 = d.extended9
    key = {"extended": "extended", "emulator_on_runs": "emulator_on_runs"}.get(name)
    labels = e9.get("labels", {}).get("extended" if name == "extended" else "solver")
    totals = e9.get("annual_totals_low", {}).get(key) if key else None
    if totals is None or labels is None or len(labels) != len(totals):
        return None
    loss = pd.Series(totals, index=labels)
    return y["label"].map(loss).to_numpy(float)


def f8_trigger_levels(d: Data) -> Result:
    r8 = d.results8
    rows: list[dict[str, Any]] = []
    n = 0
    for trig_key, t_attach in (("triggers", 25.0), ("triggers_10y", 10.0)):
        for name, trig in r8.get(trig_key, {}).items():
            if name not in d.years:
                continue
            y = d.years[name]
            w = _num(y, "weight_years")
            for idx, t in trig.items():
                x = _num(y, idx)
                ok = ~np.isnan(x)
                t_a = float(t.get("attach_return_period_y", t_attach))
                level = tools_level(x[ok], w[ok], t_a)
                lev_e = tools_level(x[ok], w[ok], 100.0)
                attach = level
                if level <= 0:
                    pos = x[ok][x[ok] > 0]
                    attach = float(pos.min()) if pos.size else level
                checks = [
                    ("level_100y", lev_e),
                    ("exhaustion_100y", lev_e),
                    ("level_attach", level),
                ]
                # index (c) at 25 years attaches by a fixed rule (2 of 12, CH-37)
                fixed = idx == "c_sensors" and "of 12" in str(t.get("attachment_rule", ""))
                if not fixed:
                    checks.append(("attachment", attach))
                for key, mine in checks:
                    if key not in t:
                        continue
                    n += 1
                    if not close(mine, t[key], rtol=1e-8, atol=1e-12):
                        rows.append(
                            {
                                "item": f"{trig_key}|{name}|{idx}|{key}",
                                "reason": "level differs from the years table",
                                "values": {"published": t[key], "recomputed": mine},
                            }
                        )
                share = float(w[ok & (x > 0)].sum() / w[ok].sum())
                if "share_of_years_positive" in t:
                    n += 1
                    if abs(share - t["share_of_years_positive"]) > PROB_ATOL:
                        rows.append(
                            {
                                "item": f"{trig_key}|{name}|{idx}|share_of_years_positive",
                                "reason": "share of years with a positive index differs",
                                "values": {
                                    "published": t["share_of_years_positive"],
                                    "recomputed": share,
                                },
                            }
                        )
    flagged = flag_list(rows)
    return Result(
        id="f8_trigger_levels",
        stage="F8",
        kind="invariant",
        rule=(
            "Each set's trigger levels recomputed from its years table (f8/years_<set>.csv, with "
            "its weights): attachment = the tools' level at the stated return period (25 y main, "
            "10 y sensitivity; the smallest positive value if that level is 0), exhaustion = the "
            "100-year level (algorithms.md §31); index (c)'s attachment is a fixed rule (2 of 12, "
            "CH-37), so only its level is recomputed; the share of years with a positive index"
        ),
        threshold="relative 1e-8 [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f8_payouts(d: Data) -> Result:
    """Pure premium, frequency and basis-risk counts recomputed per set and trigger set."""
    r8 = d.results8
    limit = float(r8.get("limit_usd_2026", np.nan))
    levels = {
        "solver_triggers": ("triggers", "solver", r8.get("loss_year_level_usd_2026")),
        "solver_triggers_10y": ("triggers_10y", "solver", r8.get("loss_year_level_10y_usd_2026")),
    }
    rows: list[dict[str, Any]] = []
    n = 0
    not_read: list[str] = []
    for name, freq in r8.get("frequency", {}).items():
        if name not in d.years:
            continue
        y = d.years[name]
        w = _num(y, "weight_years")
        big_m = w.sum()
        loss = _set_losses(d, name)
        for fkey, (tkey, tset, loss_level) in {
            **levels,
            "own_triggers": ("triggers", name, r8.get("loss_year_level_usd_2026")),
        }.items():
            block = freq.get(fkey)
            trig = r8.get(tkey, {}).get(tset)
            if block is None or trig is None:
                continue
            for idx, pub in block.items():
                if idx not in trig:
                    continue
                t = trig[idx]
                x = np.nan_to_num(_num(y, idx), nan=-np.inf)
                pay = payout(x, float(t["attachment"]), float(t["exhaustion_100y"]), limit)
                paid = pay > 0
                mine: dict[str, float] = {
                    "p_pay": float(w[paid].sum() / big_m),
                    "pure_premium": float((w * pay).sum() / big_m),
                }
                if loss is not None and loss_level is not None and not np.isnan(loss).any():
                    ly = loss >= float(loss_level) * (1 - 1e-12)
                    mine |= {
                        "p_loss_year": float(w[ly].sum() / big_m),
                        "paid_and_loss": float(w[paid & ly].sum() / big_m),
                        "paid_no_loss": float(w[paid & ~ly].sum() / big_m),
                        "unpaid_loss": float(w[~paid & ly].sum() / big_m),
                        "coverage_ratio": float((w * pay * ly).sum() / (w * loss).sum()),
                        "expected_overpayment": float(
                            (w * np.maximum(pay - loss, 0)).sum() / big_m
                        ),
                        "expected_shortfall": float((w * np.maximum(loss - pay, 0)).sum() / big_m),
                    }
                elif f"{name}" not in not_read:
                    not_read.append(name)
                for key, val in mine.items():
                    if key not in pub:
                        continue
                    n += 1
                    if not close(val, pub[key], rtol=1e-7, atol=1e-9):
                        rows.append(
                            {
                                "item": f"{name}|{fkey}|{idx}|{key}",
                                "reason": "differs from the payouts recomputed per year",
                                "size": abs(val - pub[key]) / max(abs(pub[key]), 1e-12),
                                "values": {"published": pub[key], "recomputed": val},
                            }
                        )
    flagged = flag_list(rows)
    return Result(
        id="f8_payouts",
        stage="F8",
        kind="invariant",
        rule=(
            "Per set and trigger set, payouts recomputed per year from the years table with the "
            "stated payout structure (0 below the attachment, 10% of the limit at it, linear to "
            "the limit at the exhaustion; algorithms.md §31): frequency of payment, pure premium, "
            "and where the set's losses are published (F6 main__low; F9 extended.json) the "
            "loss-year shares, coverage ratio, overpayment and shortfall. So a payment can occur "
            "only in a year whose index meets the attachment"
        ),
        threshold="relative 1e-7 [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note=(
            "basis-risk figures not recomputed for "
            + ", ".join(not_read)
            + " (no year-aligned losses published)"
            if not_read
            else ""
        ),
    )


def f8_storm_panel(d: Data) -> Result:
    r8 = d.results8
    limit = float(r8.get("limit_usd_2026", np.nan))
    rows: list[dict[str, Any]] = []
    n = 0
    for pkey, tkey in (("storm_panel", "triggers"), ("storm_panel_10y", "triggers_10y")):
        trig = r8.get(tkey, {}).get("solver", {})
        for day, panel in r8.get(pkey, {}).items():
            for idx, v in panel.get("indices", {}).items():
                a, e, val = float(v["attachment"]), float(v["exhaustion"]), float(v["value"])
                share = float(payout(np.array([val]), a, e, limit)[0] / limit)
                why = []
                if bool(v["paid"]) != (share > 0):
                    why.append("paid flag differs from value >= attachment")
                if abs(share - float(v["payout_share_of_limit"])) > 1e-8:
                    why.append("share of the limit differs from the payout structure")
                t = trig.get(idx, {})
                if t and not close(a, t.get("attachment"), rtol=1e-8, atol=1e-12):
                    why.append("attachment differs from the set's trigger")
                n += 1
                if why:
                    rows.append(
                        {
                            "item": f"{pkey}|{day}|{idx}",
                            "reason": "; ".join(why),
                            "values": {
                                "value": val,
                                "attachment": a,
                                "exhaustion": e,
                                "paid": v["paid"],
                                "share": v["payout_share_of_limit"],
                                "recomputed_share": share,
                            },
                        }
                    )
    flagged = flag_list(rows)
    return Result(
        id="f8_storm_panel",
        stage="F8",
        kind="invariant",
        rule=(
            "The two storm panels (2021-09-01, 2023-09-29; 25-year and 10-year triggers): 'paid' "
            "exactly when the value meets the attachment, the share of the limit by the payout "
            "structure, the attachment equal to the solver set's trigger"
        ),
        threshold="share tolerance 1e-8 [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def average_precision(score: np.ndarray, label: np.ndarray) -> float:
    """PR-AUC as average precision over distinct values in descending order (§34)."""
    total = label.sum()
    if total == 0:
        return float("nan")
    ap, prev_r = 0.0, 0.0
    for v in np.unique(score)[::-1]:
        pred = score >= v
        tp = float((pred & label).sum())
        p, r = tp / pred.sum(), tp / total
        ap += (r - prev_r) * p
        prev_r = r
    return ap


def f8_day_scores(d: Data) -> Result:
    r8 = d.results8
    days = d.day_indices.merge(d.fused, on="day", how="left")
    flood = _num(days, "p_flood") >= FLOOD_P - 1e-12
    rows: list[dict[str, Any]] = []
    n = 0
    skipped: list[str] = []
    rounding_days: set[str] = set()
    for skey, tkey in (("scores", "triggers"), ("scores_10y", "triggers_10y")):
        trig = r8.get(tkey, {}).get("solver", {})
        for name, s in r8.get(skey, {}).items():
            col = s.get("column")
            base = name.replace("_emulated", "").replace("_modelled", "")
            if col is None or col not in days.columns or base not in trig:
                skipped.append(f"{skey}|{name}")
                continue
            x = _num(days, col)
            ok = ~np.isnan(x)
            a = float(trig[base]["attachment"])
            paid = x[ok] >= a - DAY_RTOL * abs(a)
            strict = x[ok] >= a - TRIGGER_RTOL * abs(a)
            for day in days["day"].to_numpy()[ok][paid & ~strict]:
                rounding_days.add(f"{skey}|{name}|{day}")
            lab = flood[ok]
            table = {
                "paid_flood": int((paid & lab).sum()),
                "paid_no_flood": int((paid & ~lab).sum()),
                "unpaid_flood": int((~paid & lab).sum()),
                "unpaid_no_flood": int((~paid & ~lab).sum()),
            }
            mine: dict[str, float] = {
                "days": int(ok.sum()),
                "flood_days": int(lab.sum()),
                "days_paid": int(paid.sum()),
                "precision": table["paid_flood"] / paid.sum() if paid.sum() else float("nan"),
                "recall": table["paid_flood"] / lab.sum() if lab.sum() else float("nan"),
                "pr_auc": average_precision(x[ok], lab),
            }
            pub = {**{k: s.get(k) for k in mine}, **s.get("table", {})}
            for key, val in {**mine, **table}.items():
                if pub.get(key) is None:
                    continue
                n += 1
                same = (
                    (math.isnan(val) and math.isnan(float(pub[key])))
                    if isinstance(val, float) and math.isnan(val)
                    else abs(float(val) - float(pub[key])) <= 1e-9
                )
                if not same:
                    rows.append(
                        {
                            "item": f"{skey}|{name}|{key}",
                            "reason": "differs from the days table and the fused label",
                            "values": {"published": pub[key], "recomputed": val, "column": col},
                        }
                    )
    # the two-of-N vote
    src = d.day_by_source
    votes = (src[list(VOTE_SOURCES)] == 1).sum(axis=1) >= 2
    pub_vote = d.fused.set_index("day")["vote_two_of_n"]
    mine_vote = pd.Series(votes.to_numpy().astype(int), index=src["day"])
    diff = mine_vote.reindex(pub_vote.index) != pub_vote
    n += len(pub_vote)
    for day in pub_vote.index[diff.to_numpy()]:
        rows.append(
            {
                "item": f"vote|{day}",
                "reason": "two-of-N vote differs from the sources",
                "values": {"published": pub_vote[day], "recomputed": mine_vote.get(day)},
            }
        )
    flagged = flag_list(rows)
    return Result(
        id="f8_day_scores",
        stage="F8",
        kind="invariant",
        rule=(
            "Scores against the fused label recomputed from f8/day_indices.csv and f8/fused.csv: "
            "a flood day is fused P >= 0.5, an index pays when it meets the solver set's "
            "attachment (algorithms.md §34); days, flood days, days paid, the hit/miss table, "
            "precision, recall and PR-AUC; and the two-of-N vote from day_by_source.csv"
        ),
        threshold="exact counts; 1e-9 on rates; an index meets its attachment within 1e-5 "
        "relative (day_indices.csv prints 6 significant digits) [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
        note=("not recomputed: " + ", ".join(skipped)) if skipped else "",
        numbers={
            "flood_days_p_ge_0_5": int(flood.sum()),
            "paid_only_within_print_rounding": sorted(rounding_days),
        },
    )


# --- F9: emulator ---------------------------------------------------------------------------------


def f9_scores_from_predictions() -> Result:
    return not_checked(
        "f9_scores_from_predictions",
        "F9",
        "invariant",
        "CSI, RMSE and reliability recomputed from the held-out predictions",
        "the held-out predictions are not published (they are in the cache, "
        "data/cache/flood/f9/predict/eval/, one compressed grid per year, not committed); only "
        "the scores and their hit/miss/false-alarm counts are in f9/scores.json",
    )


def f9_scores_from_counts(d: Data) -> Result:
    rows: list[dict[str, Any]] = []
    n = 0
    for split, s in d.scores9.get("scores", {}).items():
        for thr in ("0.1", "0.3"):
            c = s.get(f"counts_{thr}")
            if not c:
                continue
            h, m, f = c["hits"], c["misses"], c["false_alarms"]
            mine = h / (h + m + f) if h + m + f else float("nan")
            n += 1
            if abs(round(mine, 4) - s[f"csi_{thr}"]) > 1e-4 + 1e-12:
                rows.append(
                    {
                        "item": f"{split}|csi_{thr}",
                        "reason": "CSI differs from hits / (hits + misses + false alarms)",
                        "values": {"published": s[f"csi_{thr}"], "recomputed": mine, **c},
                    }
                )
        rel = s.get("reliability")
        if rel:
            cells = np.array([b["cells"] for b in rel], float)
            gap = np.abs(
                np.array([b["mean_p"] for b in rel])
                - np.array([b["solver_wet_share"] for b in rel])
            )
            mine = float((cells * gap).sum() / cells.sum())
            n += 1
            # the bins are printed to 4 decimals, so the recomputed error carries that rounding
            if abs(mine - s["ece"]) > 1e-4:
                rows.append(
                    {
                        "item": f"{split}|ece",
                        "reason": "ECE differs from the reliability table",
                        "values": {"published": s["ece"], "recomputed": mine},
                    }
                )
    flagged = flag_list(rows)
    return Result(
        id="f9_scores_from_counts",
        stage="F9",
        kind="invariant",
        rule=(
            "f9/scores.json, every split: CSI at 0.1 and 0.3 m = hits / (hits + misses + false "
            "alarms) from its own published counts; ECE = cell-weighted mean |mean_p - solver wet "
            "share| over its published reliability bins (algorithms.md §28). A consistency check "
            "of the published scores, not of the predictions"
        ),
        threshold="1e-4 (scores printed to 4 decimals) [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


def f9_extended_year_table(d: Data) -> Result:
    e9 = d.extended9
    totals = e9.get("annual_totals_low", {})
    results = e9.get("results", {})
    mass6 = d.annual.set_index("event_id")["mass"]
    labels_solver = e9.get("labels", {}).get("solver", [])
    rows: list[dict[str, Any]] = []
    n = 0
    for name, losses in totals.items():
        x = np.asarray(losses, float)
        if len(x) == len(labels_solver) and len(x) == len(mass6):
            w = pd.Series(labels_solver).map(mass6).to_numpy(float)
        else:
            w = np.full(len(x), 1.0 / len(x))
        res = results.get(name, {})
        pub = res.get("families", {}).get("low", {}).get("eal")
        if pub is not None:
            mine = float((x * w).sum())
            n += 1
            if not close(mine, pub):
                rows.append(
                    {
                        "item": f"{name}|eal",
                        "reason": "EAL differs from the mean of the year-loss table",
                        "size": abs(mine - pub),
                        "values": {"published": pub, "recomputed": mine},
                    }
                )
        curve = res.get("exceedance_low")
        if curve:
            n += len(curve)
            rows += exceedance_flags(curve, x, w, f"f9|{name}")
    solver = totals.get("solver")
    if solver is not None and len(labels_solver) == len(solver):
        f6 = d.annual.set_index("event_id")["main__low"]
        for lab, v in zip(labels_solver, solver, strict=True):
            n += 1
            if not close(v, f6.get(lab, np.nan)):
                rows.append(
                    {
                        "item": f"solver|{lab}",
                        "reason": "F9's solver year differs from F6's main__low",
                        "values": {"f9": v, "f6": f6.get(lab)},
                    }
                )
    flagged = flag_list(rows)
    return Result(
        id="f9_extended_year_table",
        stage="F9",
        kind="invariant",
        rule=(
            "f9/extended.json: each set's EAL (Nirandjan) = the mean of its year-loss table "
            "(annual_totals_low; block masses for the 150 solver years, 1/years otherwise, "
            "algorithms.md §29); its exceedance curve rising in loss, falling in probability and "
            "equal to the table's; the solver years equal F6's main__low year by year"
        ),
        threshold=f"relative {RTOL:g} + ${ATOL_USD:g}; probability {PROB_ATOL:g} [P]",
        tag="P",
        n_examined=n,
        n_flagged=len(flagged),
        flagged=flagged,
    )


# --- screens --------------------------------------------------------------------------------------


def _drivers(d: Data, b: pd.DataFrame) -> pd.DataFrame:
    occ = d.fm8.set_index("LocNumber")["occupancy"]
    return b.assign(occupancy=b["LocNumber"].map(occ))


DRIVERS = [
    "eal_event_table",
    "value_mid_usd_2026",
    "value_substitute",
    "occupancy",
    "curve_id",
    "ffh_m",
    "basement",
    "runs_read",
    "depth_100y_point",
    "loss_100y_point",
]


def top_losses(d: Data) -> Result:
    b = _drivers(d, in_sums(d.buildings))
    v = _num(b, "eal_event_table")
    k = max(1, int(math.ceil(TOP_SHARE * len(b))))
    order = np.argsort(-v, kind="stable")[:k]
    hit = np.zeros(len(b), bool)
    hit[order] = True
    share = float(v[hit].sum() / v.sum()) if v.sum() else 0.0
    return Result(
        id="top_losses",
        stage="F6",
        kind="screen",
        rule="The 0.1% of buildings in the sums with the largest EAL, each with its drivers",
        threshold="top 0.1% [P]",
        tag="P",
        n_examined=len(b),
        n_flagged=k,
        flagged=flag_rows(b, hit, "LocNumber", DRIVERS, "among the largest 0.1% of EAL", v),
        numbers={"cut_usd": float(v[hit].min()), "share_of_buildings_eal": share},
    )


def robust_z_wet(d: Data) -> Result:
    b = _drivers(d, in_sums(d.buildings))
    wet = _num(b, "runs_read") > 0
    w = b[wet].reset_index(drop=True)
    x = _num(w, "eal_event_table")
    med = float(np.median(x)) if len(x) else float("nan")
    mad = float(np.median(np.abs(x - med))) * MAD_SCALE if len(x) else float("nan")
    numbers = {"wet_buildings": len(w), "median_usd": med, "mad_scaled_usd": mad}
    if not mad > 0:
        return Result(
            id="robust_z_wet",
            stage="F6",
            kind="screen",
            rule="Robust z of EAL within the study area, wet buildings only",
            threshold="|z| > 4 [P]",
            tag="P",
            n_examined=len(w),
            checked=False,
            note="the MAD of the wet buildings' EAL is 0: the z-score cannot screen",
            numbers=numbers,
        )
    z = (x - med) / mad
    hit = np.abs(z) > Z_LIMIT
    numbers["eal_at_z_4_usd"] = med + Z_LIMIT * mad
    numbers["wet_with_eal_0"] = int((x == 0).sum())
    return Result(
        id="robust_z_wet",
        stage="F6",
        kind="screen",
        rule=(
            "Within the study area (one area), buildings in the sums that are wet (runs_read > 0: "
            "0.05 m or more at the walls in some run) whose EAL has a robust z-score "
            "(x - median) / (1.4826 MAD) above 4 in size"
        ),
        threshold="|z| > 4 [P]",
        tag="P",
        n_examined=len(w),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            w.assign(_robust_z=z), hit, "LocNumber", [*DRIVERS, "_robust_z"], "|z| above 4", z
        ),
        numbers=numbers,
    )


def lone_wet(d: Data, radius_m: float = LONE_RADIUS_M) -> Result:
    from scipy.spatial import cKDTree

    if d.coords is None:
        return not_checked("lone_wet", "F6", "screen", "lone wet buildings", "no coordinates")
    fail = d.buildings["failure"].fillna("").astype(str)
    b = d.buildings[fail == ""].merge(d.coords, on="LocNumber", how="left")
    b = b[b["x"].notna() & b["y"].notna()].reset_index(drop=True)
    xy = b[["x", "y"]].to_numpy(float)
    wet = _num(b, "runs_read") > 0
    tree = cKDTree(xy)
    lone = np.zeros(len(b), bool)
    n_near = np.zeros(len(b))
    alone = 0
    for i, found in zip(
        np.flatnonzero(wet), tree.query_ball_point(xy[wet], r=radius_m), strict=True
    ):
        others = [j for j in found if j != i]
        if not others:
            alone += 1
            continue
        if not wet[others].any():
            lone[i] = True
            n_near[i] = len(others)
    b = b.assign(_neighbours_within_r=n_near)
    return Result(
        id="lone_wet",
        stage="F6",
        kind="screen",
        rule=(
            "A wet building (runs_read > 0) while every other building within 50 m (projected "
            "x, y of assets_oed.csv; buildings without a failure) is dry in every run; a wet "
            "building with no other building within 50 m is counted, not listed"
        ),
        threshold="50 m [P]",
        tag="P",
        n_examined=int(wet.sum()),
        n_flagged=int(lone.sum()),
        flagged=flag_rows(
            b,
            lone,
            "LocNumber",
            ["runs_read", "eal_event_table", "depth_100y_point", "x", "y", "_neighbours_within_r"],
            "wet while every building within 50 m is dry",
            _num(b, "runs_read"),
        ),
        numbers={"wet_without_any_building_within_r": alone},
    )


# --- run -----------------------------------------------------------------------------------------


def run_checks(d: Data, *, spatial: bool = True) -> list[Result]:
    out = [
        f6_loss_without_wet_run(d),
        f6_loss_without_any_storm(d),
        f6_event_loss_dry_wall(d),
        f6_loss_at_t_without_depth(d),
        f6_substation_dry(d),
        f6_ratio_bounds(d),
        f6_loss_is_ratio_times_value(d),
        f6_ratio_monotone_in_depth(d),
        f6_rarity_order(d),
        f6_event_sums(d),
        f6_building_eal(d),
        f6_year_table(d),
        f6_exceedance(d),
        f6_one_in_t(d),
        f7_avoided_nonnegative(d),
        f7_avoided_bounds(d),
        f7_break_even(d),
        f7_sums(d),
        f7_monotone_in_height(d),
        f7_fill_zero_at_high_end(d),
        f8_trigger_levels(d),
        f8_payouts(d),
        f8_storm_panel(d),
        f8_day_scores(d),
        f9_scores_from_predictions(),
        f9_scores_from_counts(d),
        f9_extended_year_table(d),
        top_losses(d),
        robust_z_wet(d),
    ]
    if spatial:
        out.append(lone_wet(d))
    return out


def flagged_table(results: list[Result]) -> pd.DataFrame:
    frames = []
    for r in results:
        if r.flagged.empty:
            continue
        f = r.flagged.copy()
        f.insert(0, "check", r.id)
        f["values"] = [json.dumps(v, sort_keys=True, default=str) for v in f["values"]]
        frames.append(f[["check", "item", "reason", "size", "values"]])
    if not frames:
        return pd.DataFrame(columns=["check", "item", "reason", "size", "values"])
    return pd.concat(frames, ignore_index=True)


def _check(r: Result) -> Check:
    tag = f" [{r.tag}]" if r.tag and f"[{r.tag}]" not in r.threshold else ""
    if not r.checked:
        return Check(r.id, r.rule, None, threshold="not checked", note=r.note)
    if r.kind == "screen":
        return Check(
            r.id,
            r.rule,
            None,
            value=r.n_flagged,
            threshold=f"screen, no pass mark; {r.threshold}",
            proposed=r.tag == "P",
            note=f"screen: {r.n_flagged} of {r.n_examined} listed for a look. {r.note}".strip(),
            unit="items",
        )
    return Check(
        r.id,
        r.rule,
        r.n_flagged == 0,
        value=r.n_flagged,
        threshold=0,
        proposed=r.tag == "P",
        note=f"invariant: {r.n_flagged} of {r.n_examined} flagged; {r.threshold}{tag}. {r.note}",
        unit="items",
    )


def summary_rows(results: list[Result]) -> list[dict[str, Any]]:
    return [
        {
            "id": r.id,
            "stage": r.stage,
            "kind": r.kind,
            "checked": r.checked,
            "threshold": r.threshold,
            "tag": r.tag,
            "n_examined": r.n_examined,
            "n_flagged": r.n_flagged,
            "note": r.note,
        }
        for r in results
    ]


def markdown(results: list[Result], csv_path: Path) -> str:
    lines = [
        "# B3 plausibility checks of Brooklyn's outputs F6 to F9",
        "",
        "Generated by `python -m flood_lab.checks.v_brooklyn`; the record "
        f"`site/flood/tests/records/{RECORD_ID}.json` holds the same numbers. An invariant must "
        "flag nothing; a screen lists what deserves a look. No check says 'valid'.",
        "",
        "| Check | Stage | Kind | Threshold | Examined | Flagged |",
        "| --- | --- | --- | --- | ---: | ---: |",
    ]
    for r in results:
        if not r.checked:
            lines.append(f"| {r.id} | {r.stage} | {r.kind} | not checked | | |")
        else:
            lines.append(
                f"| {r.id} | {r.stage} | {r.kind} | {r.threshold} | {r.n_examined:,} | "
                f"{r.n_flagged:,} |"
            )
    lines += ["", "## Not checked", ""]
    lines += [f"- {r.id}: {r.note}" for r in results if not r.checked]
    lines += ["", "## Flagged: the three largest examples", ""]
    for r in results:
        if r.checked and r.n_flagged:
            lines.append(f"### {r.id} ({r.kind}, {r.n_flagged:,} flagged)")
            lines.append("")
            for e in r.examples():
                lines.append(
                    f"- {e['item']}: {e['reason']}; "
                    f"`{json.dumps(e['values'], sort_keys=True, default=str)}`"
                )
            lines.append("")
    lines += [f"Every flagged item: `{csv_path}`.", ""]
    return "\n".join(lines)


def _commit() -> str:
    try:
        head = subprocess.run(
            ["git", "-C", str(paths.ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(paths.ROOT), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return head + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _input(path: Path) -> Input:
    try:
        rel = str(path.relative_to(paths.ROOT))
    except ValueError:
        rel = str(path)
    return Input(rel, sha256_file(path), path.stat().st_size)


def build_record(
    results: list[Result], site: Path, event_losses: Path | None, csv_path: Path
) -> Record:
    inputs = [_input(site / f) for f in FILES.values() if (site / f).is_file()]
    if event_losses is not None and Path(event_losses).is_file():
        inputs.append(_input(Path(event_losses)))
    params = [
        Parameter("dry_threshold_m", DRY_M, "P", "loss-rules.md BD-6 (accepted CH-34)"),
        Parameter("curve_lowest_point_m", MINUS_4FT_M, "S", "loss-rules.md BD-3 (Hazus -4 ft)"),
        Parameter("flood_day_p", FLOOD_P, "P", "algorithms.md §34"),
        Parameter("payout_share_at_attachment", MIN_SHARE, "P", "algorithms.md §31"),
        Parameter("rtol", RTOL, "P", "brief of stage B3"),
        Parameter("atol_usd", ATOL_USD, "P", "brief of stage B3"),
        Parameter("ratio_tol", RATIO_TOL, "P", "brief of stage B3"),
        Parameter("loss_rtol", LOSS_RTOL, "P", "brief of stage B3"),
        Parameter("ffh_rounding_m", FFH_ROUND_M, "P", "buildings.csv ffh_m in millimetres"),
        Parameter("avoided_rtol", AVOIDED_RTOL, "P", "brief of stage B3 (1e-12 rounding)"),
        Parameter("prob_atol", PROB_ATOL, "P", "brief of stage B3"),
        Parameter("trigger_rtol", TRIGGER_RTOL, "P", "brief of stage B3"),
        Parameter("top_share", TOP_SHARE, "P", "plan-validation-tier.md §5.3"),
        Parameter("robust_z_limit", Z_LIMIT, "P", "plan-validation-tier.md §5.3"),
        Parameter("mad_scale", MAD_SCALE, "S", "normal-consistency constant of the MAD"),
        Parameter("lone_wet_radius_m", LONE_RADIUS_M, "P", "plan-validation-tier.md §5.3"),
    ]
    numbers: dict[str, Any] = {
        "checker_commit": _commit(),
        "event_table_read": event_losses is not None and Path(event_losses).is_file(),
        "by_check": {
            r.id: {
                "stage": r.stage,
                "kind": r.kind,
                "n_examined": r.n_examined,
                "n_flagged": r.n_flagged,
                **r.numbers,
            }
            for r in results
            if r.checked
        },
    }
    tables = {
        "summary": summary_rows(results),
        "examples": {r.id: r.examples(20) for r in results if r.checked and r.n_flagged},
    }
    return Record(
        id=RECORD_ID,
        stage=STAGE,
        title="Plausibility of Brooklyn's own outputs F6 to F9 (B3)",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables=json.loads(json.dumps(tables, default=str)),
        checks=[_check(r) for r in results],
        notes=[
            "Reads F6 to F9's published files as a user would; imports no code that built them.",
            "F6's building event-loss table is read from the cache (not committed) when present.",
            f"Every flagged item in {csv_path} (git-ignored).",
            "An invariant must flag nothing; a screen has no pass mark. The judgement is Yuri's.",
        ],
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", type=Path, default=SITE_DATA, help="site/flood/data folder")
    ap.add_argument(
        "--event-losses", type=Path, default=EVENT_LOSSES, help="F6 building event-loss table"
    )
    ap.add_argument("--no-event-losses", action="store_true", help="read published files only")
    ap.add_argument("--out", type=Path, default=OUT, help="folder for the CSV and summary")
    ap.add_argument("--records", type=Path, default=paths.RECORDS, help="folder for the record")
    args = ap.parse_args(argv)
    ev = None if args.no_event_losses else args.event_losses
    d = load(args.site, ev)
    results = run_checks(d)
    csv_path = args.out / CSV_NAME
    table = flagged_table(results)
    write_text_atomic(csv_path, table.to_csv(index=False))
    write_text_atomic(args.out / MD_NAME, markdown(results, csv_path))
    record = build_record(results, args.site, ev, csv_path)
    path = record.write(args.records)
    for r in results:
        state = "not checked" if not r.checked else f"{r.n_flagged:,} of {r.n_examined:,}"
        print(f"{r.stage} {r.kind:9s} {r.id:32s} {state}")
    print(f"record {path}\nflagged items {csv_path} ({len(table):,})\nsummary {args.out / MD_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
