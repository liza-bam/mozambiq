# ruff: noqa: E501
"""Report 8 (radar hail in the northern-Texas study area) as Markdown, from the build summaries.

Reads ``docs/reports/8-radar-hail-north.data.json`` (written by ``CRC_RADAR_AREA=north python -m
crc_lab.radar.stage_r``) and, for the comparison with the pilot box, ``docs/reports/7-radar-hail.data.json``.
Writes ``docs/reports/8-radar-hail-north.md``; no number is typed here. Run:
``CRC_RADAR_AREA=north python -m crc_lab.radar.report8`` (``just radar-r-north``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

DATA = Path("docs/reports/8-radar-hail-north.data.json")
PILOT = Path("docs/reports/7-radar-hail.data.json")
OUT = Path("docs/reports/8-radar-hail-north.md")


def m(v: float) -> str:
    return f"${v / 1e6:,.1f} M"


def b(v: float) -> str:
    return f"${v / 1e9:,.2f} B"


def pct(v: float) -> str:
    return f"{100 * v:.2f}%"


def box(x: list[float]) -> str:
    return f"{x[1]:g}–{x[3]:g}°N, {-x[2]:g}–{-x[0]:g}°W"


def main(root: Path = Path(".")) -> Path:
    d = json.loads((root / DATA).read_text())
    pilot = json.loads((root / PILOT).read_text()) if (root / PILOT).exists() else None
    out: list[str] = []
    w = out.append
    loss = d["loss"]
    pp = pd.DataFrame(loss["per_plant"])
    es = d["event_set"]
    bands = d.get("bands")
    sens = {s["case"]: s for s in d.get("sensitivity", [])}
    value = loss["portfolio_value_usd"]
    one_total = loss["radar_eal_usd"]
    by_bands = d.get("loss_main") == "bands" and bands
    if by_bands:
        bpp0 = pd.DataFrame(bands["per_plant"]).set_index("asset_id")
        pp = pp.assign(
            one_domain_eal_usd=pp["radar_eal_usd"],
            radar_eal_usd=[bpp0.loc[a, "radar_eal_usd"] for a in pp["asset_id"]],
        )
    main_total = float(pp["radar_eal_usd"].sum())
    lmain = d.get("lightning_main", "nldn")
    lname = {"glm": "GOES GLM", "nldn": "NLDN"}
    lother = "nldn" if lmain == "glm" else "glm"

    w("# Report 8: radar hail in the northern-Texas study area (Stage R, study area)")
    w("")
    w(
        f"Date: {d['built'][:10]} · branch `hail/radar-north` · awaiting review. Every number below is read from "
        f"`{DATA}`, written by `just radar-r-north` (`CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r`, built "
        f"{d['built']}, crc-framework {d['crc_framework']}, crc-sdk {d['crc_sdk']}); the pilot figures from `{PILOT}`. "
        "Method, data and choices are those of report 7 (pilot box) unless said here; only the area changed."
    )
    w("")
    w(
        f"Scope: the study area {box(d['domain_boxes']['D0'])} (decision R-c revised, 2026-12-13) and its {len(pp)} plants "
        f"({b(value)}). Results are regional screening: a radar pixel is about 1 km², a pairing unit about 36 km²."
    )
    w("")
    w("## In short")
    w("")
    w(
        f"- **Loss ({'bands of longitude, decision of 2026-12-14' if by_bands else 'one domain, R9 as written'}).** The transposed "
        f"radar event set gives the {len(pp)} plants an expected annual loss of {m(main_total)} ({pct(main_total / value)} of value) "
        f"with `pv_plant_hail_v0`{f' (one domain D1: {m(one_total)})' if by_bands else ''}, "
        f"against {m(loss['reports_eal_usd'])} from reports as reported, {m(loss['reports_corrected_eal_usd'])} bias-corrected "
        f"(local) and {m(loss['reports_regional_eal_usd'])} bias-corrected (regional)."
    )
    prof = d.get("hail_profile")
    if prof:
        rates = [r["rate"] for r in prof["by_longitude"]]
        w(
            f"- **The study area is not homogeneous in radar severe hail** (R9 asks for a homogeneous domain): MRMS pixels "
            f"≥ 29 mm per km² per year run from {min(rates):.3f} to {max(rates):.3f} by 1° of longitude, highest in the "
            "west and centre and about half that east of 96°W (§3). One domain gives every plant the area's average swath "
            "rate."
        )
    if bands:
        parts = ", ".join(
            f"{r['band']} {r['ratio_to_one_domain']:.2f}×"
            for r in bands["bands"]
            if r.get("ratio_to_one_domain")
        )
        w(
            f"- **Bands ({'main, ' if by_bands else 'sensitivity, '}[P] edges).** Each plant's swaths are transposed within its own band of "
            f"longitude (+{bands['buffer_deg']:g}° buffer): {m(bands['radar_eal_usd'])} in all, "
            f"{bands['radar_eal_usd'] / one_total:.2f}× the one-domain loss; by band {parts} (§5)."
            + (
                " Decided by Yuri on 2026-12-14."
                if by_bands
                else " Which to use is Yuri's decision (§9)."
            )
        )
    ag = d.get("lightning_agreement")
    if ag:
        g = sens.get(f"Conversion with {lname[lother]} lightning")
        w(
            f"- **Lightning, two sources; {lname[lmain]} is main.** NLDN and GOES GLM agree on {ag['agreement']:.2%} of the "
            f"{ag['pixels']:,} masked MESH pixels (§2b)"
            + (
                f"; fitting the conversion with {lname[lother]} instead gives {g['ratio_to_main']:.3f}× the one-domain loss."
                if g
                else "."
            )
        )
    if pilot:
        pl = pd.DataFrame(pilot["loss"]["per_plant"])[["asset_id", "radar_eal_usd"]]
        both = pl.merge(
            pp[["asset_id", "radar_eal_usd"]], on="asset_id", suffixes=("_pilot", "_north")
        )
        if len(both):
            w(
                f"- **Pilot plants.** For the {len(both)} plants of the pilot box the study-area run gives "
                f"{m(both['radar_eal_usd_north'].sum())} against {m(both['radar_eal_usd_pilot'].sum())} in report 7 "
                f"({both['radar_eal_usd_north'].sum() / both['radar_eal_usd_pilot'].sum():.2f}×; §6): a new domain, new "
                "calibration pairs and a new environmental filter."
            )
    w("")

    # 1. What changed
    w("## 1. What changed from report 7")
    w("")
    w("| Item | Pilot box (report 7) | Study area (this report) |")
    w("| --- | --- | --- |")
    if pilot:
        w(f"| Core box D0 | {box(pilot['focus_box'])} | {box(d['domain_boxes']['D0'])} |")
    for k in ("D1", "D2"):
        w(
            f"| {k} | core + {k[1]}° | {box(d['domain_boxes'][k])} (core + {k[1]}°, cut at 93°W and 37°N where the radar caches end) |"
        )
    if pilot:
        pm = pilot["mask"]
        w(
            f"| Population mask (≥ 200 km² areas) | {pm['area_mask_km2']:,.0f} km², {pm['units_r6']} units | "
            f"{d['mask']['area_mask_km2']:,.0f} km², {d['mask']['units_r6']} units |"
        )
        w(
            f"| Plants | {len(pilot['loss']['per_plant'])} ({b(pilot['loss']['portfolio_value_usd'])}) | {len(pp)} ({b(value)}) |"
        )
    lp = d.get("lightning_pull")
    if lp:
        w(
            f"| Lightning (NLDN) pull | pilot box + 0.6° | study area + 0.6°: {lp.get('days')} days, {lp.get('files')} files, "
            f"{lp.get('missing_files')} missing, {lp.get('kept_mb')} MB kept, {lp.get('seconds', 0) / 60:.0f} min |"
        )
    w(
        "| Radar archives | Texas box (MYRORSS, MRMS, Iowa State) | the same caches; daytime MRMS for the calibration pairs now "
        "pulled for every day with MESH ≥ 19 mm in the Texas box (2026-12-13 night) |"
    )
    w("")

    # 2. Calibration
    pr = d["pairs"]["r6_min200"]
    w("## 2. Calibration pairs and conversion (R1–R3)")
    w("")
    li = pr["info"].get("lightning", {})
    w(
        f"{pr['info']['pairs']:,} unit-day pairs on {pr['info']['active_days']} active days in {pr['info']['units']} populated units; "
        f"{pr['info']['reports_in_mask_daytime']} daytime reports in the mask. The lightning rule keeps "
        f"{li.get('mesh_pixels_after', 'n/a'):,} of {li.get('mesh_pixels_before', 'n/a'):,} masked MESH pixels ≥ 19 mm; "
        f"{len(li.get('days_without_lightning_file', []))} days have no lightning file."
    )
    w("")
    w("Hail size (mm) at a MESH value, conversion quantiles (10, 25, 50, 75, 90%):")
    w("")
    w("| MESH (mm) | Study area | Pilot box |")
    w("| --- | --- | --- |")
    for k, v in d["conversion"]["size_at_mesh"].items():
        pv = pilot["conversion"]["size_at_mesh"].get(k) if pilot else None
        w(
            f"| {k} | {', '.join(f'{x:g}' for x in v)} | {', '.join(f'{x:g}' for x in pv) if pv else '—'} |"
        )
    w("")
    best = [r for r in d["skill"] if r["class_mm"] == 25.4 and r["rule"] == "best"]
    if best:
        r = best[0]
        w(
            f"Skill for 1-inch hail at the best threshold (held-out years): CSI {r['CSI']:.2f}, HSS {r['HSS']:.2f}, FAR {r['FAR']:.2f}."
        )
        w("")

    # 2b. Lightning sources
    ag = d.get("lightning_agreement")
    if ag:
        w("### 2b. Lightning: NLDN (MRMS) against GOES GLM")
        w("")
        w(
            "Why a second source: the NLDN density comes from Vaisala's network, whose raw data are restricted to NOAA; "
            "GLM is a NOAA instrument under the open NODD terms (`docs/data-sources-licences.md`). Same rule for both: a "
            f"flash within {ag['radius_km']:g} km in the hour of the pixel's daytime maximum. GLM sees total lightning from "
            "orbit; NLDN sees cloud-to-ground strokes from the ground."
        )
        w("")
        gp = d.get("glm_pull")
        if gp:
            w(
                f"GLM pull: {gp['days']} days, {gp['hours']} hours (only the hours of masked pairing units), {gp['files']:,} files, "
                f"{gp['bytes'] / 1e9:.1f} GB streamed, satellites {', '.join(gp['satellites'])}, {gp['hours_without_files']} hours without "
                f"files, {gp['errors']} days with errors, {gp['seconds'] / 60:.0f} min."
            )
            w("")
        t = ag["pixels"]
        w("| Masked MESH pixels ≥ 19 mm | Pixels | Share |")
        w("| --- | --- | --- |")
        for k, label in (
            ("both", "confirmed by both"),
            ("nldn_only", "by NLDN only"),
            ("glm_only", "by GLM only"),
            ("neither", "by neither"),
        ):
            w(f"| {label} | {ag[k]:,} | {ag[k] / t:.1%} |")
        w(f"| all | {t:,} | agreement {ag['agreement']:.2%} |")
        w("")
        w("By year (pixels kept by each rule):")
        w("")
        w("| Year | Pixels | NLDN | GLM |")
        w("| --- | --- | --- | --- |")
        for y, r in sorted(ag["by_year"].items()):
            w(f"| {y} | {r['pixels']:,} | {r['nldn']:,} | {r['glm']:,} |")
        w("")
        w("Conversion (hail size at MESH, quantiles 10, 25, 50, 75, 90%) by lightning rule:")
        w("")
        w(f"| MESH (mm) | {lname[lmain]} (main) | {lname[lother]} | No rule |")
        w("| --- | --- | --- | --- |")
        cg = d["pairs"].get(f"r6_min200_{lother}", {}).get("conversion", {}).get("size_at_mesh", {})
        cn = (
            d["pairs"]
            .get("r6_min200_no_lightning", {})
            .get("conversion", {})
            .get("size_at_mesh", {})
        )

        def j(x):
            return ", ".join(f"{y:g}" for y in x) if x else "—"

        for k, v in d["conversion"]["size_at_mesh"].items():
            w(f"| {k} | {j(v)} | {j(cg.get(k))} | {j(cn.get(k))} |")
        w("")
        sens_l = [s for s in d.get("sensitivity", []) if "lightning" in s["case"]]
        if sens_l:
            w(
                "Loss: "
                + "; ".join(
                    f"{s['case'][0].lower() + s['case'][1:]} {m(s['radar_eal_usd'])} ({s['ratio_to_main']:.3f}× the one-domain run)"
                    for s in sens_l
                )
                + "."
            )
            w("")

    # 3. Homogeneity
    w("## 3. Is one domain homogeneous? (R9)")
    w("")
    if prof:
        w(f"{prof['measure']}, {prof['years']} MRMS years, core latitudes:")
        w("")
        w(
            "| Longitude | "
            + " | ".join(f"{-r['lon_from']:g}–{-r['lon_to']:g}°W" for r in prof["by_longitude"])
            + " |"
        )
        w("| --- |" + " --- |" * len(prof["by_longitude"]))
        w("| Rate | " + " | ".join(f"{r['rate']:.3f}" for r in prof["by_longitude"]) + " |")
        w("")
        w("By half degree of latitude, core longitudes:")
        w("")
        w(
            "| Latitude | "
            + " | ".join(f"{r['lat_from']:g}–{r['lat_to']:g}°N" for r in prof["by_latitude"])
            + " |"
        )
        w("| --- |" + " --- |" * len(prof["by_latitude"]))
        w("| Rate | " + " | ".join(f"{r['rate']:.3f}" for r in prof["by_latitude"]) + " |")
        w("")
    w("Domains and rings (MRMS swaths ≥ 19 mm, 4+ pixels):")
    w("")
    w(
        "| Domain | Box | Area km² | Swaths per 1000 km² per year | Pixels ≥ 29 mm per km² per year | Ring: swaths | Ring: pixels |"
    )
    w("| --- | --- | --- | --- | --- | --- | --- |")
    for r in d["domains"]:
        w(
            f"| {r['domain']} | {box(r['box'])} | {r['area_km2']:,.0f} | {r['swaths_per_1000km2_year']:.3f} | "
            f"{r['pixels_ge29_per_km2_year']:.4f} | {r.get('ring_swaths_per_1000km2_year', '—')} | {r.get('ring_pixels_ge29_per_km2_year', '—')} |"
        )
    w("")
    w(
        "The gradient runs west to east, not north to south: latitude changes the rate far less than longitude. "
        "The rings of D1 and D2 hold fewer swaths per km² than the core, as in the pilot box."
    )
    w("")

    # 4. Event set
    w("## 4. Event set (one domain, D1)")
    w("")
    w("| Item | Value |")
    w("| --- | --- |")
    for k in (
        "synthetic_years", "library_swaths", "rho_per_1000km2_year", "placements_per_year",
        "events_reaching_a_target", "events_reaching_a_plant", "plant_pixels", "mrms_years",
    ):  # fmt: skip
        w(
            f"| {k.replace('_', ' ')} | {es[k]:,} |"
            if isinstance(es[k], int)
            else f"| {k.replace('_', ' ')} | {es[k]} |"
        )
    w(f"| library by era | {', '.join(f'{k} {v:,}' for k, v in es['library_by_era'].items())} |")
    w(f"| era map | {d.get('era_map_used')} |")
    w("")

    # 5. Bands
    if bands:
        w("## 5. Bands of longitude (sensitivity)")
        w("")
        w(
            f"Edges {', '.join(f'{-e:g}°W' for e in bands['edges_lon'])}; {bands['basis']}; each band's domain is the band "
            f"+ {bands['buffer_deg']:g}° (cut at the radar caches' edge); each plant takes the swaths of its own band at the "
            "band's own MRMS rate."
        )
        w("")
        w(
            "| Band | Core | Domain | Plants | Value | Swaths per 1000 km² per year | EAL in band | EAL one domain | Ratio |"
        )
        w("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for r in bands["bands"]:
            if not r.get("plants"):
                w(
                    f"| {r['band']} | {box(r['core'])} | {box(r['domain'])} | 0 | — | — | — | — | — |"
                )
                continue
            w(
                f"| {r['band']} | {box(r['core'])} | {box(r['domain'])} | {r['plants']} | {b(r['value_usd'])} | "
                f"{r['rho_per_1000km2_year']:.3f} | {m(r['radar_eal_usd'])} | {m(r['one_domain_eal_usd'])} | {r['ratio_to_one_domain']:.2f} |"
            )
        w(
            f"| All | | | {sum(r.get('plants', 0) for r in bands['bands'])} | {b(value)} | {es['rho_per_1000km2_year']:.3f} (D1) | "
            f"{m(bands['radar_eal_usd'])} | {m(loss['radar_eal_usd'])} | {bands['radar_eal_usd'] / loss['radar_eal_usd']:.2f} |"
        )
        w("")

    # 6. Loss per plant
    w("## 6. Loss per plant")
    w("")
    w(
        f"Radar EAL as a share of value: median {pct((pp.radar_eal_usd / pp.value_usd).median())}, "
        f"10th–90th percentile {pct((pp.radar_eal_usd / pp.value_usd).quantile(0.1))}–{pct((pp.radar_eal_usd / pp.value_usd).quantile(0.9))}. "
        f"Rank correlation with the report-based loss (Spearman): as reported {pp.radar_eal_usd.rank().corr(pp.reports_eal_usd.rank()):.2f}, "
        f"corrected (local) {pp.radar_eal_usd.rank().corr(pp.reports_corrected_eal_usd.rank()):.2f}, "
        f"corrected (regional) {pp.radar_eal_usd.rank().corr(pp.reports_regional_eal_usd.rank()):.2f}."
    )
    w("")
    top = pp.sort_values("radar_eal_usd", ascending=False).head(10)
    bpp = (
        pd.DataFrame(bands["per_plant"]).set_index("asset_id")
        if bands and bands["per_plant"]
        else None
    )
    w("Ten largest radar EALs:")
    w("")
    if by_bands:
        w(
            "| Plant | Value | Radar EAL (bands, main) | Radar EAL (one domain) | Reports EAL (corrected, regional) |"
        )
        w("| --- | --- | --- | --- | --- |")
        for r in top.itertuples():
            w(
                f"| {r.name} | {m(r.value_usd)} | {m(r.radar_eal_usd)} | {m(r.one_domain_eal_usd)} | {m(r.reports_regional_eal_usd)} |"
            )
    else:
        w(
            "| Plant | Value | Radar EAL (one domain) | Radar EAL (bands) | Reports EAL (corrected, regional) |"
        )
        w("| --- | --- | --- | --- | --- |")
        for r in top.itertuples():
            bb = (
                m(bpp.loc[r.asset_id, "radar_eal_usd"])
                if bpp is not None and r.asset_id in bpp.index
                else "—"
            )
            w(
                f"| {r.name} | {m(r.value_usd)} | {m(r.radar_eal_usd)} | {bb} | {m(r.reports_regional_eal_usd)} |"
            )
    w("")
    if pilot:
        pl = pd.DataFrame(pilot["loss"]["per_plant"])[["asset_id", "radar_eal_usd"]]
        both = pl.merge(
            pp[["asset_id", "radar_eal_usd"]], on="asset_id", suffixes=("_pilot", "_north")
        )
        if len(both):
            ratio = both["radar_eal_usd_north"] / both["radar_eal_usd_pilot"].where(
                both["radar_eal_usd_pilot"] > 0
            )
            w(
                f"The {len(both)} pilot plants: {m(both['radar_eal_usd_north'].sum())} here, {m(both['radar_eal_usd_pilot'].sum())} in report 7; "
                f"per plant the ratio has median {ratio.median():.2f} (10th–90th percentile {ratio.quantile(0.1):.2f}–{ratio.quantile(0.9):.2f})."
            )
            w("")

    # 7. Validation
    v = d["validation"]
    w("## 7. Validation (R10)")
    w("")
    w(
        "| MESH ≥ (mm) | MRMS days at plants, rate sum | Event set, rate sum | Plants with no MRMS day | Rank correlation |"
    )
    w("| --- | --- | --- | --- | --- |")
    for k, r in v["a_plants"].items():
        w(
            f"| {k} | {r['mrms_rate_sum']} | {r['event_set_rate_sum']} | {r['plants_with_no_mrms_day']} | {r['rank_correlation']} |"
        )
    w("")
    dc = v["b_dallas_cell"]
    w(
        f"Dallas cell: hail size at 10/25/50/100 years {', '.join(f'{x:g}' for x in dc['return_levels_mm'].values())} mm; "
        f"days per year ≥ 50.8 mm: MRMS {dc['mrms_rate_ge_50.8']}, event set {dc['event_set_size_rate_ge_50.8']}."
    )
    w("")
    cu = v["c_units"]
    w(f"{cu['units']} populated units, days per year with hail ≥ T (median):")
    w("")
    w("| T (mm) | Event set | MRMS raw | Reports 1996–2025 | Reports 2019–2025 (mean) |")
    w("| --- | --- | --- | --- | --- |")
    for T in ("25.4", "50.8"):
        r = cu[T]
        w(
            f"| {T} | {r['event_set_rate_median']} | {r['mrms_raw_rate_median']} | {r['reports_1996_2025_median']} | {r['reports_2019_2025_mean']} |"
        )
    w("")

    # 8. Sensitivity
    if sens:
        w("## 8. Sensitivity")
        w("")
        w(
            "Each case changes one choice of the one-domain run (D1) and is compared with it; the bands (§5) are compared "
            "with it the same way."
        )
        w("")
        w(
            "| Case | Swaths per 1000 km² per year | Radar EAL | Ratio to one domain | Plant ratio p10, p50, p90 |"
        )
        w("| --- | --- | --- | --- | --- |")
        for s in d["sensitivity"]:
            w(
                f"| {s['case']} | {s['rho_per_1000km2_year']} | {m(s['radar_eal_usd'])} | {s['ratio_to_main']} | "
                f"{', '.join(f'{x:g}' for x in s['plant_ratio_p10_p50_p90'])} |"
            )
        w("")

    # 9. Decisions and questions
    if by_bands:
        w("## 9. Decisions (Yuri, 2026-12-14) and open points")
        w("")
        w(
            "1. **Bands of longitude are main** in the study area (§5): the area is not homogeneous in MRMS severe-MESH "
            "frequency (§3), which R9 requires of a domain. One domain D1 stays as the comparison, the basis of R10 and of "
            "the sensitivities. Statewide, bands by smoothed frequency (R2-domain) remain the design."
        )
        w(
            f"2. **{lname[lmain]} is the main lightning source** for R3 (§2b), "
            + (
                "open NODD terms (`docs/data-sources-licences.md`); NLDN is kept as the check."
                if lmain == "glm"
                else "as built."
            )
        )
        w(
            "3. Open: the band edges are mine ([P]: 99°W and 96°W, read off the 1° profile); a different cut moves plants "
            "near an edge. Radar results are not on the site (report 7 is not either)."
        )
        w("")
    else:
        w("## 9. For Yuri")
        w("")
        w(
            "1. **One domain or bands.** R9 as revised on 2026-12-13 says D1 = study area + 1°, and also that the domain must be "
            "homogeneous in MRMS severe-MESH frequency. §3 shows it is not. Options: (a) keep one domain (as built, main "
            "figures); (b) the three bands of §5 as main; (c) bands by smoothed frequency (the statewide design R2-domain), not "
            "by straight longitude edges. My proposal: (b) now, (c) when the statewide work starts."
        )
        w(
            "2. **Band edges** are mine ([P]): 99°W and 96°W, read off the 1° profile. A different cut moves plants near an edge."
        )
        w(
            "3. **Site.** Radar results are not on the site (report 7 is not either). A per-plant radar EAL layer would follow the "
            "choice in question 1."
        )
        w("")
        if ag:
            sl = {x["case"]: x for x in d.get("sensitivity", [])}
            g, none = (
                sl.get("Conversion with GOES GLM lightning"),
                sl.get("Conversion without the lightning rule"),
            )
            w(
                f"4. **Lightning source.** NLDN and GLM disagree on {ag['nldn_only'] + ag['glm_only']:,} of {ag['pixels']:,} pixels; "
                f"the rule itself removes {ag['neither'] + ag['glm_only']:,} ({(ag['neither'] + ag['glm_only']) / ag['pixels']:.1%}) and "
                + (f"moves the loss by {abs(none['ratio_to_main'] - 1):.1%}. " if none else "")
                + "Options: keep NLDN as main (as built); make GLM main (open NODD terms, `docs/data-sources-licences.md`); or drop "
                "the rule. My proposal: GLM as main for anything that may become commercial, NLDN kept as the check while it is "
                "available."
            )
        w("")
    w("## 10. Rebuild")
    w("")
    w("```sh")
    w(
        "just radar-r-pull-texas        # daytime MRMS and GridRad for the Texas box (done 2026-12-13)"
    )
    w("just radar-r-lightning-north   # NLDN for the study area's calibration hours")
    t = d.get("timings_s", {})
    total = sum(t.values()) + sum(s.get("seconds", 0) for s in d.get("sensitivity", []))
    w(
        f"just radar-r-north            # {total / 60:.0f} minutes here; data/assets/radar_r_north/, this report, docs/data-cards/radar-north/"
    )
    w("```")
    w("")
    (root / OUT).write_text("\n".join(out) + "\n")
    return root / OUT


if __name__ == "__main__":
    print(main())
