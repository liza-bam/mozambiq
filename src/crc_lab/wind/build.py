# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""``python -m crc_lab.wind.build [--fetch]``: station gusts (W.1), fits (W.2), Storm Events (W.3).

Without ``--fetch`` only the cached station files are read (``data/cache/ghcnh-gusts/``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from crc_lab.wind import fit, ghcnh, nist, separate
from crc_lab.wind import regions as gust_regions
from crc_lab.wind import storm_events as se
from crc_lab.wind.box import FOCUS, Box, haversine_km, parse_extent, versions
from lab_common.io import write_json_atomic

#: [D] 2026-12-13: stations left out of the fits and pools by default, with the reason. ``--exclude``
#: adds to this list; ``--no-default-exclude`` empties it.
DEFAULT_EXCLUDE = {
    "USW00013902": (
        "Altus AFB (USAF 723520): step up of about 40% in the peak gusts from 2007, not at its neighbours "
        "and not in its NIST metadata; 2007-2025 not comparable with the region (report 7w §14) "
        "[D] 2026-12-13"
    ),
}


#: [D] 2026-12-13 (Yuri accepted the proposal the same day): a station whose thunderstorm annual maxima are censored at the
#: 25-kt floor in more than this share of its complete years is left out: its remarks rarely or never
#: carry a peak wind, so the floor stands in for unmeasured gusts and would pull its region's index
#: down. No station of the pilot box comes near it (largest share 0.04); statewide it drops four.
#: ``--keep-censored`` keeps them.
MAX_CENSORED_SHARE = 0.5
#: [D] 2026-12-14 (Yuri): a station with this many measured thunderstorm years, but fewer than
#: ``fit.MIN_YEARS``, joins its region's pooled curve without a curve of its own
MIN_REGION_YEARS = 10

#: [D] 2026-12-14 (Yuri): a thunderstorm annual maximum censored at the 25-kt floor is a year without
#: peak-wind remarks, not a calm year (neighbour check, docs/reports/7w-censored-years.md): it is left
#: out of the station's sample, the regions' samples and the pool. A station then needs
#: ``fit.MIN_YEARS`` years with a measured peak. ``--censored-at-floor`` restores the floor values and
#: rule W-d (``MAX_CENSORED_SHARE``).


def t_values(rows: list[dict], at_floor: bool = False) -> list[float]:
    """A station's thunderstorm annual maxima: measured years only, or with the floor values."""
    return [r["T_ms"] for r in rows if r["T_ms"] is not None and (at_floor or not r["T_censored"])]


def censored_exclusions(summaries: list[dict], limit: float = MAX_CENSORED_SHARE) -> dict[str, str]:
    """Station id to reason for stations whose thunderstorm maxima are mostly at the reporting floor."""
    out = {}
    for e in summaries:
        years = e.get("complete_years") or 0
        if "fits_T" in e and years and e["T_censored_years"] / years > limit:
            out[e["station"]] = (
                f"{e['T_censored_years']} of {years} thunderstorm annual maxima censored at the 25-kt "
                f"reporting floor (more than {limit:.0%}): peak-wind remarks rarely or never reported "
                "[D] 2026-12-13"
            )
    return out


def exclusions(extra: list[str], use_default: bool = True) -> dict[str, str]:
    """Station id to reason: the default list (unless switched off) plus ``--exclude`` ids."""
    out = dict(DEFAULT_EXCLUDE) if use_default else {}
    for sid in extra:
        out.setdefault(sid, "left out with --exclude (data quality)")
    return out


def _factor(station: nist.NistStation | None):
    """5-s speed to the 3-s, 10 m standard at a time: NIST's sonic date and heights if known."""
    if station is None:
        return separate.durst_everywhere, "1.03 every year, 10 m assumed [P]"
    sonic = station.date("Changed to Sonic")

    def factor(when: dt.datetime) -> float:
        durst = 1.0 if (sonic and when.date() >= sonic) else separate.DURST_5S_TO_3S
        height = station.height_m(when.date())
        lift = (10.0 / height) ** (1 / 9.5) if height and abs(height - 10.0) > 0.5 else 1.0
        return durst * lift

    return (
        factor,
        f"NIST file {station.usaf}: 1.03 before sonic switch {sonic}, then 1.0; heights from NIST",
    )


def _write_parquet(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".parquet.part")
    pq.write_table(pa.Table.from_pylist(rows), tmp)
    tmp.replace(path)


def plants_in_box(path: Path, box: Box = FOCUS) -> list[dict[str, Any]]:
    table = pq.read_table(path, columns=["asset_id", "name", "latitude", "longitude"])
    return [r for r in table.to_pylist() if box.contains(r["latitude"], r["longitude"])]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache/ghcnh-gusts"))
    parser.add_argument("--nist-cache", type=Path, default=Path("data/cache/nist-extreme-wind"))
    parser.add_argument("--events", type=Path, default=Path("data/storm-events/events.parquet"))
    parser.add_argument("--assets", type=Path, default=Path("data/assets/solar_tx.parquet"))
    parser.add_argument("--out", type=Path, default=Path("data/wind"))
    parser.add_argument("--fetch", action="store_true", help="download missing station files")
    parser.add_argument("--climdiv-cache", type=Path, default=Path("data/cache/climdiv"))
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GHCNH_ID",
        help="leave a station out of the fits and pools (data quality; recorded in the summary), "
        "in addition to the default list (USW00013902 Altus AFB)",
    )
    parser.add_argument(
        "--no-default-exclude",
        action="store_true",
        help="keep the stations of the default exclusion list in the fits and pools",
    )
    parser.add_argument(
        "--censored-at-floor",
        action="store_true",
        help="keep censored years at the 25-kt floor (before 2026-12-14) and apply rule W-d",
    )
    parser.add_argument(
        "--keep-censored",
        action="store_true",
        help=f"with --censored-at-floor: keep stations with more than {MAX_CENSORED_SHARE:.0%} of maxima at the floor",
    )
    parser.add_argument(
        "--no-review",
        action="store_true",
        help="keep unsupported dry thunderstorm peaks in the samples (the review rule of 2026-12-14 off)",
    )
    parser.add_argument(
        "--extent",
        default="focus",
        help="focus (default), texas, or south,north,west,east: plants, stations within 50 km and reports",
    )
    args = parser.parse_args(argv)
    box = parse_extent(args.extent)

    stations = ghcnh.parse_station_list(ghcnh.station_list(args.cache).open(), box)
    if args.fetch:
        ghcnh.fetch_all(args.cache, stations)
    history = nist.isd_history(args.nist_cache)

    summaries: list[dict[str, Any]] = []
    am_rows: list[dict[str, Any]] = []
    peak_rows: list[dict[str, Any]] = []
    flagged: list[dict[str, Any]] = []
    nist_rows: list[dict[str, Any]] = []
    extracted: dict[str, separate.StationPeaks] = {}
    pending: list[tuple[Any, dict[str, Any], str | None, Any]] = []
    for s in stations:
        path = ghcnh.station_path(args.cache, s.id)
        if not path.exists():
            continue
        manifest = json.loads(path.with_suffix(".manifest.json").read_text())
        entry = s.as_dict() | {
            "station": s.id,
            "years_present": len(manifest["years_present"]),
            "first_year": min(manifest["years_present"], default=None),
            "last_year": max(manifest["years_present"], default=None),
            "rows": manifest["rows"],
        }
        usaf = nist.usaf_for(history, s.id[-5:]) if s.id.startswith("USW") else None
        nist_station = nist.fetch_station(args.nist_cache, usaf) if usaf else None
        factor, factor_note = _factor(nist_station)
        entry |= {
            "usaf": usaf,
            "nist_file": nist_station is not None,
            "standardisation": factor_note,
        }
        if manifest["rows"] == 0:
            summaries.append(entry)
            continue
        extracted[s.id] = separate.extract(ghcnh.read_station(args.cache, s.id), factor)
        pending.append((s, entry, usaf, nist_station))

    where = {s.id: (s.latitude, s.longitude) for s, *_ in pending}
    reviewed = [] if args.no_review else separate.review(extracted, where, haversine_km)
    for s, entry, usaf, nist_station in pending:
        peaks = extracted.pop(s.id)
        independent = separate.independent(peaks)
        keys = {(p["time"], p["speed_kt"]) for cls in independent.values() for p in cls}
        for p in peaks.peaks:
            peak_rows.append(
                {
                    "station": s.id,
                    "time": p["time"],
                    "speed_kt": p["speed_kt"],
                    "direction_deg": p["direction_deg"],
                    "class": p["class"],
                    "independent": (p["time"], p["speed_kt"]) in keys,
                    "factor": p["factor"],
                    "gust_3s_ms": p["gust_3s_ms"],
                }
            )
        for p in peaks.flagged:
            flagged.append(
                {"station": s.id, **{k: p[k] for k in ("time", "speed_kt", "class", "metar")}}
            )
        rows = separate.annual_maxima(peaks)
        am_rows.extend(rows)
        complete = [y for y, q in peaks.years.items() if q["complete"]]
        entry |= {
            "complete_years": len(complete),
            "complete_first": min(complete, default=None),
            "complete_last": max(complete, default=None),
            "peaks": len(peaks.peaks),
            "peaks_T": sum(p["class"] == "T" for p in peaks.peaks),
            "peaks_NT": sum(p["class"] == "NT" for p in peaks.peaks),
            "independent_T": len(independent["T"]),
            "independent_NT": len(independent["NT"]),
            "thunder_marks": peaks.marks,
            "dropped_over_110kt": peaks.dropped_high,
            "dropped_uncorroborated": len(peaks.dropped_uncorroborated),
            "dropped_uncorroborated_T": sum(
                "TS" in d["metar"] for d in peaks.dropped_uncorroborated
            ),
            "flagged_over_60kt": len(peaks.flagged),
            "reviewed_T": len(peaks.reviewed),
            "years_with_peaks": len({p["time"].year for p in peaks.peaks}),
            "T_censored_years": sum(r["T_censored"] for r in rows),
        }
        t_sample = t_values(rows, args.censored_at_floor)
        entry["T_sample_years"] = len(t_sample)
        if len(rows) >= fit.MIN_YEARS and len(t_sample) < fit.MIN_YEARS:
            why = (
                f"{len(t_sample)} years with a measured thunderstorm peak (fewer than {fit.MIN_YEARS}); "
                f"{entry['T_censored_years']} censored at the 25-kt floor left out [D] 2026-12-14"
            )
            if len(t_sample) >= MIN_REGION_YEARS and not args.censored_at_floor:
                entry["region_only"] = (
                    why + f": in its region's pool only (at least {MIN_REGION_YEARS})"
                )
            else:
                entry["excluded"] = why
        if len(t_sample) >= fit.MIN_YEARS:
            entry["fits_T"] = fit.fit_both(t_sample)
            entry["fits_ALL"] = fit.fit_both([r["ALL_ms"] for r in rows])
            entry["fits_NT"] = fit.fit_both([r["NT_ms"] for r in rows])
            for family in fit.FAMILIES:
                levels = entry["fits_T"][family].get("levels", {})
                entry[f"T_{family}_rp50"] = levels.get("rp50")
                entry[f"T_{family}_rp100"] = levels.get("rp100")
        if nist_station is not None:
            ours = {r["year"]: r for r in rows}
            for cls in ("T", "NT", "ALL"):
                theirs = nist_station.annual_maxima(cls)
                for year, value in theirs.items():
                    if year in ours:
                        nist_rows.append(
                            {
                                "station": s.id,
                                "usaf": usaf,
                                "class": cls,
                                "year": year,
                                "nist_ms": value,
                                "ours_ms": ours[year][f"{cls}_ms"],
                            }
                        )
            theirs_t = nist_station.annual_maxima("T")
            asos = nist_station.date("Changed to ASOS")
            t_after = [v for y, v in theirs_t.items() if asos and y > asos.year]
            entry["nist"] = {
                "asos": str(asos),
                "sonic": str(nist_station.date("Changed to Sonic")),
                "last_peak": str(nist_station.rows[-1]["time"]) if nist_station.rows else None,
                "T_years_after_asos": len(t_after),
                "fits_T_after_asos": fit.fit_both(t_after) if len(t_after) >= 10 else None,
            }
        summaries.append(entry)
        print(f"{s.id} {s.name}: {entry.get('complete_years')} years, {entry.get('peaks')} peaks")

    excluded = exclusions(args.exclude, not args.no_default_exclude)
    if args.censored_at_floor and not args.keep_censored:
        for sid, why in censored_exclusions(summaries).items():
            excluded.setdefault(sid, why)
    for e in summaries:
        if e["station"] in excluded:
            e["excluded"] = excluded[e["station"]]
    qualifying = [e for e in summaries if "fits_T" in e and "excluded" not in e]
    region_only = [
        e for e in summaries if "region_only" in e and "excluded" not in e and "fits_T" not in e
    ]
    pooled_stations = qualifying + region_only
    ids = {q["station"] for q in pooled_stations}
    pooled = t_values([r for r in am_rows if r["station"] in ids], args.censored_at_floor)
    regional = fit.fit_both(pooled)
    plants = []
    for plant in plants_in_box(args.assets, box):
        row = dict(plant)
        for family in fit.FAMILIES:
            for rp in ("rp50", "rp100"):
                got = fit.idw(plant["latitude"], plant["longitude"], qualifying, f"T_{family}_{rp}")
                row[f"T_{family}_{rp}"] = got["value"]
                row["stations"] = got["stations"]
                row["distances_km"] = got.get("distances_km")
        plants.append(row)

    last_year = ghcnh.LAST_YEAR
    reports = se.reports(args.events, last_year, box)
    years = last_year - se.FIRST_YEAR + 1
    se_summary = se.summary(reports)
    layer = se.cell_layer(reports, years)
    matches = se.match_station_peaks(
        reports, qualifying, [p for p in peak_rows if p["class"] == "T" and p["independent"]]
    )

    args.out.mkdir(parents=True, exist_ok=True)
    _write_parquet(am_rows, args.out / "annual_maxima.parquet")
    _write_parquet(peak_rows, args.out / "peaks.parquet")
    _write_parquet(plants, args.out / "plants_gust.parquet")
    _write_parquet(nist_rows, args.out / "nist_check.parquet")
    built = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    write_json_atomic(
        args.out / "storm_events_gusts_layer.json",
        {"built_at": built, "years": [se.FIRST_YEAR, last_year], "resolution": 5, "cells": layer},
        indent=1,
    )
    events_card = json.loads(args.events.with_suffix(".card.json").read_text())
    write_json_atomic(
        args.out / "storm_events_gusts_layer.card.json",
        {
            "name": f"Storm Events thunderstorm wind reports in the box ({args.extent}), MG and EG per H3 r5 cell",
            "built_at": built,
            "source": {
                "table": str(args.events),
                "retrieved_at": events_card.get("retrieved_at"),
                "url": events_card.get("source_url"),
            },
            "licence": events_card.get("licence"),
            "attribution": events_card.get("attribution"),
            "coverage": {
                "years": [se.FIRST_YEAR, last_year],
                "cells": len(layer),
                "box": box.__dict__,
            },
            "known_biases": [
                "Report-based: an empty cell may be unobserved, not calm. Reports follow people and roads.",
                "MG reports in the box are mostly the same airport anemometers as the stations "
                "(see the station matches in data/wind/summary.json).",
                "EG magnitudes are human estimates; divide by 1.25 where a magnitude is used.",
                "Regional screening: a cell is about 253 km².",
            ],
            "versions": versions(),
        },
        indent=1,
        default=str,
    )
    summary = {
        "built_at": built,
        "versions": versions(),
        "box": box.__dict__,
        "stations_considered": len(stations),
        "stations": summaries,
        "qualifying": [q["station"] for q in qualifying],
        "region_only": [q["station"] for q in region_only],
        "pooled_stations": [q["station"] for q in pooled_stations],
        "excluded": {e["station"]: e["excluded"] for e in summaries if "excluded" in e},
        "regional_pooled_T": regional,
        "plants": plants,
        "storm_events": se_summary | {"station_matches": matches, "cells": len(layer)},
        "flagged_over_60kt": flagged,
        "review": [{k: (str(v) if k == "time" else v) for k, v in r.items()} for r in reviewed],
        "rules": {
            "censored_years": (
                "at the 25-kt floor, rule W-d (stations above half censored left out)"
                if args.censored_at_floor
                else "left out of samples and pools (a year without peak-wind remarks) [D] 2026-12-14"
            ),
            "window_h": separate.WINDOW.total_seconds() / 3600,
            "independence_days": {
                k: v.total_seconds() / 86400 for k, v in separate.INDEPENDENCE.items()
            },
            "durst": separate.DURST_5S_TO_3S,
            "complete_day_share": separate.COMPLETE_DAY_SHARE,
            "min_years": fit.MIN_YEARS,
            "nearest": fit.NEAREST,
            "corroborate_above_kt": separate.CORROBORATE_ABOVE_KT,
            "corroborate_share": separate.CORROBORATE_SHARE,
            "review": (
                "off (--no-review)"
                if args.no_review
                else f"thunderstorm peaks of {separate.REVIEW_FROM_KT} kt or more with no weather in the report "
                f"and no peak of {separate.SUPPORT_KT} kt or more at another station within "
                f"{separate.SUPPORT_KM:g} km and {separate.SUPPORT_WINDOW.total_seconds() / 3600:g} h go to "
                "the review list instead of the sample [D] 2026-12-14"
            ),
        },
    }
    # gust regions (docs/algorithms.md §38): each plant takes its region's index-flood curve
    samples = {
        q["station"]: t_values(
            [r for r in am_rows if r["station"] == q["station"]], args.censored_at_floor
        )
        for q in pooled_stations
    }
    gust_regions.apply(summary, samples, args.climdiv_cache)
    write_json_atomic(args.out / "summary.json", summary, indent=1, default=str)
    write_json_atomic(args.out / "station_gusts.card.json", card(summary), indent=1, default=str)
    print(f"qualifying stations: {len(qualifying)}; pooled years {len(pooled)}")
    for family, f in regional.items():
        print(family, f.get("levels"), f.get("xi"))
    return 0


def card(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": f"Station peak gusts, box {summary['box']} + 50 km, separated thunderstorm / non-thunderstorm",
        "built_at": summary["built_at"],
        "source": {
            "provider": "NOAA NCEI",
            "product": "GHCNh (hourly), per-station per-year Parquet files, read directly",
            "url_pattern": ghcnh.ROOT + "/<year>/parquet/GHCNh_<station>_<year>.parquet",
            "documentation": ghcnh.DOCUMENTATION,
            "station_list": ghcnh.STATION_LIST,
            "checksums": "one manifest per station in data/cache/ghcnh-gusts/stations/*.manifest.json "
            "(URL, retrieval time, bytes, ETag, SHA-256 of every file read)",
            "why_not_crc_sdk": "crc-sdk 1.2.0's GHCNh provider offers two annual temperature indicators "
            "only; no wind, gust, present weather or remarks",
            "check": {"provider": "NIST", "page": nist.PAGE, "isd_history": nist.ISD_HISTORY},
        },
        "licence": ghcnh.LICENCE,
        "attribution": ghcnh.ATTRIBUTION,
        "coverage": {
            "stations_considered": summary["stations_considered"],
            "stations_with_files": sum(1 for s in summary["stations"] if s.get("rows")),
            "qualifying_stations": len(summary["qualifying"]),
            "years": [ghcnh.FIRST_YEAR, ghcnh.LAST_YEAR],
        },
        "unit": "m/s, 3-second gust at 10 m, open terrain (standardised)",
        "rules": summary["rules"],
        "known_biases": [
            "Peak-wind remarks start at 25 kt; lower annual maxima are censored at that floor.",
            "A thunderstorm mark is TS or VCTS at the station or a TSB/TSE time within 1.5 h; automated "
            "stations detect lightning (ALDARS), so late years may flag more thunderstorms than early ones.",
            "Sonic-anemometer dates and heights are known only for stations with a NIST file; elsewhere "
            "1.03 is applied to every year and 10 m is assumed.",
            "Exposure (roughness) is assumed open at every station; airports are mostly open.",
            "Point measurements: a downburst a few km from a station is missed, so station maxima "
            "understate the areal maximum over a region.",
        ],
        "versions": summary["versions"],
    }


if __name__ == "__main__":
    raise SystemExit(main())
