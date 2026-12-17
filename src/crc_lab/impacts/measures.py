# ruff: noqa: E501
"""Stage M: ``python -m crc_lab.impacts.measures``, resilience measures valued against the CA composite (report 12).

Plan: ``docs/plan-components-measures.md``, section M and decisions M-a to M-f. Parameters, each with its tag and
source: ``measures.json``.

- **Base**: v1 main case (hail first, NWS trigger, direction uniform) inside the Stage CA composite (hail on
  modules, thunderstorm wind [P] and tornado [P] on their components, each component capped at its value a
  year, decision CA-g [D]).
- **A measure** is a hail case of Stage R (``pv_hail_v1_loss.CASES``, computed on the same band event sets and
  written per simulated year to ``plant_year_loss.parquet``). For every plant the composite is built once per case
  with the **same** wind and tornado draws (``composite.plant_draws``, the composite's seed), so for M1-M5 the
  differences come from hail alone (through the component cap where a year is capped).
- Per plant and measure: composite EAL, avoided EAL = EAL(base) - EAL(measure) (not clipped, decision M-c),
  avoided 1-in-100-year loss (difference of the two 99% quantiles of the plant's years), avoided lost revenue
  (CA.3, a separate line), break-even cost = present value of the avoided EAL at 7% over 15, 20 and 30 years
  (3.1% as a sensitivity, "not a FEMA rate"), in $ and in c/W AC (AC capacity from the asset table).
- Combinations are their own Stage R cases (computed, never summed); the sum of the singles is shown beside.
- FM4: the ratio across drawn project lives (20 years at 7%) of the study area's avoided loss per year.
- Costs beside the break-even only for M2 and M4 (M-f): source c/W taken as DC, converted to AC with the
  ILR range (c/W AC = c/W DC x ILR), shown as a range.

Writes ``data/assets/measures/`` (``plant_measures.parquet``, ``summary.json``), the data card
``docs/data-cards/measures/plant-measures.md``, ``docs/reports/12-measures.data.json`` and report 12
(``crc_lab.impacts.report12``). The build stops if the base composite differs from Stage CA's
(``data/assets/composite/plant_composite.parquet``), or if a plant the measure does not apply to has
different hail years.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.assets import components as comp
from crc_lab.impacts import benefit_cost as bc
from crc_lab.impacts import composite, pv_hail_v1_loss
from lab_common.io import write_json_atomic, write_text_atomic

PARAMETERS = Path(__file__).with_name("measures.json")
OUT = Path("data/assets/measures")
CARD = Path("docs/data-cards/measures/plant-measures.md")
DATA: Path | None = Path("docs/reports/12-measures.data.json")
COMPOSITE_PLANTS = composite.OUT / "plant_composite.parquet"
COMPOSITE_SUMMARY = composite.OUT / "summary.json"
#: per area: output folder, data card, committed data file (None for the statewide run: report 13 reads
#: the summary from the output folder); the composite's paths follow ``composite.use_area``
AREAS: dict[str, dict[str, Path | None]] = {
    "north": {"out": OUT, "card": CARD, "data": DATA},
    "texas": {
        "out": Path("data/assets/measures_texas"),
        "card": Path("docs/data-cards/measures/plant-measures-texas.md"),
        "data": None,
    },
}
#: report 8 §8: the radar-to-size conversion at the median and at u = 0.9 (the range "about x0.3 to x3.9")
REPORT8 = Path("docs/reports/8-radar-hail-north.data.json")
SIZE_CASES = ("Conversion at the median (u = 0.5)", "Conversion at u = 0.9")
BASE_CASE = composite.MAIN_CASE
RTOL = 1e-9


def load(path: Path = PARAMETERS) -> dict[str, Any]:
    doc = json.loads(path.read_text())
    if doc.get("schema") != "crc-lab-measures/v1":
        raise ValueError("expected schema crc-lab-measures/v1")
    names = {n for n, _, _ in pv_hail_v1_loss.CASES}
    ids = [m["id"] for m in doc["measures"]]
    if len(ids) != len(set(ids)):
        raise ValueError("measure ids must be unique")
    for m in doc["measures"]:
        for c in (m["case"], m.get("base", BASE_CASE)):
            if c not in names:
                raise ValueError(f"{m['id']}: {c!r} is not a case of pv_hail_v1_loss.CASES")
        for part in m.get("parts", []):
            if part not in ids:
                raise ValueError(f"{m['id']}: unknown part {part!r}")
    if doc["measures"][0].get("base", BASE_CASE) != BASE_CASE:
        raise ValueError(
            "the first measure must have the base case v1 (the base figures are read from it)"
        )
    return doc


def use_area(name: str, night: bool = False) -> None:
    """Point this module's and the composite's paths at an area (``AREAS``, ``composite.AREAS``); ``night``
    (R13) as in ``composite.use_area``: the night-conversion run, outputs in ``<out>_night/``."""
    global OUT, CARD, DATA, COMPOSITE_PLANTS, COMPOSITE_SUMMARY
    composite.use_area(name, night=night)
    p = AREAS[name]
    OUT, CARD, DATA = p["out"], p["card"], p["data"]
    if night:
        OUT = OUT.with_name(OUT.name + "_night")
        CARD, DATA = OUT / "card.md", None
    COMPOSITE_PLANTS = composite.OUT / "plant_composite.parquet"
    COMPOSITE_SUMMARY = composite.OUT / "summary.json"


def rate_key(rate: float) -> str:
    return f"{100 * rate:g}pct"


def applies(rule: str, tracker: bool, glass_class: str) -> bool:
    """Does a measure apply to the plant? ``rule``: "all", "trackers", a glass class, or several joined by " or "."""
    for part in (x.strip() for x in rule.split(" or ")):
        if part == "all" or (part == "trackers" and tracker) or part == glass_class:
            return True
    return False


def c_per_w(usd: Any, capacity_mw: Any) -> Any:
    """USD over a capacity in MW, in cents per W."""
    return np.asarray(usd, float) / (np.asarray(capacity_mw, float) * 1e6) * 100.0


def dc_to_ac(c_per_w_dc: tuple[float, float], ilr: tuple[float, float]) -> tuple[float, float]:
    """A c/W DC range on the AC basis: 1 W AC carries ILR W DC, so c/W AC = c/W DC x ILR; the low end
    with the low ILR, the high end with the high ILR."""
    return (c_per_w_dc[0] * ilr[0], c_per_w_dc[1] * ilr[1])


def break_evens(
    avoided_eal: float, rates: tuple[float, ...], lives: tuple[int, ...]
) -> dict[str, dict[str, float]]:
    return {rate_key(r): {str(L): bc.break_even(avoided_eal, r, L) for L in lives} for r in rates}


@dataclass
class Years:
    """One plant's composite loss and lost revenue per simulated year (USD) for one hail case."""

    loss: np.ndarray
    lost_revenue: np.ndarray


def composite_years(
    value: float,
    capacity_ac_mw: float,
    hail_year_loss: np.ndarray,
    draws: composite.Draws,
    table: tuple[comp.Component, ...] = comp.COMPONENTS,
) -> Years:
    """The composite (component cap, CA-g) for one hail case and the plant's fixed wind and tornado draws."""
    c = composite.compose(value, composite.year_ratios(hail_year_loss, value, draws, table), table)
    loss = c.plant
    return Years(loss, composite.lost_revenue(loss / value, capacity_ac_mw))


def compare(base: Years, measure: Years) -> dict[str, float]:
    """Avoided loss of a measure against its base on the same years; differences, never clipped (M-c)."""
    b100 = float(np.quantile(base.loss, 0.99))
    m100 = float(np.quantile(measure.loss, 0.99))
    return {
        "eal_base_usd": float(base.loss.mean()),
        "eal_usd": float(measure.loss.mean()),
        "avoided_eal_usd": float(base.loss.mean() - measure.loss.mean()),
        "loss_1_in_100_base_usd": b100,
        "loss_1_in_100_usd": m100,
        "avoided_loss_1_in_100_usd": b100 - m100,
        "lost_revenue_base_usd": float(base.lost_revenue.mean()),
        "lost_revenue_usd": float(measure.lost_revenue.mean()),
        "avoided_lost_revenue_usd": float(base.lost_revenue.mean() - measure.lost_revenue.mean()),
    }


def plants_table(root: Path) -> pd.DataFrame:
    """Stage R's plants (v1 table) with their AC capacity, sorted by asset_id as in the composite."""
    plants = (
        pd.read_parquet(root / composite.PLANTS_V1).sort_values("asset_id").reset_index(drop=True)
    )
    ac = pd.read_parquet(root / composite.ASSETS, columns=["asset_id", "capacity_ac_mw"]).set_index(
        "asset_id"
    )["capacity_ac_mw"]
    missing = sorted(set(plants["asset_id"]) - set(ac.dropna().index))
    if missing:
        raise SystemExit(f"no AC capacity for {missing}")
    plants["capacity_ac_mw"] = plants["asset_id"].map(ac).astype(float)
    return plants


def build(root: Path, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
    P = dict(params or load())
    measures = P["measures"]
    rates = (P["rates"]["main"]["value"], P["rates"]["sensitivity"]["value"])
    lives = tuple(int(x) for x in P["lives_years"]["value"])
    table = comp.COMPONENTS
    composite.check_parameters()
    plants = plants_table(root)
    cases = sorted(
        {BASE_CASE} | {m["case"] for m in measures} | {m.get("base", BASE_CASE) for m in measures}
    )
    years = {c: composite.year_losses(root / composite.YEAR_LOSS, c) for c in cases}
    for c, per in years.items():
        if set(per) != set(plants["asset_id"]):
            raise SystemExit(
                f"plant_year_loss.parquet: case {c!r} holds different plants from plant_loss_v1.parquet"
            )
    n_years = len(next(iter(years[BASE_CASE].values())))
    wind = json.loads((root / composite.WIND).read_text())
    tornado = pd.read_parquet(root / composite.TORNADO).set_index("asset_id")
    seeds = composite.plant_seeds_for(plants)
    study_years = {m["id"]: np.zeros(n_years) for m in measures}
    base_hazard = np.zeros(len(comp.HAZARDS))
    base_eal: dict[str, float] = {}
    rows: list[dict[str, Any]] = []
    for i, p in enumerate(plants.itertuples()):
        value, cap = float(p.value_usd), float(p.capacity_ac_mw)
        draws = composite.plant_draws(seeds[i], p.asset_id, bool(p.tracker), wind, tornado, n_years)
        per = {c: composite_years(value, cap, years[c][p.asset_id], draws, table) for c in cases}
        base_c = composite.compose(
            value, composite.year_ratios(years[BASE_CASE][p.asset_id], value, draws, table), table
        )
        base_hazard += base_c.by_hazard().mean(axis=1)
        base_eal[p.asset_id] = float(per[BASE_CASE].loss.mean())
        for m in measures:
            b, w = m.get("base", BASE_CASE), m["case"]
            app = applies(m["applies"], bool(p.tracker), str(p.glass_class))
            if not app and not np.array_equal(years[b][p.asset_id], years[w][p.asset_id]):
                raise SystemExit(
                    f"FAILED: {m['id']} does not apply to {p.asset_id} but changes its hail years"
                )
            r = compare(per[b], per[w])
            study_years[m["id"]] += per[b].loss - per[w].loss
            row: dict[str, Any] = {
                "asset_id": p.asset_id, "name": p.name, "band": p.band, "tracker": bool(p.tracker), "glass_class": p.glass_class,
                "value_usd": value, "capacity_ac_mw": cap, "measure": m["id"], "kind": m["kind"], "applies": app, **r,
                "avoided_hail_stage_r_usd": float(years[b][p.asset_id].mean() - years[w][p.asset_id].mean()),
            }  # fmt: skip
            for rk, by_life in break_evens(r["avoided_eal_usd"], rates, lives).items():
                for L, usd in by_life.items():
                    row[f"break_even_usd_{rk}_{L}y"] = usd
                    row[f"break_even_c_per_w_ac_{rk}_{L}y"] = float(c_per_w(usd, cap))
            rows.append(row)
    check: dict[str, Any] = {"plants_compared": 0, "max_relative_difference": None}
    if (root / COMPOSITE_PLANTS).exists():
        ca = pd.read_parquet(root / COMPOSITE_PLANTS, columns=["asset_id", "eal_usd"]).set_index(
            "asset_id"
        )["eal_usd"]
        mine = pd.Series(base_eal)
        rel = float(
            ((mine - ca.reindex(mine.index)).abs() / ca.reindex(mine.index).clip(lower=1.0)).max()
        )
        check = {"plants_compared": int(len(mine)), "max_relative_difference": rel}
        if not rel <= RTOL:
            raise SystemExit(
                f"FAILED: the base composite differs from Stage CA's plant_composite.parquet ({rel:g})"
            )
    return {
        "per_plant": pd.DataFrame(rows),
        "study_years": study_years,
        "n_years": n_years,
        "base_by_hazard": dict(zip(comp.HAZARDS, map(float, base_hazard), strict=True)),
        "composite_check": check,
        "params": P,
        "rates": rates,
        "lives": lives,
    }


def group(df: pd.DataFrame, rates: tuple[float, ...], lives: tuple[int, ...]) -> dict[str, Any]:
    """Study-area figures of one measure over the plants in ``df``; c/W over the AC capacity of the plants
    the measure applies to."""
    app = df[df["applies"]]
    cap = float(app["capacity_ac_mw"].sum())
    avoided = float(df["avoided_eal_usd"].sum())
    be = break_evens(avoided, rates, lives)
    base = float(df["eal_base_usd"].sum())
    return {
        "plants": int(len(df)),
        "plants_applicable": int(len(app)),
        "capacity_ac_mw_applicable": cap,
        "value_usd_applicable": float(app["value_usd"].sum()),
        "eal_base_usd": base,
        "eal_usd": float(df["eal_usd"].sum()),
        "avoided_eal_usd": avoided,
        "avoided_share_of_base": avoided / base if base else None,
        "avoided_loss_1_in_100_usd_sum": float(df["avoided_loss_1_in_100_usd"].sum()),
        "avoided_lost_revenue_usd": float(df["avoided_lost_revenue_usd"].sum()),
        "avoided_hail_stage_r_usd": float(df["avoided_hail_stage_r_usd"].sum()),
        "plants_negative": int((app["avoided_eal_usd"] < 0).sum()),
        "plants_positive": int((app["avoided_eal_usd"] > 0).sum()),
        "break_even_usd": be,
        "break_even_c_per_w_ac": {rk: {L: (float(c_per_w(u, cap)) if cap > 0 else None) for L, u in v.items()} for rk, v in be.items()},
    }  # fmt: skip


def spread(df: pd.DataFrame, rates: tuple[float, ...], lives: tuple[int, ...]) -> dict[str, Any]:
    """Per-plant break-even c/W AC over the plants the measure applies to: p10, median, p90."""
    app = df[df["applies"]]
    if app.empty:
        return {}
    return {
        rate_key(r): {
            str(L): dict(zip(("p10", "median", "p90"), map(float, np.quantile(app[f"break_even_c_per_w_ac_{rate_key(r)}_{L}y"], [0.1, 0.5, 0.9])), strict=True))
            for L in lives
        }
        for r in rates
    }  # fmt: skip


def combinations(measures: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each combination's own avoided loss (its Stage R case, computed on the same events) beside the sum of
    its parts' avoided losses; the sum is shown, never used."""
    by_id = {m["id"]: m for m in measures}
    return {
        m["id"]: {
            "computed_avoided_eal_usd": m["avoided_eal_usd"],
            "sum_of_parts_avoided_eal_usd": float(
                sum(by_id[x]["avoided_eal_usd"] for x in m["parts"])
            ),
            "parts": list(m["parts"]),
        }
        for m in measures
        if m["kind"] == "combination"
    }


def summarise(b: dict[str, Any], root: Path) -> dict[str, Any]:
    P, df, rates, lives = b["params"], b["per_plant"], b["rates"], b["lives"]
    ilr = tuple(P["ilr"]["value"])
    v1_loss = json.loads((root / composite.V1_LOSS).read_text())
    r8 = json.loads((root / REPORT8).read_text())
    sens = {s["case"]: s for s in r8.get("sensitivity", [])}
    missing = [c for c in SIZE_CASES if c not in sens]
    if missing:
        raise SystemExit(f"{REPORT8}: no sensitivity {missing} (Stage R with --quick drops them)")
    ca = (
        json.loads((root / COMPOSITE_SUMMARY).read_text())
        if (root / COMPOSITE_SUMMARY).exists()
        else {}
    )
    fm4 = P["fm4"]
    first = P["measures"][0]["id"]  # its base is v1 (checked in load)
    d0 = df[df["measure"] == first]
    out_measures = []
    for m in P["measures"]:
        d = df[df["measure"] == m["id"]]
        g = group(d, rates, lives)
        pv = bc.life_draws(
            b["study_years"][m["id"]],
            np.full(b["n_years"], 1.0 / b["n_years"]),
            fm4["rate"],
            fm4["life_years"],
            draws=fm4["draws"],
            seed=fm4["seed"],
        )
        costs = None
        if m.get("cost"):
            costs = [
                {
                    **c,
                    "c_per_w_dc": list(c["c_per_w"]),
                    "c_per_w_ac": list(dc_to_ac(tuple(c["c_per_w"]), ilr)),
                }
                for c in P["costs"][m["cost"]]
            ]
        out_measures.append({
            **{k: m.get(k) for k in ("id", "label", "kind", "case", "applies", "what", "tag", "parts")},
            "base": m.get("base", BASE_CASE),
            **g,
            "per_plant_break_even_c_per_w_ac": spread(d, rates, lives),
            "fm4_ratio": bc.ratio_distribution(pv, bc.break_even(g["avoided_eal_usd"], fm4["rate"], fm4["life_years"])),
            "costs": costs,
            "by_band": {str(k): group(x, rates, lives) for k, x in d.groupby("band")},
            **({"by_region": {k: group(x, rates, lives) for k, x in d.groupby(np.where(d["band"].isin(composite.NORTH_BANDS), "north", "rest"))}} if composite.AREA != "north" else {}),
            "by_mounting": {("tracker" if k else "fixed"): group(x, rates, lives) for k, x in d.groupby("tracker")},
            "by_glass": {str(k): group(x, rates, lives) for k, x in d.groupby("glass_class")},
        })  # fmt: skip
    combos = combinations(out_measures)
    hail_v1 = v1_loss["cases"][BASE_CASE]["eal_usd"]
    report10_cases = {
        k: {"eal_usd": c["eal_usd"], "change_from_v1_usd": c["eal_usd"] - hail_v1}
        for k, c in v1_loss["cases"].items()
        if k != BASE_CASE and not pv_hail_v1_loss.is_measure(k)
    }
    return {
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "label": "regional screening; draft for review",
        **(
            {"area_name": composite.AREA, "wind_scope": composite.WIND_SCOPE}
            if composite.AREA != "north"
            else {}
        ),
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "seed": composite.SEED,
        "synthetic_years": b["n_years"],
        "inputs": {
            "hail_year_losses": str(composite.YEAR_LOSS),
            "v1_loss": str(composite.V1_LOSS),
            "v1_loss_built": v1_loss["built"],
            "area": v1_loss["area"],
            "composite_built": ca.get("built"),
            "wind": str(composite.WIND),
            "tornado": str(composite.TORNADO),
            "assets": str(composite.ASSETS),
            "report8": str(REPORT8),
            "report8_built": r8.get("built"),
            "parameters": "src/crc_lab/impacts/measures.json",
            "cases": "src/crc_lab/impacts/pv_hail_v1_loss.py (CASES)",
            "benefit_cost": "src/crc_lab/impacts/benefit_cost.py (copied from src/flood_lab/risk/benefit_cost.py, CA-f)",
        },
        "parameters": P,
        "annuity_factors": {
            rate_key(r): {str(L): bc.annuity_factor(r, L) for L in lives} for r in rates
        },
        "base": {
            "case": BASE_CASE,
            "plants": int(len(d0)),
            "value_usd": float(d0["value_usd"].sum()),
            "capacity_ac_mw": float(d0["capacity_ac_mw"].sum()),
            "eal_usd": float(d0["eal_base_usd"].sum()),
            "by_hazard": b["base_by_hazard"],
            "lost_revenue_usd": float(d0["lost_revenue_base_usd"].sum()),
            "composite_check": b["composite_check"],
            "composite_summary_eal_usd": ca.get("portfolio", {}).get("eal_usd"),
            "plants_by_mounting": {
                ("tracker" if k else "fixed"): int(v)
                for k, v in d0["tracker"].value_counts().items()
            },
            "plants_by_glass": {
                str(k): int(v) for k, v in d0["glass_class"].value_counts().items()
            },
            "capacity_ac_mw_by_mounting": {
                ("tracker" if k else "fixed"): float(g["capacity_ac_mw"].sum())
                for k, g in d0.groupby("tracker")
            },
        },  # fmt: skip
        "measures": out_measures,
        "combinations": combos,
        "what_moves": {
            "hail_v1_stage_r_eal_usd": hail_v1,
            "size_conversion": {
                c: {
                    "ratio_to_main": sens[c]["ratio_to_main"],
                    "radar_eal_usd": sens[c]["radar_eal_usd"],
                }
                for c in SIZE_CASES
            },
            "size_conversion_note": "ratios of the v0 loss on the one-domain event set (report 8 §8); applied to v1's hail loss they are an inference [I]",
            "report10_cases": report10_cases,
            "p_stow": v1_loss["inputs"]["p_stow"],
            "p_stow_main": v1_loss["inputs"]["p_stow_main"],
        },  # fmt: skip
        "not_valued": [
            {
                **x,
                "reference_cost": (
                    P["reference_costs"][x["reference_cost"]] if x.get("reference_cost") else None
                ),
            }
            for x in P["not_valued"]
        ],
    }


def card(s: dict[str, Any]) -> str:
    i = s["inputs"]
    return "\n".join([
        "# Data card: resilience measures for solar plants, avoided loss and break-even cost (Stage M)",
        "",
        "| Field | Value |",
        "| --- | --- |",
        "| What | Per plant and measure: composite expected annual loss (hail, thunderstorm wind, tornado; Stage CA) with and without the measure, avoided expected annual loss, avoided 1-in-100-year loss, avoided lost revenue (a separate line), break-even cost at 7% (3.1% as a sensitivity, not a FEMA rate) over 15, 20 and 30 years in $ and c/W AC |",
        f"| Files | `{OUT}/plant_measures.parquet` (one row per plant and measure), `{OUT}/summary.json`; `{DATA or 'docs/reports/13-statewide.data.json'}` |",
        f"| Built | {s['built']} by `python -m crc_lab.impacts.measures`; crc-sdk {s['versions']['crc-sdk']}, crc-framework {s['versions']['crc-framework']}; seed {s['seed']} (the composite's), FM4 seed {s['parameters']['fm4']['seed']} |",
        f"| Inputs | hail: `{i['hail_year_losses']}` (Stage R band event sets, each measure a case; built {i['v1_loss_built']}); wind `{i['wind']}` and tornado `{i['tornado']}` (draws as Stage CA); AC capacity `{i['assets']}`; parameters `{i['parameters']}`; size conversion range `{i['report8']}` |",
        f"| Coverage | {s['base']['plants']} plants of the {i['area']}, ${s['base']['value_usd'] / 1e6:,.1f} M, {s['base']['capacity_ac_mw']:,.0f} MW AC; {s['synthetic_years']:,} simulated years |",
        "| Licence | derived from NOAA (SPC, MRMS, MYRORSS, Storm Events), NCEI GHCNh, USPVDB and EIA data (public domain; attribution asked) |",
        "| Label | regional screening; draft for review |",
        "",
        "Known biases and limits:",
        "",
        "- The hail curve v1 rests on placeholders [P] (direction model, inelastic shape, time needed to stow); M1's stow rule (decision M-a) is a model of a control rule, not an observed behaviour.",
        "- Wind and tornado curves are placeholders [P]; they enter only through the component cap, with the same draws in base and measure.",
        "- Break-even is the present value of the avoided expected annual loss: no cost is assumed except the sourced ranges beside M2 and M4; source c/W read as DC [P] and converted with ILR 1.3 to 1.34 [S].",
        "- M4 is valued as if the plant had the glass now; its benefit starts at repowering and its cost is incremental then.",
        "- Avoided loss can be negative (decision M-c) and is never clipped.",
        "- Project lives [P]; the 1-in-100-year loss is the 99% quantile of each plant's simulated years, the avoided one a difference of quantiles.",
        *([f"- Wind: {composite.WIND_SCOPE} (decision S-c). Hail south of the study area uses the north's MESH-to-size conversion (S-a); the size-conversion range is the north's (report 8 §8)."] if composite.AREA != "north" else []),
        "",
    ])  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument(
        "--area",
        choices=sorted(AREAS),
        default="north",
        help="north: the study area (report 12); texas: the statewide run (Stage S, report 13)",
    )
    ap.add_argument(
        "--night",
        action="store_true",
        help="R13: against the night-conversion composite (components --night) into <out>_night/",
    )
    a = ap.parse_args(argv)
    root = a.root
    use_area(a.area, night=a.night)
    b = build(root)
    s = summarise(b, root)
    composite.write_parquet_atomic(b["per_plant"], root / OUT / "plant_measures.parquet")
    write_json_atomic(root / OUT / "summary.json", s, indent=1, default=str)
    write_text_atomic(root / CARD, card(s))
    if DATA is not None:
        write_json_atomic(root / DATA, s, indent=1, default=str)
        from crc_lab.impacts import report12

        report12.main(["--data", str(root / DATA), "--report", str(root / report12.REPORT)])
    print(
        json.dumps({m["id"]: round(m["avoided_eal_usd"] / 1e6, 2) for m in s["measures"]}, indent=1)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
