# ruff: noqa: E501
"""Report 12: resilience measures for solar plants (Stage M), generated from ``docs/reports/12-measures.data.json``.

The data file is written by ``python -m crc_lab.impacts.measures`` (which also calls this module); every number in
the report is read from it. ``python -m crc_lab.impacts.report12`` re-renders the report alone.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

DATA = Path("docs/reports/12-measures.data.json")
REPORT = Path("docs/reports/12-measures.md")
HAZ_LABEL = {"hail": "hail", "wind": "thunderstorm wind [P]", "tornado": "tornado [P]"}
GLASS_LABEL = {
    "glass_glass_2.0": "2.0/2.0 glass-glass",
    "glass_backsheet_3.2": "3.2 mm glass-backsheet",
}
APPLIES_LABEL = {
    "all": "all plants",
    "trackers": "trackers",
    "glass_glass_2.0": "2.0/2.0 glass-glass plants",
    "trackers or glass_glass_2.0": "trackers or 2.0/2.0 glass-glass plants",
}


def money(x: float | None) -> str:
    if x is None:
        return "-"
    return f"{'−' if x < 0 else ''}${abs(x) / 1e6:,.1f} M"


def cents(x: float | None, d: int = 2) -> str:
    return "-" if x is None else f"{x:.{d}f}"


def pct(x: float | None, d: int = 1) -> str:
    return "-" if x is None else f"{100 * x:.{d}f}%"


def crange(r: list[float]) -> str:
    return f"{r[0]:.2f}" if abs(r[0] - r[1]) < 1e-12 else f"{r[0]:.2f}-{r[1]:.2f}"


def cost_cell(m: dict[str, Any]) -> str:
    if not m.get("costs"):
        return "none found"
    return "; ".join(f"{crange(c['c_per_w_ac'])} {c['tag'].split(',')[0]}" for c in m["costs"])


def render(d: dict[str, Any], data_path: Path) -> str:
    P = d["parameters"]
    B = d["base"]
    M = d["measures"]
    by = {m["id"]: m for m in M}
    lives = [str(x) for x in P["lives_years"]["value"]]
    main_life = str(P["lives_years"]["main"])
    r7 = f"{100 * P['rates']['main']['value']:g}pct"
    r3 = f"{100 * P['rates']['sensitivity']['value']:g}pct"
    lab7, lab3 = P["rates"]["main"]["label"], P["rates"]["sensitivity"]["label"]
    ilr = P["ilr"]["value"]
    W = d["what_moves"]
    sc = W["size_conversion"]
    lo, hi = (sc[k]["ratio_to_main"] for k in sc)
    combos = [m for m in M if m["kind"] == "combination"]
    hail_v1 = W["hail_v1_stage_r_eal_usd"]
    r10 = W["report10_cases"]
    r10_lo = min(c["change_from_v1_usd"] for c in r10.values())
    r10_hi = max(c["change_from_v1_usd"] for c in r10.values())
    negatives = [m for m in M if m["avoided_eal_usd"] < 0]
    some_negative = [m for m in M if m["plants_negative"] > 0]
    fm4 = P["fm4"]

    def be_c(m: dict[str, Any], rk: str = r7, life: str = main_life) -> str:
        return cents(m["break_even_c_per_w_ac"][rk][life])

    w: list[str] = []
    w += [
        "# Report 12: resilience measures for solar plants (Stage M)",
        "",
        f"Branch `hail/next` · **draft for review**, {d['built'][:10]} · **regional screening**. Every number is read from `{data_path}`, "
        "written by `python -m crc_lab.impacts.measures` from the Stage R band event sets (each measure a hail case of "
        "`pv_hail_v1_loss.CASES`, on the same events) inside the Stage CA composite (report 11), with the same wind and tornado draws as the base. "
        "Plan: `docs/plan-components-measures.md` (M; decisions M-a to M-f and CA-g agreed by Yuri on 2026-12-16). Parameters with tags and sources: "
        "`src/crc_lab/impacts/measures.json`. Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. "
        "Wind and tornado curves are placeholders [P]; the measures change hail only.",
        "",
        "## In short",
        "",
        f"- **Base**: v1 (hail first, NWS trigger, direction uniform) in the composite of the {B['plants']} plants ({money(B['value_usd'])}, "
        f"{B['capacity_ac_mw']:,.0f} MW AC): expected annual loss {money(B['eal_usd'])} ("
        + ", ".join(f"{HAZ_LABEL[h]} {money(v)}" for h, v in B["by_hazard"].items())
        + ").",
        *[
            f"- **{m['id']}**, {m['label'][0].lower() + m['label'][1:]}: avoided {money(m['avoided_eal_usd'])} a year ({pct(m['avoided_share_of_base'])} of the base); "
            f"break-even {be_c(m)} c/W AC at {lab7} over {main_life} years on the {m['plants_applicable']} plants it applies to"
            + (f"; sourced cost {cost_cell(m)} c/W AC" if m.get("costs") else "")
            + "."
            for m in M
            if m["kind"] == "single"
        ],
        "- **Combinations** (computed, not summed): "
        + "; ".join(
            f"{m['id']} {money(m['avoided_eal_usd'])} against {money(d['combinations'][m['id']]['sum_of_parts_avoided_eal_usd'])} for the sum of its parts"
            for m in combos
        )
        + ".",
        *(
            [
                "- **No negative avoided loss**: no measure and no plant has one on these events (decision M-c: it would be reported, not clipped)."
            ]
            if not negatives and not some_negative
            else []
        ),
        *(
            [
                "- **Negative avoided loss** (decision M-c, not clipped): "
                + "; ".join(f"{m['id']} {money(m['avoided_eal_usd'])}" for m in negatives)
                + "."
            ]
            if negatives
            else []
        ),
        *(
            [
                "- **Plants with a negative avoided loss**: "
                + "; ".join(
                    f"{m['id']} {m['plants_negative']} of {m['plants_applicable']}"
                    for m in some_negative
                )
                + "."
            ]
            if some_negative
            else []
        ),
        f"- **What moves the answer most** (§7): the radar-to-size conversion (report 8 §8) moves the hail loss by ×{lo:.2f} to ×{hi:.2f}; the largest single "
        f"measure avoids {money(max(m['avoided_eal_usd'] for m in M if m['kind'] == 'single'))} a year; report 10's v1 cases move the hail loss by {money(r10_lo)} to {money(r10_hi)}.",
        "- Break-even is the largest cost at which the present value of the avoided loss covers the cost; it is shown beside a sourced cost where one exists (M2, M4) "
        "and is not a recommendation.",
        "",
        "## 1. Measures",
        "",
        "| ID | Measure | What changes | Applies to | Tag | Cost found |",
        "| --- | --- | --- | --- | --- | --- |",
        *[
            f"| {m['id']} | {m['label']} | {m['what']} | {APPLIES_LABEL.get(m['applies'], m['applies'])} ({m['plants_applicable']}) | {m['tag']} | "
            + (
                "; ".join(f"{crange(c['c_per_w_dc'])} c/W {c['tag']}" for c in m["costs"])
                if m.get("costs")
                else "none: break-even only"
            )
            + " |"
            for m in M
        ],
        "",
        f"Base of every measure: v1's main case (stow chance {W['p_stow_main']['p_stow']:.3f} with NWS warnings); M5's base is the wind-first case, so its avoided loss is "
        "the value of keeping the hail-first rule. M3 with the vendor alert has a stow chance of "
        f"{W['p_stow']['vendor_alert']['p_stow']:.3f} [S] vendor; M3 at 0.95 is the plan's round number [P]. The combinations use M3 with the vendor alert. "
        "Fixed-tilt plants: M1, M2, M3 and M5 do not apply; the build checks that their hail years are identical in base and measure, so their avoided loss is exactly 0. "
        "M1's upper bound is report 10's case with every face turned fully away from the wind, fixed plants included (decision M-a).",
        "",
        "## 2. Study area: avoided loss and break-even cost",
        "",
        f"Present value of the avoided expected annual loss at {lab7} over {', '.join(lives)} years [P lives]; c/W AC over the AC capacity of the plants the measure applies to. "
        f"Annuity factors at {lab7}: "
        + ", ".join(f"{L} y {d['annuity_factors'][r7][L]:.3f}" for L in lives)
        + ".",
        "",
        "| ID | Base EAL | Avoided EAL | % of base | Avoided 1-in-100 (sum of plants) | Avoided lost revenue (separate) | Break-even "
        + " / ".join(f"{L} y" for L in lives)
        + " | c/W AC "
        + " / ".join(f"{L} y" for L in lives)
        + " | Sourced cost, c/W AC |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        *[
            f"| {m['id']} | {money(m['eal_base_usd'])} | {money(m['avoided_eal_usd'])} | {pct(m['avoided_share_of_base'])} | {money(m['avoided_loss_1_in_100_usd_sum'])} | "
            f"{money(m['avoided_lost_revenue_usd'])} | "
            + " / ".join(money(m["break_even_usd"][r7][L]) for L in lives)
            + " | "
            + " / ".join(cents(m["break_even_c_per_w_ac"][r7][L]) for L in lives)
            + f" | {cost_cell(m)} |"
            for m in M
        ],
        "",
        f"At {lab3}, a sensitivity only:",
        "",
        "| ID | Break-even "
        + " / ".join(f"{L} y" for L in lives)
        + " | c/W AC "
        + " / ".join(f"{L} y" for L in lives)
        + " |",
        "| --- | ---: | ---: |",
        *[
            f"| {m['id']} | "
            + " / ".join(money(m["break_even_usd"][r3][L]) for L in lives)
            + " | "
            + " / ".join(cents(m["break_even_c_per_w_ac"][r3][L]) for L in lives)
            + " |"
            for m in M
        ],
        "",
        f"**Costs** (decision M-f [D]: sourced ranges beside the break-even for M2 and M4 only). Each source's c/W is taken as DC [P] and converted to AC with "
        f"the ILR {ilr[0]:g} to {ilr[1]:g} [S] ({P['ilr']['source']}): c/W AC = c/W DC × ILR.",
        "",
        "| ID | Source | Tag | c/W as given (DC) | c/W AC | Break-even c/W AC at "
        + lab7
        + ", "
        + " / ".join(f"{L} y" for L in lives)
        + " |",
        "| --- | --- | --- | ---: | ---: | ---: |",
        *[
            f"| {m['id']} | {c['source']} | {c['tag']} | {crange(c['c_per_w_dc'])} | {crange(c['c_per_w_ac'])} | "
            + " / ".join(cents(m["break_even_c_per_w_ac"][r7][L]) for L in lives)
            + " |"
            for m in M
            if m.get("costs")
            for c in m["costs"]
        ],
        "",
        "M2 is new build only (decision M-b): no retrofit cost was found, so no retrofit case. **M4 is valued as if the plants had the glass now** (the same expected "
        "loss avoided every year); its benefit starts only at repowering, and its cost is the incremental cost of the thicker glass at that time, not a retrofit. "
        "M4 with 4.0 mm glass is a sensitivity (decision V-b): its energy factor is a placeholder [P].",
        "",
        "## 3. By band, mounting and glass class",
        "",
        "Avoided expected annual loss (and, in brackets, break-even c/W AC at "
        + lab7
        + f" over {main_life} years on the group's plants the measure applies to):",
        "",
    ]
    groups = (
        [("by_band", k, f"Band {k}") for k in M[0]["by_band"]]
        + [("by_mounting", k, k.capitalize()) for k in M[0]["by_mounting"]]
        + [("by_glass", k, GLASS_LABEL.get(k, k)) for k in M[0]["by_glass"]]
    )
    w += [
        "| ID | " + " | ".join(f"{lab} ({M[0][g][k]['plants']})" for g, k, lab in groups) + " |",
        "| --- |" + " ---: |" * len(groups),
        "| Base EAL | "
        + " | ".join(money(M[0][g][k]["eal_base_usd"]) for g, k, _ in groups)
        + " |",
        *[
            f"| {m['id']} | "
            + " | ".join(
                money(m[g][k]["avoided_eal_usd"])
                + (
                    f" ({cents(m[g][k]['break_even_c_per_w_ac'][r7][main_life])})"
                    if m[g][k]["plants_applicable"]
                    else ""
                )
                for g, k, _ in groups
            )
            + " |"
            for m in M
        ],
        "",
        "## 4. Combinations against the sum of the singles",
        "",
        "Each combination is its own case on the same events; effects do not add. They overlap where two measures stop the same stones (computed below the sum), "
        "and they can reinforce each other where one measure makes the other act more often (computed above the sum; for example a better stow face is worth more "
        "when the tracker reaches stow more often).",
        "",
        "| Combination | Computed avoided EAL | Sum of the parts | Computed ÷ sum | Break-even c/W AC, "
        + lab7
        + f", {main_life} y |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[
            f"| {k} | {money(c['computed_avoided_eal_usd'])} | {money(c['sum_of_parts_avoided_eal_usd'])} ({' + '.join(c['parts'])}) | "
            f"{(c['computed_avoided_eal_usd'] / c['sum_of_parts_avoided_eal_usd']) if c['sum_of_parts_avoided_eal_usd'] else float('nan'):.2f} | {be_c(by[k])} |"
            for k, c in d["combinations"].items()
        ],
        "",
        "## 5. Per-plant spread",
        "",
        f"Break-even c/W AC per plant at {lab7}, over the plants the measure applies to:",
        "",
        "| ID | Plants | With negative avoided loss | "
        + " | ".join(f"p10 / median / p90, {L} y" for L in lives)
        + " |",
        "| --- | ---: | ---: |" + " ---: |" * len(lives),
        *[
            f"| {m['id']} | {m['plants_applicable']} | {m['plants_negative']} | "
            + " | ".join(
                " / ".join(
                    cents(m["per_plant_break_even_c_per_w_ac"][r7][L][q])
                    for q in ("p10", "median", "p90")
                )
                for L in lives
            )
            + " |"
            for m in M
            if m["per_plant_break_even_c_per_w_ac"]
        ],
        "",
        "## 6. The ratio across simulated lives (FM4)",
        "",
        f"A life of {fm4['life_years']} years is drawn {fm4['draws']:,} times from the {d['synthetic_years']:,} simulated years (with replacement, equal mass; seed {fm4['seed']}); "
        f"the present value at {100 * fm4['rate']:g}% of the study area's avoided losses in the drawn years, divided by the break-even cost, is the ratio the measure would "
        "have returned at a cost equal to its break-even (mean 1). Its spread shows how much one plant owner's lifetime can differ from the expectation. "
        "Quantiles from crc-framework (`Distribution.empirical`).",
        "",
        "| ID | q05 | q25 | median | q75 | q95 | Share of lives below 1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[
            (
                f"| {m['id']} | "
                + " | ".join(
                    f"{m['fm4_ratio'][q]:.2f}" for q in ("q05", "q25", "q50", "q75", "q95")
                )
                + f" | {pct(m['fm4_ratio']['share_below_1'], 0)} |"
                if m["fm4_ratio"]
                else f"| {m['id']} | - | - | - | - | - | break-even not positive |"
            )
            for m in M
        ],
        "",
        "## 7. What moves the answer most",
        "",
        f"Hail loss of the base (v1, Stage R, plant cap): {money(hail_v1)} a year. Beside it, on the same scale:",
        "",
        "| What | Change in expected annual loss | Source |",
        "| --- | ---: | --- |",
        *[
            f"| Radar-to-size conversion: {k} (×{v['ratio_to_main']:.3f}) | {money(hail_v1 * (v['ratio_to_main'] - 1))} | report 8 §8 ratio on v0, applied to v1 [I] |"
            for k, v in sc.items()
        ],
        *[
            f"| Report 10 case: {k} | {money(c['change_from_v1_usd'])} | report 10 §5 (Stage R, hail only) |"
            for k, c in r10.items()
        ],
        *[
            f"| Measure {m['id']} ({m['label']}) | {money(-m['avoided_eal_usd'])} | composite, this report |"
            for m in M
        ],
        "",
        "The size conversion is the largest uncertainty by far: its range is wider than any measure's effect. A measure's avoided loss scales roughly with the hail "
        "loss it acts on, so if the conversion moved the hail loss, the avoided losses and break-even costs would move with it [I]; report 8's ratios are for v0 on the "
        "one-domain event set.",
        "",
        "## 8. Not valued",
        "",
        "| ID | Measure | Why not | Reference cost |",
        "| --- | --- | --- | --- |",
        *[
            f"| {x['id']} | {x['label']} | {x['reason']} | "
            + (
                f"{x['reference_cost']['c_per_w']:g} c/W DC new-build {x['reference_cost']['tag']} ({x['reference_cost']['source']})"
                if x.get("reference_cost")
                else "none found"
            )
            + " |"
            for x in d["not_valued"]
        ],
        "",
        "## 9. Limits",
        "",
        "- **Hail physics v1 [P] in parts** (report 10): the direction model, the inelastic correction's shape and the time needed to stow are placeholders. "
        "M1's rule (decision M-a) models a control rule that picks the sheltered face of a single-axis tracker; whether controllers can do so is not checked.",
        "- **A steeper stow need not help under v1** (plan M): the inelastic correction grows with the angle of incidence, and wind drives stones into a face turned toward it. "
        "Avoided losses are reported as computed, negative included (decision M-c).",
        "- **Wind and tornado [P]** enter only through the component cap (decision CA-g: each component capped at its value a year); base and measure use the same draws, "
        "so their wind and tornado parts cancel except where a year is capped.",
        "- **Break-even, not a verdict**: costs exist only for M2 (vendor, modelled, basis unstated; FM forum directional) and M4 (literature lead); both read as DC [P]. "
        "Project lives [P]; 3.1% is not a FEMA rate. Lost revenue is a separate line and is not in the break-even.",
        "- **M4 at repowering**: valued as if in place now; the timing of repowering and the glass then on the market are not modelled.",
        "- **1-in-100-year loss**: the 99% quantile of each plant's simulated years; the avoided value is a difference of quantiles, summed over plants.",
        "- Regional screening: the event sets and gust regions are regional; plant values are not engineering assessments.",
        "",
        "## 10. Rebuild",
        "",
        "1. `CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r` (computes every case of `pv_hail_v1_loss.CASES`, the measures included, and writes "
        "`data/assets/radar_r_north/plant_year_loss.parquet` and `v1_loss.json`; `--quick` skips the sensitivities of report 8 and so drops them from its data file).",
        "2. `just components` (Stage CA, report 11).",
        "3. `just measures` (= `uv run python -m crc_lab.impacts.measures`; about a minute): writes `data/assets/measures/`, the data card "
        "`docs/data-cards/measures/plant-measures.md`, this report and its data file.",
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
