"""One compact JSON file per horizon from a canonical hazard Parquet (shared by the projects).

Each file holds, per cell, the curve evaluated by crc-sdk at fixed return periods
(``Dataset.evaluate(...).return_periods(...)``) plus the raw curve parameters (from
``decode_curves`` and the row's ``curve`` struct). The browser never re-implements a curve
(decided 2026-11-10).

Since crc-sdk 1.x the input is a Dataset 2.0 file: rows keyed by variable, scenario, period,
support and H3 delivery cell, with a tagged ``curve`` struct in place of 0.11's flat ``curve_*``
columns. ``flat_curve`` turns a row back into those columns, which the site files keep.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pyarrow as pa
from crc_sdk import Assets, CellColumn, Dataset, ProbabilityKind

from lab_common.texas import write_json_atomic

RETURN_PERIODS: tuple[int, ...] = (2, 5, 10, 20, 50, 100, 200, 500)
KINDS: tuple[str, ...] = ("fitted", "hurdle", "point_mass", "tabulated", "no_data", "discrete")
SIGNIFICANT_DIGITS = 6
#: 1.x ``curve.kind`` to the kind names of the site files
KIND_NAMES = {
    "parametric": "fitted",
    "hurdle": "hurdle",
    "point_mass": "point_mass",
    "quantile": "tabulated",
    "quantile_curve": "tabulated",
    "discrete": "discrete",
}


@dataclass
class HazardBuild:
    """What one hazard's build produced, for the manifest and the report."""

    hazard: str
    parquet: str
    unit: str
    tail: str
    h3_resolution: int
    horizons: list[int]
    cells_in_texas: int
    rows_per_horizon: dict[int, int] = field(default_factory=dict)
    kinds: dict[str, int] = field(default_factory=dict)
    families: dict[str, int] = field(default_factory=dict)
    no_data_reasons: dict[str, int] = field(default_factory=dict)
    outside_tabulated_support: int = 0
    warnings: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    periods: dict[str, list[int]] = field(default_factory=dict)
    seconds: float = 0.0


def flat_curve(row: dict[str, Any]) -> dict[str, Any]:
    """One Dataset 2.0 row as 0.11's flat curve columns (``curve_kind``, ``curve_type``, ...)."""
    curve = row.get("curve")
    out: dict[str, Any] = {
        "cell_index": row["cell_id"],
        "curve_kind": "no_data",
        "curve_type": None,
        "curve_location": None,
        "curve_scale": None,
        "curve_shape": None,
        "curve_atom_probability": None,
        "curve_atom_location": None,
        "curve_probabilities": None,
    }
    if curve is None or row.get("failure") is not None:
        out["curve_type"] = (row.get("failure") or {}).get("code") or "no_data"
        return out
    kind = curve["kind"]
    out["curve_kind"] = KIND_NAMES.get(kind, kind)
    base = None
    if kind == "parametric":
        base = curve["parametric"]
    elif kind == "hurdle":
        base = json.loads(curve["hurdle"]["base"])
        out["curve_atom_probability"] = curve["hurdle"]["atom_probability"]
        out["curve_atom_location"] = curve["hurdle"]["atom_location"]
        if base.get("kind") != "parametric":
            base = None
    if base is not None:
        out.update(
            curve_type=base["family"],
            curve_location=base["location"],
            curve_scale=base["scale"],
            curve_shape=base.get("shape"),
        )
    elif kind == "point_mass":
        out.update(curve_type="point_mass", curve_location=curve["point_mass"]["value"])
    elif kind in ("quantile", "quantile_curve"):
        out.update(
            curve_type="linear_probability", curve_probabilities=curve[kind]["probabilities"]
        )
    elif kind == "discrete":
        out.update(curve_type="discrete", curve_probabilities=curve["discrete"]["probabilities"])
    else:
        out["curve_type"] = kind
    return out


def _round(value: float | None) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    if value == 0:
        return 0.0
    return float(f"{value:.{SIGNIFICANT_DIGITS}g}")


def _params(row: dict[str, Any]) -> list[Any]:
    """Raw curve description: kind code, type (family or no-data reason), then numbers."""
    kind = row["curve_kind"]
    out: list[Any] = [KINDS.index(kind), row["curve_type"]]
    if kind in ("fitted", "hurdle"):
        out += [
            _round(row["curve_location"]),
            _round(row["curve_scale"]),
            _round(row["curve_shape"]),
        ]
    if kind == "hurdle":
        out += [_round(row["curve_atom_probability"]), _round(row["curve_atom_location"])]
    if kind == "point_mass":
        out += [_round(row["curve_location"])]
    if kind in ("tabulated", "discrete"):
        out += [len(row["curve_probabilities"] or [])]
    return out


def evaluate_cells(
    dataset: Dataset, cells: Sequence[int], return_periods: Sequence[int]
) -> tuple[dict[int, list[float | None]], dict[int, set[str]]]:
    """Return levels per cell, through ``evaluate`` with the cells as assets; and the failure
    codes met per cell (``query_outside_support`` for a quantile curve queried past its knots)."""
    assets = Assets(
        {"asset_id": [f"{c:x}" for c in cells], "cell_id": pa.array(list(cells), pa.uint64())},
        location=CellColumn(),
    )
    table = dataset.evaluate(assets).return_periods(list(return_periods)).read().table
    index = {rp: i for i, rp in enumerate(return_periods)}
    values: dict[int, list[float | None]] = {}
    failures: dict[int, set[str]] = {}
    for row in table.select(
        ["asset_id", "support_id", "query_value", "value", "failure"]
    ).to_pylist():
        if row["support_id"] is None:
            continue
        cell = int(row["asset_id"], 16)
        values.setdefault(cell, [None] * len(return_periods))[index[int(row["query_value"])]] = row[
            "value"
        ]
        if row["failure"] is not None:
            failures.setdefault(cell, set()).add(row["failure"]["code"])
    return values, failures


def evaluate_cells_by_period(
    dataset: Dataset, cells: Sequence[int], return_periods: Sequence[int]
) -> dict[str, tuple[dict[int, list[float | None]], dict[int, set[str]]]]:
    """``evaluate_cells`` for every period of ``dataset`` in one ``evaluate`` call, keyed by
    period ID (one call over several periods costs about what one call over one period does)."""
    assets = Assets(
        {"asset_id": [f"{c:x}" for c in cells], "cell_id": pa.array(list(cells), pa.uint64())},
        location=CellColumn(),
    )
    table = dataset.evaluate(assets).return_periods(list(return_periods)).read().table
    index = {rp: i for i, rp in enumerate(return_periods)}
    out: dict[str, tuple[dict[int, list[float | None]], dict[int, set[str]]]] = {}
    for row in table.select(
        ["asset_id", "period_id", "support_id", "query_value", "value", "failure"]
    ).to_pylist():
        if row["support_id"] is None:
            continue
        values, failures = out.setdefault(row["period_id"], ({}, {}))
        cell = int(row["asset_id"], 16)
        values.setdefault(cell, [None] * len(return_periods))[index[int(row["query_value"])]] = row[
            "value"
        ]
        if row["failure"] is not None:
            failures.setdefault(cell, set()).add(row["failure"]["code"])
    return out


def _unit(unit: Any) -> str | None:
    """A measurement's unit as text: an enum member's value, or the string itself."""
    if unit is None:
        return None
    return str(getattr(unit, "value", unit))


def horizon_of(period: Any) -> int | None:
    """The horizon a period stands for: its year, or the middle of a window (CRC Open's
    ten-year climatologies are "around each horizon: 2050 is 2046-2055"); None for a period
    without years."""
    if period.start is None or period.end is None:
        return None
    if period.start == period.end:
        return int(period.start)
    return int(period.start + (period.end - period.start + 1) // 2 - 1)


def _series_meta(dataset: Dataset) -> dict[str, Any]:
    meta = dataset.metadata
    series = meta.spec.series[0]
    measurement = series.variable.measurement
    probability = series.probability
    return {
        "unit": _unit(getattr(measurement, "unit", None)),
        "value_semantics": series.variable.label or getattr(measurement, "quantity", None),
        "tail": probability.tail.value if probability and probability.tail else None,
        "probability_semantics": "annual_value_distribution"
        if probability and probability.kind is ProbabilityKind.ANNUAL
        else (probability.kind.value if probability else None),
        "resolution": meta.spatial.index_resolution,
    }


def write_horizon_files(
    parquet: Path | Sequence[Path],
    hazard: str,
    cells_by_resolution: dict[int, set[int]],
    out_dir: Path,
    *,
    horizons: tuple[int, ...],
    pathway: str,
    release: str,
    return_periods: tuple[int, ...] = RETURN_PERIODS,
    unit: str | None = None,
    value_semantics: str | None = None,
    period_of: Callable[[Any], int] = lambda period: period.end,
    workers: int | None = None,
    result: HazardBuild | None = None,
) -> HazardBuild:
    """One JSON per horizon from Dataset 2.0 files (CRC Open or curves built here).

    ``parquet`` is one file or the parts of one hazard. ``period_of`` names the horizon of a
    period (by default its last year). ``unit`` and ``value_semantics`` override the label
    written to the site files (the measurement's unit symbol otherwise).
    """
    del workers  # evaluation runs inside crc-sdk
    paths = [parquet] if isinstance(parquet, Path) else list(parquet)
    datasets = [Dataset.open(p) for p in paths]
    meta = _series_meta(datasets[0])
    resolution = meta["resolution"]
    cells = cells_by_resolution[resolution]
    result = result or HazardBuild(
        hazard=hazard,
        parquet=", ".join(str(p) for p in paths),
        unit=unit or meta["unit"],
        tail=meta["tail"],
        h3_resolution=resolution,
        horizons=list(horizons),
        cells_in_texas=len(cells),
    )
    # Each file is read and evaluated once for all horizons, then split by period. A horizon
    # that several periods stand for keeps its own read and evaluate, as before, since their
    # values per cell would otherwise mix in another order.
    found_by: dict[tuple[int, int], list[dict[str, Any]]] = {}
    evaluated: dict[tuple[int, int], dict[str, Any]] = {}
    for d, dataset in enumerate(datasets):
        wanted = {
            h: [p for p in dataset.metadata.spec.periods if period_of(p) == h] for h in horizons
        }
        wanted = {h: ps for h, ps in wanted.items() if ps}
        if all(len(ps) == 1 for ps in wanted.values()):
            batches = [list(wanted)] if wanted else []
        else:
            batches = [[h] for h in wanted]
        for batch in batches:
            periods = [p for h in batch for p in wanted[h]]
            part = dataset.select(periods=periods)
            table = part.read().table
            keep = [i for i, c in enumerate(table["cell_id"].to_pylist()) if c in cells]
            found = table.take(pa.array(keep, pa.int64())).to_pylist()
            by_period = evaluate_cells_by_period(
                part, sorted({r["cell_id"] for r in found}), return_periods
            )
            for h in batch:
                ids = {p.id for p in wanted[h]}
                found_by[d, h] = [r for r in found if r["period_id"] in ids]
                merged: tuple[dict[int, Any], dict[int, set[str]]] = ({}, {})
                for period_id, (v, f) in by_period.items():
                    if period_id in ids:
                        merged[0].update(v)
                        for c, codes in f.items():
                            merged[1].setdefault(c, set()).update(codes)
                evaluated[d, h] = {"values": merged[0], "failures": merged[1]}
    for horizon in horizons:
        rows: list[dict[str, Any]] = []
        values: dict[int, list[float | None]] = {}
        outside = 0
        for d in range(len(datasets)):
            if (d, horizon) not in found_by:
                continue
            rows += [flat_curve(r) for r in found_by[d, horizon]]
            v = evaluated[d, horizon]["values"]
            failures = evaluated[d, horizon]["failures"]
            values.update(v)
            outside += sum(
                sum(1 for x in v[c] if x is None)
                for c, codes in failures.items()
                if "query_outside_support" in codes
            )
        rows.sort(key=lambda r: r["cell_index"])
        result.outside_tabulated_support += outside
        probabilities = [
            1.0 - 1.0 / t if meta["tail"] != "lower" else 1.0 / t for t in return_periods
        ]
        payload = {
            "hazard": hazard,
            "horizon": horizon,
            "pathway": pathway,
            "release": release,
            "unit": unit or meta["unit"],
            "value_semantics": value_semantics or meta["value_semantics"],
            "tail": meta["tail"],
            "probability_semantics": meta["probability_semantics"],
            "h3_resolution": resolution,
            "return_periods": list(return_periods),
            "probabilities": probabilities,
            "kinds": list(KINDS),
            "cells": [f"{row['cell_index']:x}" for row in rows],
            "values": [
                [_round(v) for v in values.get(row["cell_index"], [None] * len(return_periods))]
                for row in rows
            ],
            "params": [_params(row) for row in rows],
        }
        path = out_dir / hazard / f"{horizon}.json"
        write_json_atomic(path, payload)
        result.files.append(str(path.relative_to(out_dir.parent)))
        result.rows_per_horizon[horizon] = len(rows)
        for row in rows:
            result.kinds[row["curve_kind"]] = result.kinds.get(row["curve_kind"], 0) + 1
            if row["curve_kind"] in ("fitted", "hurdle"):
                result.families[row["curve_type"]] = result.families.get(row["curve_type"], 0) + 1
            if row["curve_kind"] == "no_data":
                reason = row["curve_type"]
                result.no_data_reasons[reason] = result.no_data_reasons.get(reason, 0) + 1
    return result
