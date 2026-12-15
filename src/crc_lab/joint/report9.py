# ruff: noqa: E501
"""Report 9 from the Stage J summary: every number is read from the data file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from crc_lab.joint import stow


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{100 * x:.1f}%"


def _v(x: Any) -> str:
    return "–" if x is None else f"{x}"


def _table(rows: list[dict[str, Any]]) -> list[str]:
    th = stow.THRESHOLDS
    head = (
        "| MESH (mm) | Events | With a peak | Median gust (m/s) | 90th pct | Max | "
        + " | ".join(f"≥ {th[k]['ms']:g} m/s" for k in th)
        + " |"
    )
    out = [head, "| --- " * (6 + len(th)) + "|"]
    for r in rows:
        out.append(
            f"| {r['mesh_class']} | {r['events']:,} | {r['with_peak']:,} | {_v(r['gust_median_ms'])} | "
            f"{_v(r['gust_p90_ms'])} | {_v(r['gust_max_ms'])} | "
            + " | ".join(f"{_pct(r[f'share_{k}'])} ({r[f'n_{k}']})" for k in th)
            + " |"
        )
    return out


def render(d: dict[str, Any], data_path: Path) -> str:
    P = d["parameters"]
    th = P["thresholds"]
    E = d["events"]
    S = d["samples"]
    w: list[str] = []
    w += [
        "# Report 9: hail and convective wind together, and the stow conflict (Stage J)",
        "",
        f"Branch `hail/next` · draft for review, {d['built_at'][:10]}. Every number is read from `{data_path}`, "
        "written by `python -m crc_lab.joint.build` from the statewide wind build (`data/wind/`, built "
        f"{d['inputs']['wind_summary_built_at']}) and the study-area Stage R swath catalogue (`{d['inputs']['radar']}`). "
        "Nothing was fetched. Tags: [S] sourced, [L] from the literature review, [P] a proposal of this stage, [I] inferred.",
        "",
        "## In short",
        "",
    ]
    m, a = S["mrms"], S["all_eras"]
    R = d["point_rates"]
    names = d.get("station_names", {})
    mall = m["table"][-1]
    aall = a["table"][-1]
    w += [
        f"- A **joint event** is a gust station and a convective day on which a radar hail swath (MESH ≥ 19 mm) comes within "
        f"{P['radius_km']:g} km of the station (J1). The study area holds {d['stations']['in_study_area']} gust stations; "
        f"{E['all']:,} joint events over 1998-2025, {E['by_era'].get('mrms_aws', 0) + E['by_era'].get('mrms_isu', 0):,} of them in the MRMS era.",
        f"- MRMS era: of {mall['events']:,} joint events with a known gust, {_pct(mall['share_wind_trigger_high'])} reached "
        f"{th['wind_trigger_high']['ms']:g} m/s (37.3 mph, a wind-stow trigger), {_pct(mall['share_vde_hail_stow'])} reached "
        f"{th['vde_hail_stow']['ms']:g} m/s (67 mph, VDE's hail-stow design check) and {_pct(mall['share_rohr_flat'])} reached 40 m/s.",
        f"- All eras: {_pct(aall['share_wind_trigger_high'])}, {_pct(aall['share_vde_hail_stow'])} and {_pct(aall['share_rohr_flat'])} of {aall['events']:,}.",
        f"- J4 check (MESH 55-65 mm against 67 mph): MRMS era {m['j4']['gust_at_or_above_67mph']} of {m['j4']['mesh_55_65_events']} events; "
        f"all eras {a['j4']['gust_at_or_above_67mph']} of {a['j4']['mesh_55_65_events']}.",
        f"- At a point in the study area ({R['years'][0]}-{R['years'][1]}, {R['station_years']} station-years): hail-stow weather "
        f"(MESH ≥ 19 mm within {P['radius_km']:g} km) {R['hail_stow_events_per_year']:.1f} times a year; with a gust of 37.3 mph or more "
        f"{R['with_wind_trigger_high_per_year']:.1f} times; with 67 mph or more {R['with_vde_hail_stow_per_year']:.2f} times a year (about once in "
        f"{1 / R['with_vde_hail_stow_per_year']:.0f} years).",
        f"- Reading [I]: under **hail first**, the gust that comes with the hail reaches VDE's 67 mph in {_pct(mall['share_vde_hail_stow'])} "
        f"of hail-stow events (MRMS era; {_pct(S['timed']['cases']['hail_first']['gust_at_or_above_vde_67mph']['share'])} of the timed "
        f"events with a gust peak); under **wind first**, a 37.3 mph trigger takes the tracker out of hail stow in "
        f"{_pct(mall['share_wind_trigger_high'])} of them. Which rule a plant runs moves far more events than the tracker's "
        "strength in hail stow does. Point gusts miss downbursts between stations, so these shares are lower bounds for the "
        "gust a plant sees.",
        "",
        "## 1. How events are matched (J1)",
        "",
        f"- Radius {P['radius_km']:g} km and window ±{P['window_min']:g} min [L] review §A6. The swaths are daily (12 to 12 UTC), so "
        "matching is by convective day; the station's largest thunderstorm peak of that day is the event's gust "
        "(3-s gust at 10 m, open terrain, from the wind build).",
        f"- Gust states: {', '.join(f'{k} {v:,}' for k, v in E['by_gust_state'].items())}. `below_floor`: the station wrote "
        f"peak-wind remarks that year but none that day, taken as under {P['floor_ms']:g} m/s [P]; `not_measured` (a year "
        "without peak-wind remarks, W-e) is left out.",
        "- Timing (MRMS from 2020-10-14, daytime hours 12-03 UTC only): the pixel with the largest daytime MESH within the "
        "radius gives the hour of its maximum; the event is *coincident* when the gust falls from 90 min before to 30 min after "
        f"the end of that hour [P]. States: {', '.join(f'{k} {v:,}' for k, v in E['by_timing_mrms_aws'].items())}. Gust time "
        f"minus the end of the MESH hour: median {_v(d['timing_lag_min']['median'])} min (10th to 90th percentile "
        f"{_v(d['timing_lag_min']['q10'])} to {_v(d['timing_lag_min']['q90'])}; n = {d['timing_lag_min']['n']}).",
        "- MYRORSS MESH (1998-2011) is used as recorded here, without the era map of Stage R, so its classes are not "
        "directly comparable with MRMS [P]; the MRMS sample is the main one.",
        "",
        "## 2. Gust given hail (MRMS era, main)",
        "",
        *_table(m["table"]),
        "",
        "Thresholds: "
        + "; ".join(f"{v['ms']:g} m/s = {v['label']} {v['tag']}" for v in th.values())
        + ".",
        "",
        "## 3. All eras and the timed events",
        "",
        "All eras (1998-2025):",
        "",
        *_table(a["table"]),
        "",
        "Timed and coincident (MRMS, daytime). Only days with a gust peak can be timed, so this sample has no "
        "`below_floor` days and its shares are conditional on a peak of 25 kt or more; compare its medians and upper "
        "shares with §2, not its lower ones:",
        "",
        *_table(S["timed"]["table"]),
        "",
        "## 4. Stow cases (J2)",
        "",
        "| Sample | Hail-stow events | Hail first: gust ≥ 67 mph | Hail first: gust ≥ 40 m/s | Wind first: leaves hail stow at 30 mph | at 37.3 mph | at 37.3 mph with MESH ≥ 45 mm |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, label in (
        ("mrms", "MRMS era"),
        ("all_eras", "All eras"),
        ("myrorss", "MYRORSS (raw MESH)"),
        ("timed", "Timed, coincident"),
    ):
        c = S[name]["cases"]
        hf, wf = c["hail_first"], c["wind_first"]
        w.append(
            f"| {label} | {c['hail_stow_events']:,} | {_pct(hf['gust_at_or_above_vde_67mph']['share'])} | "
            f"{_pct(hf['gust_at_or_above_rohr_40ms']['share'])} | {_pct(wf['leaves_hail_stow_at_30mph']['share'])} | "
            f"{_pct(wf['leaves_hail_stow_at_37_3mph']['share'])} | {_pct(wf['and_mesh_45mm_or_more_at_37_3mph']['share'])} |"
        )
    w += [
        "",
        "- **Hail first** (VDE: hail stow over wind stow where the maker allows [S]; one Arkansas operator's rule [S]): the "
        "tracker holds its hail-stow tilt; the conflict is a gust above what it can hold there. No critical speed at a stowed "
        "tilt is published [I]; 67 mph is VDE's design check, 40 m/s Rohr's flat-stow bound at panel height [S].",
        "- **Wind first**: the tracker leaves hail stow when the gust reaches its wind-stow trigger (30 to 37.3 mph in "
        "Sandia's modelled sensor strategies [S]) and the hail falls on modules near flat.",
        "- The two shares are not exclusive outcomes of one plant; they are the same events read under two rules.",
        "",
        "## 5. J4 check",
        "",
        "VDE's Fort Bend example: a tracker in hail stow must hold 67 mph, after a safety factor, to resist 55-65 mm hail [S]. "
        "The example's sizes are observed hail; MESH overstates most observed sizes, so MESH 55-65 mm is a stronger storm "
        "class than the example's [I].",
        "",
        "| Sample | Events, MESH 55-65 mm | Gust ≥ 67 mph | Largest gust (m/s) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, label in (("mrms", "MRMS era"), ("all_eras", "All eras")):
        j = S[name]["j4"]
        w.append(
            f"| {label} | {j['mesh_55_65_events']} | {j['gust_at_or_above_67mph']} | {_v(j['largest_gust_ms'])} |"
        )
    w += [
        "",
        "## 6. Largest gusts in joint events",
        "",
        "The largest peaks come through the wind build's checks (corroboration, review rule); the MYRORSS-era ones "
        "are untimed and may come from another storm the same day.",
        "",
        "| Station | Day | Era | MESH (mm) | Gust (m/s) | Peak (kt) | Timing |",
        "| --- | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for r in d["largest_gusts"]:
        w.append(
            f"| {names.get(r['station'], '')} ({r['station']}) | {r['day']} | {r['era']} | {r['mesh_mm']} | {r['gust_ms']} | {r['gust_kt']} | {r['timing']} |"
        )
    w += [
        "",
        "## 7. How often at a point",
        "",
        f"Full AWS years {R['years'][0]}-{R['years'][1]}, study-area stations, years with peak-wind remarks only "
        f"({R['station_years']} station-years). A station's {P['radius_km']:g}-km disc is about 1,257 km², far larger than a plant, "
        "so these are rates of storms near a point, not of hail on an array [I].",
        "",
        "| Per station and year | Events |",
        "| --- | ---: |",
        f"| Hail-stow weather (MESH ≥ 19 mm within the radius) | {R['hail_stow_events_per_year']} |",
        f"| … with MESH ≥ 45 mm | {R['mesh_45_or_more_per_year']} |",
        *[
            f"| … with a gust ≥ {th[k]['ms']:g} m/s ({th[k]['label'].split(':')[0]}) | {R[f'with_{k}_per_year']} |"
            for k in th
        ],
        "",
        "## 8. For V.1: gust given MESH",
        "",
        "`conditional_gust_given_mesh_mrms` in the data file gives, per MESH class, the share of events below the reporting "
        "floor and quantiles of the peaks: V.1 draws the gust of a transposed swath from it (with the impact angle from the "
        "gust and the stow face, V3).",
        "",
        "| MESH (mm) | Events | Below floor | q50 | q90 | q99 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in d["conditional_gust_given_mesh_mrms"]:
        q = r["peak_quantiles_ms"] or {}
        w.append(
            f"| {r['mesh_class']} | {r['events']} | {_pct(r['share_below_floor'])} | {_v(q.get('q50'))} | {_v(q.get('q90'))} | {_v(q.get('q99'))} |"
        )
    w += [
        "",
        "## 9. Limits",
        "",
        "- Point gusts: a station records the gust where it stands; a downburst a few km away is missed, so the gust a plant "
        "under the swath sees can be larger [I]. Shares above thresholds are lower bounds in that sense.",
        "- Day-level matching outside the timed sample: the gust can come from another storm the same day.",
        "- Gust and thresholds are taken as the same quantity (3-s, 10 m) [P]; VDE does not state its reference, Rohr's is at "
        "panel height, Sandia's peak is the 5-min maximum of 3-s samples.",
        "- Regional screening: results are pooled over the study area's stations; they are not plant-specific.",
        "",
        "## 10. Decisions (Yuri, 2026-12-15)",
        "",
        "- J-b, agreed: the MRMS-era conditional gust table (§8) is V.1's input, with all eras as the sensitivity.",
        "- J-c, agreed: hail first and wind first are two cases in V.1 and the measures (M), not a probability, until an "
        "operator's rule is sourced for a given plant.",
        "",
        "## 11. Rebuild",
        "",
        "`just joint` (after `just wind` and `just radar-r-north`); offline, under a minute.",
        "",
    ]
    return "\n".join(w)


def write(d: dict[str, Any], path: Path, data_path: Path) -> None:
    import os
    import tempfile

    text = render(d, data_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part.md")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(tmp, path)
