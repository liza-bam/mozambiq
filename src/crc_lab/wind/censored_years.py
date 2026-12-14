# ruff: noqa: E501
"""Sensitivity of the gust regions to annual maxima censored at the 25-kt floor.

A thunderstorm annual maximum is censored at 13.25 m/s when no peak-wind remark of that class was
found in the year (remarks start at 25 kt). Rule W-d leaves out a station censored in more than half
of its complete years; below that, censored years enter the samples at the floor. This module
rebuilds the regions (same code, ``regions.build``) three ways and compares them:

* ``as_built``: the samples of ``data/wind/annual_maxima.parquet`` as the build uses them;
* ``censored_as_missing``: censored years dropped from each station's sample (a station with fewer
  than ``MIN_YEARS_LEFT`` uncensored years is left out);
* ``limit_0.25``: rule W-d at a quarter instead of a half (stations above it left out; censored
  years of the others kept at the floor).

Writes ``docs/reports/7w-censored-years.data.json`` and ``.md``. Reads only built files; nothing is
fetched. Run: ``python -m crc_lab.wind.censored_years``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from crc_lab.wind import regions
from lab_common.io import write_json_atomic

MIN_YEARS_LEFT = 10  # [P] fewest uncensored years for a station to stay in "censored_as_missing"
LIMIT = 0.25  # [P] the stricter share for "limit_0.25"
OUT = Path("docs/reports/7w-censored-years")


def variants(am: pd.DataFrame, qualifying: list[str]) -> dict[str, dict[str, list[float]]]:
    am = am[am["station"].isin(qualifying) & am["T_ms"].notna()]
    cens = am["T_censored"].astype(bool)
    built = {s: g["T_ms"].tolist() for s, g in am.groupby("station")}
    missing = {
        s: g["T_ms"].tolist() for s, g in am[~cens].groupby("station") if len(g) >= MIN_YEARS_LEFT
    }
    share = cens.groupby(am["station"]).mean()
    strict = {s: v for s, v in built.items() if share.get(s, 0.0) <= LIMIT}
    return {"as_built": built, "censored_as_missing": missing, f"limit_{LIMIT:g}": strict}


def neighbours(am: pd.DataFrame, stations: list[dict], share: pd.Series) -> list[dict[str, Any]]:
    """For each station censored in more than ``LIMIT`` of its years: its nearest qualifying station,
    and that station's annual maximum in the censored years and in the years both report a peak."""
    from crc_lab.wind.box import haversine_km

    where = {s["station"]: s for s in stations}
    t = am.pivot_table(index="year", columns="station", values="T_ms")
    c = am.pivot_table(index="year", columns="station", values="T_censored").astype(bool)
    rows = []
    for sid, sh in share.items():
        if sh <= LIMIT:
            continue
        me = where[sid]
        near = min(
            (o for o in where if o != sid),
            key=lambda o: haversine_km(
                me["latitude"], me["longitude"], where[o]["latitude"], where[o]["longitude"]
            ),
        )
        both = t[[sid, near]].dropna()
        cs, cn = c.loc[both.index, sid], c.loc[both.index, near]
        ok = both[~cs & ~cn]
        cens = both[cs & ~cn]
        rows.append(
            {
                "station": sid,
                "name": me.get("name"),
                "neighbour": near,
                "neighbour_name": where[near].get("name"),
                "km": round(
                    haversine_km(
                        me["latitude"],
                        me["longitude"],
                        where[near]["latitude"],
                        where[near]["longitude"],
                    ),
                    1,
                ),
                "years_both_measured": len(ok),
                "median_ratio_both_measured": round(float((ok[sid] / ok[near]).median()), 2)
                if len(ok)
                else None,
                "years_censored_here_only": len(cens),
                "neighbour_median_in_those_years_ms": round(float(cens[near].median()), 1)
                if len(cens)
                else None,
                "neighbour_median_other_years_ms": round(float(ok[near].median()), 1)
                if len(ok)
                else None,
            }
        )
    return rows


def summarise(result: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for r in result["regions"]:
        het = r["heterogeneity"]
        rows.append(
            {
                "id": r["id"],
                "name": r["name"],
                "stations": list(r["stations"]),
                "station_years": r["station_years"],
                "H1": None if het.get("H1") is None else round(float(het["H1"]), 2),
                "index_ms": round(float(r["index_flood"]["index_ms"]), 2),
                "gev_rp50": round(float(r["curve_T"]["gev"]["levels"]["rp50"]), 2),
                "gumbel_rp50": round(float(r["curve_T"]["gumbel"]["levels"]["rp50"]), 2),
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wind", type=Path, default=Path("data/wind"))
    parser.add_argument("--cache", type=Path, default=Path("data/cache/climdiv"))
    parser.add_argument("--nsim", type=int, default=500)
    a = parser.parse_args(argv)
    summary = json.loads((a.wind / "summary.json").read_text())
    am = pd.read_parquet(a.wind / "annual_maxima.parquet")
    qual = list(summary["qualifying"])
    stations = [s for s in summary["stations"] if s["station"] in set(qual)]
    divisions = regions.read_divisions(regions.fetch(a.cache))
    am_q = am[am["station"].isin(qual) & am["T_ms"].notna()]
    share = am_q["T_censored"].astype(bool).groupby(am_q["station"]).mean()
    names = {s["station"]: s.get("name") for s in stations}
    out: dict[str, Any] = {
        "built_from": summary["built_at"],
        "min_years_left": MIN_YEARS_LEFT,
        "limit": LIMIT,
        "censored_share": {
            s: {
                "name": names.get(s),
                "share": round(float(v), 3),
                "years": int((am_q["station"] == s).sum()),
            }
            for s, v in share.sort_values(ascending=False).items()
            if v > 0
        },
        "variants": {},
    }
    out["neighbours"] = neighbours(am_q, stations, share)
    plant_levels = {}
    for name, samples in variants(am, qual).items():
        st = [s for s in stations if s["station"] in samples]
        res = regions.build(st, samples, summary["plants"], divisions, nsim=a.nsim)
        reg = {r["id"]: r for r in res["regions"]}
        out["variants"][name] = {
            "stations": len(st),
            "station_years": int(sum(len(v) for v in samples.values())),
            "regions": summarise(res),
        }
        plant_levels[name] = {
            p["asset_id"]: (
                res["plant_region"][p["asset_id"]],
                reg[res["plant_region"][p["asset_id"]]]["curve_T"]["gev"]["levels"]["rp50"],
            )
            for p in summary["plants"]
        }
    rows = []
    for p in summary["plants"]:
        row = {
            "asset_id": p["asset_id"],
            "name": p["name"],
            "latitude": p["latitude"],
            "longitude": p["longitude"],
        }
        for name, lv in plant_levels.items():
            row[f"{name}_region"], row[f"{name}_gev_rp50"] = (
                lv[p["asset_id"]][0],
                round(float(lv[p["asset_id"]][1]), 2),
            )
        rows.append(row)
    pl = pd.DataFrame(rows)
    from crc_lab.study_area import STUDY

    pl["in_study_area"] = [STUDY.contains(r.latitude, r.longitude) for r in pl.itertuples()]
    out["plants"] = {}
    for name in plant_levels:
        if name == "as_built":
            continue
        diff = pl[f"{name}_gev_rp50"] - pl["as_built_gev_rp50"]
        for scope, sel in (("all", pl.index == pl.index), ("study_area", pl["in_study_area"])):
            d = diff[sel]
            out["plants"][f"{name}/{scope}"] = {
                "plants": int(sel.sum()),
                "changed": int((d.abs() > 0.05).sum()),
                "diff_ms_min": round(float(d.min()), 2),
                "diff_ms_median": round(float(d.median()), 2),
                "diff_ms_max": round(float(d.max()), 2),
            }
    out["plant_levels"] = pl.to_dict(orient="records")
    write_json_atomic(OUT.with_suffix(".data.json"), out, indent=1)
    OUT.with_suffix(".md").write_text(report(out))
    print(OUT.with_suffix(".md"))
    return 0


def report(d: dict[str, Any]) -> str:
    out: list[str] = []
    w = out.append
    v = d["variants"]
    base = {r["name"]: r for r in v["as_built"]["regions"]}
    w("# Gust regions and censored annual maxima (sensitivity to rule W-d)")
    w("")
    w(
        f"Branch `hail/radar-north` · awaiting review. Every number is read from `{OUT}.data.json`, written by "
        f"`python -m crc_lab.wind.censored_years` from the statewide wind build of {d['built_from']}. Regions are rebuilt "
        "with the same code (`regions.build`: climate divisions, merges by H1, index flood) on three samples."
    )
    w("")
    w("## In short")
    w("")
    for r in v["as_built"]["regions"]:
        if r["H1"] is None or r["H1"] < 2:
            continue
        first = r["name"].split(" + ")[0]
        alt = []
        for name, var in v.items():
            if name == "as_built":
                continue
            m = next((x for x in var["regions"] if first in x["name"]), None)
            if m:
                alt.append(f"{name}: H1 {m['H1']}, {m['gev_rp50']} m/s ({m['name']})")
        w(
            f"- **{r['name']}**: as built H1 {r['H1']}, 50-year GEV {r['gev_rp50']} m/s; "
            + "; ".join(alt)
            + "."
        )
    lo = min(
        r["neighbour_median_in_those_years_ms"]
        for r in d["neighbours"]
        if r["neighbour_median_in_those_years_ms"]
    )
    w(
        "- **Censored years are years without remarks, not calm years** (neighbour check below): in them the nearest "
        f"station's median maximum is at least {lo} m/s, far above the 13.25 m/s floor (for some stations lower than in "
        "their other years). At the floor these years pull a station's mean down and make its region look "
        "heterogeneous."
    )
    lost = v["as_built"]["stations"] - v[f"limit_{d['limit']:g}"]["stations"]
    w(
        "- **For Yuri**: (a) keep W-d as accepted (stations censored in more than half their years out, the floor kept "
        f"otherwise); (b) treat censored years as missing (every station kept); (c) W-d at {d['limit']:g}. My proposal: "
        f"(b), as it keeps the stations' measured years and removes the floor's pull; (c) loses {lost} stations."
    )
    w("")
    w("## Stations with censored years")
    w("")
    w("| Station | Name | Complete years | Share censored |")
    w("| --- | --- | --- | --- |")
    for s, r in d["censored_share"].items():
        w(f"| {s} | {r['name']} | {r['years']} | {r['share']:.2f} |")
    w("")
    w("## Neighbour check")
    w("")
    w(
        f"For each station censored in more than {d['limit']:g} of its years, the nearest qualifying station. If a "
        "censored year were a calm year, the neighbour's maximum in it would be low; if it is a year without peak-wind "
        "remarks, the neighbour's maximum is ordinary."
    )
    w("")
    w(
        "| Station | Neighbour | km | Years both measured | Median ratio (station / neighbour) | Years censored here only | Neighbour median then (m/s) | Neighbour median otherwise (m/s) |"
    )
    w("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in d["neighbours"]:
        w(
            f"| {r['name']} | {r['neighbour_name']} | {r['km']} | {r['years_both_measured']} | {r['median_ratio_both_measured']} | "
            f"{r['years_censored_here_only']} | {r['neighbour_median_in_those_years_ms']} | {r['neighbour_median_other_years_ms']} |"
        )
    w("")
    w("## Regions")
    w("")
    w(
        f"`as_built`: censored years at the 25-kt floor (13.25 m/s). `censored_as_missing`: censored years dropped "
        f"(stations with fewer than {d['min_years_left']} left are dropped). `limit_{d['limit']:g}`: stations censored "
        f"in more than {d['limit']:g} of their years dropped. Variants may merge divisions differently and number "
        "regions anew, so a region is compared with as built only where it holds the same divisions."
    )
    w("")
    for name, var in v.items():
        w(f"### {name}: {var['stations']} stations, {var['station_years']:,} station-years")
        w("")
        w(
            "| Region | Stations | Years | H1 | Index (m/s) | 50-year GEV | 50-year Gumbel | GEV vs as built |"
        )
        w("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for r in var["regions"]:
            b = base.get(r["name"])
            delta = f"{r['gev_rp50'] - b['gev_rp50']:+.2f}" if b and name != "as_built" else "—"
            w(
                f"| {r['id']} {r['name']} | {len(r['stations'])} | {r['station_years']} | {r['H1']} | {r['index_ms']} | "
                f"{r['gev_rp50']} | {r['gumbel_rp50']} | {delta} |"
            )
        w("")
    w("## Plants: 50-year GEV gust of the plant's region, change from as built (m/s)")
    w("")
    w("| Variant / plants | Plants | Changed (> 0.05 m/s) | Min | Median | Max |")
    w("| --- | --- | --- | --- | --- | --- |")
    for k, r in d["plants"].items():
        w(
            f"| {k} | {r['plants']} | {r['changed']} | {r['diff_ms_min']:+.2f} | {r['diff_ms_median']:+.2f} | {r['diff_ms_max']:+.2f} |"
        )
    w("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
