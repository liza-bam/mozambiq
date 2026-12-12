"""Sources track (S1): schematic explorer layers for crc-sdk sources other than CRC Open.

``python -m crc_data_explorer.sources [--only name ...]`` writes GeoJSON files under
``site/data/sources/`` plus a ``manifest.json`` data card (G2). Layers are registered in
``site/layers.json`` with kind ``points`` or ``lines``; the page draws them generically.

Curves at points are either published by the source (NOAA CO-OPS annual exceedance levels,
shipped as published) or fitted by crc-sdk (GHCNh station curves, ``SampleFit`` from
crc-framework, evaluated with ``Dataset.evaluate`` at the same return periods as the CRC Open
layers). Nothing is fitted or interpolated here. The IBTrACS layer cannot be rebuilt with
crc-sdk 1.2 (``crc_data_explorer.tracks``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import time
import warnings
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Any

from crc_data_explorer.hazards import KINDS, RETURN_PERIODS, _params, _round, flat_curve
from lab_common import PINNED
from lab_common.horizons import _series_meta
from lab_common.texas import write_json_atomic

TEXAS = (-106.645646, 25.837377, -93.508292, 36.500704)
GHCNH_YEARS = (2000, 2024)

# NOAA CO-OPS water-level stations in Texas (state == "TX"), listed 2026-11-10 from
# https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels
COOPS_TX_STATIONS = (
    "8770475",
    "8770520",
    "8770613",
    "8770777",
    "8770808",
    "8770822",
    "8770971",
    "8771013",
    "8771341",
    "8771367",
    "8771450",
    "8771486",
    "8771972",
    "8772471",
    "8772985",
    "8773037",
    "8773146",
    "8773259",
    "8773701",
    "8773767",
    "8774230",
    "8774513",
    "8774770",
    "8775132",
    "8775222",
    "8775237",
    "8775241",
    "8775283",
    "8775296",
    "8775792",
    "8775870",
    "8776139",
    "8776604",
    "8777812",
    "8778490",
    "8779280",
    "8779748",
    "8779749",
    "8779770",
)


def _f(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def in_box(lon: float, lat: float, box: tuple[float, float, float, float]) -> bool:
    return box[0] <= lon <= box[2] and box[1] <= lat <= box[3]


# ---------------------------------------------------------------- IBTrACS (tracks)
def build_ibtracs(cache_dir: Path, out: Path) -> dict[str, Any]:
    """Explorer v2: storm records with per-point wind, from ``crc_data_explorer.tracks``."""
    from crc_data_explorer.tracks import build_tracks

    return build_tracks(cache_dir, out)


# ---------------------------------------------------------------- crc-sdk helpers
def _bounds(box: tuple[float, float, float, float]) -> Any:
    from crc_sdk import Bounds

    return Bounds(west=box[0], south=box[1], east=box[2], north=box[3])


def _runtime(cache: Path, workers: int | None = None) -> Any:
    from crc_sdk import Cache, Runtime

    cache.mkdir(parents=True, exist_ok=True)
    return Runtime(cache=Cache.reuse(cache), workers=workers or 1)


def _diagnostics(report: Any) -> list[str]:
    """A report's diagnostics as ``code: first message (n times)``, one line per code."""
    seen: dict[str, tuple[str, int]] = {}
    for item in report.diagnostics:
        message, count = seen.get(item.code, (str(item.message), 0))
        seen[item.code] = (message, count + 1)
    return [f"{code}: {message} ({count} times)"[:200] for code, (message, count) in seen.items()]


def _sample_fit(minimum_samples: int = 3) -> Any:
    """GEV by sample L-moments, as 0.11's ``BlockExtremaPolicy.curated`` fitted."""
    from crc_framework import DistributionFamily, SampleEstimator, SampleFit

    return SampleFit(
        family=DistributionFamily.GENERALIZED_EXTREME_VALUE,
        estimator=SampleEstimator.L_MOMENTS,
        minimum_samples=minimum_samples,
    )


def _centre_year(years: tuple[int, int]) -> int:
    """The horizon written for an observation window: the middle year, rounded down (as 0.11)."""
    return (years[0] + years[1]) // 2


def point_of(geometry: bytes) -> tuple[float, float]:
    """Longitude and latitude of a WKB geometry: the point itself, else its centroid."""
    import shapely

    shape = shapely.from_wkb(geometry)
    if shape.geom_type != "Point":
        shape = shape.centroid
    return shape.x, shape.y


def evaluate_points(
    dataset: Any,
    points: Sequence[tuple[str, float, float]],
    return_periods: Sequence[int],
    *,
    nearest_km: float | None = None,
    runtime: Any = None,
) -> dict[str, tuple[str, list[float | None]]]:
    """Return levels at points through ``Dataset.evaluate(Assets(...))``.

    ``points`` are ``(asset_id, longitude, latitude)``. The result maps an asset to the
    support it matched and its values in the order of ``return_periods`` (None where crc-sdk
    gives no value, for example a query outside a quantile curve's knots). Unmatched assets
    are left out. ``nearest_km`` matches point supports within that distance
    (``SpatialMatch.nearest``); otherwise the support covering the point.
    """
    from crc_sdk import Assets, Distance, SpatialMatch

    if not points:
        return {}
    assets = Assets(
        {
            "asset_id": [p[0] for p in points],
            "longitude": [float(p[1]) for p in points],
            "latitude": [float(p[2]) for p in points],
        }
    )
    spatial = (
        None
        if nearest_km is None
        else SpatialMatch.nearest(max_distance=Distance.kilometres(nearest_km))
    )
    table = (
        dataset.evaluate(assets, spatial=spatial)
        .return_periods(list(return_periods))
        .read(runtime=runtime)
        .table
    )
    index = {int(rp): i for i, rp in enumerate(return_periods)}
    out: dict[str, tuple[str, list[float | None]]] = {}
    for row in table.select(["asset_id", "support_id", "query_value", "value"]).to_pylist():
        if row["support_id"] is None:
            continue
        support, values = out.setdefault(
            row["asset_id"], (row["support_id"], [None] * len(return_periods))
        )
        if support == row["support_id"]:  # a point on a shared edge keeps its first support
            values[index[int(row["query_value"])]] = row["value"]
    return out


# ---------------------------------------------------------------- NOAA CO-OPS (points)
def coops_feature(info: dict[str, Any], levels: list[dict[str, Any]]) -> dict | None:
    """One station's published annual-exceedance levels as a point with a curve (pure)."""
    if not levels:
        return None
    first = levels[0]
    lon, lat = _f(first.get("longitude")), _f(first.get("latitude"))
    if lon is None or lat is None:
        return None
    rows = sorted(
        (
            r
            for r in levels
            if _f(r.get("published_return_period_years")) and _f(r.get("water_level_m")) is not None
        ),
        key=lambda r: float(r["published_return_period_years"]),
    )
    station = info.get("station") if isinstance(info.get("station"), dict) else {}
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
        "properties": {
            "label": f"{first.get('station_name')} ({first.get('station_id')})",
            "station_id": first.get("station_id"),
            "datum": f"{first.get('datum')} (epoch {first.get('datum_epoch')})",
            "trend_mm_per_year": _f(info.get("trend")),
            "trend_period": f"{info.get('trend_start_date')} to {info.get('trend_end_date')}"
            if info.get("trend_start_date")
            else None,
            "levels_published": len(rows),
            "curve": {
                "return_periods": [float(r["published_return_period_years"]) for r in rows],
                "values": [float(r["water_level_m"]) for r in rows],
                "lower_90ci": [_f(r.get("lower_90ci_m")) for r in rows],
                "upper_90ci": [_f(r.get("upper_90ci_m")) for r in rows],
                "unit": f"m above {first.get('datum')}",
                "note": (
                    "Published by NOAA CO-OPS (annual exceedance probability levels, "
                    "detrended series); not fitted by crc-sdk."
                ),
            },
            "station_title": station.get("stationTitle") if isinstance(station, dict) else None,
        },
    }


#: the start of the label crc-sdk 1.2 gives a station's level variable
COOPS_LABEL = "Annual high-water elevation at "


def coops_levels(
    rows: list[dict[str, Any]], variables: dict[str, tuple[str | None, str | None]]
) -> list[dict[str, Any]]:
    """crc-sdk 1.2 ``NOAAWaterLevels().confidence_intervals()`` rows as the level dicts
    ``coops_feature`` takes (pure).

    ``variables`` maps a variable ID to its label and the datum of its measurement
    (``noaa:{station}:{datum}:{epoch}``), from the read's metadata. Each row carries the
    published return period (``coordinate.years``), the central level (``value``) and the
    90% bounds (``interval``).
    """
    out = []
    for row in rows:
        coordinate = row.get("coordinate") or {}
        if coordinate.get("kind") != "return_period" or row.get("geometry") is None:
            continue
        label, datum = variables.get(row["variable_id"], (None, None))
        parts = (datum or "").split(":", 3)
        lon, lat = point_of(row["geometry"])
        interval = row.get("interval") or {}
        out.append(
            {
                "station_id": row.get("station_id"),
                "station_name": (label or "").removeprefix(COOPS_LABEL) or None,
                "longitude": lon,
                "latitude": lat,
                "datum": parts[2] if len(parts) == 4 else None,
                "datum_epoch": parts[3] if len(parts) == 4 else None,
                "published_return_period_years": coordinate.get("years"),
                "water_level_m": row.get("value"),
                "lower_90ci_m": interval.get("lower"),
                "upper_90ci_m": interval.get("upper"),
            }
        )
    return out


def build_coops(cache_dir: Path, out: Path) -> dict[str, Any]:
    from crc_sdk import NOAAWaterLevels

    started = time.time()
    runtime = _runtime(cache_dir / "coops")
    features, skipped = [], {}
    for sid in COOPS_TX_STATIONS:
        # The evidence rows of confidence_intervals() carry the published return period, the
        # central level and the 90% bounds together; levels() holds the same central levels
        # as a quantile curve keyed by probability, without the published return periods.
        try:
            result = (
                NOAAWaterLevels()
                .select(stations=[sid])
                .confidence_intervals()
                .read(runtime=runtime)
            )
        except Exception as error:  # noqa: BLE001 - a station without the product is a finding, not a crash
            skipped[sid] = f"{type(error).__name__}: {str(error)[:160]}"
            continue
        variables = {
            v.id: (v.label, getattr(v.measurement, "datum", None))
            for v in result.metadata.spec.variables
        }
        # crc-sdk 1.2 does not return the station's sea-level trend, its period or the
        # station title that 0.11's source_info() gave: those properties are None.
        feature = coops_feature({}, coops_levels(result.table.to_pylist(), variables))
        if feature is None:
            skipped[sid] = "no published levels"
            continue
        features.append(feature)
    write_json_atomic(out, {"type": "FeatureCollection", "features": features})
    return {
        "layer": "coops",
        "file": str(out),
        "stations_tried": len(COOPS_TX_STATIONS),
        "stations_with_levels": len(features),
        "skipped": skipped,
        "source": (
            "NOAA CO-OPS Extreme Water Levels product (api.tidesandcurrents.noaa.gov) through "
            "crc-sdk NOAAWaterLevels; station list from the CO-OPS metadata API, 2026-11-10"
        ),
        "licence": "U.S. government work; attribution requested (NOAA CO-OPS)",
        "seconds": round(time.time() - started, 1),
        "bytes": out.stat().st_size,
    }


# ---------------------------------------------------------------- GHCNh (points with fitted curves)
def station_of(support_id: str) -> str:
    """The station ID of a crc-sdk 1.x station support (``{station}@{position hash}``)."""
    return support_id.partition("@")[0]


def station_features(
    table_rows: list[dict[str, Any]],
    values: list[tuple[float | None, ...]],
    names: dict[str, str],
    unit: str,
    return_periods=RETURN_PERIODS,
    *,
    horizon: int | None = None,
) -> list[dict]:
    """Dataset 2.0 station rows + evaluated values -> point features with a curve (pure)."""
    import shapely

    features = []
    for row, vals in zip(table_rows, values, strict=True):
        geom = shapely.from_wkb(row["geometry"]) if row.get("geometry") else None
        if geom is None:
            continue
        sid = station_of(row["support_id"])
        flat = flat_curve(row)
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [round(geom.x, 4), round(geom.y, 4)]},
                "properties": {
                    "label": f"{names.get(sid, sid)} ({sid})",
                    "station": sid,
                    "hazard": row.get("variable_id"),
                    "horizon": horizon,
                    "curve_kind": flat["curve_kind"],
                    "family": flat["curve_type"],
                    "cell_index": f"{flat['cell_index']:x}"
                    if flat.get("cell_index") is not None
                    else None,
                    "params": _params(flat),
                    "curve": {
                        "return_periods": list(return_periods),
                        "values": [_round(v) for v in vals],
                        "unit": unit,
                        "note": (
                            "Fitted by crc-sdk (GEV, sample L-moments) from GHCNh hourly "
                            "temperature, evaluated by Dataset.evaluate at the station."
                        ),
                    },
                },
            }
        )
    return features


def _ghcnh_dataset_path(cache_dir: Path) -> Path:
    # a new name: the 0.11 file at ghcnh-txx-texas.parquet is not a Dataset 2.0 file
    return cache_dir / "ghcnh" / "ghcnh-txx-texas.dataset.parquet"


def build_ghcnh(
    cache_dir: Path, out: Path, *, max_stations: int = 40, workers: int | None = None
) -> dict[str, Any]:
    from crc_sdk import Dataset, FitFailure, GHCNh, Period

    started = time.time()
    cache = cache_dir / "ghcnh"
    runtime = _runtime(cache, workers)
    window = Period.window(*GHCNH_YEARS)
    recipe = GHCNh(indicator=GHCNh.Indicator.ANNUAL_MAXIMUM_DAILY_MAXIMUM_TEMPERATURE)
    catalogue = recipe.select(area=_bounds(TEXAS), time=window).inspect(runtime=runtime).stations
    usw = [s for s in catalogue if s.id.startswith("USW")][:max_stations]
    names = {s.id: s.label for s in usw}
    target = _ghcnh_dataset_path(cache_dir)
    notes: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        samples = recipe.select(stations=[s.id for s in usw], time=window).read(runtime=runtime)
        # 0.11's minimum_years=15 is the fit's minimum number of samples; a station with
        # fewer usable years keeps a no-data row, as 0.11 did
        fitted = samples.fit(_sample_fit(minimum_samples=15), on_failure=FitFailure.KEEP_NO_DATA)
        fitted.write(target, overwrite=True, runtime=runtime)
    notes.extend(sorted({str(w.message)[:200] for w in caught}))
    notes.extend(_diagnostics(samples.report))
    dataset = Dataset.open(target)
    meta = _series_meta(dataset)
    rows = sorted(dataset.read().table.to_pylist(), key=lambda r: r["support_id"])
    points = [(r["support_id"], *point_of(r["geometry"])) for r in rows if r.get("geometry")]
    evaluated = evaluate_points(dataset, points, RETURN_PERIODS, nearest_km=1.0)
    rows = [r for r in rows if r.get("geometry")]
    values = [
        tuple(evaluated.get(r["support_id"], ("", [None] * len(RETURN_PERIODS)))[1]) for r in rows
    ]
    unit = meta["unit"]
    features = station_features(rows, values, names, unit, horizon=_centre_year(GHCNH_YEARS))
    write_json_atomic(out, {"type": "FeatureCollection", "features": features})
    kinds: dict[str, int] = {}
    for r in rows:
        kind = flat_curve(r)["curve_kind"]
        kinds[kind] = kinds.get(kind, 0) + 1
    return {
        "layer": "ghcnh",
        "file": str(out),
        "stations_in_texas_catalogue": len(catalogue),
        "stations_requested": len(usw),
        "stations_with_curves": len(features),
        "years": list(GHCNH_YEARS),
        "kinds": kinds,
        "unit": unit,
        "tail": meta["tail"],
        "probability_semantics": meta["probability_semantics"],
        "warnings": notes,
        "source": str(dataset.metadata.source)[:400],
        "licence": "CC0-1.0 per the AWS registry; attribution requested (NOAA GHCNh)",
        "seconds": round(time.time() - started, 1),
        "bytes": out.stat().st_size,
    }


def verify_ghcnh(cache_dir: Path, out: Path, *, sample: int = 3) -> dict[str, Any]:
    """Shipped station values equal crc-sdk's ``Dataset.evaluate`` at the station point
    (nearest station support within 1 km; the shipped coordinates are rounded)."""
    from crc_sdk import Dataset

    payload = json.loads(out.read_text())
    feats = payload["features"][:sample]
    if not feats:
        return {"layer": "ghcnh", "values_checked": 0, "mismatches": [], "note": "no features"}
    points = [(f["properties"]["station"], *f["geometry"]["coordinates"][:2]) for f in feats]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        evaluated = evaluate_points(
            Dataset.open(_ghcnh_dataset_path(cache_dir)), points, RETURN_PERIODS, nearest_km=1.0
        )
    checked, mismatches = 0, []
    for feat in feats:
        station = feat["properties"]["station"]
        _support, theirs_all = evaluated.get(station, ("", [None] * len(RETURN_PERIODS)))
        for rp, mine, theirs in zip(
            RETURN_PERIODS, feat["properties"]["curve"]["values"], theirs_all, strict=True
        ):
            checked += 1
            if mine is None and theirs is None:
                continue
            if (
                mine is None
                or theirs is None
                or not math.isclose(mine, theirs, rel_tol=1e-5, abs_tol=1e-6)
            ):
                mismatches.append(
                    {"station": station, "rp": rp, "shipped": mine, "evaluate": theirs}
                )
    return {"layer": "ghcnh", "values_checked": checked, "mismatches": mismatches}


# ---------------------------------------------------------------- ERA5 txx baseline (h3-cells, r4)
ERA5_YEARS = (1991, 2020)
ERA5_RESOLUTION = 4


def box_cells(box: tuple[float, float, float, float], resolution: int) -> list[int]:
    """H3 cells whose centres lie in a lon/lat box (pure)."""
    from h3.api import basic_int as h3

    west, south, east, north = box
    shape = h3.LatLngPoly([(south, west), (south, east), (north, east), (north, west)])
    return sorted(int(c) for c in h3.h3shape_to_cells(shape, resolution))


def build_era5(cache_dir: Path, out_dir: Path, *, workers: int | None = None) -> dict[str, Any]:
    """ERA5 ``txx`` 1991–2020 fitted by crc-sdk per ERA5 pixel, shown on H3 r4 cells.

    Written in the same file shape as the CRC Open hazard files
    (``data/hazards/{hazard}/{horizon}.json``) so the page draws it through the ``h3-cells``
    kind; the registry entry carries its own ``horizons`` (the window centre).

    Forced by crc-sdk 1.2 (0.11 read the 1.5° WeatherBench2 store, land only, and fitted on
    H3 r4 cells): ``ERA5`` reads only the hourly 0.25° ARCO store, has no land mask and
    delivers one support per 0.25° pixel. Each pixel is fitted (GEV, sample L-moments) and
    each r4 cell whose centre lies in the Texas box shows the curve of the pixel under its
    centre, evaluated there by crc-sdk; sea cells are included. Reading 30 years of hourly
    global chunks is a large download.
    """
    from crc_sdk import ERA5, Dataset, FitFailure, Period

    started = time.time()
    cache = cache_dir / "era5"
    runtime = _runtime(cache, workers)
    # a new name: the 0.11 file at era5-txx-r4.parquet is not a Dataset 2.0 file
    target = cache / "era5-txx-texas.dataset.parquet"
    notes: list[str] = []
    if not target.exists():
        recipe = ERA5(indicator=ERA5.Indicator.ANNUAL_MAXIMUM_DAILY_MAXIMUM_TEMPERATURE).select(
            area=_bounds(TEXAS), time=Period.window(*ERA5_YEARS)
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            samples = recipe.read(runtime=runtime)
            fitted = samples.fit(_sample_fit(), on_failure=FitFailure.KEEP_NO_DATA)
            fitted.write(target, overwrite=True, runtime=runtime)
        notes.extend(sorted({str(w.message)[:200] for w in caught}))
        notes.extend(_diagnostics(samples.report))
    dataset = Dataset.open(target)
    meta = _series_meta(dataset)
    pixels = {r["support_id"]: flat_curve(r) for r in dataset.read().table.to_pylist()}
    from h3.api import basic_int as h3

    points = []
    for cell in box_cells(TEXAS, ERA5_RESOLUTION):
        lat, lon = h3.cell_to_latlng(cell)
        points.append((f"{cell:x}", lon, lat))
    evaluated = evaluate_points(dataset, points, RETURN_PERIODS, runtime=runtime)
    cells = [p[0] for p in points if p[0] in evaluated]
    horizon = _centre_year(ERA5_YEARS)
    source = dataset.metadata.source
    release = (
        f"ERA5 via crc-sdk {source.provider}/{source.product}"
        f"{'' if source.release is None else ' ' + source.release.id}"
        if source is not None
        else "ERA5"
    )
    payload = {
        "hazard": "era5_txx",
        "horizon": horizon,
        "pathway": "historical",
        "release": release,
        "unit": meta["unit"],
        "value_semantics": meta["value_semantics"],
        "tail": meta["tail"],
        "probability_semantics": meta["probability_semantics"],
        "h3_resolution": ERA5_RESOLUTION,
        "return_periods": list(RETURN_PERIODS),
        "probabilities": _probabilities(meta["tail"]),
        "kinds": list(KINDS),
        "cells": cells,
        "values": [[_round(v) for v in evaluated[c][1]] for c in cells],
        "params": [_params(pixels[evaluated[c][0]]) for c in cells],
    }
    path = out_dir / f"{horizon}.json"
    write_json_atomic(path, payload)
    files = [str(path)]
    return {
        "layer": "era5_txx",
        "files": files,
        "years": list(ERA5_YEARS),
        "h3_resolution": ERA5_RESOLUTION,
        "horizons": [horizon],
        "cells_per_horizon": {str(horizon): len(cells)},
        "pixels_fitted": len(pixels),
        "unit": meta["unit"],
        "tail": meta["tail"],
        "probability_semantics": meta["probability_semantics"],
        "temporal_window": list(ERA5_YEARS),
        "fitting": "GEV, sample L-moments, per ERA5 0.25 degree pixel (crc_framework.SampleFit)",
        "warnings": notes,
        "source": str(source)[:400],
        "licence": (
            "CC BY 4.0 (Copernicus); "
            "'Contains modified Copernicus Climate Change Service information'"
        ),
        "seconds": round(time.time() - started, 1),
        "bytes": sum(Path(f).stat().st_size for f in files),
    }


def _probabilities(tail: str | None) -> list[float]:
    """Non-exceedance probability of each return period (``1 / T`` for a lower tail)."""
    return [1.0 / t if tail == "lower" else 1.0 - 1.0 / t for t in RETURN_PERIODS]


# ---------------------------------------------------------------- JRC flood depth (h3-cells)
# One layer per area; the same boxes and resolutions as the source validation project's assessment
# of `jrc-flood` (docs/validation/reports/V8.1-jrc-flood-verification.md).
JRC_AREAS: tuple[tuple[str, str, tuple[float, float, float, float], int], ...] = (
    ("glofas_tx", "glofas", TEXAS, 7),
    ("glofas_houston", "glofas", (-95.9, 29.3, -94.9, 30.2), 9),
    ("glofas_austin", "glofas", (-98.0, 30.0, -97.5, 30.5), 9),
    ("glofas_fremont", "glofas", (-122.15, 37.42, -121.85, 37.62), 10),
    ("efas_rhine", "efas", (7.0, 49.7, 8.5, 50.9), 7),
)
JRC_FIRST_PERIOD = 10  # the shortest return period JRC publishes; shorter ones are not shown


def cells_touching(geometry: bytes, resolution: int) -> list[int]:
    """H3 cells a pixel polygon overlaps (a point: the cell holding it) (pure)."""
    import shapely
    from h3.api import basic_int as h3

    shape = shapely.from_wkb(geometry)
    if shape.geom_type == "Point":
        return [int(h3.latlng_to_cell(shape.y, shape.x, resolution))]
    ring = [(lat, lon) for lon, lat in shape.exterior.coords[:-1]]
    cells = h3.h3shape_to_cells_experimental(h3.LatLngPoly(ring), resolution, contain="overlap")
    return sorted(int(c) for c in cells)


def largest_by_cell(
    geometries: Sequence[bytes], values: Any, resolution: int
) -> tuple[Any, Any, Any]:
    """Per H3 cell, the largest value among the pixels touching it (pure).

    ``values`` has one row per pixel and one column per return period, NaN where empty.
    Returns the sorted cells, their largest values (NaN where every pixel is empty) and the
    number of pixels touching each cell.
    """
    import numpy as np

    rows: list[int] = []
    cells: list[int] = []
    for index, geometry in enumerate(geometries):
        touched = cells_touching(geometry, resolution)
        rows += [index] * len(touched)
        cells += touched
    values = np.asarray(values, dtype=float).reshape(len(geometries), -1)
    unique, inverse, counts = np.unique(
        np.asarray(cells, dtype=np.uint64), return_inverse=True, return_counts=True
    )
    largest = np.full((len(unique), values.shape[1]), np.nan)
    np.fmax.at(largest, inverse, values[np.asarray(rows, dtype=np.int64)])
    return unique, largest, counts


def build_jrc(cache_dir: Path, out_dir: Path, *, workers: int | None = None) -> dict[str, Any]:
    """JRC river flood depth (GloFAS, EFAS) as published, reduced to one value per H3 cell.

    crc-sdk 1.2 returns each flooded source pixel with the publisher's depths as quantile
    knots (no fit; 0.11 fitted a Gumbel per pixel, so values differ by design). Each pixel's
    curve is evaluated by crc-sdk (``Dataset.evaluate`` at the pixel centre) and a cell at the
    layer's resolution gets the largest value among the pixels touching it, as crc-docs'
    ``flood_risk_by_province`` notebook does. Return periods shorter than the publisher's
    shortest (10 years) are left empty; a value outside the published knots is null.
    """
    import numpy as np
    from crc_sdk import JRC, Dataset

    started = time.time()
    layers: dict[str, Any] = {}
    files: list[str] = []
    shown = [p for p in RETURN_PERIODS if p >= JRC_FIRST_PERIOD]
    for layer, product, bounds, resolution in JRC_AREAS:
        folder = (cache_dir / "jrc" / layer).resolve()
        runtime = _runtime(folder / "cache", workers)
        # a new name: the 0.11 file at hazard.parquet is not a Dataset 2.0 file
        target = folder / "dataset.parquet"
        notes: list[str] = []
        if not target.exists():
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                JRC(product=JRC.Product(product)).select(area=_bounds(bounds)).write(
                    target, overwrite=True, runtime=runtime
                )
            notes.extend(sorted({str(w.message)[:200] for w in caught}))
        dataset = Dataset.open(target)
        notes.extend(_diagnostics(dataset.metadata.report))
        meta = _series_meta(dataset)
        table = dataset.read().table.select(["support_id", "geometry"])
        supports = table["support_id"].to_pylist()
        geometries = table["geometry"].to_pylist()
        evaluated = evaluate_points(
            dataset,
            [(s, *point_of(g)) for s, g in zip(supports, geometries, strict=True)],
            shown,
            runtime=runtime,
        )
        per_pixel = np.full((len(supports), len(RETURN_PERIODS)), np.nan)
        columns = [RETURN_PERIODS.index(p) for p in shown]
        for index, support in enumerate(supports):
            found = evaluated.get(support)
            if found is not None:
                per_pixel[index, columns] = [np.nan if v is None else v for v in found[1]]
        cells, values, counts = largest_by_cell(geometries, per_pixel, resolution)
        source = dataset.metadata.source
        release = None if source is None or source.release is None else source.release.id
        uri = source.resources[0].uri if source is not None and source.resources else None
        payload = {
            "hazard": f"jrc_{layer}",
            "horizon": 0,
            "pathway": "historical",
            "release": f"{product} {release}",
            "unit": meta["unit"],
            "value_semantics": f"{meta['value_semantics']}: largest pixel value in the cell",
            "tail": meta["tail"],
            "probability_semantics": meta["probability_semantics"],
            "h3_resolution": resolution,
            "return_periods": list(RETURN_PERIODS),
            "probabilities": _probabilities(meta["tail"]),
            "kinds": [
                "largest of the cell's pixel curves (published depths, linear between the "
                "publisher's return periods; not fitted)"
            ],
            "cells": [f"{int(cell):x}" for cell in cells],
            "values": [
                [None if not math.isfinite(v) else round(float(v), 3) for v in row]
                for row in values
            ],
            "params": [[0, int(count)] for count in counts],
        }
        path = out_dir / f"jrc_{layer}" / "0.json"
        write_json_atomic(path, payload)
        files.append(str(path))
        at100 = values[:, RETURN_PERIODS.index(100)] if len(cells) else np.array([])
        layers[layer] = {
            "dataset": product,
            "bounds": list(bounds),
            "h3_resolution": resolution,
            "rows": len(supports),
            "cells": len(cells),
            "release": release,
            "uri": uri,
            "largest_at_100_years_m": round(float(np.nanmax(at100)), 3)
            if np.isfinite(at100).any()
            else None,
            "cells_below_zero_at_10_years": int((values[:, RETURN_PERIODS.index(10)] < 0).sum())
            if len(cells)
            else 0,
            "warnings": notes,
            "bytes": path.stat().st_size,
        }
    return {
        "layer": "jrc",
        "files": files,
        "areas": layers,
        "reduction": "largest value among the source pixels touching a cell",
        "evaluated_by": "crc_sdk Dataset.evaluate(...).return_periods(...) at each pixel centre",
        "return_periods_shown": shown,
        "licence": (
            "crc-sdk states CC BY 4.0; the publisher's README names the Open Database License "
            "v1.0 and its copyright.txt CC BY 4.0 (finding CRC-018-JRC)"
        ),
        "seconds": round(time.time() - started, 1),
        "bytes": sum(Path(f).stat().st_size for f in files),
    }


BUILDERS = {
    "ibtracs": build_ibtracs,
    "coops": build_coops,
    "ghcnh": build_ghcnh,
    "era5": build_era5,
    "jrc": build_jrc,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("site/data/sources"))
    parser.add_argument("--cache", type=Path, default=Path("data/cache/sources"))
    parser.add_argument("--only", nargs="+", default=list(BUILDERS))
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    manifest = (
        json.loads(manifest_path.read_text())
        if manifest_path.exists()
        else {"layers": {}, "verification": {}}
    )
    started = time.time()
    for name in args.only:
        if name == "era5":
            target = args.out / "era5_txx"
        elif name == "jrc":
            target = args.out
        elif name == "ibtracs":
            target = args.out / "ibtracs.json"
        else:
            target = args.out / f"{name}.geojson"
        record = BUILDERS[name](args.cache, target)
        manifest["layers"][name] = record
        keys = (
            "storms_crossing_texas",
            "track_points",
            "stations_with_levels",
            "stations_with_curves",
        )
        keys += ("kinds", "seconds", "bytes")
        print(f"{name}: {json.dumps({k: v for k, v in record.items() if k in keys})}")
        if args.verify and name == "ghcnh":
            check = verify_ghcnh(args.cache, args.out / "ghcnh.geojson")
            manifest["verification"]["ghcnh"] = check
            n_bad = len(check["mismatches"])
            print(f"verify ghcnh: {check['values_checked']} values, {n_bad} mismatches")
    manifest.update(
        {
            "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "versions": {name: version(name) for name in PINNED},
            "return_periods": list(RETURN_PERIODS),
            "texas_bounds": TEXAS,
            "seconds": round(time.time() - started, 1),
        }
    )
    write_json_atomic(manifest_path, manifest, indent=1)
    failed = [k for k, v in manifest["verification"].items() if v.get("mismatches")]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
