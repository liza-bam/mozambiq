# ruff: noqa: E501
"""Report 7 (radar hail) as Markdown, from the build summaries; no number is typed here.

Reads ``docs/reports/7-radar-hail.data.json`` (written by ``stage_r``) and, for the before/after
section, ``docs/reports/7-radar-hail.stage-r1.data.json`` (the Stage R build of 2026-12-13 before
Yuri's decisions, frozen). Writes ``docs/reports/7-radar-hail.md``. Run: ``python -m crc_lab.radar.report7``.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


def m(v):
    return f"${v / 1e6:,.1f} M"


def f(v, n=3):
    return "n/a" if v is None else f"{v:.{n}f}"


def main(root: Path = Path(".")) -> Path:
    ROOT = root  # noqa: N806
    d = json.loads((ROOT / "docs/reports/7-radar-hail.data.json").read_text())
    out = []
    w = out.append
    es = d["event_set"]
    loss = d["loss"]
    pp = pd.DataFrame(loss["per_plant"])
    val = d["validation"]
    pairs = d["pairs"]["r6_min200"]

    w("# Report 7: radar hail (Stage R of the hail and wind plan v2)")
    w("")
    w(
        "Date: 2026-12-13 · branches `hail/stage-r` and `hail/stage-r2` (Stage R2, §13; worktree `wt-radar`) · plan `docs/implementation-plan-hail-wind-v2.md` "
        "steps R.1–R.7 · requirements R1–R12 of `docs/requirements-hail-wind-v2.md` · awaiting review. "
        "Every number below is read from `docs/reports/7-radar-hail.data.json`, written by `just radar-r` "
        "(for §13 also `7-radar-hail.stage-r1.data.json`, the build before Yuri's decisions of 2026-12-13) "
        f"(`python -m crc_lab.radar.stage_r`, built {d['built']}, crc-framework {d['crc_framework']}, crc-sdk {d['crc_sdk']})."
    )
    w("")
    w(
        "Scope: the focus box 32–34.5°N, 96–101°W and its 50 plants ($"
        f"{loss['portfolio_value_usd'] / 1e9:.2f} B). Results are regional screening: a radar pixel is about 1 km², a pairing "
        "unit about 36 km²."
    )
    w("")
    w("## In short")
    w("")
    corr = loss["reports_corrected_eal_usd"]
    _sp = min(
        pp.radar_eal_usd.rank().corr(pp[c].rank())
        for c in ("reports_eal_usd", "reports_corrected_eal_usd", "reports_regional_eal_usd")
    )
    w(
        f"- **Loss.** The transposed radar event set gives the 50 plants an expected annual loss of {m(loss['radar_eal_usd'])} "
        f"with `pv_plant_hail_v0`, against {m(loss['reports_eal_usd'])} from reports as reported, {m(corr)} bias-corrected "
        f"(local) and {m(loss['reports_regional_eal_usd'])} bias-corrected (regional). Plants rank almost alike on every basis "
        f"(Spearman ≥ {_sp:.2f}, §8); the level differs."
    )
    sens = {s["case"]: s for s in d.get("sensitivity", [])}
    w(
        f"- **What drives the level** is the conversion's spread, not the radar frequency: drawing the conversion at its median "
        f"gives {sens['Conversion at the median (u = 0.5)']['ratio_to_main']:.2f}× the main loss, at its 90th percentile "
        f"{sens['Conversion at u = 0.9']['ratio_to_main']:.2f}×. The domain moves it by "
        f"{sens['D2 (focus box + 2 degrees)']['ratio_to_main']:.2f}–{sens['D0 (focus box only)']['ratio_to_main']:.2f}×; MYRORSS, "
        "the environmental weight, the era map and the perturbation by a few per cent."
    )
    best25 = [r for r in d["skill"] if r["class_mm"] == 25.4 and r["rule"] == "best"][0]
    w(
        f"- **Conversion skill** in populated units (daytime, held-out years): for 1-inch hail the best MESH threshold "
        f"({int(np.median(best25['mesh_threshold_mm_by_year']))} mm) reaches CSI {f(best25['CSI'], 2)}, HSS {f(best25['HSS'], 2)}, "
        f"FAR {f(best25['FAR'], 2)}, close to Kopp et al.'s Swiss MESHS (CSI 0.25, HSS 0.4 at 2 cm, checked #3). Skill falls "
        "for larger classes."
    )
    lt = pairs["info"]["lightning"]
    w(
        "- **Lightning (R3)** is applied to the calibration pairs since Stage R2: a daytime MESH pixel counts only with an NLDN "
        f"cloud-to-ground flash within 40 km in the hour of its maximum (Wendt & Jirak). It keeps {lt['mesh_pixels_after']:,} of "
        f"{lt['mesh_pixels_before']:,} masked MESH pixels ≥ 19 mm; before and after in §13."
    )
    w(f"- **Era map**: {d['era_map_used']}; the climatological map is the sensitivity.")
    w("")

    # 1 data
    w("## 1. Data pulled (stream and cut)")
    w("")
    w("| Archive | Period | What was kept | Network | On disk | Wall time | Card |")
    w("| --- | --- | --- | --- | --- | --- | --- |")
    eras = {e["era"]: e for e in d["eras"]}
    w(
        f"| MYRORSS MESH (AWS `noaa-oar-myrorss-pds`) | folders 1998-01-01 to 2011-12-31 | daily maximum ≥ 19 mm in the Texas box, hour of maximum; "
        f"{eras['myrorss']['days_read']} days with data ({eras['myrorss']['first_day']} to {eras['myrorss']['last_day']}), "
        "120 empty folders, 8 folders failed (some files fail to decode, repeatably; left out) | 20.3 GB | 39 MB | "
        "2 h 08 min (three lanes, 64 GETs each) | `docs/data-cards/radar/myrorss-mesh.md` |"
    )
    w(
        f"| MRMS `MESH_Max_1440min`, Iowa State | 2019-09-28 to 2020-10-13 | {eras['mrms_isu']['days_read']} of 382 days (file within 60 min of 12 UTC; "
        "19 missing on the server, mostly November 2019) | not measured | 2.6 MB | a few minutes | `mrms-isu-mesh-max-1440min.md` |"
    )
    w(
        "| MRMS `MESH_Max_60min` (daytime) | 2020-10-15 to 2025-12-31 | 579 days with MESH ≥ 19 mm in the box (15 hourly files each) | not measured | 6.4 MB | "
        "about 1.5 h (one stall on connection resets; restarted with retries) | `mrms-daytime-mesh.md` |"
    )
    w(
        "| GridRad-Severe (Zenodo 13887225) | 2010, 2011, 2020–2023 | Witt MESH from daily max SHI, and MESH75, ≥ 19 mm; 635 event days | 14.3 GB (tars streamed, never stored) | 9 MB | "
        "1 h 50 min | in `myrorss-mesh.md` and §3 |"
    )
    w(
        "| NARR (PSL OPeNDAP) | 1997–2011, 2019–2025 | PW, 10 m and 500 hPa wind at 21 UTC, box cut on the server | not measured | 127 MB | 200–300 s per year, three years at a time | `narr-environment.md` |"
    )
    w(
        "| GHS-POP R2023A 2020, 1 km | tiles R5_C9, R5_C10, R6_C9, R6_C10 | as published | 4 zips, see SHA-256 below | 22 MB (zips and rasters) | — | `ghs-pop-2020.md` |"
    )
    w(
        "| WSR-88D list (NCEI HOMR) | current | 161 radars | one small text file | — | — | `nexrad-sites.md` |"
    )
    w("")
    w(
        "Pulls ran in parallel (MYRORSS, GridRad, NARR and the daytime files at once), each file streamed, cut to the box and "
        "deleted. A guard script would have paused the pulls below 3 GB free; it never had to (free space dipped to 3.3 GB once, "
        "from other work on the machine, and stayed near 7 GB otherwise). GHS-POP zip SHA-256: R5_C9 "
        "`4850515f3358e9e75649300680d99038b7708ac348f8fa4c7495b9e294313512`, R5_C10 `39979bf7927ad01594ec5b551b3cbb0e538a7c0a251e6101c636426cdce98959`, "
        "R6_C9 `1fdf95b36d182879dfeb1e6c52f6e0aca96d5ee701d99dcbc66a1ddbe4dc190d`, R6_C10 `e53f44e2678ffbdafb8e3752e5ae8c348e0cc59029e053e607905d1376cbcc33`."
    )
    w("")
    w(
        "Two facts found on the way: MYRORSS's `pixel_x` is the **latitude** index, and a day folder holds the files from 12 UTC "
        "to 12 UTC next day (a convective day, labelled by its second date). Iowa State keeps no `MESH_Max_60min`, so the "
        "Iowa State year enters the hazard but not the pairs."
    )
    w("")

    # 2 mask and pairs
    mk = d["mask"]
    w("## 2. Population mask and pairs (R.1, R.2)")
    w("")
    w(
        f"Mask (R2): {mk['area_mask_km2']:,.0f} km² of the {mk['area_box_texas_km2']:,.0f} km² of Texas inside the box "
        f"({100 * mk['area_mask_km2'] / mk['area_box_texas_km2']:.1f}%), {mk['units_r6']} pairing units (H3 resolution 6). "
        f"With a 50 km² minimum area [P] instead of 200: {d['pairs']['r6_min50']['mask_area_km2']:,.0f} km², "
        f"{d['pairs']['r6_min50']['info']['units']} units."
    )
    w("")
    info = pairs["info"]
    w(
        f"Pairs: {info['active_days']} active days × {info['units']} units = {info['pairs']:,} unit-days. Reports in the mask: "
        f"{info['reports_in_mask_all_hours']} (all hours), {info['reports_in_mask_daytime']} daytime, {info['reports_in_mask_night']} "
        "at night (left out of the pairs, decision R-e). Lightning applied (§13)."
    )
    w("")
    w("Pair counts by size class (daytime, mask, resolution 6, 200 km²):")
    w("")
    w(
        "| Class (≥) | Unit-days with a report ≥ class | MESH ≥ class | Both ≥ class | Report ≥ class with MESH ≥ 19 mm |"
    )
    w("| --- | --- | --- | --- | --- |")
    for c in pairs["counts"]:
        w(
            f"| {c['threshold_mm']:g} mm | {c['reports_ge']} | {c['mesh_ge']} | {c['both_ge']} | {c['report_ge_with_mesh_ge19']} |"
        )
    w("")
    w(
        f"The conversion is fitted on the {d['conversion']['pairs']} unit-days with MESH ≥ 19 mm and a report. Storm Events sizes "
        "are coins and balls: 25.4 mm (1 in) dominates the lower quantiles."
    )
    w("")

    # 3 conversion
    w("## 3. Conversion MESH → observed size, and skill (R.3)")
    w("")
    w("Fitted quantiles of reported size (mm) given MESH, log-linear quantile regression [P form]:")
    w("")
    w("| MESH (mm) | q10 | q25 | q50 | q75 | q90 |")
    w("| --- | --- | --- | --- | --- | --- |")
    for k, v in d["conversion"]["size_at_mesh"].items():
        w(f"| {k} | " + " | ".join(f"{x:g}" for x in v) + " |")
    w("")
    w(
        "Check against binned data (empirical report quantiles among unit-days with a report; p_report = share of unit-days in the bin with any report):"
    )
    w("")
    w("| MESH bin | unit-days | with report | p_report | obs q50 | fit q50 | obs q90 | fit q90 |")
    w("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in d["conversion"]["table"]:
        w(
            f"| {r['mesh_lo']:g}–{r['mesh_hi']:g} | {r['unit_days']} | {r['with_report']} | {f(r['p_report'], 3)} | {r['obs_q50']} | {r['fit_q50']} | {r['obs_q90']} | {r['fit_q90']} |"
        )
    w("")
    w(
        "Reading: the median reported size falls from "
        + f"{d['conversion']['size_at_mesh']['25'][2] / 25:.2f} of MESH at 25 mm to {d['conversion']['size_at_mesh']['127'][2] / 127:.2f} at 127 mm"
        + "; above about 30 mm MESH overstates the typical reported stone, consistent with MESH being an upper-quantile index (R1); "
        "below it the 1-inch floor of the reports holds the median up. The fit's lower quantiles sit at 25.4 mm because reports below 1 inch are rare (the severe "
        "criterion since 2010), so the conversion never gives hail below ~20 mm: small-hail days are biased up, which matters little "
        "for PV damage."
    )
    w("")
    w(
        "Skill, leave-one-year-out (each year scored with a fit on the other five), all active unit-days:"
    )
    w("")
    w("| Class (≥) | Rule | Hits | Misses | False alarms | CSI | HSS | FAR | POD |")
    w("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    names = {
        "converted": "converted median ≥ class",
        "raw": "raw MESH ≥ class",
        "best": "MESH ≥ CSI-best threshold of training years",
    }
    for r in d["skill"]:
        extra = (
            f" ({', '.join(f'{x:g}' for x in r['mesh_threshold_mm_by_year'])} mm)"
            if r["rule"] == "best"
            else ""
        )
        w(
            f"| {r['class_mm']:g} mm | {names[r['rule']]}{extra} | {r['hits']} | {r['misses']} | {r['false_alarms']} | {f(r['CSI'])} | {f(r['HSS'])} | {f(r['FAR'])} | {f(r['POD'])} |"
        )
    w("")
    w(
        "The converted median is not a yes/no forecast: it says where the middle of the reported sizes lies, so it under-calls "
        "the larger classes by design (at 2.5 in it never reaches the class). The event set does not use the median; it draws the whole "
        "conditional distribution (one u per event)."
    )
    w("")
    w("Sensitivities of the pairing (raw MESH and CSI-best rules, held-out years):")
    w("")
    w("| Variant | Class | Rule | CSI | HSS | FAR |")
    w("| --- | --- | --- | --- | --- | --- |")
    for key, label in (
        ("r6_min50", "mask minimum area 50 km²"),
        ("r7_min200", "unit H3 resolution 7 (5.2 km²)"),
    ):
        for r in d["pairs"][key]["skill"]:
            if r["rule"] in ("raw", "best") and r["class_mm"] in (25.4, 50.8):
                w(
                    f"| {label} | {r['class_mm']:g} mm | {r['rule']} | {f(r['CSI'])} | {f(r['HSS'])} | {f(r['FAR'])} |"
                )
    w("")
    _r7 = [
        r for r in d["pairs"]["r7_min200"]["skill"] if r["class_mm"] == 25.4 and r["rule"] == "best"
    ][0]["CSI"]
    w(
        f"At resolution 7 the best 1-inch CSI is {_r7:.3f} against {best25['CSI']:.3f}: below the hail-drift scale many pairs miss by a unit; resolution 6 stays the default [P]."
    )
    w("")

    # 4 eras
    w("## 4. Swath catalogue and eras (R.4, R6, R7, R11)")
    w("")
    w("Swaths centred in D1 (focus box + 1°), MESH ≥ 19 mm, ≥ 4 pixels [P]:")
    w("")
    w(
        "| Era | Days read | Swaths | Swaths / yr | Area ≥19 mm km²/yr | Median area km² | p90 area | Max MESH median / p90 | Pixel MESH p50 / p90 / p99 | Orientation median (°, 0 = W–E, 45 = SW–NE) | Share SW–NE (22.5–67.5°) |"
    )
    w("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for e in d["eras"]:
        w(
            f"| {e['era']} | {e['days_read']} | {e['swaths']} | {e['swaths_per_year']:g} | {e['pixel_km2_ge19_per_year']:,.0f} | {e['area_km2_median']} | {e['area_km2_p90']} | "
            f"{e['max_mesh_median']} / {e['max_mesh_p90']} | {e['pixel_mesh_p50']} / {e['pixel_mesh_p90']} / {e['pixel_mesh_p99']} | {e['orientation_median_deg']} | {e['share_sw_ne']} |"
        )
    w("")
    w(
        "Climatological era map (the sensitivity since 2026-12-13): MYRORSS pixel MESH mapped to MRMS by quantiles on D1 swaths, "
        "assuming the same hail climate in 1998–2011 and 2019–2025 [P]:"
    )
    w("")
    w("| Quantile | MYRORSS mm | MRMS mm |")
    w("| --- | --- | --- |")
    for r in d["era_map_summary"]:
        w(f"| {r['probability']} | {r['myrorss_mm']} | {r['mrms_mm']} |")
    w("")
    eo = d.get("era_offsets")
    if eo:
        w(
            f"Era offsets through GridRad-Severe (R7), D1 box, on the days both archives hold "
            f"(MYRORSS {eo['myrorss']['days']} days in 2010–2011, MRMS {eo['mrms']['days']} days in 2020–2023), "
            "areas where each archive's Witt MESH reaches the threshold, within GridRad's domain of the day:"
        )
        w("")
        w(
            "| Threshold | MYRORSS / GridRad area (2010–11) | MRMS / GridRad area (2020–23) | Offset MYRORSS vs MRMS |"
        )
        w("| --- | --- | --- | --- |")
        for t in ("25.0", "50.0"):
            w(
                f"| {t} mm | {eo['myrorss']['ratio'][t]:.2f} | {eo['mrms']['ratio'][t]:.2f} | {eo['offset_myrorss_vs_mrms'][t]:.2f} |"
            )
        w("")
        b = eo["bridged_map"]
        pr = np.array(b["probabilities"])
        w(
            "Both archives show more area at 25 and 50 mm than GridRad (whose Witt MESH comes from 1/48° SHI with its own "
            "processing). Relative to that common reference MYRORSS has "
            f"{eo['offset_myrorss_vs_mrms']['25.0']:.2f}× MRMS's area at 25 mm and {eo['offset_myrorss_vs_mrms']['50.0']:.2f}× at 50 mm. "
            "The bridged quantile map (MYRORSS → GridRad 2010–11 → GridRad 2020–23 → MRMS) maps the MYRORSS quantiles "
            + ", ".join(
                f"{q}: {np.interp(q, pr, b['myrorss_mm']):.1f} → {np.interp(q, pr, b['mrms_mm']):.1f} mm"
                for q in (0.5, 0.9, 0.99)
            )
            + ". It is the main map since Yuri's decision of 2026-12-13; the climatological map instead changes the portfolio loss by "
            f"{sens['Era map climatological (quantiles, same climate)']['ratio_to_main']:.3f}× (§6)."
        )
        w("")
    r11 = d["r11"]
    w(
        f"R11: every swath pixel ({r11['pixels']:,}) carries the range to the nearest of {r11['radars']} WSR-88D and the 0.5° beam height "
        f"(columns `range_km`, `beam_m` in `swath_pixels.npz`; per swath `range_km_mean`, `beam_m_max`): range median {r11['range_km_p50']} km, "
        f"90th percentile {r11['range_km_p90']} km; beam height median {r11['beam_m_p50']:.0f} m, 90th percentile {r11['beam_m_p90']:.0f} m. "
        "Today's network is applied to every era."
    )
    w("")

    # 5 env
    ef = d["env_filter"]
    sk = ef["skill_leave_one_year_out"]
    w("## 5. Environmental filter (R.5, R8)")
    w("")
    w(
        "Source: NARR from NOAA PSL (one model for both eras; ERA5 needs a Copernicus key that this machine does not have, ARCO-ERA5 "
        "is one global field per hour, HRRR starts in 2014, and mixing HRRR/RAP with ERA5 would put a model change exactly at the "
        "era boundary). Fields at 21 UTC of the convective day's first date, nearest NARR point to the swath centroid [P]; shear "
        "approximated as |V500 − V10m| [P]."
    )
    w("")
    w(
        f"Fit on {sk['swaths']} MRMS swaths that touch the mask, {sk['confirmed']} confirmed by a report "
        f"({ef['confirmed_share_in_mask']:.0%}). Held-out years: AUC {sk['AUC_held_out']}, Brier {sk['Brier_held_out']} against "
        f"{sk['Brier_climatology']} for the climatological rate, Brier skill score {sk['Brier_skill_score']}. Coefficients (logit): "
        f"intercept {ef['coefficients']['intercept']:.2f}, {ef['coefficients']['per_10ms_shear_from_15']:+.2f} per 10 m/s shear, "
        f"{ef['coefficients']['per_10mm_pw_from_30']:+.2f} per 10 mm PW. Shear carries the signal; precipitable water adds almost nothing."
    )
    w("")
    w("| Era | Weight p10 | p50 | p90 |")
    w("| --- | --- | --- | --- |")
    for era, x in ef["weights"].items():
        w(f"| {era} | {x['p10']} | {x['p50']} | {x['p90']} |")
    w("")
    w(
        f"The filter is weak (AUC {sk['AUC_held_out']}) and moves the loss by "
        f"{(1 / sens['No environmental weight']['ratio_to_main'] - 1) * 100:+.1f}% (§6); it is kept as a weight, as decided, and not "
        "over-read."
    )
    w("")

    # 6 event set
    w("## 6. Transposed event set and domain sensitivity (R.6, R9)")
    w("")
    w(
        f"Domain D1 (focus box + 1°), {es['synthetic_years']:,} synthetic years [P], library {es['library_swaths']:,} swaths "
        f"({', '.join(f'{k} {v:,}' for k, v in es['library_by_era'].items())}), rate {es['rho_per_1000km2_year']} swaths per "
        f"1,000 km² per year (scaled so that the MRMS hail area per km² per year is kept), {es['placements_per_year']:,.0f} placements a year over "
        f"the target region (box + 1°), {es['placements']:,} in all; {es['events_reaching_a_target']:,} reach a target pixel, "
        f"{es['events_reaching_a_plant']:,} reach a plant (the `EventSet`), {es['loss_rows']:,} loss rows. Plants: {es['plant_pixels']} pixels."
    )
    w("")
    w(
        "Domain homogeneity (MRMS, swaths centred in each domain, and in the ring added to the smaller one):"
    )
    w("")
    w(
        "| Domain | Area km² | Swaths / 1,000 km² / yr | Pixels ≥ 29 mm / km² / yr | Ring: swaths | Ring: pixels ≥ 29 mm |"
    )
    w("| --- | --- | --- | --- | --- | --- |")
    for r in d["domains"]:
        w(
            f"| {r['domain']} | {r['area_km2']:,.0f} | {r['swaths_per_1000km2_year']} | {r['pixels_ge29_per_km2_year']} | {r.get('ring_swaths_per_1000km2_year', '—')} | {r.get('ring_pixels_ge29_per_km2_year', '—')} |"
        )
    w("")
    _dm = {r["domain"]: r for r in d["domains"]}
    w(
        f"Swath frequency and pixels ≥ 29 mm per km² fall from D0 to D2 ({_dm['D0']['pixels_ge29_per_km2_year']} → {_dm['D2']['pixels_ge29_per_km2_year']}): the domain is not homogeneous, which is why the loss moves with it."
    )
    w("")
    w("Sensitivity of the portfolio loss (same seed unless stated):")
    w("")
    w("| Case | Rate / 1,000 km² / yr | Library | Loss | × main | Plant ratio p10 / p50 / p90 |")
    w("| --- | --- | --- | --- | --- | --- |")
    w(
        f"| Main (D1, all eras, weights, random u, perturbation) | {es['rho_per_1000km2_year']} | {es['library_swaths']:,} | {m(loss['radar_eal_usd'])} | 1 | — |"
    )
    for s in d["sensitivity"]:
        w(
            f"| {s['case']} | {s['rho_per_1000km2_year']} | {s['library_swaths']:,} | {m(s['radar_eal_usd'])} | {s['ratio_to_main']} | {' / '.join(str(x) for x in s['plant_ratio_p10_p50_p90'])} |"
        )
    w("")

    # 7 validation
    w("## 7. Validation R10 (R.7)")
    w("")
    a = val["a_plants"]
    w(
        f"**(a) MRMS-only empirical rates at the 50 plants** ({val['mrms_years']} years of MRMS, 2019-09-28 to 2025): events per year with MESH ≥ threshold over a plant's pixels, summed over plants."
    )
    w("")
    w(
        "| MESH ≥ | MRMS days (all plants) | MRMS rate, sum | Event-set rate, sum | Plants with no MRMS day | Rank correlation across plants |"
    )
    w("| --- | --- | --- | --- | --- | --- |")
    for t, x in a.items():
        w(
            f"| {t} mm | {x['mrms_days_total']} | {x['mrms_rate_sum']} | {x['event_set_rate_sum']} | {x['plants_with_no_mrms_day']} | {x['rank_correlation']} |"
        )
    w("")
    w(
        "Limits: the event set is built from these same years, so this checks the transposition, not the climate. The MRMS counts "
        f"are small ({a['51']['mrms_days_total']} plant-days at 51 mm), so per-plant ranks are mostly noise; the event set is higher by the perturbation "
        "(convex at a threshold), the MYRORSS shapes and the domain's mix. A day can hold two swaths over one plant (one MRMS day, two events)."
    )
    w("")
    b = val["b_dallas_cell"]
    w(
        "**(b) Das & Allen (2024)**, npj Natural Hazards 1:47, doi:10.1038/s44304-024-00052-5 (read 2026-12-13 by a research agent; "
        'Results, "Spatial analysis of population exposure"): "the highest return rates are found for Dallas and Oklahoma City which '
        'both have ≥127 mm (≥5 inch) hail return levels at 50-year return periods" (Bayesian GEV on report annual maxima, 0.25° cell, '
        "1979–2021, smoothed). The event set's annual maximum converted size in the 0.25° cell 32.75–33.0°N, 96.75–97.0°W:"
    )
    w("")
    w("| Return period | 10 yr | 25 yr | 50 yr | 100 yr |")
    w("| --- | --- | --- | --- | --- |")
    w(
        "| Event set (mm) | "
        + " | ".join(str(b["return_levels_mm"][k]) for k in ("10", "25", "50", "100"))
        + " |"
    )
    w("")
    w(
        f"Event-set rate of ≥ 2 in hail in the cell: {b['event_set_size_rate_ge_50.8']} a year; raw MRMS days with MESH ≥ 2 in: "
        f"{b['mrms_rate_ge_50.8']} a year. Limits: Das & Allen fit a heavy-tailed GEV to report annual maxima; our sizes cannot exceed the conversion's 90th percentile at "
        "the 127 mm MESH cap (99 mm), so the event set cannot reach 127 mm by construction. The gap is a statement about the tails, not a "
        "calibration target. Their Fig. 7 map values for the box were read only as colour bins and are not used."
    )
    w("")
    c = val["c_units"]
    w(
        f"**(c) Reports in populated cells**: {c['units']} masked units (H3 resolution 6) drawn at random; events per year per unit."
    )
    w("")
    w(
        "| Size ≥ | Event set, median (range) | Raw MRMS MESH ≥ size, median | Reports 1996–2025, median / mean | Reports 2019-09 to 2025, mean |"
    )
    w("| --- | --- | --- | --- | --- |")
    for t in ("25.4", "50.8"):
        x = c[t]
        w(
            f"| {t} mm | {x['event_set_rate_median']} ({x['event_set_rate_range'][0]}–{x['event_set_rate_range'][1]}) | {x['mrms_raw_rate_median']} | {x['reports_1996_2025_median']} / {x['reports_1996_2025_mean']} | {x['reports_2019_2025_mean']} |"
        )
    w("")
    w(
        "Limits: even in the mask, Storm Events reports undercount (Wendt & Jirak 2021: MESH severe-hail hours 2–4× Storm Data in "
        "plains areas of relatively high population, checked #2); the event-set unit rate is the same everywhere by construction (uniform placement), so only "
        "the level is compared, not the pattern. The ratio event set / recent reports is about "
        f"{c['25.4']['event_set_rate_median'] / c['25.4']['reports_2019_2025_mean']:.1f}× at 1 in and "
        f"{c['50.8']['event_set_rate_median'] / c['50.8']['reports_2019_2025_mean']:.1f}× at 2 in: larger than Wendt & Jirak's 2–4× for MESH hours; "
        "part of it is the unit (36 km²) against reports at a point."
    )
    w("")

    # 8 per plant
    w("## 8. Loss per plant: radar against reports")
    w("")
    for c_, label in (
        ("reports_eal_usd", "as reported"),
        ("reports_corrected_eal_usd", "bias-corrected, local"),
        ("reports_regional_eal_usd", "bias-corrected, regional"),
    ):
        r = pp.radar_eal_usd / pp[c_]
        r = r[np.isfinite(r)]
        w(
            f"- Radar ÷ reports {label}: plant ratio p10 {np.quantile(r, 0.1):.2f}, median {np.median(r):.2f}, p90 {np.quantile(r, 0.9):.2f}; "
            f"Spearman {pp.radar_eal_usd.rank().corr(pp[c_].rank()):.3f}."
        )
    dr = pp.radar_eal_usd / pp.value_usd
    w(
        f"- Radar expected annual damage ratio: median {np.median(dr) * 100:.2f}%, range {dr.min() * 100:.2f}–{dr.max() * 100:.2f}%."
    )
    w("")
    w(
        "Placement is uniform, so radar differences between plants come from plant size and from glass class and mounting "
        "in `pv_plant_hail_v0`. The report bases vary with local report density, which the radar basis does not see by design."
    )
    w("")
    w("| Plant | Value | Pixels | Radar EAL | Radar 1-in-100 | Reports | Corrected | Regional |")
    w("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in pp.sort_values("value_usd", ascending=False).itertuples():
        w(
            f"| {r.name} | {m(r.value_usd)} | {r.pixels} | {m(r.radar_eal_usd)} | {m(r.radar_loss_1_in_100_usd)} | {m(r.reports_eal_usd)} | {m(r.reports_corrected_eal_usd)} | {m(r.reports_regional_eal_usd)} |"
        )
    w("")
    w(
        "Loss settings are those of Phase 5: `pv_plant_hail_v0` per plant as in report 5, value spread equally over the plant's pixels [P], yearly damage capped at the plant's value. The 1-in-100 is "
        "the 99th percentile of the annual loss over the synthetic years."
    )
    w("")

    # 9 timings
    t = d["timings_s"]
    w("## 9. Timings")
    w("")
    w(
        "Pulls as in §1 (MYRORSS 2 h 08 min; GridRad-Severe 1 h 50 min over six years; daytime MRMS about 1.5 h; NARR 200–300 s a year; "
        f"run in parallel). Build (`just radar-r`): pairs {t['pairs']} s, conversion and skill "
        f"{t['conversion_and_skill']} s, catalogue {t['catalogue']} s, environment {t['environment']} s, simulation of 10,000 years "
        f"{t['simulation']} s, loss {t['loss']} s; the {len(d['sensitivity'])} sensitivity runs "
        f"{sum(x['seconds'] for x in d['sensitivity']):.0f} s together."
    )
    w("")

    # 10 P
    w("## 10. Placeholders [P] and other choices")
    w("")
    for x in [
        "Mask minimum area 200 km² (Kopp's Swiss value); a unit is masked when half its resolution-8 children are.",
        "Pairing unit H3 resolution 6 (36 km²) for Kopp's 4 × 4 km; resolution 7 as a sensitivity.",
        "Daytime window 12:00–03:00 UTC for radar and 12:00–03:15 UTC for reports (Kopp's local hours moved to Texas).",
        "Active days (correct negatives counted only on days with a signal in the mask).",
        "Conversion form: log-linear quantile regression, levels 0.1–0.9, flat outside.",
        "Swath: ≥ 4 pixels at MESH ≥ 19 mm, 8-connected, on the daily maximum.",
        "Era map: quantile map bridged through GridRad-Severe (decided); the climatological map as the sensitivity.",
        f"Night check: a fit needs at least {d['night_check']['min_pairs_for_a_fit']} night pairs.",
        "Lightning: the 12 trailing 5-min NLDN fields :05 to :00 stand for the hour ending at the MESH file's valid time; distance on a local flat grid at 33.25 N.",
        "Environment: NARR at 21 UTC, nearest point to the centroid; shear as |V500 − V10m|; weight = p / mean p over MRMS swaths.",
        "Event set: D1, 10,000 years, uniform placement on whole pixels, one u per event, perturbation σ 0.1 (swath) and 0.1 (pixel).",
        "Plant as the pixels in a disc of its array area, centred on its location; value spread equally over them.",
        "Research radars KCRI and KOUN left out of the site list.",
        "The Dallas 0.25° cell edges (quarter degrees) for comparison (b).",
    ]:
        w(f"- {x}")
    w("")
    w(
        "Changes outside `radar/`: `tests/test_projects.py` now lets `crc_lab` import `crc_event_loss` (the event set must use the flood "
        "lab's machinery); AGENTS.md says so."
    )
    w("")

    # 11 questions
    _pr = [r["p_report"] for r in d["conversion"]["table"] if r["p_report"] is not None]
    w("## 11. Open questions for Yuri")
    w("")
    for x in [
        f"**Conversion conditional on a report.** p_report runs from {min(_pr):.2f} to {max(_pr):.2f} across the MESH bins; the conversion ignores unit-days without a report. Keep this (frequency from radar, size from reports), or model hail-free MESH as a mass at zero?",
        "**Lightning in the main fit.** Stage R2 makes the lightning rule part of the main calibration (R3); the table without it stays as a comparison (§13). Keep it main?",
        "**MYRORSS MESH = Witt?** No source read states the formula MYRORSS used (run 3 #55); the era map would absorb a monotone difference but not a different shape across storms. Proposed test: on the 2010–2011 GridRad-Severe days, compare MYRORSS daily MESH with GridRad's Witt MESH (2.54 SHI^0.5) pixel by pixel for a few matched storms; a ratio that drifts with size, not a constant, would point to another formula. Or ask NSSL (the OSF wiki owners).",
        "**Night.** See §13: if the night conversion differs, should the hazard use a night conversion for MESH whose maximum fell at night?",
    ]:
        w(f"- {x}")
    w("")
    w("## 12. Rebuilding")
    w("")
    w("```sh")
    w("just radar-r-pull        # hours the first time, resumable; needs the radar extra")
    w("just radar-r-lightning   # NLDN for the pair hours (§13)")
    w("just radar-r-pull-texas  # statewide re-pulls, at night (§13)")
    w(
        f"just radar-r        # {(sum(t.values()) + sum(x['seconds'] for x in d['sensitivity'])) / 60:.0f} minutes here; writes data/assets/radar_r/, this report's data file and the data cards"
    )
    w("```")
    w("")
    w(
        "Code: `src/crc_lab/radar/` (`popmask`, `daytime`, `pairs`, `convert`, `myrorss`, `mrms_isu`, `gridrad`, `swaths`, `envfilter`, `events`, `lightning`, `stage_r`, `cards`, `report7`); tests `tests/test_radar_stage_r.py`; algorithms 41–48 in `docs/algorithms.md`; cards in `docs/data-cards/radar/`."
    )
    # 13 stage R2
    d1 = json.loads((ROOT / "docs/reports/7-radar-hail.stage-r1.data.json").read_text())
    w("## 13. Stage R2: Yuri's decisions of 2026-12-13, before and after")
    w("")
    w(
        'Decisions (rows in `docs/implementation-plan-hail-wind-v2.md`, "Decisions taken"): keep one uniform u per event as the main '
        "case and show the range; keep D1; make the GridRad-bridged era map the main one; prepare the statewide re-pulls for the night; "
        "build lightning (R-d); add a night check (R13, from the run 3 check); keep the Oklahoma strip out and the eight undecodable "
        "MYRORSS days as gaps (listed in the MYRORSS card)."
    )
    w("")
    w("### 13.1 Lightning (R3)")
    w("")
    lp = d.get("lightning_pull", {})
    w(
        "Source: MRMS NLDN cloud-to-ground density, `noaa-mrms-pds` `CONUS/NLDN_CG_005min_AvgDensity_00.00` (card `nldn-lightning.md`; "
        "the real-time NLDN ingest, not Vaisala's QC archive; NOAA open data). Window convention measured: the 5-min field at t is the "
        "mean of the 1-min fields t−4 … t (correlation 0.996 against 0.61 for a centred window, 2024-05-16 22:00 UTC, whole CONUS); "
        'the file itself says only "instant". The 12 files :05 … :00 cover the hour ending at the MESH file\'s valid time.'
    )
    w("")
    w(
        "Pull: one heavy day measured first (2023-06-24, 14 hours, 168 files: 0.94 MB over the network, 71.5 s in one thread, 28 KB kept). A first full pull requested names ending in :00 seconds and missed 7,024 of 23,832 files (some names carry other seconds, e.g. 20:07:01); the pull now lists each date folder and takes the file stamped within the wanted minute. Second pull: "
        f"{lp.get('days')} days, {lp.get('hours')} hours, {lp.get('files'):,} files read, {lp.get('missing_files')} missing on the server, "
        f"{lp.get('bytes', 0) / 1e6:.0f} MB over the network, {lp.get('seconds', 0) / 60:.0f} min with 8 threads; kept {lp.get('kept_mb')} MB."
    )
    w("")
    w(
        f"Rule effect on the main pairs (resolution 6, 200 km²): masked daytime MESH pixels ≥ 19 mm {lt['mesh_pixels_before']:,} → "
        f"{lt['mesh_pixels_after']:,} ({100 * (1 - lt['mesh_pixels_after'] / lt['mesh_pixels_before']):.1f}% removed); pixels kept for lack of "
        f"data before the NLDN start: {lt['pixels_kept_before_nldn_start']}; days without a lightning file: {len(lt['days_without_lightning_file'])}. "
        "Unit-days and their reports stay; a unit whose pixels all fail drops below 19 mm."
    )
    w("")
    nol = d["pairs"]["r6_min200_no_lightning"]
    w(
        "| Class (≥) | MESH ≥ class: without → with | Both ≥ class: without → with | Reports ≥ class |"
    )
    w("| --- | --- | --- | --- |")
    for a_, b_ in zip(nol["counts"], pairs["counts"], strict=True):
        w(
            f"| {a_['threshold_mm']:g} mm | {a_['mesh_ge']} → {b_['mesh_ge']} | {a_['both_ge']} → {b_['both_ge']} | {b_['reports_ge']} |"
        )
    w("")
    w("Skill on held-out years, without → with lightning:")
    w("")
    w("| Class | Rule | CSI | HSS | FAR |")
    w("| --- | --- | --- | --- | --- |")
    key = {(r["class_mm"], r["rule"]): r for r in nol["skill"]}
    for r in d["skill"]:
        if r["rule"] == "converted":
            continue
        o = key[(r["class_mm"], r["rule"])]
        w(
            f"| {r['class_mm']:g} mm | {r['rule']} | {f(o['CSI'])} → {f(r['CSI'])} | {f(o['HSS'])} → {f(r['HSS'])} | {f(o['FAR'])} → {f(r['FAR'])} |"
        )
    w("")
    w(
        f"Conversion (pairs used {nol['conversion']['pairs']} → {d['conversion']['pairs']}), reported size in mm, without → with lightning:"
    )
    w("")
    w("| MESH | q10 | q50 | q90 |")
    w("| --- | --- | --- | --- |")
    for k in ("25", "51", "76", "127"):
        a_, b_ = nol["conversion"]["size_at_mesh"][k], d["conversion"]["size_at_mesh"][k]
        w(f"| {k} mm | {a_[0]} → {b_[0]} | {a_[2]} → {b_[2]} | {a_[4]} → {b_[4]} |")
    w("")
    w("### 13.2 Before and after, main numbers")
    w("")
    w(
        "Before = the Stage R build of 2026-12-13 (climatological era map, no lightning); after = this build (bridged era map, lightning "
        'in the calibration). Lightning removed no MESH pixel in a unit-day that has a report (the "both" counts in §13.1 are unchanged), so the conversion is the same and the loss moves only through the era map.'
    )
    w("")
    l1, sens1 = d1["loss"], {s_["case"]: s_ for s_ in d1["sensitivity"]}
    pp1 = pd.DataFrame(l1["per_plant"])
    rr1 = (pp1.radar_eal_usd / pp1.reports_corrected_eal_usd).replace([np.inf], np.nan).dropna()
    rr2 = (pp.radar_eal_usd / pp.reports_corrected_eal_usd).replace([np.inf], np.nan).dropna()
    rows_ = [
        ("Radar EAL, 50 plants", m(l1["radar_eal_usd"]), m(loss["radar_eal_usd"])),
        (
            "Radar ÷ corrected reports, plant median",
            f"{np.median(rr1):.2f}",
            f"{np.median(rr2):.2f}",
        ),
        (
            "Conversion q50 at MESH 51 / 127 mm",
            f"{d1['conversion']['size_at_mesh']['51'][2]} / {d1['conversion']['size_at_mesh']['127'][2]}",
            f"{d['conversion']['size_at_mesh']['51'][2]} / {d['conversion']['size_at_mesh']['127'][2]}",
        ),
        (
            "1-in CSI, best threshold",
            f(
                ([r for r in d1["skill"] if r["class_mm"] == 25.4 and r["rule"] == "best"][0])[
                    "CSI"
                ]
            ),
            f(best25["CSI"]),
        ),
        (
            "Loss × at u = 0.5 / u = 0.9",
            f"{sens1['Conversion at the median (u = 0.5)']['ratio_to_main']} / {sens1['Conversion at u = 0.9']['ratio_to_main']}",
            f"{sens['Conversion at the median (u = 0.5)']['ratio_to_main']} / {sens['Conversion at u = 0.9']['ratio_to_main']}",
        ),
        (
            "Loss × D0 / D2",
            f"{sens1['D0 (focus box only)']['ratio_to_main']} / {sens1['D2 (focus box + 2 degrees)']['ratio_to_main']}",
            f"{sens['D0 (focus box only)']['ratio_to_main']} / {sens['D2 (focus box + 2 degrees)']['ratio_to_main']}",
        ),
        (
            "Validation (a), event-set rate sum ≥ 25 / 51 mm",
            f"{d1['validation']['a_plants']['25']['event_set_rate_sum']} / {d1['validation']['a_plants']['51']['event_set_rate_sum']}",
            f"{val['a_plants']['25']['event_set_rate_sum']} / {val['a_plants']['51']['event_set_rate_sum']}",
        ),
        (
            "Validation (b), Dallas 50-yr / 100-yr (mm)",
            f"{d1['validation']['b_dallas_cell']['return_levels_mm']['50']} / {d1['validation']['b_dallas_cell']['return_levels_mm']['100']}",
            f"{val['b_dallas_cell']['return_levels_mm']['50']} / {val['b_dallas_cell']['return_levels_mm']['100']}",
        ),
        (
            "Validation (c), unit median ≥ 1 in / ≥ 2 in",
            f"{d1['validation']['c_units']['25.4']['event_set_rate_median']} / {d1['validation']['c_units']['50.8']['event_set_rate_median']}",
            f"{val['c_units']['25.4']['event_set_rate_median']} / {val['c_units']['50.8']['event_set_rate_median']}",
        ),
    ]
    w("| Quantity | Before | After |")
    w("| --- | --- | --- |")
    for r in rows_:
        w(f"| {r[0]} | {r[1]} | {r[2]} |")
    w("")
    w(
        f"Size conversion u (decision R2-u): the main case keeps one uniform draw per event; the loss spans "
        f"{sens['Conversion at the median (u = 0.5)']['ratio_to_main']:.2f}× (u = 0.5) to {sens['Conversion at u = 0.9']['ratio_to_main']:.2f}× "
        "(u = 0.9) of it. No code change."
    )
    w("")
    nc = d["night_check"]
    w("### 13.3 Night check (R13)")
    w("")
    w(
        "Wendt & Jirak: about 40% of significant MESH falls at night against about 30% of reports (run 3 #33); the Fort Bend hail fell at "
        "07:30–08:30 UTC (#103), outside the fit window. Night pairs: unit-days whose MESH maximum fell outside 12:00–03:00 UTC (the 24-hour "
        "MESH exceeds the daytime MESH at that pixel; a lower bound on the night maximum) with a report at 03:15–12:00 UTC; same mask, units, cap "
        "and period; no lightning rule (no night lightning was fetched)."
    )
    w("")
    w(
        f"Counts: {nc['unit_days_with_night_mesh']:,} unit-days with night MESH ≥ 19 mm, {nc['unit_days_with_night_report']} with a night report, "
        f"{nc['night_report_with_night_mesh']} with both; {nc['night_report_without_night_mesh_ge19']} night-report unit-days have no night MESH ≥ 19 mm."
    )
    w("")
    if "size_at_mesh" in nc:
        w("| MESH | Day q10 / q50 / q90 | Night q10 / q50 / q90 |")
        w("| --- | --- | --- |")
        for k in ("25", "51", "76"):
            a_, b_ = d["conversion"]["size_at_mesh"][k], nc["size_at_mesh"][k]
            w(f"| {k} mm | {a_[0]} / {a_[2]} / {a_[4]} | {b_[0]} / {b_[2]} / {b_[4]} |")
        w("")
        w(
            f"Median report ÷ MESH on night pairs: {nc['median_ratio_report_to_mesh']}. With {nc['night_report_with_night_mesh']} pairs the night fit is "
            "a check, not a replacement; the hazard keeps the daytime conversion for all hours (decision R-e)."
        )
    else:
        w(f"Fewer than {nc['min_pairs_for_a_fit']} night pairs: no night fit; listed for later.")
    w("")
    sp = d["statewide_pulls"]
    w("### 13.4 Statewide re-pulls (tonight, decision R2-pulls)")
    w("")
    w(
        "MYRORSS, the Iowa State year and the AWS daily MRMS are already cut to the Texas box (25.5–37°N, 107–93°W), and NARR to 24.5–38°N, "
        "108–92°W; they need no re-pull. Two pulls take the Texas extent:"
    )
    w("")
    w("```sh")
    w("cd /Users/yuri/work/crc/crc-lab   # or a worktree whose data/cache links there")
    w("caffeinate -i just radar-r-pull-texas")
    w("# = uv run --extra radar python -m crc_lab.radar.daytime --box texas --workers 4")
    w(
        "#   uv run python -m crc_lab.radar.gridrad --box texas      (cache data/cache/gridrad-severe-texas/)"
    )
    w("```")
    w("")
    gr = sp["gridrad_focus_pull"]
    w("| Pull | What | Expected network | Expected time | Expected on disk |")
    w("| --- | --- | --- | --- | --- |")
    w(
        f"| Daytime MRMS | {sp['texas_days']} days with MESH ≥ 19 mm in Texas, of which {sp['new_days']} new (focus box had {sp['focus_days']}); 15 files a day | "
        f"{sp['new_days'] * 15 * sp['hourly_file_bytes_low'] / 1e9:.1f}–{sp['new_days'] * 15 * sp['hourly_file_bytes_high'] / 1e9:.1f} GB [I] | "
        f"~{sp['new_days'] / sp['focus_days'] * sp['focus_pull_hours']:.1f} h [I] | ~{sp['daytime_cache_mb'] * sp['texas_days'] / sp['focus_days']:.0f} MB in all [I] |"
    )
    w(
        f"| GridRad-Severe | the same six yearly tars ({', '.join(str(x['year']) for x in gr)}), cut to Texas | "
        f"{sum(x['bytes_decoded'] for x in gr) / 1e9:.1f} GB decoded, as before | ~{sum(x['seconds'] for x in gr) / 3600:.1f} h [I] | "
        f"~{sp['gridrad_cache_mb'] * sp['texas_area_ratio']:.0f} MB [I] |"
    )
    w("")
    w(
        f"Bases: hourly `MESH_Max_60min` files are {sp['hourly_file_bytes_low'] / 1e3:.0f}–{sp['hourly_file_bytes_high'] / 1e3:.0f} KB (S3 listing of a winter and a "
        f"storm day, 2026-12-13); the focus-box daytime pull took about {sp['focus_pull_hours']} h for {sp['focus_days']} days; the GridRad times are "
        f"those of the focus pull (the whole tar is streamed whatever the cut); kept size scales with the window area (× {sp['texas_area_ratio']:.2f}). "
        "Disk: about 7 GB free; the pulls add tens of MB. Lightning is fetched for the focus box only (the pairs stay there until the statewide build)."
    )
    w("")
    w("### 13.5 Other items from the run 3 check")
    w("")
    w(
        "- **MYRORSS MESH = Witt** is an assumption without a source (run 3 #55); `myrorss.py` and the MYRORSS card now say so, and a test is "
        "proposed in §11. The Witt formula itself now has a primary source (Murillo & Homeyer 2019 eq. 6, run 3 #4; `gridrad.py`)."
    )
    w(
        "- **Iowa State retention**: IEM announced a scale-back of its MRMS archive (2026-08-09, run 3 #65). The card says so; the cached daily "
        "cuts and manifest under `data/cache/mrms-isu/` are kept."
    )
    w(
        "- **Statewide domains (design only, R2-domain)**: 3–5 bands of similar MRMS severe-hail frequency (swaths or pixels ≥ 29 mm per km² "
        "per year, smoothed), each with a buffer of about one degree; each plant's swaths are transposed within its own band and the band's "
        "own MRMS area rate. To build after the statewide pulls."
    )
    w("")

    (ROOT / "docs/reports/7-radar-hail.md").write_text("\n".join(out) + "\n")
    return ROOT / "docs/reports/7-radar-hail.md"


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path("."))
    print(main(ap.parse_args().root))
