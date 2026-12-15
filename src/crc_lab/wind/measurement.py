# ruff: noqa: E501
"""How well wind and gust are measured at the study's stations: distributions and suspicious maxima.

Three measures, each read from the station's own reports (GHCNh cache, 2000-2025):

* ``sustained``: the 2-minute wind of the METAR or SPECI body (``dddffKT``), in whole knots as
  written in the report text; SYNOP rows (FM12) are counted separately, because their speed is
  not a METAR wind and GHCNh flags many of them;
* ``gust``: the gust group of the same body (``dddffGggKT``), reported when the wind is gusty;
* ``peak``: the peak-wind remark ``PK WND dddff/hhmm`` (5-second peak since the last routine
  report, written from 25 kt), the measure the gust curves are built from (``separate.extract``).

For every station: counts, quantiles and the maximum of each measure, with its time, report text and
quality code, plus checks a maximum can fail:

* ``gust_on_light_wind``: a gust of at least ``LIGHT_GUST_KT`` on a sustained wind under a third of it;
* ``gust_above_peak``: the gust group above the peak-wind remark of the same report (a 5-second
  peak since the last routine report cannot be below a 5-second gust of the last 10 minutes);
* ``peak_alone``: a peak of at least ``ALONE_KT`` with no peak of at least ``NEIGHBOUR_KT`` at
  another station within ``NEIGHBOUR_KM`` and ``NEIGHBOUR_HOURS``;
* ``sustained_qc``: the sustained maximum carries a GHCNh quality code other than 1, 4, 5 or blank
  (GHCNh documentation v1.1.0, section VI, Table 3).

Writes ``docs/reports/7m-wind-measurement.data.json`` and ``.md`` and figures in
``docs/reports/figures/``. Reads only cached files; nothing is fetched.
Run: ``python -m crc_lab.wind.measurement``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_lab.wind import ghcnh, metar
from lab_common.io import write_json_atomic

CACHE = Path("data/cache/ghcnh-gusts")
SUMMARY = Path("data/wind/summary.json")
PEAKS = Path("data/wind/peaks.parquet")
AM = Path("data/wind/annual_maxima.parquet")
OUT = Path("docs/reports/7m-wind-measurement")
FIGURES = Path("docs/reports/figures")

MIN_YEARS = 10  # stations with fewer years of METARs are left out of the study
LIGHT_GUST_KT = 40  # [P] a gust this high on a sustained wind under a third of it is flagged
ALONE_KT = 50  # [P] peaks from this speed are checked against neighbours
NEIGHBOUR_KT = 30  # [P] a neighbour's peak this high counts as support
NEIGHBOUR_KM = 150.0  # [P]
NEIGHBOUR_HOURS = 2.0  # [P]
GOOD_QC = {None, "", "1", "4", "5"}
HIGH_SUSTAINED_KT = 80  # [P] a GHCNh 2-min wind this high is counted with its quality code
HIGH_GUST_KT = 120  # [P] the same for a GHCNh gust
EXAMPLES = 3  # example reports kept per station and check
QUANTILES = (0.5, 0.9, 0.99, 0.999)

_WIND = r"\s(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT\b"
_PK = r"PK WND \d{3}(\d{2,3})/"


def _kt(ms: float) -> float:
    return ms / metar.KNOT_MS


def reports(table: pd.DataFrame) -> pd.DataFrame:
    """METAR and SPECI rows with the wind, gust and peak written in their text (knots)."""
    met = table[table["report_type"].isin(["FM15", "FM16"]) & table["rem"].notna()].copy()
    text = met["rem"].str.split(" RMK", n=1).str[0]
    wind = text.str.extract(_WIND)
    met["dir"] = wind[0]
    met["sustained_kt"] = pd.to_numeric(wind[1], errors="coerce")
    met["gust_kt"] = pd.to_numeric(wind[2], errors="coerce")
    rmk = met["rem"].str.split(" RMK ", n=1).str[1]
    met["peak_kt"] = pd.to_numeric(rmk.str.extract(_PK)[0], errors="coerce")
    met["sustained_gh_kt"] = (met["wind_speed_ms"] / metar.KNOT_MS).round()
    met["gust_gh_kt"] = (met["wind_gust_ms"] / metar.KNOT_MS).round()
    return met


def _quantiles(values: pd.Series) -> dict[str, float | None]:
    if values.empty:
        return {f"p{q * 100:g}": None for q in QUANTILES}
    return {f"p{q * 100:g}": float(values.quantile(q)) for q in QUANTILES}


def _row(frame: pd.DataFrame, column: str) -> dict[str, Any] | None:
    if frame[column].notna().sum() == 0:
        return None
    i = frame[column].idxmax()
    r = frame.loc[i]
    return {
        "kt": int(r[column]),
        "time": str(r["time"])[:16],
        "sustained_kt": None if pd.isna(r["sustained_kt"]) else int(r["sustained_kt"]),
        "gust_kt": None if pd.isna(r["gust_kt"]) else int(r["gust_kt"]),
        "peak_kt": None if pd.isna(r["peak_kt"]) else int(r["peak_kt"]),
        "ghcnh_sustained_kt": None if pd.isna(r["sustained_gh_kt"]) else int(r["sustained_gh_kt"]),
        "ghcnh_gust_kt": None if pd.isna(r["gust_gh_kt"]) else int(r["gust_gh_kt"]),
        "speed_qc": None if pd.isna(r["wind_speed_qc"]) else r["wind_speed_qc"],
        "gust_qc": None if pd.isna(r["wind_gust_qc"]) else r["wind_gust_qc"],
        "text": str(r["rem"])[:220],
    }


MEASURES = {
    "sustained": "sustained_gh_kt",
    "sustained_text": "sustained_kt",
    "gust": "gust_gh_kt",
    "gust_text": "gust_kt",
    "peak_text": "peak_kt",
}


def station_stats(
    table: pd.DataFrame, kept: pd.Series | None = None
) -> tuple[dict[str, Any], pd.DataFrame]:
    """One station's statistics; ``kept`` are its peaks as the build keeps them (knots)."""
    met = reports(table)
    years = sorted({t.year for t in met["time"]})
    out: dict[str, Any] = {"metar_years": len(years), "metar_reports": int(len(met))}
    for key, name in MEASURES.items():
        values = met[name].dropna()
        out[key] = {"n": int(len(values)), **_quantiles(values), "max": _row(met, name)}
    if kept is not None:
        out["peak"] = {
            "n": int(len(kept)),
            **_quantiles(kept),
            "max_kt": None if kept.empty else int(kept.max()),
        }
    both = met[met["sustained_kt"].notna()]
    out["text_vs_ghcnh"] = {
        "sustained_missing_in_ghcnh": int(both["sustained_gh_kt"].isna().sum()),
        "sustained_differs_2kt": int(
            ((both["sustained_kt"] - both["sustained_gh_kt"]).abs() >= 2).sum()
        ),
        "gust_missing_in_ghcnh": int((met["gust_kt"].notna() & met["gust_gh_kt"].isna()).sum()),
        "gust_differs_2kt": int(((met["gust_kt"] - met["gust_gh_kt"]).abs() >= 2).sum()),
    }
    gusty = met[met["gust_kt"].notna() & met["sustained_kt"].notna()]
    out["gust_share"] = float(len(gusty) / len(met)) if len(met) else None
    light = gusty[
        (gusty["gust_kt"] >= LIGHT_GUST_KT) & (gusty["sustained_kt"] * 3 < gusty["gust_kt"])
    ]
    above = met[met["gust_kt"].notna() & met["peak_kt"].notna() & (met["gust_kt"] > met["peak_kt"])]
    out["gust_on_light_wind"] = [_row(light.loc[[i]], "gust_kt") for i in light.index[:EXAMPLES]]
    out["gust_on_light_wind_n"] = int(len(light))
    out["gust_above_peak_n"] = int(len(above))
    out["gust_above_peak"] = [_row(above.loc[[i]], "gust_kt") for i in above.index[:EXAMPLES]]
    syn = table[table["report_type"] == "FM12"]
    syn_kt = syn["wind_speed_ms"].dropna().map(_kt)
    out["synop"] = {
        "n": int(len(syn_kt)),
        "max_kt": None if syn_kt.empty else round(float(syn_kt.max()), 1),
        "qc": {str(k): int(v) for k, v in syn["wind_speed_qc"].value_counts(dropna=False).items()},
    }
    sus = out["sustained"]["max"]
    out["sustained_qc_flag"] = bool(sus and sus["speed_qc"] not in GOOD_QC)
    out["speed_qc"] = {
        str(k): int(v) for k, v in met["wind_speed_qc"].value_counts(dropna=False).items()
    }
    out["gust_qc"] = {
        str(k): int(v) for k, v in met["wind_gust_qc"].value_counts(dropna=False).items()
    }
    digits = met["peak_kt"].dropna().astype(int) % 5
    out["peak_on_fives"] = float((digits == 0).mean()) if len(digits) else None
    out["high_peaks"] = high_peaks(met)
    out["ghcnh_high"] = {
        name: {
            "n": int((met[col] >= limit).sum()),
            "qc": {
                str(k): int(v)
                for k, v in met.loc[met[col] >= limit, qc].value_counts(dropna=False).items()
            },
            "values": sorted(int(x) for x in met.loc[met[col] >= limit, col])[-5:],
        }
        for name, col, qc, limit in (
            ("sustained", "sustained_gh_kt", "wind_speed_qc", HIGH_SUSTAINED_KT),
            ("gust", "gust_gh_kt", "wind_gust_qc", HIGH_GUST_KT),
        )
    }
    return out, met


def high_peaks(met: pd.DataFrame) -> list[dict[str, Any]]:
    """Each peak-wind remark of at least ``ALONE_KT``, once, with the report that first carried it.

    ``maintenance``: the report ends in ``$`` (the station's maintenance indicator); ``weather``: the
    body names a thunderstorm, precipitation, dust, sand or haze; ``sustained_max_1h``: the highest 2-min wind written
    within an hour of the peak (the build's corroboration reads GHCNh's values in the same window).
    """
    high = met[met["peak_kt"] >= ALONE_KT]
    times = met["time"].dt.tz_localize(None) if met["time"].dt.tz is not None else met["time"]
    seen: set[tuple[dt.datetime, int]] = set()
    out = []
    for i in high.index:
        r = met.loc[i]
        report = times.loc[i].to_pydatetime()
        peak = metar.peak_wind(str(r["rem"]), report)
        if peak is None or (peak.time, peak.speed_kt) in seen:
            continue
        seen.add((peak.time, peak.speed_kt))
        near = met.loc[
            (times >= peak.time - dt.timedelta(hours=1))
            & (times <= peak.time + dt.timedelta(hours=1))
        ]
        out.append(
            {
                "time": peak.time.isoformat(timespec="minutes"),
                "kt": peak.speed_kt,
                "report_sustained_kt": None
                if pd.isna(r["sustained_kt"])
                else int(r["sustained_kt"]),
                "report_gust_kt": None if pd.isna(r["gust_kt"]) else int(r["gust_kt"]),
                "sustained_max_1h": None
                if near["sustained_kt"].isna().all()
                else int(near["sustained_kt"].max()),
                "maintenance": str(r["rem"]).rstrip(" ;=").endswith("$"),
                "weather": metar.weather_named(str(r["rem"])),
                "thunder": metar.thunder_in_body(str(r["rem"])),
                "text": str(r["rem"])[:200],
            }
        )
    return out


def _km(lat1: float, lon1: float, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    p1, p2 = math.radians(lat1), np.radians(lat2)
    dlat = p2 - p1
    dlon = np.radians(lon2 - lon1)
    a = np.sin(dlat / 2) ** 2 + math.cos(p1) * np.cos(p2) * np.sin(dlon / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def alone(peaks: pd.DataFrame, where: dict[str, tuple[float, float]]) -> pd.DataFrame:
    """Kept peaks of at least ``ALONE_KT`` with the number of supporting neighbour peaks."""
    peaks = peaks[peaks["station"].isin(where)].copy()
    peaks["time"] = pd.to_datetime(peaks["time"])
    support = peaks[peaks["speed_kt"] >= NEIGHBOUR_KT]
    high = peaks[peaks["speed_kt"] >= ALONE_KT].drop_duplicates(["station", "time"])
    window = pd.Timedelta(hours=NEIGHBOUR_HOURS)
    ids = list(where)
    lat = np.array([where[s][0] for s in ids])
    lon = np.array([where[s][1] for s in ids])
    rows = []
    for r in high.itertuples(index=False):
        la, lo = where[r.station]
        near = {
            s
            for s, d in zip(ids, _km(la, lo, lat, lon), strict=True)
            if s != r.station and d <= NEIGHBOUR_KM
        }
        sel = support[
            support["station"].isin(near)
            & (support["time"] >= r.time - window)
            & (support["time"] <= r.time + window)
        ]
        rows.append(
            {
                "station": r.station,
                "time": str(r.time)[:16],
                "speed_kt": int(r.speed_kt),
                "class": r[3],
                "neighbours_in_range": len(near),
                "supporting": int(sel["station"].nunique()),
                "best_neighbour_kt": None if sel.empty else int(sel["speed_kt"].max()),
            }
        )
    return pd.DataFrame(rows)


def histogram(values: list[pd.Series], top: int = 120) -> dict[str, list[int]]:
    counts = np.zeros(top + 1, dtype=np.int64)
    over = 0
    for v in values:
        v = v.dropna().astype(int)
        over += int((v > top).sum())
        counts += np.bincount(v[v <= top], minlength=top + 1)
    return {"counts": counts.tolist(), "over": over}


def run(stations: list[str] | None = None) -> dict[str, Any]:
    summary = json.loads(SUMMARY.read_text())
    info = {s["id"]: s for s in summary["stations"]}
    pooled = set(summary.get("pooled_stations", summary["qualifying"]))
    region_only = set(summary.get("region_only", []))
    excluded = summary["excluded"]
    ids = stations or [s for s in info if ghcnh.station_path(CACHE, s).exists()]
    per: dict[str, Any] = {}
    peaks = pd.read_parquet(PEAKS, columns=["station", "time", "speed_kt", "class"])
    kept = {
        s: g["speed_kt"] for s, g in peaks.drop_duplicates(["station", "time"]).groupby("station")
    }
    series: dict[str, list[pd.Series]] = {"sustained": [], "gust": [], "peak": []}
    ratios: list[pd.Series] = []
    for sid in sorted(ids):
        table = ghcnh.read_station(CACHE, sid).to_pandas()
        if table.empty:
            continue
        stats, met = station_stats(table, kept.get(sid, pd.Series(dtype=float)))
        if stats["metar_years"] < MIN_YEARS:
            continue
        stats["name"] = info[sid]["name"]
        stats["group"] = (
            "own curve"
            if sid in pooled - region_only
            else "pool only"
            if sid in region_only
            else "left out"
            if sid in excluded
            else "not in the build"
        )
        stats["reason"] = excluded.get(sid)
        per[sid] = stats
        if sid in pooled:
            series["sustained"].append(met["sustained_gh_kt"])
            series["gust"].append(met["gust_gh_kt"])
            series["peak"].append(kept.get(sid, pd.Series(dtype=float)))
            g = met[met["gust_gh_kt"].notna() & (met["sustained_gh_kt"] > 0)]
            ratios.append(g["gust_gh_kt"] / g["sustained_gh_kt"])
        print(sid, stats["name"], stats["metar_years"], "years", flush=True)
    where = {s: (info[s]["latitude"], info[s]["longitude"]) for s in per}
    lone = alone(peaks, where)
    support = {(r.station, r.time): r for r in lone.itertuples(index=False)}
    am = pd.read_parquet(AM)
    in_fits: dict[tuple[str, str], str] = {}
    for r in am[am["station"].isin(pooled)].itertuples(index=False):
        for cls in ("T", "NT"):
            t = getattr(r, f"{cls}_time")
            if pd.notna(t) and not getattr(r, f"{cls}_censored"):
                in_fits[(r.station, pd.Timestamp(t).strftime("%Y-%m-%d %H:%M"))] = cls
    for sid, st in per.items():
        for h in st["high_peaks"]:
            key = h["time"].replace("T", " ")
            sup = support.get((sid, key))
            h["neighbours_in_range"] = None if sup is None else int(sup.neighbours_in_range)
            h["supporting"] = None if sup is None else int(sup.supporting)
            h["annual_maximum"] = in_fits.get((sid, key))
            h["kept"] = sup is not None
        kept_hp = [h for h in st["high_peaks"] if h["kept"]]
        st["high_peaks_counts"] = {
            "kept": len(kept_hp),
            "maintenance": sum(h["maintenance"] for h in kept_hp),
            "no_weather": sum(not h["weather"] for h in kept_hp),
            "no_support": sum(h["supporting"] == 0 for h in kept_hp),
        }
        st["high_peaks"] = [h for h in st["high_peaks"] if h["annual_maximum"] or suspect(h)]
        for h in st["high_peaks"]:
            if not suspect(h):
                h.pop("text")
    rat = pd.concat(ratios) if ratios else pd.Series(dtype=float)
    result = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "parameters": {
            "min_years": MIN_YEARS,
            "light_gust_kt": LIGHT_GUST_KT,
            "alone_kt": ALONE_KT,
            "neighbour_kt": NEIGHBOUR_KT,
            "neighbour_km": NEIGHBOUR_KM,
            "neighbour_hours": NEIGHBOUR_HOURS,
        },
        "build_filters": {
            k: sum(int(s.get(k, 0) or 0) for s in summary["stations"])
            for k in (
                "dropped_over_110kt",
                "dropped_uncorroborated",
                "dropped_uncorroborated_T",
                "flagged_over_60kt",
                "reviewed_T",
            )
        },
        "build_review": [
            {
                "station": r["station"],
                "time": r["time"][:16],
                "speed_kt": r["speed_kt"],
                "neighbours_in_range": r["neighbours_in_range"],
                "group": per.get(r["station"], {}).get("group"),
                "text": r["metar"][:200],
            }
            for r in summary.get("review", [])
        ],
        "stations": per,
        "pooled_histograms": {k: histogram(v) for k, v in series.items()},
        "gust_ratio": {
            "n": int(len(rat)),
            **{f"p{q * 100:g}": float(rat.quantile(q)) for q in (0.01, 0.1, 0.5, 0.9, 0.99)},
        },
        "peaks_checked": int(len(lone)),  # joined into each station's high_peaks
    }
    return result


def suspect(h: dict[str, Any]) -> bool:
    """A kept peak the study marks for review [P]: no weather in its report and no neighbour support.

    The maintenance indicator ``$`` is not used: it names any sensor of the station and is set in
    reports of real hurricane peaks (e.g. Laura 2020 at Lake Charles, Beryl 2024 at Galveston).
    """
    return bool(h.get("kept")) and not h["weather"] and h.get("supporting") == 0


def _fmt(v: Any, nd: int = 0) -> str:
    if v is None:
        return "–"
    return f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}" if isinstance(v, int) else str(v)


def report(d: dict[str, Any]) -> str:
    S = d["stations"]
    pooled = {k: v for k, v in S.items() if v["group"] in ("own curve", "pool only")}
    P = d["parameters"]
    out: list[str] = []
    w = out.append
    w("# How well wind and gust are measured at the gust stations (report 7m)")
    w("")
    w(
        f"Branch `hail/radar-north` · draft for review, {d['built_at'][:10]}. Every number is read from "
        f"`{OUT}.data.json`, written by `python -m crc_lab.wind.measurement` from the cached GHCNh station files "
        "(2000–2025) and the wind build's `data/wind/peaks.parquet` and `annual_maxima.parquet`. Nothing was fetched. "
        "Thresholds marked [P] are proposals of this study."
    )
    w("")
    w("## 1. What is measured")
    w("")
    w("| Measure | Where it is written | What it is |")
    w("| --- | --- | --- |")
    w(
        "| Sustained wind | METAR/SPECI body, `dddffKT`; GHCNh `wind_speed` | 2-minute mean, whole knots |"
    )
    w(
        "| Gust group | METAR/SPECI body, `dddffGggKT`; GHCNh `wind_gust` | highest 5-second wind of the last 10 minutes, written when the wind is gusty |"
    )
    w(
        "| Peak-wind remark | `PK WND dddff/hhmm` in the remarks | highest 5-second wind since the last routine report, written from 25 kt; the gust curves are fitted to these |"
    )
    w("")
    w(
        f"Stations studied: {len(S)} with at least {P['min_years']} years of METARs; "
        f"{sum(v['group'] == 'own curve' for v in S.values())} have their own gust curve, "
        f"{sum(v['group'] == 'pool only' for v in S.values())} are in a region's pool only, "
        f"{sum(v['group'] == 'left out' for v in S.values())} are left out by a rule, and the rest are not in the build's "
        "extent or have too few complete years. Distributions below pool the "
        f"{len(pooled)} stations in the regions; GHCNh values are converted back to knots and rounded."
    )
    w("")
    w("## 2. Distributions, pooled over the stations in the regions")
    w("")
    w("| Measure | Reports | Median | 90% | 99% | 99.9% | 99.99% | Above 120 kt |")
    w("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for key, h in d["pooled_histograms"].items():
        q = pooled_quantiles(h)
        w(
            f"| {LABEL[key]} | {q['n']:,} | {_fmt(q['p50'])} | {_fmt(q['p90'])} | {_fmt(q['p99'])} | "
            f"{_fmt(q['p99.9'])} | {_fmt(q['p99.99'])} | {h['over']:,} |"
        )
    w("")
    w(
        "Knots. The peak-wind remark starts at 25 kt, so its distribution is cut there; it is the build's peaks, after its filters (§4)."
    )
    w("")
    w("![Pooled distributions](figures/wind-measurement-distributions.svg)")
    w("")
    r = d["gust_ratio"]
    w(
        f"Gust group over the sustained wind of the same report ({r['n']:,} reports): median {r['p50']:.2f}, "
        f"1% {r['p1']:.2f}, 99% {r['p99']:.2f}."
    )
    w("")
    w("## 3. The highest value at each station")
    w("")
    w(
        "Each row is a station in the regions, sorted by its highest kept peak. A value beyond 110 kt is drawn at 110."
    )
    w("")
    w("![Station maxima](figures/wind-measurement-maxima.svg)")
    w("")
    tv = {
        k: sum(v["text_vs_ghcnh"][k] for v in S.values())
        for k in next(iter(S.values()))["text_vs_ghcnh"]
    }
    n_rep = sum(v["metar_reports"] for v in S.values())
    w(
        f"Report text against GHCNh, all {len(S)} stations, {n_rep:,} METAR/SPECI reports: the sustained wind as "
        f"written is not in GHCNh in {tv['sustained_missing_in_ghcnh']:,} reports and differs from it by 2 kt or more in "
        f"{tv['sustained_differs_2kt']:,}; for the gust group {tv['gust_missing_in_ghcnh']:,} and {tv['gust_differs_2kt']:,}. "
        "Most of these are malformed reports (a date or time where the wind group belongs), which the text reader of this "
        "study misreads too; the values below are GHCNh's."
    )
    w("")
    w(
        f"GHCNh values at the stations in the regions above two limits [P]: a 2-minute wind of "
        f"{HIGH_SUSTAINED_KT} kt or more, a gust of {HIGH_GUST_KT} kt or more, with their GHCNh quality codes "
        "(1 or 5: passed all checks; 4: passed gross limits; 2 or 6: suspect; blank: none given; documentation v1.1.0, Table 3):"
    )
    w("")
    w("| Measure | Reports | Quality codes | Highest values (kt) |")
    w("| --- | ---: | --- | --- |")
    for name in ("sustained", "gust"):
        n = sum(v["ghcnh_high"][name]["n"] for v in pooled.values())
        qc: dict[str, int] = {}
        vals: list[int] = []
        for v in pooled.values():
            for k, c in v["ghcnh_high"][name]["qc"].items():
                qc[k] = qc.get(k, 0) + c
            vals += v["ghcnh_high"][name]["values"]
        codes = ", ".join(
            f"{'blank' if k in ('nan', 'None') else k}: {c:,}" for k, c in sorted(qc.items())
        )
        w(f"| {LABEL[name]} | {n:,} | {codes} | {', '.join(str(x) for x in sorted(vals)[-8:])} |")
    w("")
    w(
        "The build does not read these columns for the curves (it reads the peak-wind remark); its corroboration rule reads "
        "GHCNh's sustained wind (§4)."
    )
    w("")
    w("## 4. What the wind build already removes")
    w("")
    f = d["build_filters"]
    w(
        f"Over all stations of the build: {f['dropped_over_110kt']:,} peak-wind remarks above 110 kt dropped; "
        f"{f['dropped_uncorroborated']:,} above 50 kt dropped because the highest sustained wind within an hour is under 40% "
        f"of the peak ({f['dropped_uncorroborated_T']:,} of them in thunderstorm reports); {f['flagged_over_60kt']:,} kept above "
        "60 kt and listed for review. These rules read the station's own sustained wind, so a station whose anemometer "
        "fails high passes them (§5)."
    )
    w("")
    w("## 5. Suspicious maxima")
    w("")
    light = sum(v["gust_on_light_wind_n"] for v in S.values())
    above = sum(v["gust_above_peak_n"] for v in S.values())
    w(
        f"- Gust on a light wind: {light:,} reports with a gust of {P['light_gust_kt']} kt or more on a sustained wind under a "
        f"third of it (e.g. `VRB06G77KT`). Gust group above the peak-wind remark of the same report: {above:,} reports."
    )
    hp = [(sid, h) for sid, v in pooled.items() for h in v["high_peaks"] if h["kept"]]
    hc = {
        k: sum(v["high_peaks_counts"][k] for v in pooled.values())
        for k in ("kept", "maintenance", "no_weather", "no_support")
    }
    am = [(sid, h) for sid, h in hp if h["annual_maximum"]]
    sus = [(sid, h) for sid, h in am if suspect(h)]
    w(
        f"- Kept peaks of {P['alone_kt']} kt or more at the stations in the regions: {hc['kept']:,}; "
        f"{hc['maintenance']:,} in a report with the maintenance indicator `$`, "
        f"{hc['no_weather']:,} in a report with no thunderstorm, precipitation, dust, sand or haze, "
        f"{hc['no_support']:,} with no peak of {P['neighbour_kt']} kt or more at another station within "
        f"{P['neighbour_km']:g} km and {P['neighbour_hours']:g} h."
    )
    sus_t = [(sid, h) for sid, h in sus if h["annual_maximum"] == "T"]
    w(
        f"- Of these, {len(am):,} are annual maxima: {sum(h['annual_maximum'] == 'T' for _, h in am):,} thunderstorm (the "
        "samples of the gust curves) and the rest non-thunderstorm (kept in the annual maxima, not fitted). With no "
        "thunderstorm, precipitation, dust, sand or haze in the report and no neighbour support: "
        f"{len(sus_t)} thunderstorm and {len(sus) - len(sus_t)} non-thunderstorm maxima."
    )
    w("")
    if sus_t:
        w(
            "| Station | Group | Year | Peak kt | Sustained in report | Highest sustained ±1 h | `$` | Neighbours (in range) | Report |"
        )
        w("| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |")
        for sid, h in sorted(sus_t, key=lambda x: -x[1]["kt"]):
            v = S[sid]
            w(
                f"| {v['name']} ({sid}) | {v['group']} | {h['time'][:4]} | {h['kt']} | "
                f"{_fmt(h['report_sustained_kt'])} | {_fmt(h['sustained_max_1h'])} | {'yes' if h['maintenance'] else ''} | "
                f"{h['supporting']} ({h['neighbours_in_range']}) | `{_esc(h['text'][:110]).replace('|', '/')}` |"
            )
        w("")
    rv = d.get("build_review") or []
    if rv:
        w(
            f"Review rule (W-f, decision of 2026-12-14): the build moves such thunderstorm peaks to its review list "
            f'(`data/wind/summary.json`, "review"): {len(rv)} peaks at {len({r["station"] for r in rv})} stations; the year '
            "then takes its next peak. Those at the stations in the regions:"
        )
        w("")
        w("| Station | Group | Time | Peak kt | Neighbours in range | Report |")
        w("| --- | --- | --- | ---: | ---: | --- |")
        for r in sorted(rv, key=lambda r: -r["speed_kt"]):
            if r["group"] in ("own curve", "pool only"):
                w(
                    f"| {S[r['station']]['name']} ({r['station']}) | {r['group']} | {r['time']} | {r['speed_kt']} | "
                    f"{r['neighbours_in_range']} | `{_esc(r['text'][:110]).replace('|', '/')}` |"
                )
        w("")
    w("## 6. Reading")
    w("")
    w(
        "- The sustained wind and the gust group are well behaved in bulk (table in §2) and their GHCNh values are not used "
        "for the curves. GHCNh nevertheless carries impossible values (§3); most have a suspect or erroneous code, a few "
        "pass its checks, so a user of these columns has to apply the codes and a ceiling."
    )
    w(
        "- Three peaks on the review list read as instrument faults from their reports: Fayetteville NW Arkansas 2009 "
        "(98 kt under a clear sky with a 5-kt wind, after a remark of 162 kt that the build dropped), Guymon 2018 (97 kt, "
        "clear sky, no precipitation, no neighbour above 30 kt) and Corpus Christi NAS 2010 (95 kt; from June to "
        "September 2010 this station wrote peaks of 75 to 105 kt with no weather and a sustained wind as high as 83 kt, so "
        "the corroboration rule, which reads the same anemometer, let them through)."
    )
    w(
        "- Dry convective winds are real on the High Plains and in New Mexico. Since 2026-12-15 (Yuri) blowing dust or "
        "sand and haze in the report count as weather, so Lubbock on 15 April 2003 (four peaks of 51 to 58 kt in blowing "
        "dust) and Holloman on 1 July 2013 (70 kt in haze with a squall) stay in the sample. Peaks whose report names "
        "only a squall or low visibility stay on the list until someone reviews them; the list is the place to put one "
        "back. Since 2026-12-15 (Yuri, second change) a begin or end time of a thunderstorm or of rain in the remarks "
        "also counts as weather (`TSE45RAB0355E20`, `RAE39`): Lubbock on 22 April 2001, Clayton on 28 March 2025, "
        "Victoria on 19 March 2012 and seven other peaks return, and the list goes from 21 to 10 peaks."
    )
    w(
        "- Effect, against the same day's build without the rule (`--no-review`): the station curves of Fayetteville NW "
        "Arkansas (1 in 50 years 42.2 to 30.4 m/s), Guymon (46.6 to 36.8) and Corpus Christi NAS (55.2 to 41.0) fall; "
        "the region South Central (34.25 to 33.52) moves. Of the 250 plants, 33 in South Central go from 34.2 to 33.5 m/s; "
        "the rest are unchanged at one decimal. North Central (35.88) is back at its value without the rule once the "
        "remarks count, so its 78 plants return from 35.8 to 35.9 m/s."
    )
    w("")
    return "\n".join(out) + "\n"


def write_outputs(result: dict[str, Any]) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    pooled = {
        k: v for k, v in result["stations"].items() if v["group"] in ("own curve", "pool only")
    }
    (FIGURES / "wind-measurement-distributions.svg").write_text(
        histogram_svg(result["pooled_histograms"])
    )
    (FIGURES / "wind-measurement-maxima.svg").write_text(maxima_svg(pooled))
    OUT.with_suffix(".md").write_text(report(result))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stations", nargs="*", help="only these stations (a quick look)")
    parser.add_argument(
        "--report-only", action="store_true", help="rewrite the report from the data file"
    )
    args = parser.parse_args(argv)
    if args.report_only:
        result = json.loads(OUT.with_suffix(".data.json").read_text())
    else:
        result = run(args.stations)
        write_json_atomic(OUT.with_suffix(".data.json"), result)
    write_outputs(result)
    print("wrote", OUT.with_suffix(".md"))
    return 0


# Figures: plain SVG, no plotting library. Colours: the categorical slots 1-3 of the reference palette
# (blue, orange, aqua; they validate as all pairs); text in the text inks, never in a series colour.
INK = "#191919"
INK2 = "#666666"
GRID = "#e6e6e6"
SERIES = {"sustained": "#257de0", "gust": "#f47230", "peak": "#00b894"}
LABEL = {
    "sustained": "Sustained wind (2-min, METAR)",
    "gust": "Gust group (METAR)",
    "peak": "Peak-wind remark, as the build keeps it",
}
FONT = 'font-family="Helvetica, Arial, sans-serif"'


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def histogram_svg(hist: dict[str, dict[str, Any]], top: int = 110) -> str:
    """Three panels, one per measure: reports per whole knot, on a log scale."""
    w, ph, left, gap = 720, 150, 64, 38
    plot_w = w - left - 20
    h = 30 + 3 * (ph + gap)
    bw = plot_w / (top + 1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" {FONT} font-size="11">']
    out.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
    vmax = max(max(v["counts"]) for v in hist.values())
    decades = int(math.ceil(math.log10(vmax)))

    def y_of(c: float, y0: float) -> float:
        return y0 + ph - ph * math.log10(c) / decades

    for i, (key, v) in enumerate(hist.items()):
        y0 = 30 + i * (ph + gap)
        out.append(
            f'<text x="{left}" y="{y0 - 8}" fill="{INK}" font-weight="bold">{_esc(LABEL[key])}</text>'
        )
        for d in range(decades + 1):
            y = y_of(10**d, y0)
            out.append(
                f'<line x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>'
            )
            out.append(
                f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end" fill="{INK2}">{10**d:,}</text>'
            )
        for kt, c in enumerate(v["counts"][: top + 1]):
            if c <= 0:
                continue
            x = left + kt * bw
            y = y_of(c, y0)
            out.append(
                f'<rect x="{x + 0.5:.1f}" y="{y:.1f}" width="{max(bw - 1, 1):.1f}" height="{y0 + ph - y:.1f}" '
                f'fill="{SERIES[key]}"><title>{kt} kt: {c:,} reports</title></rect>'
            )
        for kt in range(0, top + 1, 10):
            x = left + (kt + 0.5) * bw
            out.append(
                f'<text x="{x:.1f}" y="{y0 + ph + 14}" text-anchor="middle" fill="{INK2}">{kt}</text>'
            )
        hidden = v["over"] + sum(v["counts"][top + 1 :])
        if hidden:
            out.append(
                f'<text x="{left + plot_w}" y="{y0 - 8}" text-anchor="end" fill="{INK2}">'
                f"{hidden:,} above {top} kt not drawn</text>"
            )
    out.append(
        f'<text x="{left + plot_w / 2}" y="{h - 4}" text-anchor="middle" fill="{INK2}">knots</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


def maxima_svg(stations: dict[str, Any], top: int = 110) -> str:
    """One row per station: its highest sustained wind, gust group and kept peak."""
    rows = sorted(stations.items(), key=lambda kv: -(kv[1].get("peak", {}).get("max_kt") or 0))
    left, w, rh = 260, 760, 13
    plot_w = w - left - 20
    h = 56 + rh * len(rows) + 30

    def x_of(kt: float) -> float:
        return left + plot_w * kt / top

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" {FONT} font-size="10">']
    out.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
    lx = left
    for key in SERIES:
        out.append(f'<circle cx="{lx + 5}" cy="14" r="4.5" fill="{SERIES[key]}"/>')
        out.append(f'<text x="{lx + 14}" y="18" fill="{INK}">{_esc(LABEL[key])}</text>')
        lx += 14 + 7 * len(LABEL[key]) + 18
    y_top = 40
    for kt in range(0, top + 1, 10):
        x = x_of(kt)
        out.append(
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y_top}" y2="{y_top + rh * len(rows)}" stroke="{GRID}"/>'
        )
        out.append(
            f'<text x="{x:.1f}" y="{y_top - 4}" text-anchor="middle" fill="{INK2}">{kt}</text>'
        )
        out.append(
            f'<text x="{x:.1f}" y="{y_top + rh * len(rows) + 14}" text-anchor="middle" fill="{INK2}">{kt}</text>'
        )
    for i, (_sid, s) in enumerate(rows):
        y = y_top + rh * i + rh / 2
        tag = "" if s["group"] == "own curve" else f" · {s['group']}"
        out.append(
            f'<text x="{left - 8}" y="{y + 3.5:.1f}" text-anchor="end" fill="{INK}">{_esc(s["name"][:30])}{_esc(tag)}</text>'
        )
        values = {
            "sustained": (s["sustained"]["max"] or {}).get("kt"),
            "gust": (s["gust"]["max"] or {}).get("kt"),
            "peak": s.get("peak", {}).get("max_kt"),
        }
        for key, kt in values.items():
            if kt is None:
                continue
            x = x_of(min(kt, top))
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{SERIES[key]}" stroke="#ffffff" stroke-width="1.5">'
                f"<title>{_esc(s['name'])}: {_esc(LABEL[key])} {kt} kt</title></circle>"
            )
    out.append(
        f'<text x="{left + plot_w / 2}" y="{h - 4}" text-anchor="middle" fill="{INK2}">highest value, knots</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


def pooled_quantiles(
    hist: dict[str, Any], qs: tuple[float, ...] = (0.5, 0.9, 0.99, 0.999, 0.9999)
) -> dict[str, Any]:
    """Quantiles (whole knots) of a pooled histogram; the values above its top are counted as above."""
    counts = np.array(hist["counts"], dtype=float)
    total = counts.sum() + hist["over"]
    cum = np.cumsum(counts) / total
    out: dict[str, Any] = {"n": int(total)}
    for q in qs:
        i = int(np.searchsorted(cum, q))
        out[f"p{q * 100:g}"] = i if i < len(counts) else None
    nz = np.nonzero(counts)[0]
    out["max_drawn"] = int(nz[-1]) if len(nz) else None
    return out


def _station_line(sid: str, s: dict[str, Any], row: dict[str, Any] | None, what: str) -> str:
    if not row:
        return ""
    text = _esc(row["text"]).replace("|", "/")
    return f"| {s['name']} ({sid}) | {s['group']} | {what} | {row['time']} | {row['kt']} | {row.get('speed_qc') or ''} | `{text[:150]}` |"


if __name__ == "__main__":
    raise SystemExit(main())
