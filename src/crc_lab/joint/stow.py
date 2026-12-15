# ruff: noqa: E501
"""J.2: the stow conflict as cases on the joint events, and the J4 check.

Two rules (requirement J2), applied to each joint event whose hail would trigger a hail stow:

* **hail first** (VDE memo: hail stow takes precedence where the maker allows [S] run 2 #46; one
  Arkansas system "prioritize[s] hail stow over wind stow" [S] run 3 #105): the tracker sits at its
  hail-stow tilt through the storm. The conflict is a gust at or above what the tracker must hold at
  that tilt. No critical speed at a stowed tilt is published ([I] run 2 #22); the cases use VDE's
  design check of 67 mph (30 m/s) [S] run 2 #47 and, as an upper reference, Rohr et al.'s 40 m/s
  (torsional galloping of unsheltered trackers stowed flat, 3-s gust at panel height) [S] run 2 #1.
* **wind first**: the tracker leaves hail stow for its wind stow (flat or low tilt) when the gust
  reaches its wind-stow trigger, and the hail then falls on modules near flat. Triggers of the
  sensor strategies Sandia modelled: peak 30 to 37.3 mph (13.4-16.7 m/s; peak = 5-min maximum of
  3-s samples) [S] run 2 #16; Array's exterior rows moved at
  68-80 mph [S] run 2 #18 (these are recorded speeds, not design thresholds).

The hail-stow trigger is a swath of MESH >= 19 mm (0.75 in) within the radius: VDE's tier 2 is a
storm within 30 mi with at least 30% probability of severe hail ([S] in part, run 3 #91: the 0.75 in
qualifier was not in the page text read), so 19 mm is [P]; it is also the cut of every radar archive
here. The radius is J1's 20 km, narrower than the alert radius [P].

Station gusts are 3-second gusts at 10 m in open terrain (the wind build's standardisation); the
thresholds above are taken as the same quantity [P]: VDE does not state its reference height, and
Rohr's 40 m/s is at panel height.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from crc_lab.wind import metar, separate

MPH_MS = 0.44704
#: gust thresholds in m/s with their source tags
THRESHOLDS: dict[str, dict[str, Any]] = {
    "wind_trigger_low": {
        "ms": round(30 * MPH_MS, 1),
        "label": "30 mph: sensor wind-stow trigger, low end (Sandia)",
        "tag": "[S] run 2 #16",
    },
    "wind_trigger_high": {
        "ms": round(37.3 * MPH_MS, 1),
        "label": "37.3 mph: sensor wind-stow trigger, high end (Sandia)",
        "tag": "[S] run 2 #16",
    },
    "vde_hail_stow": {
        "ms": round(67 * MPH_MS, 1),
        "label": "67 mph: VDE's design check in hail stow",
        "tag": "[S] run 2 #47",
    },
    "rohr_flat": {
        "ms": 40.0,
        "label": "40 m/s: Rohr et al., galloping when stowed flat (upper bound)",
        "tag": "[S] run 2 #1",
    },
}
#: MESH classes (mm); 55-65 is the J4 example's hail size [S] (observed size there, MESH here)
MESH_BINS = (19.0, 29.0, 45.0, 55.0, 65.0, np.inf)
MESH_LABELS = ("19-29", "29-45", "45-55", "55-65", "65+")
#: a day under the 25-kt reporting floor (13.2 m/s as a 3-s gust) is taken as below every threshold
#: here (13.4 m/s and up) [P]; a station's exposure factor can lift a floor peak a little
FLOOR_MS = round(separate.REPORT_FLOOR_KT * metar.KNOT_MS * separate.DURST_5S_TO_3S, 1)


def mesh_class(mesh: pd.Series) -> pd.Series:
    return pd.cut(mesh, MESH_BINS, right=False, labels=MESH_LABELS)


def usable(events: pd.DataFrame) -> pd.DataFrame:
    """Events whose gust is known: a peak, or a measured year with no peak that day."""
    return events[events["gust_state"].isin(["peak", "below_floor"])]


def exceed(events: pd.DataFrame, ms: float) -> pd.Series:
    return events["gust_ms"].fillna(0.0) >= ms


def table(events: pd.DataFrame) -> list[dict[str, Any]]:
    """Per MESH class: counts, gust quantiles among peaks and shares above each threshold."""
    ev = usable(events).copy()
    ev["mesh_class"] = mesh_class(ev["mesh_mm"])
    rows = []
    for label in (*MESH_LABELS, "all"):
        part = ev if label == "all" else ev[ev["mesh_class"] == label]
        peaks = part["gust_ms"].dropna()
        row: dict[str, Any] = {
            "mesh_class": label,
            "events": int(len(part)),
            "with_peak": int(len(peaks)),
            "gust_median_ms": round(float(peaks.median()), 1) if len(peaks) else None,
            "gust_p90_ms": round(float(peaks.quantile(0.9)), 1) if len(peaks) else None,
            "gust_max_ms": round(float(peaks.max()), 1) if len(peaks) else None,
        }
        for key, th in THRESHOLDS.items():
            k = int(exceed(part, th["ms"]).sum())
            row[f"n_{key}"] = k
            row[f"share_{key}"] = round(k / len(part), 4) if len(part) else None
        rows.append(row)
    return rows


def conditional(
    events: pd.DataFrame, probs=(0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99)
) -> list[dict[str, Any]]:
    """Gust given MESH class, for V.1: share below the floor and quantiles of the peaks."""
    ev = usable(events).copy()
    ev["mesh_class"] = mesh_class(ev["mesh_mm"])
    out = []
    for label in MESH_LABELS:
        part = ev[ev["mesh_class"] == label]
        peaks = part["gust_ms"].dropna()
        out.append(
            {
                "mesh_class": label,
                "events": int(len(part)),
                "share_below_floor": round(float((part["gust_state"] == "below_floor").mean()), 4)
                if len(part)
                else None,
                "peak_quantiles_ms": {
                    f"q{int(p * 100):02d}": round(float(peaks.quantile(p)), 2) for p in probs
                }
                if len(peaks) >= 10
                else None,
            }
        )
    return out


def conditional_pooled(
    events: pd.DataFrame, probs=(0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99)
) -> dict[str, Any]:
    """Gust given hail over all MESH classes (V.1's input, decision J-b): share below the floor and
    quantiles of the peaks."""
    ev = usable(events)
    peaks = ev["gust_ms"].dropna()
    return {
        "events": int(len(ev)),
        "share_below_floor": round(float((ev["gust_state"] == "below_floor").mean()), 4),
        "peak_quantiles_ms": {
            f"q{int(p * 100):02d}": round(float(peaks.quantile(p)), 2) for p in probs
        },
        "floor_ms": FLOOR_MS,
    }


def cases(events: pd.DataFrame) -> dict[str, Any]:
    """The two stow rules on hail-stow events (MESH >= 19 mm within the radius)."""
    ev = usable(events)
    n = len(ev)

    def share(mask: pd.Series) -> dict[str, Any]:
        k = int(mask.sum())
        return {"events": k, "share": round(k / n, 4) if n else None}

    return {
        "hail_stow_events": n,
        "hail_first": {
            "gust_at_or_above_vde_67mph": share(exceed(ev, THRESHOLDS["vde_hail_stow"]["ms"])),
            "gust_at_or_above_rohr_40ms": share(exceed(ev, THRESHOLDS["rohr_flat"]["ms"])),
        },
        "wind_first": {
            "leaves_hail_stow_at_30mph": share(exceed(ev, THRESHOLDS["wind_trigger_low"]["ms"])),
            "leaves_hail_stow_at_37_3mph": share(exceed(ev, THRESHOLDS["wind_trigger_high"]["ms"])),
            "and_mesh_45mm_or_more_at_37_3mph": share(
                exceed(ev, THRESHOLDS["wind_trigger_high"]["ms"]) & (ev["mesh_mm"] >= 45.0)
            ),
        },
    }


def j4_check(events: pd.DataFrame) -> dict[str, Any]:
    """J4 (check, not a parameter): gusts with MESH 55-65 mm against VDE's 67 mph."""
    ev = usable(events)
    part = ev[(ev["mesh_mm"] >= 55.0) & (ev["mesh_mm"] < 65.0)]
    th = THRESHOLDS["vde_hail_stow"]["ms"]
    over = part[exceed(part, th)]
    return {
        "mesh_55_65_events": int(len(part)),
        "gust_at_or_above_67mph": int(len(over)),
        "largest_gust_ms": round(float(part["gust_ms"].max()), 1)
        if part["gust_ms"].notna().any()
        else None,
        "events_over": [
            {
                "station": r.station,
                "day": str(r.day),
                "mesh_mm": round(r.mesh_mm, 1),
                "gust_ms": round(r.gust_ms, 1),
            }
            for r in over.itertuples()
        ],
    }
