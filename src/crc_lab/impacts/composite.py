# ruff: noqa: E501
"""Stage CA: ``python -m crc_lab.impacts.composite``, a solar plant as components (plan CA, report 11).

Per plant and simulated year (the 10,000 years of the Stage R band event sets):

- **hail -> modules**: the year's v1 plant loss (main case "v1", ``plant_year_loss.parquet`` written by
  Stage R) / value / 0.40, the module share v1 already carries; no new physics [D] V-a;
- **thunderstorm wind -> modules and racking**: the annual-maximum 3-s gust drawn from the plant's gust
  region (index flood, ``data/wind/summary.json``; GEV main, Gumbel as the sensitivity), v0's plant
  curve c F(v) (tracker or fixed) split over modules and racking as 0.40 : 0.15 [P];
- **tornado -> modules, racking, inverters, electrical BOS, substation**: the highest EF crossing the
  footprint, drawn per year as Poisson counts per EF class from the plant's Stage T crossing rates
  (``data/tornado/plant_crossing.parquet``), r(EF) of v0 on each exposed component, the whole
  footprint (share 1, as ``crc_lab.wind.indicative``) [P];
- hazards independent of hail and of each other [P], fixed seed; per component and year the ratios are
  added and capped at 1 of the component's value; a capped year is shared among hazards pro rata [P];
- component loss = ratio x share x plant value; plant loss = the sum over components.

Downtime and lost revenue (CA.3) are a separate line, never added to the loss. Writes
``data/assets/composite/`` (per-plant and per-plant-year parquet, summary json), the data card
``docs/data-cards/composite/plant-composite.md``, ``docs/reports/11-components.data.json`` and report 11
(``crc_lab.impacts.report11``). The build stops if the hail-only composite does not give back Stage R's
v1 and v0 losses (``v1_loss.json``) with Stage R's cap, or if the module cap's gap is not exactly the
hail loss above the modules' value.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.assets import components as comp
from crc_lab.impacts import pv_hail_v1
from crc_lab.impacts import wind_curves as wc
from lab_common.io import write_json_atomic, write_text_atomic

#: the north's paths (the default); ``use_area("texas")`` switches them to the statewide run (Stage S)
AREA = "north"
RADAR = Path("data/assets/radar_r_north")
YEAR_LOSS = RADAR / "plant_year_loss.parquet"
V1_LOSS = RADAR / "v1_loss.json"
PLANTS_V1 = RADAR / "plant_loss_v1.parquet"
ASSETS = Path("data/assets/solar_tx.parquet")
WIND = Path("data/wind/summary.json")
WIND_INDICATIVE = Path("data/wind/indicative_loss.json")
TORNADO = Path("data/tornado/plant_crossing.parquet")
TORNADO_SUMMARY = Path("data/tornado/summary.json")
OUT = Path("data/assets/composite")
CARD = Path("docs/data-cards/composite/plant-composite.md")
DATA: Path | None = Path("docs/reports/11-components.data.json")
#: per area: Stage R folder, output folder, data card, committed data file (None: report 13 reads the
#: summary from the output folder, ``crc_lab.impacts.report13``)
AREAS: dict[str, dict[str, Path | None]] = {
    "north": {"radar": RADAR, "out": OUT, "card": CARD, "data": DATA},
    "texas": {
        "radar": Path("data/assets/radar_r_texas"),
        "out": Path("data/assets/composite_texas"),
        "card": Path("docs/data-cards/composite/plant-composite-texas.md"),
        "data": None,
    },
}
#: the study area's bands (Stage R): their plants keep the seeds they have in the study area's composite
NORTH_BANDS = ("B1", "B2", "B3")
#: R13: subfolder of a Stage R folder holding the night-conversion run (``crc_lab.radar.night``)
NIGHT_DIR = "night"
#: S-c (2026-12-16): said with every statewide table
WIND_SCOPE = (
    "thunderstorm (convective) wind only: tropical cyclones are not in the gust fits (Lombardo "
    "separation, Stage W), so coastal plants' wind loss leaves out hurricane winds"
)
SEED = 20261216  # [P] any fixed number (the build date)
MAIN_CASE = "v1"
WIND_FAMILY = "gev"  # main; "gumbel" as the sensitivity
EF_CLASSES = 5  # EF0..EF4 (EF4 holds EF4 or more; r(4) = r(5) = 1)
#: relative tolerance of the identity checks (hail only against Stage R; components against the plant)
RTOL = 1e-9

PARAMS = comp.load()
#: the module share the hail curve (v1, as v0) already carries [P], pv_hail_v1.json
HAIL_MODULE_SHARE = float(pv_hail_v1.load()["module_cost_share"]["value"])
WIND_SPLIT: dict[str, float] = dict(PARAMS["hazards"]["wind"]["split"])
WIND_C = float(wc.load()["curves"]["pv_tracker_wind_v0"]["defaults"]["consequence_share"])
TORNADO_SHARE = float(PARAMS["hazards"]["tornado"]["footprint_share"])
EF_RATIOS = np.asarray(wc.pv_plant_tornado_v0(np.arange(EF_CLASSES)), float)
DOWNTIME = PARAMS["downtime"]


def check_parameters() -> None:
    """The wind split sums to the curves' c; the component table's module share is the hail curve's."""
    fixed_c = float(wc.load()["curves"]["pv_fixed_wind_v0"]["consequence_share"])
    if abs(sum(WIND_SPLIT.values()) - WIND_C) > 1e-12 or abs(fixed_c - WIND_C) > 1e-12:
        raise ValueError(f"wind split {WIND_SPLIT} must sum to the curves' c = {WIND_C}")
    central = {c.name: c.share for c in comp.COMPONENTS}
    if abs(central["modules"] - HAIL_MODULE_SHARE) > 1e-12:
        raise ValueError("the module share of the component table differs from the hail curve's")


# --- component ratios per hazard (functions of the year; numpy only) ---------------------------


def hail_ratios(
    year_loss: np.ndarray, value: float, module_share: float = HAIL_MODULE_SHARE
) -> dict[str, np.ndarray]:
    """Hail on modules: the plant's year loss as a ratio of the modules' value (CA.2)."""
    return {"modules": np.asarray(year_loss, float) / value / module_share}


def wind_ratios(
    plant_ratio: np.ndarray,
    table: Sequence[comp.Component] = comp.COMPONENTS,
    split: Mapping[str, float] = WIND_SPLIT,
) -> dict[str, np.ndarray]:
    """v0's plant ratio c F(v) split over components in the ratio of ``split`` [P] (0.40 : 0.15, summing
    to c), as a ratio of each component's value: plant ratio x (split / c) / share. With the central
    shares 0.40 and 0.15 this is F(v) on both, and the components give back c F(v) of plant value."""
    c = sum(split.values())
    shares = {x.name: x.share for x in table}
    return {
        name: np.asarray(plant_ratio, float) * (w / c) / shares[name] for name, w in split.items()
    }


def tornado_ratios(
    ef_max: np.ndarray,
    table: Sequence[comp.Component] = comp.COMPONENTS,
    ratios: np.ndarray = EF_RATIOS,
    share: float = TORNADO_SHARE,
) -> dict[str, np.ndarray]:
    """r(EF) of the year's highest crossing (-1: none) on every component tornadoes reach [P]."""
    e = np.asarray(ef_max)
    r = np.where(e >= 0, ratios[np.clip(e, 0, len(ratios) - 1)], 0.0) * share
    return {x.name: r for x in table if "tornado" in x.hazards}


@dataclass
class Composite:
    """Loss per hazard, component and year (USD), shape (hazards, components, years)."""

    loss: np.ndarray
    hazards: tuple[str, ...]
    components: tuple[str, ...]

    @property
    def plant(self) -> np.ndarray:
        return self.loss.sum(axis=(0, 1))

    def by_component(self) -> np.ndarray:
        return self.loss.sum(axis=0)

    def by_hazard(self) -> np.ndarray:
        return self.loss.sum(axis=1)


def compose(
    value: float,
    ratios: Mapping[str, Mapping[str, np.ndarray]],
    table: Sequence[comp.Component] = comp.COMPONENTS,
    *,
    cap: float | None = 1.0,
) -> Composite:
    """Component loss per hazard and year. The ratios of the hazards reaching a component are added
    and capped at ``cap`` (1: the component's value, the main rule; None: no component cap, the plant
    capped at its value as Stage R does); a capped year is shared among the hazards pro rata [P].
    A hazard on a component that components.json does not expose to it is an error."""
    comp.check_shares(table)
    hazards = comp.HAZARDS
    lengths = {len(np.atleast_1d(a)) for per in ratios.values() for a in per.values()}
    if len(lengths) != 1:
        raise ValueError(f"every ratio needs the same number of years, got {sorted(lengths)}")
    n = lengths.pop()
    by_name = {x.name: x for x in table}
    for h, per in ratios.items():
        if h not in hazards:
            raise ValueError(f"unknown hazard {h!r}")
        for name in per:
            if name not in by_name:
                raise ValueError(f"unknown component {name!r}")
            if h not in by_name[name].hazards:
                raise ValueError(f"{h} does not reach {name} (components.json)")
    r = np.zeros((len(hazards), len(table), n))
    for i, h in enumerate(hazards):
        for j, x in enumerate(table):
            if x.name in ratios.get(h, {}):
                a = np.asarray(ratios[h][x.name], float)
                if np.any(a < 0) or not np.all(np.isfinite(a)):
                    raise ValueError(f"{h} on {x.name}: ratios must be finite and non-negative")
                r[i, j] = a
    total = r.sum(axis=0)
    capped = total if cap is None else np.minimum(total, cap)
    scale = np.divide(capped, total, out=np.zeros_like(total), where=total > 0)
    shares = np.array([x.share for x in table])
    loss = r * scale[None] * shares[None, :, None] * value
    if cap is None:  # the plant capped at its value, the Stage R rule
        plant = loss.sum(axis=(0, 1))
        f = np.divide(np.minimum(plant, value), plant, out=np.ones_like(plant), where=plant > 0)
        loss = loss * f[None, None]
    return Composite(loss, hazards, tuple(x.name for x in table))


# --- downtime and lost revenue (CA.3) ----------------------------------------------------------


def days_out(
    ratio: np.ndarray, factor: float = 1.0, tiers: Sequence[Mapping[str, Any]] = DOWNTIME["tiers"]
) -> np.ndarray:
    """Days out by the year's plant damage ratio; a tier holds its lower edge [P]."""
    edges = np.array([t["from"] for t in tiers], float)
    days = np.array([t["days"] for t in tiers], float)
    r = np.asarray(ratio, float)
    if np.any(r < 0):
        raise ValueError("damage ratio must be non-negative")
    return days[np.searchsorted(edges, r, side="right") - 1] * factor


def lost_mwh(
    ratio: np.ndarray,
    capacity_ac_mw: float,
    days: np.ndarray,
    capacity_factor: float = DOWNTIME["capacity_factor"]["value"],
    full_loss_ratio: float = DOWNTIME["output_lost_at_start"]["ratio_at_full_loss"],
) -> np.ndarray:
    """AC MW x capacity factor x 24 h x days x L0 / 2: output lost at the start L0 = min(1, ratio / 0.55),
    recovering linearly to full output over the days out [P]."""
    l0 = np.minimum(1.0, np.asarray(ratio, float) / full_loss_ratio)
    return capacity_ac_mw * capacity_factor * 24.0 * np.asarray(days, float) * l0 / 2.0


def lost_revenue(
    ratio: np.ndarray,
    capacity_ac_mw: float,
    factor: float = 1.0,
    price: float = DOWNTIME["price_usd_per_mwh"]["value"],
) -> np.ndarray:
    """Lost revenue per year in USD: lost MWh x price [S]; days x ``factor`` (0.5, 1.5 the sensitivity)."""
    return lost_mwh(ratio, capacity_ac_mw, days_out(ratio, factor)) * price


# --- draws -------------------------------------------------------------------------------------


def plant_gust_fit(
    wind: Mapping[str, Any], asset_id: str, family: str = WIND_FAMILY
) -> dict[str, Any]:
    """The plant's gust-region curve as one distribution: index x growth curve (index flood). GEV and
    Gumbel are location-scale families, so location and scale scale with the index, the shape is kept."""
    rid = wind["regions"]["plant_region"][asset_id]
    reg = next(r for r in wind["regions"]["regions"] if r["id"] == rid)
    g = reg["index_flood"]["growth_T"][family]
    idx = float(reg["index_flood"]["index_ms"])
    return {
        "family": family, "location": g["location"] * idx, "scale": g["scale"] * idx, "shape_crc": g.get("shape_crc"),
        "region": rid, "region_name": reg["name"], "levels": reg["curve_T"][family]["levels"],
    }  # fmt: skip


def gust_quantiles(fit: Mapping[str, Any], u: np.ndarray) -> np.ndarray:
    """Gust (m/s) at probability levels ``u`` (crc-framework, as crc_lab.wind.indicative)."""
    from crc_lab.wind.indicative import _distribution

    q = _distribution(dict(fit)).quantile(np.asarray(u, float).tolist())
    return np.maximum(np.asarray(q, float), 0.0)


def highest_ef(p_ge: Sequence[float], years: int, rng: np.random.Generator) -> np.ndarray:
    """Highest EF class crossing the footprint each year (-1: none): Poisson counts per class with
    rates lambda_k - lambda_{k+1}, lambda_k = -ln(1 - P(EF k or more)) (crossing.probabilities inverted),
    so P(highest >= k) = P(EF k or more) exactly."""
    p = np.asarray(p_ge, float)
    lam = -np.log1p(-p)
    mu = np.clip(lam - np.append(lam[1:], 0.0), 0.0, None)
    n = rng.poisson(mu, size=(years, len(mu)))
    has = n > 0
    top = len(mu) - 1 - np.argmax(has[:, ::-1], axis=1)
    return np.where(has.any(axis=1), top, -1)


def wind_plant_ratio(v: np.ndarray, tracker: bool) -> np.ndarray:
    return wc.pv_tracker_wind_v0(v) if tracker else wc.pv_fixed_wind_v0(v)


@dataclass
class Draws:
    """One plant's wind and tornado years, independent of hail (the same for every hail case)."""

    fit: dict[str, Any]
    fit_gumbel: dict[str, Any]
    gust: np.ndarray
    wind_ratio: np.ndarray
    wind_ratio_gumbel: np.ndarray
    p_ge: list[float]
    ef: np.ndarray


def plant_seeds(plants: int) -> list[np.random.SeedSequence]:
    """One seed per plant, in the order of the plants sorted by asset_id (fixed ``SEED``)."""
    return np.random.SeedSequence(SEED).spawn(plants)


def plant_seeds_for(plants: pd.DataFrame) -> list[np.random.SeedSequence]:
    """One seed per row of ``plants`` (columns asset_id, band). The study area's plants (bands B1-B3)
    take the children of ``SEED`` in the order of their asset_id, as in the study area's own composite;
    the other plants (Stage S) take the children after them, in the order of their asset_id. A child
    depends only on its index, so the study area's plants draw the same wind and tornado years in the
    statewide composite; for the study area alone this is ``plant_seeds`` in asset_id order."""
    north = plants["band"].isin(NORTH_BANDS).to_numpy()
    ids = plants["asset_id"].astype(str)
    order = sorted(ids[north]) + sorted(ids[~north])
    kids = plant_seeds(len(order))
    pos = {a: i for i, a in enumerate(order)}
    return [kids[pos[a]] for a in ids]


def use_area(name: str, night: bool = False) -> None:
    """Point the module's paths at an area's Stage R run and outputs (``AREAS``). ``night`` (R13): the
    night-conversion run of Stage R (``<radar>/night/``, ``crc_lab.radar.night``) into ``<out>_night/``,
    with the data card in that folder and no committed data file, so the main outputs stay untouched."""
    global AREA, RADAR, YEAR_LOSS, V1_LOSS, PLANTS_V1, OUT, CARD, DATA
    p = AREAS[name]
    AREA = name
    RADAR = p["radar"] / NIGHT_DIR if night else p["radar"]
    YEAR_LOSS, V1_LOSS, PLANTS_V1 = (
        RADAR / "plant_year_loss.parquet",
        RADAR / "v1_loss.json",
        RADAR / "plant_loss_v1.parquet",
    )
    OUT, CARD, DATA = p["out"], p["card"], p["data"]
    if night:
        OUT = OUT.with_name(OUT.name + "_night")
        CARD, DATA = OUT / "card.md", None


def plant_draws(
    seed: np.random.SeedSequence,
    asset_id: str,
    tracker: bool,
    wind: Mapping[str, Any],
    tornado: pd.DataFrame,
    n_years: int,
) -> Draws:
    """The plant's annual-maximum gusts (GEV main, Gumbel at the same probability levels) and highest
    EF crossings for ``n_years`` years. Spawns the seed's two children: call once per seed."""
    rng_w, rng_t = (np.random.default_rng(s) for s in seed.spawn(2))
    u = rng_w.random(n_years)
    fit = plant_gust_fit(wind, asset_id, WIND_FAMILY)
    fit_g = plant_gust_fit(wind, asset_id, "gumbel")
    gust = gust_quantiles(fit, u)
    p_ge = [float(tornado.loc[asset_id, f"p_ge_ef{k}"]) for k in range(EF_CLASSES)]
    return Draws(
        fit=fit,
        fit_gumbel=fit_g,
        gust=gust,
        wind_ratio=wind_plant_ratio(gust, tracker),
        wind_ratio_gumbel=wind_plant_ratio(gust_quantiles(fit_g, u), tracker),
        p_ge=p_ge,
        ef=highest_ef(p_ge, n_years, rng_t),
    )


def year_ratios(
    year_loss: np.ndarray, value: float, d: Draws, table: Sequence[comp.Component] = comp.COMPONENTS
) -> dict[str, dict[str, np.ndarray]]:
    """Component ratios per hazard of one plant's years: hail from a hail case's year losses, wind and
    tornado from the plant's draws."""
    return {
        "hail": hail_ratios(year_loss, value),
        "wind": wind_ratios(d.wind_ratio, table),
        "tornado": tornado_ratios(d.ef, table),
    }


# --- build -------------------------------------------------------------------------------------


def year_losses(path: Path, case: str) -> dict[str, np.ndarray]:
    """One hail case's plant losses per simulated year (Stage R, ``plant_year_loss.parquet``)."""
    t = pd.read_parquet(path, filters=[("case", "==", case)]).sort_values(["asset_id", "year"])
    if t.empty:
        raise SystemExit(f"{path}: no year losses for the case {case!r} (re-run Stage R)")
    out = {str(a): g["loss_usd"].to_numpy(float) for a, g in t.groupby("asset_id", observed=True)}
    n = {len(v) for v in out.values()}
    if len(n) != 1:
        raise SystemExit(f"{path}: plants with different numbers of years for {case}: {sorted(n)}")
    return out


def build(root: Path) -> dict[str, Any]:
    from crc_lab.wind.indicative import gust_expectation

    check_parameters()
    table = comp.COMPONENTS
    v1_loss = json.loads((root / V1_LOSS).read_text())
    plants = pd.read_parquet(root / PLANTS_V1).sort_values("asset_id").reset_index(drop=True)
    ac = pd.read_parquet(root / ASSETS, columns=["asset_id", "capacity_ac_mw"]).set_index(
        "asset_id"
    )["capacity_ac_mw"]
    missing = sorted(set(plants["asset_id"]) - set(ac.dropna().index))
    if missing:
        raise SystemExit(f"no AC capacity for {missing}")
    plants["capacity_ac_mw"] = plants["asset_id"].map(ac).astype(float)
    years_v1, years_v0 = (
        year_losses(root / YEAR_LOSS, MAIN_CASE),
        year_losses(root / YEAR_LOSS, "v0"),
    )
    if set(years_v1) != set(plants["asset_id"]) or set(years_v0) != set(plants["asset_id"]):
        raise SystemExit("plant_year_loss.parquet and plant_loss_v1.parquet hold different plants")
    n_years = len(next(iter(years_v1.values())))
    wind = json.loads((root / WIND).read_text())
    tornado = pd.read_parquet(root / TORNADO).set_index("asset_id")
    missing = sorted(set(plants["asset_id"]) - set(tornado.index))
    if missing:
        raise SystemExit(
            f"{len(missing)} plants without tornado crossing rates ({missing[:3]}): run the tornado build with an extent that covers the study area"
        )
    indicative = (
        json.loads((root / WIND_INDICATIVE).read_text())
        if (root / WIND_INDICATIVE).exists()
        else None
    )
    ind_tornado = (
        {t["asset_id"]: t["upper_bound"] for t in indicative["tornado_upper_bound"]["plants"]}
        if indicative
        else {}
    )

    seeds = plant_seeds_for(plants)
    sens_tables = {
        f"{x.name} {s:g}": comp.with_share(table, x.name, s)
        for x in table
        if x.share_range
        for s in x.share_range
    }
    sens_tot = {k: np.zeros(len(comp.HAZARDS)) for k in sens_tables}
    tiers = DOWNTIME["tiers"]
    factors = DOWNTIME["days_factors"]["value"]
    checks: dict[str, float] = {
        "hail_only_stage_r_cap_v1": 0.0,
        "hail_only_stage_r_cap_v0": 0.0,
        "hail_only_component_cap_v1": 0.0,
        "excess_over_module_value_v1": 0.0,
        "plant_years_over_module_value_v1": 0,
        "max_relative_component_sum_error": 0.0,
    }
    rows, year_rows, wind_check, tornado_check = [], [], [], []
    gumbel_wind_usd = 0.0
    for i, p in enumerate(plants.itertuples()):
        value = float(p.value_usd)
        y1, y0 = years_v1[p.asset_id], years_v0[p.asset_id]
        dr = plant_draws(seeds[i], p.asset_id, bool(p.tracker), wind, tornado, n_years)
        fit, fit_g, gust, w_ratio, w_ratio_g, p_ge, ef = (
            dr.fit, dr.fit_gumbel, dr.gust, dr.wind_ratio, dr.wind_ratio_gumbel, dr.p_ge, dr.ef
        )  # fmt: skip
        ratios = year_ratios(y1, value, dr, table)
        h1 = ratios["hail"]
        main = compose(value, ratios, table)
        plant_loss = main.plant
        rel = np.abs(main.by_component().sum(axis=0) - plant_loss) / np.maximum(plant_loss, 1.0)
        checks["max_relative_component_sum_error"] = max(
            checks["max_relative_component_sum_error"], float(rel.max())
        )
        # hail only: with Stage R's cap (the plant's value) the composite must give back Stage R exactly
        only_r = compose(value, {"hail": h1}, table, cap=None).plant
        only_r0 = compose(value, {"hail": hail_ratios(y0, value)}, table, cap=None).plant
        only_c = compose(value, {"hail": h1}, table).plant
        for got, want, name in ((only_r, y1, "v1"), (only_r0, y0, "v0")):
            if not np.allclose(got, want, rtol=RTOL, atol=1e-6):
                raise SystemExit(
                    f"FAILED: {p.asset_id}: hail-only composite ({name}) differs from Stage R's year losses"
                )
        checks["hail_only_stage_r_cap_v1"] += float(only_r.mean())
        checks["hail_only_stage_r_cap_v0"] += float(only_r0.mean())
        checks["hail_only_component_cap_v1"] += float(only_c.mean())
        checks["excess_over_module_value_v1"] += float(
            np.clip(y1 - HAIL_MODULE_SHARE * value, 0, None).mean()
        )
        checks["plant_years_over_module_value_v1"] += int((y1 > HAIL_MODULE_SHARE * value).sum())
        wind_g = float(
            compose(value, {**ratios, "wind": wind_ratios(w_ratio_g, table)}, table)
            .by_hazard()[1]
            .mean()
        )
        gumbel_wind_usd += wind_g
        for k, t in sens_tables.items():
            sens_tot[k] += compose(value, ratios, t).by_hazard().mean(axis=1)
        curve = wc.pv_tracker_wind_v0 if p.tracker else wc.pv_fixed_wind_v0
        wind_check.append({
            "asset_id": p.asset_id, "region": fit["region"], "tracker": bool(p.tracker), "value_usd": value,
            "expected_ratio": gust_expectation(fit, curve), "simulated_ratio": float(w_ratio.mean()),
            "expected_ratio_gumbel": gust_expectation(fit_g, curve),
            "rp50_check": float(gust_quantiles(fit, np.array([1 - 1 / 50]))[0] / fit["levels"]["rp50"]),
        })  # fmt: skip
        p_max = [p_ge[k] - (p_ge[k + 1] if k + 1 < EF_CLASSES else 0.0) for k in range(EF_CLASSES)]
        tornado_check.append({
            "asset_id": p.asset_id, "value_usd": value, "expected_ratio": float(np.dot(p_max, EF_RATIOS)) * TORNADO_SHARE,
            "indicative_upper_bound": ind_tornado.get(p.asset_id), "simulated_ratio": float(tornado_ratios(ef, table)["modules"].mean()),
            "years_with_crossing": int((ef >= 0).sum()), "expected_years_with_crossing": p_ge[0] * n_years,
        })  # fmt: skip
        ratio = plant_loss / value
        days = days_out(ratio)
        mwh = lost_mwh(ratio, p.capacity_ac_mw, days)
        rev = lost_revenue(ratio, p.capacity_ac_mw)
        by_ch = main.loss.mean(axis=2)  # hazards x components
        row: dict[str, Any] = {
            "asset_id": p.asset_id, "name": p.name, "band": p.band, "tracker": bool(p.tracker), "glass_class": p.glass_class,
            "value_usd": value, "capacity_ac_mw": float(p.capacity_ac_mw), "gust_region": fit["region"], "gust_region_name": fit["region_name"],
        }  # fmt: skip
        for j, c in enumerate(table):
            for h_i, h in enumerate(main.hazards):
                if h in c.hazards:
                    row[f"eal_{c.name}_{h}_usd"] = float(by_ch[h_i, j])
            row[f"eal_{c.name}_usd"] = float(by_ch[:, j].sum())
        for h_i, h in enumerate(main.hazards):
            row[f"eal_{h}_usd"] = float(by_ch[h_i].sum())
        row |= {
            "eal_usd": float(plant_loss.mean()),
            "loss_1_in_100_usd": float(np.quantile(plant_loss, 0.99)),
            "hail_only_eal_usd": float(only_c.mean()),
            "stage_r_v1_eal_usd": float(y1.mean()),
            "wind_gumbel_eal_usd": wind_g,
            "days_out_mean": float(days.mean()),
            "lost_mwh_mean": float(mwh.mean()),
            "lost_revenue_eal_usd": float(rev.mean()),
            **{f"lost_revenue_eal_usd_days_x{f:g}": float(lost_revenue(ratio, p.capacity_ac_mw, f).mean()) for f in factors},
            "lost_revenue_hail_only_eal_usd": float(lost_revenue(only_c / value, p.capacity_ac_mw).mean()),
            **{f"years_in_tier_{k}": int((days == t["days"]).sum()) for k, t in enumerate(tiers)},
        }  # fmt: skip
        rows.append(row)
        hz = main.by_hazard()
        year_rows.append(pd.DataFrame({
            "asset_id": p.asset_id, "year": np.arange(n_years, dtype=np.int32), "loss_usd": plant_loss,
            "hail_usd": hz[0], "wind_usd": hz[1], "tornado_usd": hz[2], "damage_ratio": ratio,
            "gust_ms": gust.astype(np.float32), "highest_ef": ef.astype(np.int8), "days_out": days.astype(np.float32),
            "lost_revenue_usd": rev,
        }))  # fmt: skip
    if checks["max_relative_component_sum_error"] > RTOL:
        raise SystemExit(
            f"FAILED: component losses do not sum to the plant loss ({checks['max_relative_component_sum_error']:g})"
        )
    want_v1, want_v0 = v1_loss["cases"][MAIN_CASE]["eal_usd"], v1_loss["v0"]["eal_usd"]
    for name, got, want in (
        ("v1", checks["hail_only_stage_r_cap_v1"], want_v1),
        ("v0", checks["hail_only_stage_r_cap_v0"], want_v0),
    ):
        print(
            f"hail-only composite ({name}, Stage R's cap): ${got / 1e6:,.1f} M; v1_loss.json: ${want / 1e6:,.1f} M"
        )
        if abs(got / want - 1) > RTOL:
            raise SystemExit(f"FAILED: hail-only composite {name} {got} != v1_loss.json {want}")
    gap = want_v1 - checks["hail_only_component_cap_v1"]
    print(
        f"hail-only composite (v1, module cap of CA.2): ${checks['hail_only_component_cap_v1'] / 1e6:,.1f} M; gap ${gap / 1e6:,.2f} M, the hail loss above the modules' value"
    )
    if abs(gap - checks["excess_over_module_value_v1"]) > RTOL * want_v1:
        raise SystemExit(
            "FAILED: the module cap's gap is not the hail loss above the modules' value"
        )
    return {
        "per_plant": pd.DataFrame(rows),
        "years": pd.concat(year_rows, ignore_index=True),
        "n_years": n_years,
        "checks": checks | {"v1_loss_json_v1_eal_usd": want_v1, "v1_loss_json_v0_eal_usd": want_v0},
        "wind_check": pd.DataFrame(wind_check),
        "tornado_check": pd.DataFrame(tornado_check),
        "gumbel_wind_usd": gumbel_wind_usd,
        "share_sensitivity": {
            k: dict(zip(comp.HAZARDS, map(float, v), strict=True)) for k, v in sens_tot.items()
        },
        "v1_loss": v1_loss,
        "indicative": indicative,
        "wind_built": wind.get("built_at"),
    }


def summarise(b: dict[str, Any], root: Path) -> dict[str, Any]:
    pp: pd.DataFrame = b["per_plant"]
    table = comp.COMPONENTS
    hz = list(comp.HAZARDS)

    def block(df: pd.DataFrame) -> dict[str, Any]:
        return {
            "plants": int(len(df)),
            "value_usd": float(df["value_usd"].sum()),
            "eal_usd": float(df["eal_usd"].sum()),
            "by_hazard": {h: float(df[f"eal_{h}_usd"].sum()) for h in hz},
            "loss_1_in_100_usd_sum": float(df["loss_1_in_100_usd"].sum()),
            "lost_revenue_eal_usd": float(df["lost_revenue_eal_usd"].sum()),
        }

    wck, tck, ind = b["wind_check"], b["tornado_check"], b["indicative"]
    exposed = sum(c.share for c in table if "tornado" in c.hazards)
    tiers = DOWNTIME["tiers"]
    plant_years = len(pp) * b["n_years"]
    t_summary = (
        json.loads((root / TORNADO_SUMMARY).read_text())
        if (root / TORNADO_SUMMARY).exists()
        else {}
    )
    ub = tck["indicative_upper_bound"].astype(float)
    return {
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "label": "regional screening; draft for review",
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "seed": SEED,
        "synthetic_years": b["n_years"],
        "inputs": {
            "hail_year_losses": str(YEAR_LOSS),
            "hail_case": MAIN_CASE,
            "v1_loss_built": b["v1_loss"]["built"],
            "event_set": b["v1_loss"]["event_set"].get("synthetic_years"),
            "area": b["v1_loss"]["area"],
            "wind": str(WIND),
            "wind_built": b["wind_built"],
            "wind_family_main": WIND_FAMILY,
            "tornado": str(TORNADO),
            "tornado_built": t_summary.get("built_at"),
            "tornado_extent": t_summary.get("extent"),
            "tornado_centred": t_summary.get("centred"),
            "assets": str(ASSETS),
            "components": "src/crc_lab/assets/components.json",
            "wind_curves": "src/crc_lab/impacts/wind_v0.json",
        },  # fmt: skip
        "parameters": {
            "components": [
                {
                    "name": c.name,
                    "label": c.label,
                    "share": c.share,
                    "range": c.share_range,
                    "hazards": list(c.hazards),
                    "tag": c.tag,
                    "evidence": c.evidence,
                }
                for c in table
            ],
            "hazards": PARAMS["hazards"],
            "hail_module_share": HAIL_MODULE_SHARE,
            "wind_c": WIND_C,
            "wind_split": WIND_SPLIT,
            "ef_damage_ratio": [float(x) for x in EF_RATIOS],
            "tornado_footprint_share": TORNADO_SHARE,
            "tornado_exposed_share": exposed,
            "downtime": DOWNTIME,
            "not_modelled": PARAMS["not_modelled"],
        },  # fmt: skip
        "portfolio": block(pp),
        "component_hazard_eal_usd": {
            c.name: {
                h: (float(pp[f"eal_{c.name}_{h}_usd"].sum()) if h in c.hazards else None)
                for h in hz
            }
            for c in table
        },
        "component_eal_usd": {c.name: float(pp[f"eal_{c.name}_usd"].sum()) for c in table},
        "by_band": {str(k): block(g) for k, g in pp.groupby("band")},
        "by_mounting": {("tracker" if k else "fixed"): block(g) for k, g in pp.groupby("tracker")},
        **(
            {
                "area_name": AREA,
                "wind_scope": WIND_SCOPE,
                "by_region": {
                    k: block(g)
                    for k, g in pp.groupby(np.where(pp["band"].isin(NORTH_BANDS), "north", "rest"))
                },
                "by_glass": {str(k): block(g) for k, g in pp.groupby("glass_class")},
            }
            if AREA != "north"
            else {}
        ),
        "hail_only": {
            "stage_r_cap_v1_eal_usd": b["checks"]["hail_only_stage_r_cap_v1"],
            "stage_r_cap_v0_eal_usd": b["checks"]["hail_only_stage_r_cap_v0"],
            "v1_loss_json_v1_eal_usd": b["checks"]["v1_loss_json_v1_eal_usd"],
            "v1_loss_json_v0_eal_usd": b["checks"]["v1_loss_json_v0_eal_usd"],
            "module_cap_v1_eal_usd": b["checks"]["hail_only_component_cap_v1"],
            "excess_over_module_value_v1_usd": b["checks"]["excess_over_module_value_v1"],
            "plant_years_over_module_value_v1": int(
                b["checks"]["plant_years_over_module_value_v1"]
            ),
            "plants_with_years_over_module_value_v1": int(
                (pp["stage_r_v1_eal_usd"] - pp["hail_only_eal_usd"] > 0).sum()
            ),
            "plant_years": plant_years,
            "max_relative_component_sum_error": b["checks"]["max_relative_component_sum_error"],
            "hail_in_full_composite_eal_usd": float(pp["eal_hail_usd"].sum()),
        },
        "wind_check": {
            "family": WIND_FAMILY,
            "expected_usd": float((wck["expected_ratio"] * wck["value_usd"]).sum()),
            "simulated_usd": float((wck["simulated_ratio"] * wck["value_usd"]).sum()),
            "composite_wind_eal_usd": float(pp["eal_wind_usd"].sum()),
            "expected_gumbel_usd": float((wck["expected_ratio_gumbel"] * wck["value_usd"]).sum()),
            "composite_wind_gumbel_eal_usd": float(b["gumbel_wind_usd"]),
            "rp50_reconstruction_max_rel_error": float((wck["rp50_check"] - 1).abs().max()),
            "by_region": {
                str(k): {
                    "plants": int(len(g)),
                    "trackers": int(g["tracker"].sum()),
                    "expected_ratio_tracker": float(g.loc[g["tracker"], "expected_ratio"].mean())
                    if g["tracker"].any()
                    else None,
                    "expected_ratio_fixed": float(g.loc[~g["tracker"], "expected_ratio"].mean())
                    if (~g["tracker"]).any()
                    else None,
                }
                for k, g in wck.groupby("region")
            },
            "region_names": dict(
                zip(pp["gust_region"].astype(str), pp["gust_region_name"].astype(str), strict=True)
            ),
            "indicative_statewide_pooled": ind["gust_regional"] if ind else None,
        },  # fmt: skip
        "tornado_check": {
            "expected_plant_ratio_usd": float((tck["expected_ratio"] * tck["value_usd"]).sum()),
            "expected_exposed_usd": float(
                (tck["expected_ratio"] * tck["value_usd"]).sum() * exposed
            ),
            "simulated_exposed_usd": float(
                (tck["simulated_ratio"] * tck["value_usd"]).sum() * exposed
            ),
            "composite_tornado_eal_usd": float(pp["eal_tornado_usd"].sum()),
            "plant_years_with_crossing": int(tck["years_with_crossing"].sum()),
            "expected_plant_years_with_crossing": float(tck["expected_years_with_crossing"].sum()),
            "indicative_max_rel_difference": float(((tck["expected_ratio"] - ub).abs() / ub).max())
            if ub.notna().all()
            else None,
            "expected_ratio_median": float(tck["expected_ratio"].median()),
            "expected_ratio_max": float(tck["expected_ratio"].max()),
        },
        "share_sensitivity": b["share_sensitivity"],
        "lost_revenue": {
            "eal_usd": float(pp["lost_revenue_eal_usd"].sum()),
            **{
                f"eal_usd_days_x{f:g}": float(pp[f"lost_revenue_eal_usd_days_x{f:g}"].sum())
                for f in DOWNTIME["days_factors"]["value"]
            },
            "hail_only_eal_usd": float(pp["lost_revenue_hail_only_eal_usd"].sum()),
            "lost_mwh_per_year": float(pp["lost_mwh_mean"].sum()),
            "capacity_ac_mw": float(pp["capacity_ac_mw"].sum()),
            "days_out_mean": float(pp["days_out_mean"].mean()),
            "plant_years_by_tier": [
                {
                    "from": t["from"],
                    "to": t["to"],
                    "days": t["days"],
                    "plant_years": int(pp[f"years_in_tier_{k}"].sum()),
                }
                for k, t in enumerate(tiers)
            ],
            "plant_years": plant_years,
        },  # fmt: skip
    }


def card(s: dict[str, Any]) -> str:
    i = s["inputs"]
    return "\n".join([
        "# Data card: solar plants as components, loss per component and hazard (Stage CA)",
        "",
        "| Field | Value |",
        "| --- | --- |",
        "| What | Expected annual loss per plant by component (CA.1) and hazard (hail, thunderstorm wind, tornado), 1-in-100-year plant loss, downtime and lost revenue (CA.3, a separate line) |",
        f"| Files | `{OUT}/plant_composite.parquet` (one row per plant), `{OUT}/plant_year.parquet` (plant x simulated year), `{OUT}/summary.json`; `{DATA or 'docs/reports/13-statewide.data.json'}` |",
        f"| Built | {s['built']} by `python -m crc_lab.impacts.composite`; crc-sdk {s['versions']['crc-sdk']}, crc-framework {s['versions']['crc-framework']}; seed {s['seed']} |",
        f"| Inputs | hail: `{i['hail_year_losses']}` (Stage R band event sets, case {i['hail_case']}, built {i['v1_loss_built']}); wind: `{i['wind']}` (built {i['wind_built']}); tornado: `{i['tornado']}` (built {i['tornado_built']}, extent {i['tornado_extent']}, centred boxes {i['tornado_centred']}); AC capacity: `{i['assets']}`; shares: `{i['components']}` |",
        f"| Coverage | {s['portfolio']['plants']} plants of the {i['area']}, ${s['portfolio']['value_usd'] / 1e6:,.1f} M; {s['synthetic_years']:,} simulated years |",
        "| Licence | derived from NOAA (SPC, MRMS, MYRORSS, Storm Events), NCEI GHCNh, USPVDB and EIA data (public domain; attribution asked) |",
        "| Label | regional screening; draft for review |",
        "",
        "Known biases and limits:",
        "",
        "- Every wind and tornado curve is a placeholder [P] (wind_v0.json); so is the split of the wind curve over modules and racking (0.40 : 0.15).",
        "- Wind and tornado are drawn independently of hail [P]; one thunderstorm gust a year (the annual maximum); one outage a year.",
        "- The tornado ratio applies to the whole footprint (share 1): an upper bound for large plants [P].",
        "- The component cap (1 of a component's value a year) removes the hail loss above the modules' value in years with several hail events; Stage R caps at the plant's value (report 11 §5).",
        "- Downtime tiers, output lost at the start and linear recovery are [P], anchored on claims data (run 4 §4b); lost revenue at $23/MWh and a 25% capacity factor [S].",
        "- Shares are replacement-cost shares from one cost study (Sargent & Lundy Case 16) [I]; their ranges are the sensitivity.",
        *([f"- Wind: {WIND_SCOPE} (decision S-c). Hail south of the study area uses the north's MESH-to-size conversion (S-a)."] if AREA != "north" else []),
        "",
    ])  # fmt: skip


def write_parquet_atomic(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument(
        "--area",
        choices=sorted(AREAS),
        default="north",
        help="north: the study area (report 11); texas: the statewide run (Stage S, report 13)",
    )
    ap.add_argument(
        "--night",
        action="store_true",
        help="R13: the hail of the night-conversion run (<radar>/night/) into <out>_night/; no committed file",
    )
    a = ap.parse_args(argv)
    root = a.root
    use_area(a.area, night=a.night)
    b = build(root)
    s = summarise(b, root)
    write_parquet_atomic(b["per_plant"], root / OUT / "plant_composite.parquet")
    write_parquet_atomic(b["years"], root / OUT / "plant_year.parquet")
    write_json_atomic(root / OUT / "summary.json", s, indent=1, default=str)
    write_text_atomic(root / CARD, card(s))
    if DATA is not None:
        write_json_atomic(root / DATA, s, indent=1, default=str)
        from crc_lab.impacts import report11

        report11.main(["--data", str(root / DATA), "--report", str(root / report11.REPORT)])
    print(
        json.dumps(
            {
                "eal_usd": s["portfolio"]["eal_usd"],
                "by_hazard": s["portfolio"]["by_hazard"],
                "lost_revenue_eal_usd": s["lost_revenue"]["eal_usd"],
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
