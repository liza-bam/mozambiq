# ruff: noqa: E501
"""Report 10: hail damage v1 (``pv_plant_hail_v1``, Stage V) beside v0, from the Stage R band event sets.

Reads ``data/assets/radar_r_north/v1_loss.json`` (written by ``crc_lab.radar.stage_r`` with the v1 cases),
the parameter file ``pv_hail_v1.json`` and the curve module; writes ``docs/reports/10-hail-damage-v1.md``
and its data file. Every number is computed here or read from those files.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from crc_lab.impacts import hail_curves as hc
from crc_lab.impacts import pv_hail_v1 as v1
from crc_lab.impacts import pv_hail_v1_loss as L
from lab_common.io import write_json_atomic, write_text_atomic

SIZES = (30.0, 40.0, 45.0, 50.0, 60.0, 75.0, 90.0)
GLASSES = ("glass_glass_2_0", "glass_backsheet_3_2", "glass_glass_3_2_2_0", "glass_glass_4_0")
MPH = 0.44704
R6 = Path("docs/reports/8r6-myrorss-witt.data.json")
LABEL = {
    "glass_glass_2_0": "2.0/2.0 glass-glass",
    "glass_backsheet_3_2": "3.2 mm glass-backsheet",
    "glass_glass_3_2_2_0": "3.2/2.0 glass-glass",
    "glass_glass_4_0": "4.0 mm glass",
    "glass_glass_2.0": "2.0/2.0 glass-glass",
    "glass_backsheet_3.2": "3.2 mm glass-backsheet",
}


def label(k: str) -> str:
    return LABEL.get(k, k.replace("_", " "))


def curves(gusts: v1.Gusts) -> dict[str, Any]:
    d = np.array(SIZES)
    out: dict[str, Any] = {"sizes_mm": list(SIZES), "trackers": {}, "normal_incidence": {}}
    for glass in ("glass_glass_2.0", "glass_backsheet_3.2"):
        rows = {"v0": hc.pv_plant_hail(d, glass_class=glass)}
        for name, case, g in (
            ("v1", v1.Case(glass), gusts),
            ("v1 wind first", v1.Case(glass, rule="wind_first"), gusts),
            ("v1 elastic", v1.Case(glass, inelastic=False), gusts),
            ("v1 calm", v1.Case(glass), v1.Gusts.calm()),
        ):
            rows[name] = v1.damage_ratio(d, case, g)
        out["trackers"][glass] = {k: [round(float(x), 4) for x in v] for k, v in rows.items()}
    for glass in GLASSES:
        out["normal_incidence"][glass] = [
            round(float(x), 3) for x in v1.break_probability(d, glass)
        ]
    return out


def cross_checks(gusts: v1.Gusts) -> dict[str, Any]:
    """V6: checks, not fits."""
    out: dict[str, Any] = {}

    def stowed(d: float, tilt: float, u: float, glass: str, a: float | None = 0.69) -> float:
        cs = np.cos((np.arange(36) + 0.5) * 2 * np.pi / 36)
        return float(
            np.mean(
                [
                    v1.break_probability(
                        v1.effective_diameter(np.array([d]), tilt, u, c, inelastic=a), glass
                    )[0]
                    for c in cs
                ]
            )
        )

    fb_u = 51 * MPH
    out["fort_bend"] = {
        "what": "2.0/2.0 glass-glass stowed at 52°, hail 75-100 mm (VDE), storm gusts to 51 mph [S]; field: undamaged where stowed",
        "breakage_52deg_calm": {
            str(int(d)): round(stowed(d, 52.0, 0.0, "glass_glass_2_0"), 3) for d in (75.0, 100.0)
        },
        "breakage_52deg_51mph_random_direction": {
            str(int(d)): round(stowed(d, 52.0, fb_u, "glass_glass_2_0"), 3) for d in (75.0, 100.0)
        },
        "breakage_52deg_51mph_away_from_wind": {
            str(int(d)): round(
                float(
                    v1.break_probability(
                        v1.effective_diameter(np.array([d]), 52.0, fb_u, -1.0, inelastic=0.69),
                        "glass_glass_2_0",
                    )[0]
                ),
                3,
            )
            for d in (75.0, 100.0)
        },
    }
    out["north_carolina_2019"] = {
        "what": "30.4% broken glass at a mean back-calculated 44 mm, stow and glass unknown [S]",
        "flat_breakage_44mm": {
            g: round(
                float(
                    v1.break_probability(
                        v1.effective_diameter(np.array([44.0]), 0.0, 0.0, 0.0, inelastic=None), g
                    )[0]
                ),
                3,
            )
            for g in GLASSES
        },
    }
    ratios = {}
    for d in (50.0, 60.0, 75.0):
        s = stowed(d, 60.0, 0.0, "glass_glass_2_0")
        f = float(v1.break_probability(np.array([d]), "glass_glass_2_0")[0])
        ratios[str(int(d))] = round(s / f, 3) if f else None
    out["axis_stowed_over_failed"] = {
        "what": "AXIS gross claims, successful stow $150k/MW against $380k/MW with major tracker failure: 0.39 [S]; gross of PD, BI and DSU, an outcome check",
        "axis_ratio": round(150 / 380, 3),
        "v1_breakage_stowed_60_over_flat_2_0": ratios,
    }
    out["perry_60mm"] = {
        "what": "hail of 60 mm or more gives consistent damage to modern modules (Perry et al. 2025) [L]",
        "flat_breakage_60mm": {
            g: round(float(v1.break_probability(np.array([60.0]), g)[0]), 3) for g in GLASSES
        },
    }
    return out


def r6_summary() -> dict[str, Any] | None:
    if not R6.exists():
        return None
    r = json.loads(R6.read_text())
    f = r["fits"]["floor19_nb0"]
    return {
        "n_days": f["n_days"],
        "n_cells": f["n_cells"],
        "bracket": [f["fits"]["ols"]["ci95"][0], f["fits"]["reverse"]["ci95"][1]],
        "generated_utc": r["generated_utc"],
    }


def money(x: float) -> str:
    return f"${x / 1e6:,.1f} M"


def render(d: dict[str, Any], data_path: Path) -> str:
    L_ = d["loss"]
    v0 = L_["v0"]
    # Stage M's cases (report 12) are computed by Stage R beside these and left out here
    cases = {k: c for k, c in L_["cases"].items() if not L.is_measure(k)}
    main = cases["v1"]
    P = L_["inputs"]["p_stow_main"]
    g = L_["inputs"]["gust_given_hail_mrms"]
    w: list[str] = []
    w += [
        "# Report 10: hail damage v1 for the solar plants (Stage V)",
        "",
        f"Branch `hail/next` · draft for review, {d['built'][:10]}. Every number is read from `{data_path}`, written by "
        "`python -m crc_lab.impacts.report10` from the Stage R band event sets of the study area "
        f"({L_['area']}; `CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r`, which computes v0 and every v1 case on the same events) "
        "and the curve's parameter file `src/crc_lab/impacts/pv_hail_v1.json`, where each value carries its tag and source. "
        "Tags: [S] sourced, [L] literature review, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision.",
        "",
        "## In short",
        "",
        f"- **Loss.** For the {L_['plants']} plants ({money(L_['portfolio_value_usd'])}), the expected annual loss on the radar event set "
        f"(bands of longitude, as report 8) is {money(main['eal_usd'])} with v1 against {money(v0['eal_usd'])} with v0 "
        f"({main['eal_usd'] / v0['eal_usd']:.2f}×).",
        f"- **Wind first** (the tracker leaves hail stow at a 37.3 mph gust): {money(cases['v1, wind first (trigger 37.3 mph)']['eal_usd'])} "
        f"({cases['v1, wind first (trigger 37.3 mph)']['eal_usd'] / main['eal_usd']:.2f}× v1, hail first).",
        f"- **Stow chance** (V4, NWS warnings as the trigger [P]): {P['alert']:.3f} (alert) × {P['lead']:.3f} (lead time covers "
        f"{v1.load()['p_stow']['time_needed_min']['value']:g} min) × {P['actuation']:.2f} (actuation) = {P['p_stow']:.3f}; v0 used 0.8 [P].",
        f"- **Range over the v1 cases**: {money(min(c['eal_usd'] for c in cases.values()))} to {money(max(c['eal_usd'] for c in cases.values()))} (§5). "
        "The radar-to-size conversion (report 8 §8: ×0.3 to ×3.9) stays the larger uncertainty.",
        f"- **Stow direction** matters most among the cases: with every stow face turned away from the wind (VDE's advice) the loss is "
        f"{money(cases['v1, stow faces away from the wind']['eal_usd'])} ({cases['v1, stow faces away from the wind']['eal_usd'] / v0['eal_usd']:.2f}× v0); "
        "it is also the only case that matches the undamaged stowed arrays at Fort Bend (§6).",
        "- What drives the change: wind drift raises the impact on faces turned toward the wind and lowers it on the others; the "
        "inelastic correction raises angled impacts; the stow chance moves with the alert trigger. Details §1-§5; checks §6.",
        "",
        "## 1. What v1 changes",
        "",
        "| Part | v0 | v1 | Tag |",
        "| --- | --- | --- | --- |",
        "| Glass classes | 2.0/2.0 glass-glass, 3.2 mm glass-backsheet (Kiwa PVEL) | + 3.2/2.0 glass-glass (1.7× the energy of 3.2 backsheet), 4.0 mm (3× [P]) | [S], [S] prelim., [P] |",
        "| Impact | elastic, normal energy ∝ cos² of the stow tilt | normal speed with wind drift: v_n = v_t cos θ + u sin θ cos φ; energy (v_n/v_t)²; momentum as a sensitivity | [I] |",
        "| Inelastic correction | none | × (1 + 0.69 s(ψ)), s = 1 at 75° | [S] at 75°, shape [P] |",
        "| Wind | none | gust given hail from report 9 (MRMS era), direction to the stow face uniform | [D] J-b, [P] |",
        f"| Stow chance | 0.8 [P] | POD × P(lead ≥ time needed) × actuation = {P['p_stow']:.3f} | [S] vendor, [P] |",
        "| Stow rule | hail first implied | hail first (main) and wind first as cases | [D] J-c |",
        "",
        f"Gust given hail (MRMS era, {g['events']:,} joint events): {100 * g['share_below_floor']:.1f}% below the 25-kt floor (taken as uniform from 0 to {g['floor_ms']:g} m/s [P]); "
        "peaks " + ", ".join(f"{k} {v:g}" for k, v in g["peak_quantiles_ms"].items()) + " m/s.",
        "",
        "## 2. The curve",
        "",
        "Damage ratio of plant value for a tracker (module share 0.4 [P]), by observed hail size:",
        "",
    ]
    C = d["curves"]
    for glass, rows in C["trackers"].items():
        w += [
            f"**{label(glass)}**",
            "",
            "| Case | " + " | ".join(f"{s:g} mm" for s in C["sizes_mm"]) + " |",
            "| --- " * (len(C["sizes_mm"]) + 1) + "|",
        ]
        w += [f"| {k} | " + " | ".join(f"{x:.3f}" for x in v) + " |" for k, v in rows.items()]
        w.append("")
    w += [
        "Breakage at normal incidence by glass class (the lab base of each class):",
        "",
        "| Glass | " + " | ".join(f"{s:g} mm" for s in C["sizes_mm"]) + " |",
        "| --- " * (len(C["sizes_mm"]) + 1) + "|",
        *[
            f"| {label(k)} | " + " | ".join(f"{100 * x:.0f}%" for x in v) + " |"
            for k, v in C["normal_incidence"].items()
        ],
        "",
        "## 3. Stow chance by trigger",
        "",
        "| Trigger | Alert (POD) | Lead ≥ time needed | Actuation | p_stow |",
        "| --- | ---: | ---: | ---: | ---: |",
        *[
            f"| {t.replace('_', ' ')} | {p['alert']:.3f} | {p['lead']:.3f} | {p['actuation']:.2f} | {p['p_stow']:.3f} |"
            for t, p in L_["inputs"]["p_stow"].items()
        ],
        "",
        "POD and lead-time shares: Xweather's validation table of 9 Nov 2026 (3,659 SPC severe-hail reports, Jan-Jun 2026, 30-mile buffer) [S] vendor; "
        "time needed and actuation [P] (pv_hail_v1.json).",
        "",
        "## 4. Loss: v0 and v1 on the same events",
        "",
        "| | v0 | v1 | v1 ÷ v0 |",
        "| --- | ---: | ---: | ---: |",
        f"| All {L_['plants']} plants, expected annual loss | {money(v0['eal_usd'])} | {money(main['eal_usd'])} | {main['eal_usd'] / v0['eal_usd']:.2f} |",
        f"| Sum of plants' 1-in-100-year loss | {money(v0['loss_1_in_100_usd_sum'])} | {money(main['loss_1_in_100_usd_sum'])} | {main['loss_1_in_100_usd_sum'] / v0['loss_1_in_100_usd_sum']:.2f} |",
        *[
            f"| Band {b} | {money(v0['by_band'][b])} | {money(main['by_band'][b])} | {main['by_band'][b] / v0['by_band'][b]:.2f} |"
            for b in v0["by_band"]
        ],
        *[
            f"| {label(k)} ({L_['plants_by_glass'].get(k, 0)} plants) | {money(v0['by_glass'][k])} | {money(main['by_glass'][k])} | {main['by_glass'][k] / v0['by_glass'][k]:.2f} |"
            for k in v0["by_glass"]
        ],
        *[
            f"| {k} ({L_['plants_by_mounting'].get(k, 0)} plants) | {money(v0['by_mounting'][k])} | {money(main['by_mounting'][k])} | {main['by_mounting'][k] / v0['by_mounting'][k]:.2f} |"
            for k in v0["by_mounting"]
        ],
        "",
        "## 5. v1 cases",
        "",
        "| Case | Expected annual loss | ÷ v1 | ÷ v0 |",
        "| --- | ---: | ---: | ---: |",
        *[
            f"| {k} | {money(c['eal_usd'])} | {c['eal_usd'] / main['eal_usd']:.2f} | {c['eal_usd'] / v0['eal_usd']:.2f} |"
            for k, c in cases.items()
        ],
        "",
        "## 6. Cross-checks (V6), not fits",
        "",
    ]
    X = d["cross_checks"]
    fb = X["fort_bend"]
    w += [
        f"- **Fort Bend** ({fb['what']}): v1 breakage of 2.0/2.0 at 52°, no wind (inelastic correction on): 75 mm {100 * fb['breakage_52deg_calm']['75']:.0f}%, 100 mm {100 * fb['breakage_52deg_calm']['100']:.0f}%; "
        f"with 51 mph, direction uniform: {100 * fb['breakage_52deg_51mph_random_direction']['75']:.0f}% and {100 * fb['breakage_52deg_51mph_random_direction']['100']:.0f}%; "
        f"facing away from the wind: {100 * fb['breakage_52deg_51mph_away_from_wind']['75']:.0f}% and {100 * fb['breakage_52deg_51mph_away_from_wind']['100']:.0f}%. "
        "The field saw no breakage where stowed. v1 matches that only with the face turned away from the wind, as VDE recommends [S]; "
        "with no wind or an unknown direction it expects heavy breakage, so either the arrays faced away from the wind, or the reported sizes "
        "overstate what fell on them, or the lab tables are pessimistic for stowed glass [I]. The stow direction at Fort Bend is not known [S].",
        f"- **North Carolina 2019** ({X['north_carolina_2019']['what']}): v1 flat breakage at 44 mm: "
        + ", ".join(
            f"{label(k)} {100 * v:.0f}%"
            for k, v in X["north_carolina_2019"]["flat_breakage_44mm"].items()
        )
        + ". The field value lies inside the classes' range [I].",
        f"- **AXIS claims** ({X['axis_stowed_over_failed']['what']}): v1 breakage stowed at 60° over flat, 2.0/2.0, no wind (inelastic correction on): "
        + ", ".join(
            f"{k} mm {v}"
            for k, v in X["axis_stowed_over_failed"]["v1_breakage_stowed_60_over_flat_2_0"].items()
        )
        + f", against {X['axis_stowed_over_failed']['axis_ratio']} in claims (gross, with BI and DSU; not like for like) [I].",
        f"- **Perry et al. 2025** ({X['perry_60mm']['what']}): v1 flat breakage at 60 mm: "
        + ", ".join(
            f"{label(k)} {100 * v:.0f}%" for k, v in X["perry_60mm"]["flat_breakage_60mm"].items()
        )
        + ".",
        "",
        "## 7. R6 (MYRORSS MESH and Witt)",
        "",
        *(
            [
                f"Tested on {d['r6']['n_days']} days of 2010-2011 held by MYRORSS and GridRad-Severe ({d['r6']['n_cells']:,} cells): the exponent of MYRORSS MESH "
                f"on GridRad's SHI lies between {d['r6']['bracket'][0]:.3f} (OLS, lower bound) and {d['r6']['bracket'][1]:.3f} (reverse regression, upper bound); "
                "Witt's formula gives 0.5, MESH75 0.206. The report proposes to keep the era map and record R6 as tested "
                "(`docs/reports/8r6-myrorss-witt.md`, `python -m crc_lab.radar.r6_witt`; drafted by a subagent; its cache check reproduces GridRad's own MESH75 coefficients, 15.096 SHI^0.206)."
            ]
            if d.get("r6")
            else ["Not run: `python -m crc_lab.radar.r6_witt`."]
        ),
        "",
        "## 8. Limits",
        "",
        "- Lab tables (Kiwa PVEL) stay the base; no field-over-lab factor exists for the same glass and size [S], so v1 is not scaled to the field.",
        "- The inelastic correction comes from a lab sensor at 75°, read as ×1.69; its shape at other angles is [P]. The other reading is a case (§5).",
        "- The gust is the station's (3-s, 10 m), taken as the stones' drift; the drift factor and the uniform direction are [P].",
        "- The curve is an expectation over gust, direction and stow outcome at each size: the event set's year-to-year spread does not include the spread of these draws [P].",
        "- Stow chance: vendor validation figures, the lead-time shares read as shares of detected reports [I], time needed and actuation [P].",
        "- Regional screening: the event set is regional; plant values are not engineering assessments.",
        "",
        "## 9. Decisions (Yuri, 2026-12-15)",
        "",
        "- V-a, agreed: v1 (hail first, NWS trigger) is the main hail curve for the study area; v0 stays as the comparison.",
        "- V-b, agreed: the 4.0 mm energy factor (3, range 2-5) stays a placeholder until a ratio is published; no plant is assigned 4.0 mm by the vintage rule.",
        '- V-c, agreed: the direction stays uniform in the main case; "stow faces away from the wind" is a case here (§5) and becomes a measure in M '
        "(a control rule, no hardware cost).",
        "- R6, agreed: the era map stays as it is; R6 is recorded as tested (§7).",
        "",
        "## 10. Rebuild",
        "",
        "`just joint` (gust given hail), then `CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r` (writes `v1_loss.json`), then "
        "`python -m crc_lab.impacts.report10`.",
        "",
    ]
    return "\n".join(w)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--loss", type=Path, default=Path("data/assets/radar_r_north/v1_loss.json"))
    p.add_argument("--report", type=Path, default=Path("docs/reports/10-hail-damage-v1.md"))
    a = p.parse_args(argv)
    loss = json.loads(a.loss.read_text())
    gusts = L.gust_samples(Path("."))["mrms"]
    d = {
        "built": loss["built"],
        "loss": loss,
        "curves": curves(gusts),
        "cross_checks": cross_checks(gusts),
        "parameters": v1.load(),
        "r6": r6_summary(),
    }
    data_path = a.report.with_suffix(".data.json")
    write_json_atomic(data_path, d, indent=1, default=str)
    write_text_atomic(a.report, render(d, data_path))
    print(f"wrote {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
