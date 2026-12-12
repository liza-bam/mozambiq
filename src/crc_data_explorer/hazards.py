"""E3/E4: the Texas explorer's hazard files, built from CRC Open through crc-sdk.

The file format and the evaluation of curves are in ``lab_common.horizons``; this module
writes each CRC Open variable over Texas to a local Dataset 2.0 file (``CRCOpen().select(...)``)
and checks shipped values against crc-sdk evaluating the release itself.

Since the CRC Open release of 2026-11-30 a future horizon is a ten-year climatology around it
(2050 is 2046-2055; ``lab_common.horizons.horizon_of``); river flood keeps single years.
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

import pyarrow as pa
from crc_sdk import Assets, Bounds, CellColumn, CRCOpen, Dataset, Runtime

from lab_common.horizons import (
    KINDS,
    RETURN_PERIODS,
    SIGNIFICANT_DIGITS,
    HazardBuild,
    _params,
    _round,
    evaluate_cells,
    flat_curve,
    horizon_of,
    write_horizon_files,
)

__all__ = [
    "HAZARDS", "HORIZONS", "KINDS", "RETURN_PERIODS", "SIGNIFICANT_DIGITS", "HazardBuild",
    "_params", "_round", "build_hazard", "evaluate_cells", "flat_curve", "horizon_of",
    "materialize", "variable_id", "verify_against_release", "write_horizon_files",
]  # fmt: skip

HORIZONS: tuple[int, ...] = (2030, 2050, 2080)
HAZARDS: tuple[str, ...] = (
    "tx_max",
    "tn_min",
    "rx1day",
    "rflood",
    "wind_max_daily_max",
    "fwi",
    "spei",
    "hot_days",
)
PATHWAY = "ssp585"


def variable_id(hazard: str) -> str:
    """A 0.x CRC Open hazard name as the 1.x variable ID."""
    return f"crc:{hazard}"


def bounds(box: tuple[float, float, float, float]) -> Bounds:
    return Bounds(west=box[0], south=box[1], east=box[2], north=box[3])


def materialize(
    source: CRCOpen,
    hazard: str,
    box: tuple[float, float, float, float],
    cache_dir: Path,
    runtime: Runtime,
    *,
    refresh: bool,
) -> Path:
    """One variable's rows over the box, every period, as a local Dataset 2.0 file.

    The file is reused when present; ``refresh`` reads the release again. All periods are
    kept so any subset of horizons can be built from the file.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / f"{hazard}.parquet"
    if target.exists() and not refresh:
        return target
    source.select(area=bounds(box), variables=variable_id(hazard)).write(
        target, overwrite=True, runtime=runtime
    )
    return target


def build_hazard(
    source: CRCOpen,
    hazard: str,
    box: tuple[float, float, float, float],
    cells_by_resolution: dict[int, set[int]],
    out_dir: Path,
    cache_dir: Path,
    runtime: Runtime,
    *,
    release: str,
    horizons: tuple[int, ...] = HORIZONS,
    return_periods: tuple[int, ...] = RETURN_PERIODS,
    refresh: bool = False,
) -> HazardBuild:
    started = time.time()
    parquet = materialize(source, hazard, box, cache_dir, runtime, refresh=refresh)
    result = write_horizon_files(
        parquet,
        hazard,
        cells_by_resolution,
        out_dir,
        horizons=horizons,
        pathway=PATHWAY,
        release=release,
        return_periods=return_periods,
        period_of=horizon_of,
    )
    report = Dataset.open(parquet).metadata.report
    result.warnings = [f"{d.code}: {d.message}"[:200] for d in report.diagnostics]
    result.periods = {
        str(horizon_of(p)): [p.start, p.end]
        for p in Dataset.open(parquet).metadata.spec.periods
        if horizon_of(p) in horizons
    }
    result.seconds = round(time.time() - started, 1)
    return result


def verify_against_release(
    source: CRCOpen,
    hazard: str,
    out_dir: Path,
    runtime: Runtime,
    *,
    sample: int = 5,
    horizons: tuple[int, ...] = HORIZONS,
    return_periods: tuple[int, ...] = RETURN_PERIODS,
    seed: int = 7,
    inspection: Any = None,
) -> dict[str, Any]:
    """The Phase 1 'done' test: shipped values equal crc-sdk evaluating the release itself
    (``CRCOpen().select(...).evaluate(Assets(...))``) at sampled cells.

    ``inspection`` is ``source.inspect(runtime=runtime)`` when the caller already has it
    (inspecting the release takes about 6 s; one inspection serves every hazard)."""
    import json
    import random

    first = json.loads((out_dir / hazard / f"{horizons[0]}.json").read_text())
    rng = random.Random(seed)
    skip = {first["kinds"].index("tabulated"), first["kinds"].index("no_data")}
    candidates = [i for i, p in enumerate(first["params"]) if p[0] not in skip]
    chosen = rng.sample(candidates, min(sample, len(candidates)))
    cell_ids = [int(first["cells"][i], 16) for i in chosen]
    assets = Assets(
        {"asset_id": [f"{c:x}" for c in cell_ids], "cell_id": pa.array(cell_ids, pa.uint64())},
        location=CellColumn(),
    )
    periods = {
        horizon_of(s.period): s.period
        for s in (inspection or source.inspect(runtime=runtime)).series
        if s.variable.id == variable_id(hazard)
        and s.period is not None
        and horizon_of(s.period) in horizons
    }
    table = (
        source.select(variables=variable_id(hazard), periods=list(periods.values()))
        .evaluate(assets)
        .return_periods(list(return_periods))
        .read(runtime=runtime)
        .table
    )
    by_period = {p.id: h for h, p in periods.items()}
    checked = 0
    mismatches: list[dict[str, Any]] = []
    shipped_files = {h: json.loads((out_dir / hazard / f"{h}.json").read_text()) for h in horizons}
    columns = ["asset_id", "period_id", "query_value", "value"]
    for row in table.select(columns).to_pylist():
        horizon = by_period[row["period_id"]]
        shipped = shipped_files[horizon]
        index = shipped["cells"].index(row["asset_id"])
        mine = shipped["values"][index][return_periods.index(int(row["query_value"]))]
        theirs = row["value"]
        checked += 1
        if theirs is None and mine is None:
            continue
        if (
            theirs is None
            or mine is None
            or not math.isclose(theirs, mine, rel_tol=1e-5, abs_tol=1e-6)
        ):
            mismatches.append(
                {
                    "cell": row["asset_id"],
                    "horizon": horizon,
                    "rp": int(row["query_value"]),
                    "shipped": mine,
                    "evaluate": theirs,
                }
            )
    return {
        "hazard": hazard,
        "cells": [f"{c:x}" for c in cell_ids],
        "values_checked": checked,
        "mismatches": mismatches,
    }
