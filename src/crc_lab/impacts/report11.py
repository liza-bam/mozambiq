# ruff: noqa: E501
"""Report 11: a solar plant as components (Stage CA), generated from ``docs/reports/11-components.data.json``.

The data file is written by ``python -m crc_lab.impacts.composite`` (which also calls this module); every
number in the report is read from it. ``python -m crc_lab.impacts.report11`` re-renders the report alone.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

DATA = Path("docs/reports/11-components.data.json")
REPORT = Path("docs/reports/11-components.md")
HAZ = ("hail", "wind", "tornado")
HAZ_LABEL = {"hail": "Hail", "wind": "Thunderstorm wind", "tornado": "Tornado"}


def money(x: float | None) -> str:
    return "-" if x is None else f"${x / 1e6:,.1f} M"


def tier_range(t: dict[str, Any]) -> str:
    return f"{t['from']:g} or more" if t["to"] is None else f"{t['from']:g} to {t['to']:g}"


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def render(d: dict[str, Any], data_path: Path) -> str:
    P = d["parameters"]
    pf = d["portfolio"]
    ho = d["hail_only"]
    wk = d["wind_check"]
    tk = d["tornado_check"]
    lr = d["lost_revenue"]
    dt_ = P["downtime"]
    comps = P["components"]
    ch = d["component_hazard_eal_usd"]
    w: list[str] = []
    w += [
        "# Report 11: a solar plant as components (Stage CA)",
        "",
        f"Branch `hail/next` · **draft for review**, {d['built'][:10]} · **regional screening**. Every number is read from `{data_path}`, "
        "written by `python -m crc_lab.impacts.composite` from the Stage R band event sets (hail, v1 main case), the gust regions of "
        "Stage W and the tornado crossing rates of Stage T. Plan: `docs/plan-components-measures.md` (CA, decisions CA-a to CA-f agreed by "
        "Yuri on 2026-12-16). Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. "
        "Every wind and tornado number here rests on placeholder curves [P] and is a placeholder result.",
        "",
        "## In short",
        "",
        f"- **Expected annual loss** of the {pf['plants']} plants ({money(pf['value_usd'])}): {money(pf['eal_usd'])} a year "
        f"({pct(pf['eal_usd'] / pf['value_usd'], 2)} of value): hail {money(pf['by_hazard']['hail'])}, thunderstorm wind "
        f"{money(pf['by_hazard']['wind'])} [P], tornado {money(pf['by_hazard']['tornado'])} [P].",
        f"- **By component**: modules {money(d['component_eal_usd']['modules'])}, racking {money(d['component_eal_usd']['racking'])}, inverters, "
        f"electrical BOS and substation {money(d['component_eal_usd']['inverters'])} each (tornado only); tie line and remainder carry none.",
        f"- **Hail-only check**: with Stage R's cap (the plant's value) the composite gives back report 10 exactly: v1 {money(ho['stage_r_cap_v1_eal_usd'])} "
        f"(`v1_loss.json` {money(ho['v1_loss_json_v1_eal_usd'])}), v0 {money(ho['stage_r_cap_v0_eal_usd'])} ({money(ho['v1_loss_json_v0_eal_usd'])}). "
        f"With the plan's cap at the modules' value it gives {money(ho['module_cap_v1_eal_usd'])}: {money(ho['excess_over_module_value_v1_usd'])} lower, "
        f"the hail loss above the modules' value in the {ho['plant_years_over_module_value_v1']:,} plant-years (of {ho['plant_years']:,}) with several hail events (§5).",
        f"- **Lost revenue** (a separate line, never added to the loss): {money(lr['eal_usd'])} a year at ${dt_['price_usd_per_mwh']['value']:g}/MWh, "
        f"{money(lr['eal_usd_days_x0.5'])} to {money(lr['eal_usd_days_x1.5'])} with days out ×0.5 and ×1.5 [P]; {lr['lost_mwh_per_year']:,.0f} MWh a year.",
        f"- **Sum of the plants' 1-in-100-year losses**: {money(pf['loss_1_in_100_usd_sum'])}.",
        "",
        "## 1. What CA is",
        "",
        "Each plant is split into components with shares of its value (CA.1, from the Sargent & Lundy Case 16 cost structure, run 4 §4a). "
        "Each component carries only the hazards that reach it. In every simulated year, each hazard gives each exposed component a damage "
        "ratio of that component's value; the ratios of one component are added and capped at 1; the component's loss is ratio × share × plant "
        "value, and the plant's loss is the sum over its components. The years are the "
        f"{d['synthetic_years']:,} simulated years of the Stage R band event sets ({d['inputs']['area']}), the same years for every plant.",
        "",
        "## 2. Components and shares (CA.1)",
        "",
        "| Component | Share | Range | Hazards | Tag | Evidence |",
        "| --- | ---: | --- | --- | --- | --- |",
        *[
            f"| {c['label']} | {c['share']:.2f} | {'-' if c['range'] is None else f'{c["range"][0]:.2f}-{c["range"][1]:.2f}'} | "
            f"{', '.join(c['hazards']) or 'none'} | [{c['tag']}] | {c['evidence']} |"
            for c in comps
        ],
        f"| **Sum** | **{sum(c['share'] for c in comps):.2f}** | | | | |",
        "",
        "Shares from `src/crc_lab/assets/components.json` (decision CA-a [D]). Batteries co-located (EIA-860) are not modelled (CA-d [D]); "
        "the insurance layer is not in CA (CA-e [D]).",
        "",
        "## 3. Hazards on components (CA.2)",
        "",
        "| Hazard | Input per simulated year | Curve | Components | Tag |",
        "| --- | --- | --- | --- | --- |",
        f"| Hail | the year's v1 plant loss (Stage R, main case, capped at plant value) | v1 plant ratio ÷ {P['hail_module_share']:g} (the module share v1 already carries) | modules | [D] V-a; no new physics |",
        f"| Thunderstorm wind | annual-maximum 3-s gust drawn from the plant's gust region ({wk['family'].upper()}, index flood; Gumbel as the sensitivity) | v0 tracker or fixed c F(v), c = {P['wind_c']:g}, split modules : racking = "
        f"{P['wind_split']['modules']:g} : {P['wind_split']['racking']:g}, so each carries F(v) | modules, racking | [P] curves, split [P]; CA-b [D] |",
        f"| Tornado | highest EF crossing the footprint (Poisson per EF class from the Stage T rates) | r(EF) = {', '.join(f'EF{k} {r:g}' for k, r in enumerate(P['ef_damage_ratio']))} (EF4 or more), share {P['tornado_footprint_share']:g} of the footprint | modules, racking, inverters, electrical BOS, substation ({P['tornado_exposed_share']:.2f} of value) | [P] (run 5 §4a) |",
        "",
        "Wind and tornado are drawn independently of hail and of each other [P], with a fixed seed "
        f"({d['seed']}); a component's capped year is shared among hazards pro rata to their ratios [P]. "
        "A tracker plant uses v0's 1P tracker curve (stow chance 0.8 [P]); a plant with no mounting reported is a tracker, as in Stage R.",
        "",
        "## 4. Expected annual loss by component and hazard",
        "",
        f"All {pf['plants']} plants, {money(pf['value_usd'])} of value:",
        "",
        "| Component | "
        + " | ".join(HAZ_LABEL[h] for h in HAZ)
        + " | All | % of component value |",
        "| --- |" + " ---: |" * (len(HAZ) + 2),
        *[
            f"| {c['label']} | "
            + " | ".join(money(ch[c["name"]][h]) for h in HAZ)
            + f" | {money(d['component_eal_usd'][c['name']])} | {pct(d['component_eal_usd'][c['name']] / (c['share'] * pf['value_usd']), 2)} |"
            for c in comps
        ],
        "| **Plant** | "
        + " | ".join(f"**{money(pf['by_hazard'][h])}**" for h in HAZ)
        + f" | **{money(pf['eal_usd'])}** | {pct(pf['eal_usd'] / pf['value_usd'], 2)} |",
        "",
        "By band of longitude (the Stage R bands) and by mounting:",
        "",
        "| Group | Plants | Value | "
        + " | ".join(HAZ_LABEL[h] for h in HAZ)
        + " | All | % of value | Lost revenue |",
        "| --- | ---: | ---: |" + " ---: |" * (len(HAZ) + 3),
        *[
            f"| {name} | {g['plants']} | {money(g['value_usd'])} | "
            + " | ".join(money(g["by_hazard"][h]) for h in HAZ)
            + f" | {money(g['eal_usd'])} | {pct(g['eal_usd'] / g['value_usd'], 2)} | {money(g['lost_revenue_eal_usd'])} |"
            for name, g in [
                *((f"Band {k}", v) for k, v in d["by_band"].items()),
                *((k.capitalize(), v) for k, v in d["by_mounting"].items()),
            ]
        ],
        "",
        "## 5. Hail-only check",
        "",
        "With the hail curve on modules only (no wind, no tornado):",
        "",
        "| | Composite | Stage R (`v1_loss.json`) |",
        "| --- | ---: | ---: |",
        f"| v1, plant capped at its value (Stage R's rule) | {money(ho['stage_r_cap_v1_eal_usd'])} | {money(ho['v1_loss_json_v1_eal_usd'])} |",
        f"| v0, plant capped at its value | {money(ho['stage_r_cap_v0_eal_usd'])} | {money(ho['v1_loss_json_v0_eal_usd'])} |",
        f"| v1, modules capped at their value (CA.2, the main rule here) | {money(ho['module_cap_v1_eal_usd'])} | |",
        "",
        f"The first two agree to 1e-9 in every plant-year (the build stops otherwise); components sum to the plant to {ho['max_relative_component_sum_error']:.0e} (relative). "
        f"The third is lower by {money(ho['excess_over_module_value_v1_usd'])} ({pct(ho['excess_over_module_value_v1_usd'] / ho['v1_loss_json_v1_eal_usd'])}): "
        f"in {ho['plant_years_over_module_value_v1']:,} of {ho['plant_years']:,} plant-years ({ho['plants_with_years_over_module_value_v1']} plants) several hail events in one year add up "
        f"to more than {P['hail_module_share']:g} of plant value. Stage R adds the events of a year and caps the sum at the plant's value, so its year loss can exceed the modules' value "
        "(modules replaced after one storm and broken again by the next); the plan's cap at each component's value removes that part. The build checks that the gap is exactly this "
        "excess. The component cap is the decided rule (CA-g [D], Yuri, 2026-12-16) and Stage R's plant cap is the check (§9). In the full composite hail is "
        f"{money(ho['hail_in_full_composite_eal_usd'])} after sharing capped years with wind and tornado.",
        "",
        "## 6. Wind and tornado against the expectation (crc_lab.wind.indicative)",
        "",
        f"- **Thunderstorm wind.** Expected plant loss from each plant's gust-region curve, E[c F(V)] × value by the formula of `crc_lab.wind.indicative` "
        f"(`gust_expectation`): {money(wk['expected_usd'])}; mean of the draws: {money(wk['simulated_usd'])} ({wk['simulated_usd'] / wk['expected_usd']:.3f}×); "
        f"in the composite after the caps: {money(wk['composite_wind_eal_usd'])}. Gumbel instead of GEV: expected {money(wk['expected_gumbel_usd'])}, composite "
        f"{money(wk['composite_wind_gumbel_eal_usd'])}. The region curve rebuilt as one distribution gives its 50-year gust to {wk['rp50_reconstruction_max_rel_error']:.0e}.",
        "",
        "| Gust region | Plants | Trackers | E[ratio], tracker | E[ratio], fixed |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[
            f"| {k} {wk['region_names'].get(k, '')} | {r['plants']} | {r['trackers']} | "
            + ("-" if r["expected_ratio_tracker"] is None else pct(r["expected_ratio_tracker"], 3))
            + " | "
            + ("-" if r["expected_ratio_fixed"] is None else pct(r["expected_ratio_fixed"], 4))
            + " |"
            for k, r in sorted(wk["by_region"].items())
        ],
        "",
        *(
            [
                f"`crc_lab.wind.indicative` itself uses the statewide pooled curve: E[ratio] {pct(wk['indicative_statewide_pooled']['gev']['tracker_1P'], 3)} (1P tracker) "
                f"and {pct(wk['indicative_statewide_pooled']['gev']['fixed'], 4)} (fixed) with GEV; the plants here take their gust region's curve (decision of 2026-12-13, report 7w §13), "
                "so the regional figures above differ from it by design.",
                "",
            ]
            if wk.get("indicative_statewide_pooled")
            else []
        ),
        f"- **Tornado.** Expected plant ratio by indicative's formula (Σ P(highest EF = k) r(k), share 1) agrees with `indicative_loss.json` per plant to "
        f"{tk['indicative_max_rel_difference']:.0e}; median {pct(tk['expected_ratio_median'], 3)}, largest {pct(tk['expected_ratio_max'], 3)} a year. On the exposed components "
        f"({P['tornado_exposed_share']:.2f} of value) that is {money(tk['expected_exposed_usd'])} expected against {money(tk['simulated_exposed_usd'])} drawn "
        f"({tk['simulated_exposed_usd'] / tk['expected_exposed_usd']:.3f}×; {tk['plant_years_with_crossing']:,} plant-years with a crossing against "
        f"{tk['expected_plant_years_with_crossing']:,.0f} expected): sampling error, tornado crossings being rare. Indicative's plant ratio applied to the whole value "
        f"would give {money(tk['expected_plant_ratio_usd'])}; the composite applies r(EF) to the exposed components only, as CA.2 states.",
        "",
        "## 7. Share ranges (sensitivity)",
        "",
        "One component at a time at the ends of its range, the remainder taking up the difference; the component ratios stay as they are (so hail, a ratio of the modules' value, "
        "moves with the module share).",
        "",
        "| Share | " + " | ".join(HAZ_LABEL[h] for h in HAZ) + " | All | ÷ main |",
        "| --- |" + " ---: |" * (len(HAZ) + 2),
        *[
            f"| {k} | "
            + " | ".join(money(v[h]) for h in HAZ)
            + f" | {money(sum(v.values()))} | {sum(v.values()) / pf['eal_usd']:.3f} |"
            for k, v in d["share_sensitivity"].items()
        ],
        "",
        "## 8. Downtime and lost revenue (CA.3)",
        "",
        "Days out by the year's plant damage ratio (all hazards, after the caps; one outage a year [P]):",
        "",
        "| Damage ratio | Days out | Tag | Source | Plant-years |",
        "| --- | ---: | --- | --- | ---: |",
        *[
            f"| {tier_range(t)} | {t['days']} | [{t['tag']}] | {t['source']} | "
            f"{lr['plant_years_by_tier'][k]['plant_years']:,} ({pct(lr['plant_years_by_tier'][k]['plant_years'] / lr['plant_years'])}) |"
            for k, t in enumerate(dt_["tiers"])
        ],
        "",
        f"Output lost at the start: {dt_['output_lost_at_start']['value']} [P]; linear recovery over the days out [P], so lost MWh = AC MW × "
        f"{dt_['capacity_factor']['value']:g} × 24 × days × L0 ÷ 2 (capacity factor [S], {dt_['capacity_factor']['source']}); price ${dt_['price_usd_per_mwh']['value']:g}/MWh [S] ({dt_['price_usd_per_mwh']['source']}).",
        "",
        "| | Lost revenue a year |",
        "| --- | ---: |",
        f"| Main ({lr['capacity_ac_mw']:,.0f} MW AC, {lr['lost_mwh_per_year']:,.0f} MWh a year, mean {lr['days_out_mean']:.1f} days out a year) | {money(lr['eal_usd'])} |",
        f"| Days out ×0.5 | {money(lr['eal_usd_days_x0.5'])} |",
        f"| Days out ×1.5 | {money(lr['eal_usd_days_x1.5'])} |",
        f"| Hail only (module cap) | {money(lr['hail_only_eal_usd'])} |",
        "",
        f"Lost revenue is {pct(lr['eal_usd'] / pf['eal_usd'])} of the expected annual loss: at ${dt_['price_usd_per_mwh']['value']:g}/MWh a plant earns about "
        f"${dt_['price_usd_per_mwh']['value'] * dt_['capacity_factor']['value'] * 8760 / 1e3:,.0f}k per MW AC a year, small beside the repair cost. It is a separate line, never added to the loss.",
        "",
        "## 9. Limits and open questions",
        "",
        "- **Wind and tornado curves are placeholders [P]** (`wind_v0.json`, `requirements-wind-impact-v0.md`): every critical wind speed, beta, stow chance and r(EF). So is the split of the wind curve over modules and racking (0.40 : 0.15) and the tracker type (1P for every tracker plant).",
        "- **Independence [P]**: wind and tornado are drawn independently of hail. Hail and gust come from the same storms (report 9); a joint draw would change how often they fall in the same year, and so the caps' effect.",
        "- **One thunderstorm gust a year** (the annual maximum, CA-b [D]): smaller gusts in the same year are ignored; a wind event set is a later stage.",
        "- **Tornado on the whole footprint (share 1) [P]**: an upper bound for large plants; the crossing model's own placeholders apply (report 7w).",
        "- **Downtime tiers [P]** anchored on few claims (run 4 §4b); one outage a year; linear recovery; no component-specific repair times (none found).",
        "- **Cap rule** (decided, CA-g [D], Yuri, 2026-12-16): each component is capped at its value a year (CA.2), the main rule, since a component cannot lose more than its value without a second replacement, which the model does not track; Stage R's plant cap is kept as the check. The two differ by the hail loss above the modules' value in years of several events (§5).",
        "- **Shares** from one cost study (S&L Case 16) [I]; the component ratios do not depend on the shares, so hail moves with the module share (§7).",
        "- Regional screening: the event sets and gust regions are regional; plant values are not engineering assessments.",
        "",
        "## 10. Rebuild",
        "",
        "1. `CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r` (about 30 min with the sensitivities; writes `data/assets/radar_r_north/plant_year_loss.parquet` and `v1_loss.json`; needs `just joint` first).",
        "2. `uv run python -m crc_lab.tornado.build --extent texas --centred` (cached SPC file) and `uv run python -m crc_lab.wind.indicative`.",
        "3. `just components` (= `uv run python -m crc_lab.impacts.composite`; seconds): writes `data/assets/composite/`, the data card, this report and its data file.",
        "",
    ]
    return "\n".join(w)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--report", type=Path, default=REPORT)
    a = p.parse_args(argv)
    d = json.loads(a.data.read_text())
    write_text_atomic(a.report, render(d, DATA))
    print(f"wrote {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
