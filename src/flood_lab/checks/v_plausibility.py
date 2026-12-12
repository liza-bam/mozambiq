"""B2a: plausibility checks of the citywide flood release (plan-validation-tier.md §5.1 to §5.3).

    uv run --extra flood python -m flood_lab.checks.v_plausibility --release <folder> [--out <dir>]

Reads ``flood_nyc_buildings.parquet`` and ``meta.json`` of a release folder as a user would and
never imports the code that built them (``flood_lab.citywide``, ``flood_lab.risk``, the page
builders): only ``flood_lab.records``, ``flood_lab.paths`` and ``lab_common`` of this repository.
Every check is a pure function of the table (and the meta dictionary) that returns a ``Result``:
its kind (an *invariant* must flag nothing; a *screen* lists what deserves a look and has no pass
mark), its rule, its threshold with tag ([P] placeholder, [S] sourced), how many buildings it
examined, how many it flagged and the flagged rows (BIN, reason, the values behind the flag). A
plan rule the table cannot answer is returned as "not checked" with the reason.

Writes the record ``site/flood/tests/records/v-plausibility.json``, a CSV of every flagged row and a
short Markdown summary (``data/cache/flood/validation/b2a/``, git-ignored). A check never says
"valid": the judgement is Yuri's (plan §3).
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

RECORD_ID = "v-plausibility"
STAGE = "B2a"
TABLE = "flood_nyc_buildings.parquet"
META = "meta.json"
CARD = "DATA_CARD.md"
OUT = paths.CACHE / "validation" / "b2a"
CSV_NAME = "v_plausibility_flagged.csv"
MD_NAME = "v_plausibility_summary.md"

#: the storms that enter present-day rain loss, in order of severity (requirements §6; Moderate
#: with 2050 sea level is not used for present-day loss)
USED = ("limited_current", "moderate_current", "extreme_2080")
#: every per-storm scenario of the table
STORMS = ("limited_current", "moderate_current", "moderate_2050", "extreme_2080")
EAL_COLS = (
    "rain_eal_ratio_low",
    "rain_eal_ratio_high",
    "rain_eal_ratio_low_atlas14",
    "rain_eal_ratio_high_atlas14",
    "rain_eal_ratio_high_class2_3ft",
)
COAST_RP = (10, 100, 500)
#: how an unknown occupancy group is written: "unknown" in the brief and meta.json, "" in the table
UNKNOWN_GROUP = ("unknown", "")

#: tolerances [P] (brief of stage B2a)
HIGH_LOW_RTOL = 1e-9
EAL_ATOL = 1e-9
USD_RTOL = 1e-6
VALUE_RTOL = 1e-6
#: screens [P] (plan §5.3, thresholds accepted as a start on 12 Dec 2026)
TOP_SHARE = 0.001
Z_LIMIT = 4.0
MAD_SCALE = 1.4826
LONE_RADIUS_M = 50.0
COAST_OVER_RAIN = 10.0
PROJECTED_CRS = "EPSG:32618"

#: Hazus 7.0 Inventory Technical Manual (FEMA, June 2025), Table 6-2 "Default Full Structure
#: Replacement Cost", Structure Replacement Cost/ft2 (2022), printed pages 6-2 and 6-3 [S];
#: transcribed for this check from the manual's text (fema_rsl_hazus-7-invtm_06272025_1.pdf)
HAZUS_6_2 = {
    "RES3A": 134.57,
    "RES3B": 118.30,
    "RES3C": 250.19,
    "RES3D": 232.69,
    "RES3E": 217.05,
    "RES3F": 198.83,
    "RES4": 204.58,
    "RES5": 225.12,
    "RES6": 261.45,
    "COM1": 133.61,
    "COM2": 135.47,
    "COM3": 162.58,
    "COM4": 204.43,
    "COM5": 303.88,
    "COM6": 392.76,
    "COM7": 279.38,
    "COM8": 259.48,
    "COM9": 213.33,
    "COM10": 93.88,
    "IND1": 162.65,
    "IND2": 135.47,
    "IND3": 230.43,
    "IND4": 230.43,
    "IND5": 230.43,
    "IND6": 135.47,
    "AGR1": 135.47,
    "REL1": 222.10,
    "GOV1": 174.35,
    "GOV2": 284.46,
    "EDU1": 237.73,
    "EDU2": 197.10,
}
#: Table 6-3 "Replacement Costs for RES1 Structures" (2022, printed page 6-4) [S]: the lowest
#: and highest of its 48 cells (Economy split level, no basement; Luxury one-story, finished
#: basement)
HAZUS_6_3_RANGE = (111.49, 274.34)
#: USACE CWCCIS tables of 31 March 2026, Table 1, feature code 19 "Buildings, grounds &
#: utilities" [S]: the fiscal quarters covering calendar 2022 (page 22) and calendar 2026 (page 24,
#: projected, marked *). The bound takes the widest factor 2026/2022 these allow, so it does not
#: depend on which quarter the release chose.
CWCCIS_19_2022 = {"2Q22": 1162.67, "3Q22": 1169.55, "4Q22": 1143.96, "1Q23": 1140.31}
CWCCIS_19_2026 = {"2Q26": 1191.66, "3Q26": 1199.35, "4Q26": 1207.05, "1Q27": 1217.31}
HAZUS_SOURCE = "Hazus 7.0 Inventory Technical Manual (FEMA, June 2025), Tables 6-2 and 6-3"
CWCCIS_SOURCE = "USACE CWCCIS tables 31 March 2026, Table 1, feature code 19, pages 22 and 24"


@dataclass
class Result:
    """One check's outcome. ``flagged`` has columns bin, reason, size (for ordering), values."""

    id: str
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
            {"bin": r.bin, "reason": r.reason, "values": r.values}
            for r in order.head(k).itertuples()
        ]


def _empty() -> pd.DataFrame:
    return pd.DataFrame({"bin": [], "reason": [], "size": [], "values": []})


def _plain(x: Any) -> Any:
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def flag_rows(
    df: pd.DataFrame,
    mask: Any,
    cols: list[str],
    reason: Any,
    size: Any = None,
) -> pd.DataFrame:
    """The flagged rows of ``df`` under ``mask``: BIN, reason (text or a Series), a size used to
    order them (larger first) and the values of ``cols``."""
    m = np.asarray(mask, bool)
    if not m.any():
        return _empty()
    sub = df.loc[m]
    values = [{k: _plain(v) for k, v in row.items()} for row in sub[cols].to_dict("records")]
    if isinstance(reason, pd.Series | np.ndarray):
        reasons = np.asarray(reason)[m] if len(reason) == len(df) else np.asarray(reason)
    else:
        reasons = np.full(int(m.sum()), reason, dtype=object)
    if size is None:
        sizes = np.zeros(int(m.sum()))
    else:
        s = np.asarray(size, float)
        sizes = s[m] if s.shape[0] == len(df) else s
    return pd.DataFrame(
        {
            "bin": sub["bin"].astype(str).to_numpy(),
            "reason": reasons,
            "size": sizes,
            "values": values,
        }
    )


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    frames = [f for f in frames if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else _empty()


def _num(df: pd.DataFrame, col: str) -> np.ndarray:
    return pd.to_numeric(df[col], errors="coerce").to_numpy(float)


def _why_empty(df: pd.DataFrame, col: str) -> np.ndarray:
    return df[col].fillna("").astype(str).str.strip().eq("").to_numpy()


# --- 5.1 Losses without a hazard -----------------------------------------------------------------


def rain_loss_without_rain(df: pd.DataFrame) -> Result:
    cls = np.column_stack([df[f"rain_{s}_class"].to_numpy(int) for s in USED])
    dry = (cls == 0).all(axis=1)
    cols = [c for c in EAL_COLS if c in df] + [
        c.replace("rain_eal_ratio_", "rain_eal_") + "_usd" for c in EAL_COLS
    ]
    cols = [c for c in cols if c in df]
    loss = np.zeros(len(df), bool)
    biggest = np.zeros(len(df))
    for c in cols:
        v = np.nan_to_num(_num(df, c))
        loss |= v > 0
        if "ratio" in c:
            biggest = np.maximum(biggest, v)
    hit = dry & loss
    shown = [*(f"rain_{s}_class" for s in USED), *cols]
    return Result(
        id="rain_loss_without_rain",
        kind="invariant",
        rule=(
            "A rain EAL (ratio or dollars, every frequency set) above 0 while the class of every "
            "storm used for present-day loss (limited_current, moderate_current, extreme_2080) is 0"
        ),
        threshold="0 flagged",
        n_examined=len(df),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(df, hit, shown, "rain EAL above 0 with every used class 0", biggest),
        numbers={"dry_in_every_used_storm": int(dry.sum())},
    )


def coast_loss_outside_area(df: pd.DataFrame) -> Result:
    cols = [c for c in ("coast_eal_ratio", "coast_eal_ratio_high", "coast_eal_usd") if c in df]
    outside = df["coast_area"].to_numpy(int) == 0
    loss = np.zeros(len(df), bool)
    for c in cols:
        loss |= np.nan_to_num(_num(df, c)) > 0
    hit = outside & loss
    return Result(
        id="coast_loss_outside_area",
        kind="invariant",
        rule=(
            "A storm-tide EAL (coast_eal_ratio, its high end or dollars) above 0 while coast_area "
            "is 0"
        ),
        threshold="0 flagged",
        n_examined=len(df),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            df,
            hit,
            ["coast_area", *cols],
            "storm-tide loss outside the coastal area",
            np.nan_to_num(_num(df, "coast_eal_ratio")),
        ),
        numbers={"outside_coastal_area": int(outside.sum())},
    )


def coast_loss_without_damage(df: pd.DataFrame) -> Result:
    eal = _num(df, "coast_eal_ratio")
    rp = np.column_stack([_num(df, f"coast_ratio_{r}") for r in COAST_RP])
    examined = ~np.isnan(eal)
    none = examined & (np.nan_to_num(rp) == 0).all(axis=1) & ~np.isnan(rp).any(axis=1)
    hit = none & (eal > 0)
    cols = ["coast_eal_ratio", *(f"coast_ratio_{r}" for r in COAST_RP)]
    return Result(
        id="coast_loss_without_damage",
        kind="invariant",
        rule=(
            "coast_eal_ratio above 0 while the damage ratio at the 10-, 100- and 500-year storm "
            "tides (coast_ratio_10, _100, _500) is 0 at all three"
        ),
        threshold="0 flagged",
        n_examined=int(examined.sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            df,
            hit,
            cols,
            "per-year storm-tide loss with no damage at 10, 100 or 500 years",
            np.nan_to_num(eal),
        ),
        numbers={"no_damage_at_any_return_period": int(none.sum())},
    )


def coast_loss_above_water() -> Result:
    return Result(
        id="coast_loss_above_water",
        kind="invariant",
        rule=(
            "coast_eal_ratio above 0 while the 0.2% still-water level is below the ground at the "
            "building"
        ),
        checked=False,
        note=(
            "not checked: the release table carries neither the ground elevation at the building "
            "nor the still-water level (coast_save_point_m is not documented as a water level); "
            "nothing is assumed in their place"
        ),
    )


def damage_below_curve_start() -> Result:
    return Result(
        id="damage_below_curve_start",
        kind="invariant",
        rule=(
            "A storm's ratio above 0 while depth less first-floor height is at or below the depth "
            "where the curve starts"
        ),
        checked=False,
        note=(
            "not checked: the release names each building's curve (curve_id) but does not carry "
            "the curves' ordinates, so the depth where a curve starts is not in the release; "
            "basement curves start below the first floor, so depth at or below ffh_m alone is not "
            "a defect"
        ),
    )


def value_without_occupancy(df: pd.DataFrame) -> Result:
    group = df["occupancy_group"].fillna("").astype(str).str.strip()
    unknown = group.isin(UNKNOWN_GROUP).to_numpy()
    value = _num(df, "value_usd")
    hit = unknown & ~np.isnan(value)
    spelled = {"unknown": int(group.eq("unknown").sum()), "empty": int(group.eq("").sum())}
    return Result(
        id="value_without_occupancy",
        kind="invariant",
        rule=(
            "value_usd present while occupancy_group is 'unknown' (the release writes an unknown "
            "group as an empty string; both spellings count)"
        ),
        threshold="0 flagged",
        n_examined=int(unknown.sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            df,
            hit,
            ["occupancy", "occupancy_group", "value_usd"],
            "value without occupancy",
            np.nan_to_num(value),
        ),
        numbers={"occupancy_group_spelled": spelled},
    )


def figure_pairs(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """(figure column, reason column, condition) of every figure that has a ``*_why`` column.
    ``condition`` names when a missing figure needs a reason: "always", or "coast_area > 0" (outside
    the coastal area the absence is stated by coast_area itself)."""
    pairs = []
    for s in STORMS:
        for end in ("low", "high"):
            pairs.append((f"rain_{s}_ratio_{end}", f"rain_{s}_why", "always"))
    for c in EAL_COLS:
        pairs.append((c, "rain_eal_why", "always"))
    for c in ("coast_eal_ratio", "coast_eal_ratio_high", *(f"coast_ratio_{r}" for r in COAST_RP)):
        pairs.append((c, "coast_why", "coast_area > 0"))
    pairs.append(("value_usd", "value_why", "always"))
    pairs.append(("detailed_eal_usd", "detailed_why", "tier == 'both'"))
    return [p for p in pairs if p[0] in df and p[1] in df]


def figure_without_reason(df: pd.DataFrame) -> Result:
    frames = []
    examined = np.zeros(len(df), bool)
    hit_any = np.zeros(len(df), bool)
    per_col: dict[str, int] = {}
    for fig, why, cond in figure_pairs(df):
        if cond == "coast_area > 0":
            scope = df["coast_area"].to_numpy(int) > 0
        elif cond == "tier == 'both'":
            scope = df["tier"].astype(str).eq("both").to_numpy()
        else:
            scope = np.ones(len(df), bool)
        missing = scope & np.isnan(_num(df, fig))
        examined |= missing
        hit = missing & _why_empty(df, why)
        per_col[fig] = int(hit.sum())
        hit_any |= hit
        frames.append(flag_rows(df, hit, [fig, why], f"{fig} missing and {why} empty"))
    return Result(
        id="figure_without_reason",
        kind="invariant",
        rule=(
            "A missing figure (NaN) with an empty reason column: per-storm ratios and rain EAL "
            "(rain_*_why, rain_eal_why), storm-tide figures inside the coastal area (coast_why), "
            "value_usd (value_why), detailed_eal_usd where tier is 'both' (detailed_why)"
        ),
        threshold="0 flagged",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        note="n_examined counts buildings with at least one missing figure in scope",
        numbers={"flagged_by_column": per_col},
    )


# --- 5.2 Order and bounds ------------------------------------------------------------------------


def ratio_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if "ratio" in c and pd.api.types.is_numeric_dtype(df[c])]


def ratio_bounds(df: pd.DataFrame) -> Result:
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    per_col: dict[str, dict[str, Any]] = {}
    for c in ratio_columns(df):
        v = _num(df, c)
        ok = ~np.isnan(v)
        examined |= ok
        hit = ok & ((v < 0) | (v > 1))
        if hit.any():
            per_col[c] = {"n": int(hit.sum()), "min": float(v[ok].min()), "max": float(v[ok].max())}
        hit_any |= hit
        dist = np.where(v < 0, -v, v - 1)
        frames.append(flag_rows(df, hit, [c], f"{c} outside [0, 1]", np.nan_to_num(dist)))
    return Result(
        id="ratio_bounds",
        kind="invariant",
        rule="Every column whose name contains 'ratio' lies within [0, 1] where present",
        threshold="0 flagged",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers={"columns": len(ratio_columns(df)), "flagged_by_column": per_col},
    )


def high_low_pairs(df: pd.DataFrame) -> list[tuple[str, str]]:
    """(low, high) column pairs of ratios and dollars."""
    pairs = []
    for c in df.columns:
        if "_low" in c and ("ratio" in c or c.endswith("_usd")):
            h = c.replace("_low", "_high")
            if h in df:
                pairs.append((c, h))
    explicit = [
        ("coast_eal_ratio", "coast_eal_ratio_high"),
        ("coast_eal_usd", "coast_eal_high_usd"),
    ]
    for c in df.columns:
        if c.startswith("measure_") and c.endswith("_usd") and "_high" not in c:
            h = c[: -len("_usd")] + "_high_usd"
            if h in df:
                explicit.append((c, h))
    pairs += [p for p in explicit if p[0] in df and p[1] in df and p not in pairs]
    return pairs


def high_at_least_low(df: pd.DataFrame) -> Result:
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    per_pair: dict[str, int] = {}
    for lo, hi in high_low_pairs(df):
        a, b = _num(df, lo), _num(df, hi)
        ok = ~np.isnan(a) & ~np.isnan(b)
        examined |= ok
        tol = HIGH_LOW_RTOL * np.maximum(np.abs(a), np.abs(b))
        hit = ok & (b < a - tol)
        per_pair[f"{hi} < {lo}"] = int(hit.sum())
        hit_any |= hit
        frames.append(flag_rows(df, hit, [lo, hi], f"{hi} below {lo}", np.nan_to_num(a - b)))
    return Result(
        id="high_at_least_low",
        kind="invariant",
        rule="Every *_high ratio or dollar column is at least its *_low (relative tolerance 1e-9)",
        threshold="0 flagged; tolerance 1e-9 relative",
        tag="P",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers={"pairs": len(high_low_pairs(df)), "flagged_by_pair": per_pair},
    )


def ratio_order(df: pd.DataFrame) -> Result:
    """Ratios do not fall as storms get rarer (limited <= moderate <= extreme, low and high)."""
    cls = np.column_stack([df[f"rain_{s}_class"].to_numpy(int) for s in USED])
    class_falls = (np.diff(cls, axis=1) < 0).any(axis=1)
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    split: dict[str, int] = {}
    for end in ("low", "high"):
        r = np.column_stack([_num(df, f"rain_{s}_ratio_{end}") for s in USED])
        ok = ~np.isnan(r).any(axis=1)
        examined |= ok
        drop = np.where(ok, np.max(r[:, :-1] - r[:, 1:], axis=1, initial=-np.inf), 0)
        drop = np.nan_to_num(drop, nan=0.0, neginf=0.0)
        hit = ok & (drop > 0)
        hit_any |= hit
        reason = np.where(
            class_falls,
            f"ratio_{end} falls with severity where the mapped class falls",
            f"ratio_{end} falls with severity where the class does not fall",
        )
        split[f"{end}_where_class_falls"] = int((hit & class_falls).sum())
        split[f"{end}_where_class_does_not_fall"] = int((hit & ~class_falls).sum())
        cols = [*(f"rain_{s}_class" for s in USED), *(f"rain_{s}_ratio_{end}" for s in USED)]
        frames.append(flag_rows(df, hit, cols, reason, drop))
    return Result(
        id="ratio_order",
        kind="invariant",
        rule=(
            "Per-storm damage ratios do not fall as storms get rarer: limited_current <= "
            "moderate_current <= extreme_2080, low and high separately"
        ),
        threshold="0 flagged",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers=split,
    )


def class_order(df: pd.DataFrame) -> Result:
    """Raw class order and the release's carry flag. The release carries classes forward as a
    running maximum for the per-year figure (D-20, A-2) and marks it in ``rain_class_carried``; the
    invariant is that the flag is set exactly where the mapped classes fall with severity."""
    cls = np.column_stack([df[f"rain_{s}_class"].to_numpy(int) for s in USED])
    falls = (np.diff(cls, axis=1) < 0).any(axis=1)
    carried = df["rain_class_carried"].astype(bool).to_numpy()
    hit = falls != carried
    reason = np.where(
        falls, "classes fall but rain_class_carried is false", "rain_class_carried without a fall"
    )
    cols = [*(f"rain_{s}_class" for s in USED), "rain_class_carried"]
    return Result(
        id="class_order",
        kind="invariant",
        rule=(
            "Depth class order limited_current <= moderate_current <= extreme_2080 (raw, as "
            "mapped, reported); the invariant: rain_class_carried is true exactly where the raw "
            "order is broken (the release's running maximum of classes, D-20)"
        ),
        threshold="0 flagged",
        n_examined=len(df),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(df, hit, cols, reason),
        numbers={
            "raw_class_order_broken": int(falls.sum()),
            "rain_class_carried_true": int(carried.sum()),
        },
    )


def frequency_sets(meta: dict[str, Any]) -> dict[str, list[tuple[str, float]]]:
    """Set name -> [(scenario column stem, AEP)] in the order given, anchor first."""
    return {
        name: [(p["scenario"].replace("-", "_"), float(p["aep"])) for p in points]
        for name, points in meta["frequency_sets"].items()
    }


def expected_annual(aeps: np.ndarray, ratios: np.ndarray) -> np.ndarray:
    """Trapezoid over AEP between the points plus the last point's damage times its AEP (the
    tail); one row per building. A row with a missing ratio gives NaN."""
    a = np.asarray(aeps, float)
    r = np.asarray(ratios, float)
    body = ((a[:-1] - a[1:]) * (r[:, :-1] + r[:, 1:]) / 2.0).sum(axis=1)
    return body + r[:, -1] * a[-1]


def carried_ratios(df: pd.DataFrame, end: str, stems: list[str]) -> np.ndarray:
    """Ratios at the classes carried forward as a running maximum over severity (D-20, A-2): where
    a storm's mapped class is below the highest class of a less severe storm, the ratio of that
    storm (the one that reached the class) is used."""
    cur_cls = np.full(len(df), -1)
    cur_r = np.zeros(len(df))
    out = []
    for s in stems:
        c = df[f"rain_{s}_class"].to_numpy(int)
        r = _num(df, f"rain_{s}_ratio_{end}")
        take = c >= cur_cls
        cur_r = np.where(take, r, cur_r)
        cur_cls = np.where(take, c, cur_cls)
        out.append(cur_r.copy())
    return np.column_stack(out)


def eal_recomputation(df: pd.DataFrame, meta: dict[str, Any]) -> Result:
    sets = frequency_sets(meta)
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    largest: dict[str, float] = {}
    flagged_by: dict[str, int] = {}
    raw_flagged: dict[str, int] = {}
    for name, points in sets.items():
        if points[0][0] != "anchor":
            raise ValueError(f"frequency set {name}: the first point is not the anchor")
        stems = [s for s, _ in points[1:]]
        aeps = np.array([a for _, a in points])
        suffix = "" if name == "baseline" else f"_{name}"
        for end in ("low", "high"):
            col = f"rain_eal_ratio_{end}{suffix}"
            if col not in df:
                continue
            given = _num(df, col)
            for label, m in (
                ("carried", carried_ratios(df, end, stems)),
                ("raw", np.column_stack([_num(df, f"rain_{s}_ratio_{end}") for s in stems])),
            ):
                m = np.hstack([np.zeros((len(df), 1)), m])
                mine = expected_annual(aeps, m)
                both = ~np.isnan(mine) & ~np.isnan(given)
                diff = np.where(both, np.abs(mine - given), 0.0)
                hit = (np.isnan(mine) != np.isnan(given)) | (both & (diff > EAL_ATOL))
                if label == "raw":
                    raw_flagged[col] = int(hit.sum())
                    continue
                examined |= ~np.isnan(given) | ~np.isnan(mine)
                hit_any |= hit
                flagged_by[col] = int(hit.sum())
                largest[col] = float(diff.max()) if len(diff) else 0.0
                df_mine = df.assign(_recomputed=mine)
                cols = [
                    *(f"rain_{s}_class" for s in stems),
                    *(f"rain_{s}_ratio_{end}" for s in stems),
                    col,
                    "_recomputed",
                ]
                fl = flag_rows(df_mine, hit, cols, f"{col} differs from the recomputation", diff)
                frames.append(fl)
    return Result(
        id="eal_recomputation",
        kind="invariant",
        rule=(
            "rain_eal_ratio_low/high (baseline) and _atlas14 recomputed from the per-storm ratios "
            "with the AEPs of meta.json: points (0.5, 0) anchor, limited, moderate (current sea "
            "level), extreme 2080; trapezoid over AEP between points plus the last point's ratio "
            "times its AEP; classes carried forward as a running maximum over severity (D-20, A-2: "
            "a storm whose mapped class is below an earlier storm's takes that storm's ratio). "
            "rain_eal_ratio_high_class2_3ft is not recomputed: the release has no per-storm ratio "
            "at the 3 ft class-2 end"
        ),
        threshold="0 flagged; absolute difference above 1e-9",
        tag="P",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers={
            "flagged_by_column": flagged_by,
            "largest_abs_difference": largest,
            "flagged_without_carry_by_column": raw_flagged,
        },
        note=(
            "flagged_without_carry_by_column: the same comparison with the per-storm ratios as "
            "mapped (no running maximum), for reference only"
        ),
    )


def usd_pairs(df: pd.DataFrame) -> list[tuple[str, str]]:
    """(dollar column, ratio column) twins."""
    pairs = []
    for s in STORMS:
        for end in ("low", "high"):
            pairs.append((f"rain_{s}_{end}_usd", f"rain_{s}_ratio_{end}"))
    for c in EAL_COLS:
        pairs.append((c.replace("rain_eal_ratio_", "rain_eal_") + "_usd", c))
    pairs += [("coast_eal_usd", "coast_eal_ratio"), ("coast_eal_high_usd", "coast_eal_ratio_high")]
    pairs += [(f"coast_{r}_usd", f"coast_ratio_{r}") for r in COAST_RP]
    for m in ("fill", "dfp3ft"):
        pairs += [
            (f"measure_{m}_avoided_eal_usd", f"measure_{m}_avoided_eal_ratio_low"),
            (f"measure_{m}_avoided_eal_high_usd", f"measure_{m}_avoided_eal_ratio_high"),
            (f"measure_{m}_avoided_coast_eal_usd", f"measure_{m}_avoided_coast_eal_ratio"),
        ]
    return [p for p in pairs if p[0] in df and p[1] in df]


def break_even_pairs(df: pd.DataFrame, meta: dict[str, Any]) -> list[tuple[str, str, float]]:
    out = []
    for m, spec in (meta.get("measures") or {}).items():
        a = spec.get("annuity_factor")
        if a is None:
            continue
        for be, av in (
            (f"measure_{m}_break_even_usd", f"measure_{m}_avoided_eal_usd"),
            (f"measure_{m}_break_even_high_usd", f"measure_{m}_avoided_eal_high_usd"),
            (f"measure_{m}_coast_break_even_usd", f"measure_{m}_avoided_coast_eal_usd"),
        ):
            if be in df and av in df:
                out.append((be, av, float(a)))
    return out


def dollars_match_ratio(df: pd.DataFrame, meta: dict[str, Any] | None = None) -> Result:
    value = _num(df, "value_usd")
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    per: dict[str, int] = {}
    triples = [(u, r, None) for u, r in usd_pairs(df)]
    triples += [(be, av, a) for be, av, a in break_even_pairs(df, meta or {})]
    for usd, base, factor in triples:
        got = _num(df, usd)
        expect = _num(df, base) * (value if factor is None else factor)
        both = ~np.isnan(got) & ~np.isnan(expect)
        examined |= ~np.isnan(got) | ~np.isnan(expect)
        scale = np.maximum(np.abs(got), np.abs(expect))
        diff = np.where(both, np.abs(got - expect), 0.0)
        hit = (np.isnan(got) != np.isnan(expect)) | (both & (diff > USD_RTOL * scale))
        per[usd] = int(hit.sum())
        hit_any |= hit
        what = "value_usd" if factor is None else f"annuity factor {factor}"
        cols = [usd, base] + (["value_usd"] if factor is None else [])
        size = np.where(both, diff / np.where(scale > 0, scale, 1.0), np.inf)
        frames.append(flag_rows(df, hit, cols, f"{usd} is not {base} x {what}", size))
    return Result(
        id="dollars_match_ratio",
        kind="invariant",
        rule=(
            "Every dollar twin equals its ratio times value_usd (rain per storm and per year, "
            "storm tide, measures' avoided EAL), and each break-even equals its avoided EAL times "
            "the measure's annuity factor in meta.json; empty exactly where the product is"
        ),
        threshold="0 flagged; tolerance 1e-6 relative",
        tag="P",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers={"pairs": len(triples), "flagged_by_column": per},
    )


def negative_amounts(df: pd.DataFrame) -> Result:
    cols = [
        c
        for c in df.columns
        if (c.endswith("_usd") or c.startswith("measure_")) and pd.api.types.is_float_dtype(df[c])
    ]
    frames = []
    hit_any = np.zeros(len(df), bool)
    examined = np.zeros(len(df), bool)
    per: dict[str, dict[str, Any]] = {}
    most = 0.0
    for c in cols:
        v = _num(df, c)
        ok = ~np.isnan(v)
        examined |= ok
        hit = ok & (v < 0)
        if hit.any():
            per[c] = {"n": int(hit.sum()), "min": float(v[hit].min())}
            most = min(most, float(v[hit].min()))
        hit_any |= hit
        frames.append(flag_rows(df, hit, [c], f"{c} below 0", np.nan_to_num(-v)))
    return Result(
        id="negative_amounts",
        kind="invariant",
        rule="No value below 0 in any *_usd column or numeric measure_* column",
        threshold="0 flagged",
        n_examined=int(examined.sum()),
        n_flagged=int(hit_any.sum()),
        flagged=_concat(frames),
        numbers={"columns": len(cols), "flagged_by_column": per, "most_negative": most},
    )


def unit_cost_bounds() -> dict[str, tuple[float, float]]:
    """Occupancy -> (lowest, highest) 2026 USD per square foot the sources allow."""
    lo_f = min(CWCCIS_19_2026.values()) / max(CWCCIS_19_2022.values())
    hi_f = max(CWCCIS_19_2026.values()) / min(CWCCIS_19_2022.values())
    out = {k: (v * lo_f, v * hi_f) for k, v in HAZUS_6_2.items()}
    out["RES1"] = (HAZUS_6_3_RANGE[0] * lo_f, HAZUS_6_3_RANGE[1] * hi_f)
    return out


def value_per_sqft(df: pd.DataFrame) -> Result:
    value = _num(df, "value_usd")
    area = _num(df, "floor_area_sqft")
    ok = ~np.isnan(value) & ~np.isnan(area) & (area > 0)
    per = np.where(ok, value / np.where(area > 0, area, 1.0), np.nan)
    occ = df["occupancy"].fillna("").astype(str).to_numpy()
    dist: dict[str, dict[str, float]] = {}
    for o in sorted(set(occ[ok])):
        v = per[ok & (occ == o)]
        dist[o] = {
            "n": int(v.size),
            "min": float(v.min()),
            "median": float(np.median(v)),
            "max": float(v.max()),
        }
    bounds = unit_cost_bounds()
    lo = np.array([bounds.get(o, (np.nan, np.nan))[0] for o in occ])
    hi = np.array([bounds.get(o, (np.nan, np.nan))[1] for o in occ])
    no_cost = ok & np.isnan(lo)
    out = ok & ~np.isnan(lo) & ((per < lo * (1 - VALUE_RTOL)) | (per > hi * (1 + VALUE_RTOL)))
    hit = out | no_cost
    reason = np.where(
        no_cost, "no Hazus unit cost for this occupancy", "outside the unit-cost range"
    )
    size = np.where(
        no_cost, np.inf, np.nan_to_num(np.maximum(lo - per, per - hi) / np.maximum(lo, 1))
    )
    d2 = df.assign(_usd_per_sqft=per, _bound_low=lo, _bound_high=hi)
    cols = [
        "occupancy",
        "value_usd",
        "floor_area_sqft",
        "_usd_per_sqft",
        "_bound_low",
        "_bound_high",
    ]
    return Result(
        id="value_per_sqft",
        kind="invariant",
        rule=(
            "value_usd / floor_area_sqft within the Hazus 7 unit-cost range of its occupancy "
            "(Table 6-2; RES1 the full range of Table 6-3) brought from 2022 to 2026 USD by "
            "CWCCIS feature code 19, with the widest 2026/2022 index ratio of the calendar-year "
            "quarters"
        ),
        threshold="0 flagged; bounds [S] (Hazus 7 Tables 6-2/6-3, CWCCIS), tolerance 1e-6 relative",
        tag="S",
        n_examined=int(ok.sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(d2, hit, cols, reason, size),
        numbers={
            "distribution_by_occupancy": dist,
            "bounds_usd_per_sqft": {k: list(v) for k, v in sorted(bounds.items())},
        },
    )


def annual_at_most_peak() -> Result:
    return Result(
        id="annual_at_most_peak",
        kind="invariant",
        rule=(
            "The annual ratio is at most the largest storm ratio times the total exceedance "
            "probability the frequencies give"
        ),
        checked=False,
        note=(
            "not checked as a separate rule: eal_recomputation reproduces the annual ratio from "
            "the storm ratios and the AEPs, which implies the bound (anchor AEP 0.5 times the "
            "largest carried ratio) wherever it matches"
        ),
    )


# --- 5.3 Spikes and outliers ---------------------------------------------------------------------


def top_rain_cost(df: pd.DataFrame) -> Result:
    v = _num(df, "rain_eal_high_usd")
    ok = ~np.isnan(v)
    k = math.ceil(TOP_SHARE * int(ok.sum()))
    idx = np.flatnonzero(ok)
    top = idx[np.argsort(-v[ok], kind="stable")[:k]]
    hit = np.zeros(len(df), bool)
    hit[top] = True
    cols = [
        "rain_eal_high_usd",
        "value_usd",
        "occupancy",
        "curve_id",
        "ffh_m",
        "basement",
        *(f"rain_{s}_class" for s in STORMS),
        "nta2020",
    ]
    return Result(
        id="top_rain_cost",
        kind="screen",
        rule=(
            "The 0.1% of buildings with a figure that have the largest rain_eal_high_usd, with "
            "drivers"
        ),
        threshold="top 0.1% [P]",
        tag="P",
        n_examined=int(ok.sum()),
        n_flagged=k,
        flagged=flag_rows(df, hit, cols, "top 0.1% rain cost", np.nan_to_num(v)),
        numbers={"cut_usd": float(v[top].min()) if k else None},
    )


def robust_z(values: np.ndarray, groups: np.ndarray) -> tuple[np.ndarray, dict[str, int]]:
    """(x - median) / (1.4826 MAD) within each group; NaN where the MAD is 0 or x is NaN."""
    z = np.full(values.shape, np.nan)
    stats = {"groups": 0, "groups_mad_zero": 0, "not_screened_mad_zero_off_median": 0}
    frame = pd.DataFrame({"g": groups, "x": values}).dropna(subset=["x"])
    frame = frame[frame["g"] != ""]
    for _g, part in frame.groupby("g", sort=True):
        stats["groups"] += 1
        x = part["x"].to_numpy(float)
        med = float(np.median(x))
        mad = float(np.median(np.abs(x - med))) * MAD_SCALE
        if mad == 0:
            stats["groups_mad_zero"] += 1
            stats["not_screened_mad_zero_off_median"] += int((x != med).sum())
            continue
        z[part.index.to_numpy()] = (x - med) / mad
    return z, stats


def nta_outliers(df: pd.DataFrame, col: str) -> Result:
    d = df.reset_index(drop=True)
    v = _num(d, col)
    g = d["nta2020"].fillna("").astype(str).to_numpy()
    z, stats = robust_z(v, g)
    hit = ~np.isnan(z) & (np.abs(z) > Z_LIMIT)
    d2 = d.assign(_robust_z=z)
    return Result(
        id=f"nta_outliers_{col}",
        kind="screen",
        rule=(
            f"Within each 2020 NTA, buildings whose {col} has a robust z-score "
            "(x - median) / (1.4826 MAD) above 4 in size; buildings with a figure only; an NTA "
            "whose MAD is 0 cannot be screened this way and is counted"
        ),
        threshold="|z| > 4 [P]",
        tag="P",
        n_examined=int((~np.isnan(v) & (g != "")).sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            d2,
            hit,
            ["nta2020", col, "value_usd", "occupancy", "_robust_z"],
            "|z| above 4 in its NTA",
            np.abs(np.nan_to_num(z)),
        ),
        numbers=stats,
    )


def projected_xy(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    from pyproj import Transformer

    t = Transformer.from_crs("EPSG:4326", PROJECTED_CRS, always_xy=True)
    x, y = t.transform(lon, lat)
    return np.column_stack([x, y])


def lone_wet(df: pd.DataFrame, radius_m: float = LONE_RADIUS_M) -> Result:
    from scipy.spatial import cKDTree

    d = df.reset_index(drop=True)
    lat, lon = _num(d, "lat"), _num(d, "lon")
    ok = ~np.isnan(lat) & ~np.isnan(lon)
    idx = np.flatnonzero(ok)
    xy = projected_xy(lat[ok], lon[ok])
    cls = d["rain_extreme_2080_class"].to_numpy(int)[ok]
    tree = cKDTree(xy)
    wet = np.flatnonzero(cls > 0)
    lone = np.zeros(len(d), bool)
    no_neighbour = 0
    near = tree.query_ball_point(xy[wet], r=radius_m)
    n_near = np.zeros(len(d))
    for i, found in zip(wet, near, strict=True):
        others = [j for j in found if j != i]
        if not others:
            no_neighbour += 1
            continue
        if (cls[others] == 0).all():
            lone[idx[i]] = True
            n_near[idx[i]] = len(others)
    cols = ["lat", "lon", "rain_extreme_2080_class", "rain_extreme_2080_ratio_high", "nta2020"]
    d2 = d.assign(_neighbours_within_r=n_near)
    return Result(
        id="lone_wet",
        kind="screen",
        rule=(
            "rain_extreme_2080_class above 0 while every other building within 50 m (EPSG:32618, "
            "KD-tree) has class 0; a wet building with no other building within 50 m is counted, "
            "not listed"
        ),
        threshold="50 m [P]",
        tag="P",
        n_examined=int((cls > 0).sum()),
        n_flagged=int(lone.sum()),
        flagged=flag_rows(
            d2,
            lone,
            [*cols, "_neighbours_within_r"],
            "wet while every building within 50 m is dry",
            n_near,
        ),
        numbers={"wet_without_any_building_within_r": no_neighbour},
    )


def coast_far_above_rain(df: pd.DataFrame) -> Result:
    c = _num(df, "coast_eal_usd")
    r = _num(df, "rain_eal_high_usd")
    ok = ~np.isnan(c) & ~np.isnan(r)
    hit = ok & (c > COAST_OVER_RAIN * r) & (c > 0)

    rain_zero = hit & (r == 0)
    return Result(
        id="coast_far_above_rain",
        kind="screen",
        rule=(
            "coast_eal_usd more than 10 times rain_eal_high_usd (buildings with both figures and "
            "storm-tide cost above 0). The plan's condition 'more than 1 km from the shoreline' is "
            "NOT applied: no shoreline layer is in the release or the repository's cache"
        ),
        threshold="10 times [P]; distance condition (1 km [P]) not applied",
        tag="P",
        n_examined=int(ok.sum()),
        n_flagged=int(hit.sum()),
        flagged=flag_rows(
            df,
            hit,
            ["coast_eal_usd", "rain_eal_high_usd", "coast_zone", "nta2020"],
            np.where(rain_zero, "storm-tide cost with rain cost 0", "storm tide above 10 x rain"),
            np.where(hit, c, 0.0),
        ),
        numbers={"flagged_with_rain_cost_0": int(rain_zero.sum())},
        note="ratio coast/rain is infinite where rain cost is 0; ordered by storm-tide cost",
    )


def nta_totals_map() -> Result:
    return Result(
        id="nta_totals_map",
        kind="screen",
        rule="Neighbourhood totals far from what their building count and value predict, as a map",
        checked=False,
        note="not built in stage B2a: the plan asks for a map for review; no rule or threshold",
    )


# --- run -----------------------------------------------------------------------------------------


def run_checks(df: pd.DataFrame, meta: dict[str, Any], *, spatial: bool = True) -> list[Result]:
    """Every check, in plan order. ``spatial`` False skips the lone-wet screen (needs pyproj)."""
    out = [
        rain_loss_without_rain(df),
        coast_loss_outside_area(df),
        coast_loss_above_water(),
        damage_below_curve_start(),
        value_without_occupancy(df),
        figure_without_reason(df),
        ratio_bounds(df),
        high_at_least_low(df),
        class_order(df),
        ratio_order(df),
        annual_at_most_peak(),
        eal_recomputation(df, meta),
        coast_loss_without_damage(df),
        dollars_match_ratio(df, meta),
        negative_amounts(df),
        value_per_sqft(df),
        top_rain_cost(df),
        nta_outliers(df, "rain_eal_high_usd"),
        nta_outliers(df, "coast_eal_usd"),
    ]
    if spatial:
        out.append(lone_wet(df))
    out += [coast_far_above_rain(df), nta_totals_map()]
    return out


def flagged_table(results: list[Result]) -> pd.DataFrame:
    frames = []
    for r in results:
        if r.flagged.empty:
            continue
        f = r.flagged.copy()
        f.insert(0, "check", r.id)
        f["values"] = [json.dumps(v, sort_keys=True, default=str) for v in f["values"]]
        frames.append(f[["check", "bin", "reason", "size", "values"]])
    if not frames:
        return pd.DataFrame(columns=["check", "bin", "reason", "size", "values"])
    return pd.concat(frames, ignore_index=True)


def _check(r: Result) -> Check:
    tag = f" [{r.tag}]" if r.tag else ""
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
            unit="buildings",
        )
    return Check(
        r.id,
        r.rule,
        r.n_flagged == 0,
        value=r.n_flagged,
        threshold=0,
        proposed=r.tag == "P",
        note=f"invariant: {r.n_flagged} of {r.n_examined} flagged; {r.threshold}{tag}. {r.note}",
        unit="buildings",
    )


def summary_rows(results: list[Result]) -> list[dict[str, Any]]:
    return [
        {
            "id": r.id,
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


def markdown(results: list[Result], release: str, csv_path: Path) -> str:
    lines = [
        f"# B2a plausibility checks of {release}",
        "",
        "Generated by `python -m flood_lab.checks.v_plausibility`; the record "
        f"`site/flood/tests/records/{RECORD_ID}.json` holds the same numbers. An invariant must "
        "flag nothing; a screen lists what deserves a look. No check says 'valid'.",
        "",
        "| Check | Kind | Threshold | Examined | Flagged |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for r in results:
        if not r.checked:
            lines.append(f"| {r.id} | {r.kind} | not checked | | |")
        else:
            lines.append(
                f"| {r.id} | {r.kind} | {r.threshold} | {r.n_examined:,} | {r.n_flagged:,} |"
            )
    lines += ["", "## Not checked", ""]
    lines += [f"- {r.id}: {r.note}" for r in results if not r.checked]
    lines += ["", "## Flagged invariants: the three largest examples", ""]
    for r in results:
        if r.kind == "invariant" and r.checked and r.n_flagged:
            lines.append(f"### {r.id} ({r.n_flagged:,} flagged)")
            lines.append("")
            for e in r.examples():
                lines.append(
                    f"- BIN {e['bin']}: {e['reason']}; "
                    f"`{json.dumps(e['values'], sort_keys=True, default=str)}`"
                )
            lines.append("")
    lines += [f"Every flagged row: `{csv_path}`.", ""]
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


def build_record(
    results: list[Result], meta: dict[str, Any], release_dir: Path, csv_path: Path, n_rows: int
) -> Record:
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
        Parameter("high_low_rtol", HIGH_LOW_RTOL, "P", "brief of stage B2a"),
        Parameter("eal_atol", EAL_ATOL, "P", "brief of stage B2a"),
        Parameter("usd_rtol", USD_RTOL, "P", "brief of stage B2a"),
        Parameter("value_bound_rtol", VALUE_RTOL, "P", "brief of stage B2a"),
        Parameter("top_share", TOP_SHARE, "P", "plan-validation-tier.md §5.3"),
        Parameter("robust_z_limit", Z_LIMIT, "P", "plan-validation-tier.md §5.3"),
        Parameter("mad_scale", MAD_SCALE, "S", "normal-consistency constant of the MAD"),
        Parameter("lone_wet_radius_m", LONE_RADIUS_M, "P", "plan-validation-tier.md §5.3"),
        Parameter("coast_over_rain", COAST_OVER_RAIN, "P", "plan-validation-tier.md §5.3"),
        Parameter(
            "hazus_table_6_2_usd_per_sqft_2022", HAZUS_6_2, "S", HAZUS_SOURCE + ", pp. 6-2, 6-3"
        ),
        Parameter(
            "hazus_table_6_3_range_2022", list(HAZUS_6_3_RANGE), "S", HAZUS_SOURCE + ", p. 6-4"
        ),
        Parameter("cwccis_19_2022", CWCCIS_19_2022, "S", CWCCIS_SOURCE),
        Parameter("cwccis_19_2026_projected", CWCCIS_19_2026, "S", CWCCIS_SOURCE),
    ]
    for name, points in meta.get("frequency_sets", {}).items():
        for p in points:
            params.append(
                Parameter(
                    f"aep_{name}_{p['scenario']}", p["aep"], p["tag"], f"meta.json: {p['source']}"
                )
            )
    numbers: dict[str, Any] = {
        "release": meta.get("release"),
        "release_commit": meta.get("commit"),
        "release_built_at": meta.get("built_at"),
        "release_versions": meta.get("versions"),
        "rows": n_rows,
        "checker_commit": _commit(),
        "by_check": {
            r.id: {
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
        title=f"Plausibility of the citywide flood release {meta.get('release', '')} (B2a)",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables=json.loads(json.dumps(tables, default=str)),
        checks=[_check(r) for r in results],
        notes=[
            "Reads the release table as a user would; imports no code that built it.",
            f"Release read in place from {release_dir}; every flagged row in {csv_path} "
            "(git-ignored).",
            "An invariant must flag nothing; a screen has no pass mark. The judgement is Yuri's.",
        ],
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", type=Path, required=True, help="release folder")
    ap.add_argument("--out", type=Path, default=OUT, help="folder for the CSV and summary")
    ap.add_argument("--records", type=Path, default=paths.RECORDS, help="folder for the record")
    args = ap.parse_args(argv)
    meta = json.loads((args.release / META).read_text(encoding="utf-8"))
    df = pd.read_parquet(args.release / TABLE)
    results = run_checks(df, meta)
    csv_path = args.out / CSV_NAME
    table = flagged_table(results)
    write_text_atomic(csv_path, table.to_csv(index=False))
    release = str(meta.get("release", args.release.name))
    write_text_atomic(args.out / MD_NAME, markdown(results, release, csv_path))
    record = build_record(results, meta, args.release, csv_path, len(df))
    path = record.write(args.records)
    for r in results:
        state = "not checked" if not r.checked else f"{r.n_flagged:,} of {r.n_examined:,}"
        print(f"{r.kind:9s} {r.id:36s} {state}")
    print(f"record {path}\nflagged rows {csv_path} ({len(table):,})\nsummary {args.out / MD_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
