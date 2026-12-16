# ruff: noqa: E501
"""V.2: ``pv_plant_hail_v1`` cases for the Stage R loss, beside v0 on the same event set.

Stage R (``crc_lab.radar.stage_r``) runs its event set once per band; for each case below it builds one
tabulated impact per plant type (glass class, mounting, fixed tilt) and computes the loss again on the
same events. The gust given hail is read from the Stage J build (``data/joint/summary.json``, decision J-b).
Results go to ``data/assets/radar_r_<area>/v1_loss.json`` and ``plant_loss_v1.parquet``; report 10 is
generated from them (``crc_lab.impacts.report10``).
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd

from crc_lab.impacts import pv_hail_v1 as v1

JOINT = Path("data/joint/summary.json")
MAIN = "v1"
#: (name, Case fields to change, gust sample) [P] the choice of cases
CASES: list[tuple[str, dict[str, Any], str]] = [
    (MAIN, {}, "mrms"),
    ("v1, wind first (trigger 37.3 mph)", {"rule": "wind_first"}, "mrms"),
    ("v1, elastic (no inelastic correction)", {"inelastic": False}, "mrms"),
    ("v1, inelastic read as x3.2 at 75°", {"inelastic": "alternative"}, "mrms"),
    ("v1, calm (no wind)", {}, "calm"),
    ("v1, stow faces away from the wind", {"direction": "away"}, "mrms"),
    ("v1, stones drift at half the gust", {"drift": 0.5}, "mrms"),
    ("v1, momentum instead of energy", {"mode": "momentum"}, "mrms"),
    ("v1, vendor alert (Xweather)", {"trigger": "vendor_alert"}, "mrms"),
    ("v1, MRMS MESH alert", {"trigger": "mrms_mesh_1in"}, "mrms"),
    ("v1, 18 min needed to stow", {"time_needed_min": 18.0}, "mrms"),
    ("v1, gusts of all eras", {}, "all_eras"),
    ("v1, v0's stow chance 0.8", {"p_stow": 0.8}, "mrms"),
    # Stage M (docs/plan-components-measures.md, M): changes to trackers only ("trackers") or a glass class
    # replaced at repowering ("glass": old -> new key of pv_hail_v1.json); fixed plants keep the base case
    # for M1-M3. M3 with the vendor alert, M5 (wind first) and M1's upper bound ("away") are the cases above.
    ("M1 stow with the wind behind it", {"trackers": {"direction": "sheltered_side"}}, "mrms"),
    ("M2 stow at 75°", {"trackers": {"stow_tilt_deg": 75.0}}, "mrms"),
    ("M3 stow chance 0.95", {"trackers": {"p_stow": 0.95}}, "mrms"),
    (
        "M4 3.2/2.0 glass-glass at repowering",
        {"glass": {"glass_glass_2.0": "glass_glass_3_2_2_0"}},
        "mrms",
    ),
    (
        "M4 4.0 mm glass at repowering (sensitivity)",
        {"glass": {"glass_glass_2.0": "glass_glass_4_0"}},
        "mrms",
    ),
    ("M1+M2", {"trackers": {"direction": "sheltered_side", "stow_tilt_deg": 75.0}}, "mrms"),
    ("M1+M3", {"trackers": {"direction": "sheltered_side", "trigger": "vendor_alert"}}, "mrms"),
    (
        "M2+M4",
        {"trackers": {"stow_tilt_deg": 75.0}, "glass": {"glass_glass_2.0": "glass_glass_3_2_2_0"}},
        "mrms",
    ),
    (
        "M1+M2+M3+M4",
        {
            "trackers": {
                "direction": "sheltered_side",
                "stow_tilt_deg": 75.0,
                "trigger": "vendor_alert",
            },
            "glass": {"glass_glass_2.0": "glass_glass_3_2_2_0"},
        },
        "mrms",
    ),
]


def is_measure(name: str) -> bool:
    """A Stage M case (report 12), left out of report 10's cases."""
    return name.startswith("M")


def case_for(row: Any, change: dict[str, Any]) -> v1.Case:
    """The plant's base case with a CASES change: plain Case fields apply to every plant; "trackers"
    holds fields for trackers only; "glass" maps a plant's glass class to another (repowering)."""
    change = dict(change)
    trackers = change.pop("trackers", {})
    glass = change.pop("glass", {})
    case = replace(base_case(row), **change)
    if case.tracker and trackers:
        case = replace(case, **trackers)
    if case.glass_class in glass:
        case = replace(case, glass_class=glass[case.glass_class])
    return case


def gust_samples(root: Path) -> dict[str, v1.Gusts]:
    s = json.loads((root / JOINT).read_text())
    out = {"calm": v1.Gusts.calm()}
    for key, name in (("mrms", "gust_given_hail_mrms"), ("all_eras", "gust_given_hail_all_eras")):
        g = s[name]
        out[key] = v1.Gusts.from_table(
            g["share_below_floor"], g["peak_quantiles_ms"], g["floor_ms"]
        )
    return out


def base_case(row: Any) -> v1.Case:
    if row.tracker:
        return v1.Case(glass_class=row.glass_class)
    return v1.Case(
        glass_class=row.glass_class, tracker=False, stow_tilt_deg=float(row.stow_tilt_deg)
    )


def alternatives(root: Path, plants: pd.DataFrame) -> dict[str, tuple[pd.DataFrame, dict]]:
    """Case name -> (plants with their v1 impact name, impacts by name). ``plants`` needs the columns
    glass_class, tracker and stow_tilt_deg (Stage R's plant table)."""
    from crc_lab.impacts import crc_adapter

    gusts = gust_samples(root)
    alt = v1.load()["inelastic"]["alternative_factor_at_75_deg"]["value"]
    out = {}
    for name, change, gust_key in CASES:
        change = dict(change)
        if change.get("inelastic") == "alternative":
            change["inelastic"] = alt
        impacts: dict[str, Any] = {}
        names = []
        for r in plants.itertuples():
            case = case_for(r, change)
            key = f"{name}[{case.glass_class}, {'tracker' if case.tracker else f'fixed {case.stow_tilt_deg:g}'}]"
            if key not in impacts:
                impacts[key] = crc_adapter.tabulated(v1.table(case, gusts[gust_key]))
            names.append(key)
        out[name] = (plants.assign(impact=names), impacts)
    return out


def describe(root: Path) -> dict[str, Any]:
    """The inputs of the cases, for the results file."""
    s = json.loads((root / JOINT).read_text())
    return {
        "p_stow": {t: v1.p_stow(t) for t in v1.load()["p_stow"]["triggers"]},
        "p_stow_main": v1.p_stow(),
        "gust_given_hail_mrms": s["gust_given_hail_mrms"],
        "gust_given_hail_all_eras": s["gust_given_hail_all_eras"],
        "joint_built_at": s["built_at"],
        "cases": [{"name": n, "change": c, "gusts": g} for n, c, g in CASES],
    }
