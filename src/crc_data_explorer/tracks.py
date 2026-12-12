"""IBTrACS tropical cyclone tracks for the explorer (the worked example of explorer v2).

The committed ``site/data/sources/ibtracs.json`` was built with crc-sdk 0.11's ``IBTrACSPlan``:
the North Atlantic basin subset, every storm with at least one best-track point inside the
Texas box, each track clipped to a wide Gulf box so the approach is visible, one record per
storm and one row per track point. Winds are WMO agency winds (knots) when present, else the
US agency wind, with a flag; the Saffir-Simpson category is NOAA's ``USA_SSHS`` as published.
Track points are observations, not asset winds or curves.

crc-sdk 1.2 cannot rebuild that file: ``IBTrACS(agency=...)`` returns only the agency's
maximum sustained wind and minimum central pressure per point (``ibtracs_rows`` in
``crc_sdk/_observed_decoders.py``), without the storm name, season, nature, ``USA_SSHS``,
quadrant wind radii, RMW or ROCI that the storm layer and the hail tour use. ``build_tracks``
therefore stops with an error and the committed file stays as it is; ``storm_records`` and
the helpers below are kept for the day crc-sdk returns those columns.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

TEXAS = (-106.645646, 25.837377, -93.508292, 36.500704)
WIDE_BOX = (-110.0, 14.0, -75.0, 45.0)
SEASONS = (1950, 2025)
CITATION = "Schreck et al. (2024), IBTrACS v04r01, NOAA NCEI, doi:10.25921/82ty-9e16"


def _f(value: Any) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _i(value: Any) -> int | None:
    f = _f(value)
    return int(f) if f is not None else None


def in_box(lon: float, lat: float, box: tuple[float, float, float, float]) -> bool:
    return box[0] <= lon <= box[2] and box[1] <= lat <= box[3]


QUADRANTS = ("NE", "SE", "SW", "NW")
RADII = (34, 50, 64)


def quadrant_radii(row: dict[str, Any], knots: int) -> list[float | None] | None:
    """``USA_R{knots}_{NE,SE,SW,NW}`` in nautical miles; None when no quadrant is given."""
    values = [_f(row.get(f"USA_R{knots}_{q}")) for q in QUADRANTS]
    values = [v if v is not None and v >= 0 else None for v in values]
    return values if any(v for v in values) else None


def storm_records(
    rows: list[dict[str, Any]], *, texas=TEXAS, box=WIDE_BOX, seasons=SEASONS
) -> list[dict[str, Any]]:
    """Group IBTrACS rows by storm; keep storms touching Texas; clip to ``box``.

    Pure function (tested offline). Rows carry the IBTrACS CSV columns as strings.
    """
    by_storm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        season = _i(r.get("SEASON"))
        if season is None or not seasons[0] <= season <= seasons[1]:
            continue
        by_storm[r["SID"]].append(r)
    storms = []
    for sid, pts in by_storm.items():
        pts.sort(key=lambda r: r.get("ISO_TIME") or "")
        track, hit, winds_tx, cats, winds, pres = [], False, [], [], [], []
        wind_source = set()
        has = {"r34": 0, "r50": 0, "r64": 0, "rmw": 0, "roci": 0}
        first_tx = last_tx = None
        for r in pts:
            lon, lat = _f(r.get("LON")), _f(r.get("LAT"))
            if lon is None or lat is None or not in_box(lon, lat, box):
                continue
            w = _f(r.get("WMO_WIND"))
            if w is not None:
                wind_source.add("wmo")
            else:
                w = _f(r.get("USA_WIND"))
                if w is not None:
                    wind_source.add("usa")
            p = _f(r.get("WMO_PRES"))
            if p is None:
                p = _f(r.get("USA_PRES"))
            cat = _i(r.get("USA_SSHS"))
            when = (r.get("ISO_TIME") or "")[:16]
            inside = in_box(lon, lat, texas)
            radii = [quadrant_radii(r, k) for k in RADII]
            rmw, roci = _f(r.get("USA_RMW")), _f(r.get("USA_ROCI"))
            for key, value in zip(("r34", "r50", "r64"), radii, strict=True):
                if value:
                    has[key] += 1
            has["rmw"] += rmw is not None
            has["roci"] += roci is not None
            track.append(
                [round(lon, 2), round(lat, 2), w, p, cat, when, r.get("NATURE") or None]
                + [*radii, rmw, roci]
            )
            if w is not None:
                winds.append(w)
            if p is not None:
                pres.append(p)
            if cat is not None:
                cats.append(cat)
            if inside:
                hit = True
                first_tx = first_tx or when
                last_tx = when
                if w is not None:
                    winds_tx.append(w)
        if not hit or len(track) < 2:
            continue
        head = pts[0]
        name = (head.get("NAME") or "").strip().title() or "Unnamed"
        storms.append(
            {
                "sid": sid,
                "name": name,
                "season": _i(head.get("SEASON")),
                "label": f"{name} {head.get('SEASON')}",
                "max_wind_kt": max(winds) if winds else None,
                "max_wind_kt_in_texas": max(winds_tx) if winds_tx else None,
                "min_pressure_mb": min(pres) if pres else None,
                "max_category": max(cats) if cats else None,
                "wind_source": "+".join(sorted(wind_source)) or None,
                "extent_points": has,
                "first_texas_point": first_tx,
                "last_texas_point": last_tx,
                "points": track,
            }
        )
    storms.sort(key=lambda s: (s["season"], s["sid"]))
    return storms


#: the IBTrACS columns ``storm_records`` needs that crc-sdk 1.2's ``IBTrACS`` does not return
MISSING_IN_CRC_SDK = (
    "NAME", "SEASON", "NATURE", "USA_SSHS", "USA_R34_*", "USA_R50_*", "USA_R64_*", "USA_RMW",
    "USA_ROCI",
)  # fmt: skip


def build_tracks(cache_dir: Path, out: Path) -> dict[str, Any]:
    """Stops: crc-sdk 1.2 does not return the columns this layer is built from.

    The committed ``out`` (built with crc-sdk 0.11) is left untouched.
    """
    del cache_dir, out
    raise RuntimeError(
        "crc-sdk 1.2 IBTrACS(agency=...) returns only maximum wind and minimum pressure per "
        f"point, not {', '.join(MISSING_IN_CRC_SDK)}; the storm layer cannot be rebuilt and "
        "the committed site/data/sources/ibtracs.json is kept."
    )
