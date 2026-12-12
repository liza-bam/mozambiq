# ruff: noqa: E501  (long card strings read better on one line)
"""C2 and C3: pool neighbouring cells, fit curves through ``Dataset.from_quantiles(...).fit(...)``.

Pooling rule (recorded in the data card): a cell's sample is the union of the annual maxima of
every cell within ``k`` H3 rings of it (k=1: the cell and its six neighbours, 7 × years values).
This is "station-year" pooling: it keeps the per-year zeros, multiplies the sample size and
smooths the reporting noise of single cells. It also smooths real gradients over about
2k+1 cells (~35 km per ring at r5), which the sensitivity note quantifies.

From samples to curves (the method of crc-sdk 0.11's ``CDFCurveFitPolicy`` on samples, which
1.x removed; reproduced here on crc-sdk and crc-framework 1.2):

- each cell's pooled samples are sorted, clipped at the lower bound 0 and resampled to 1,001
  even probabilities (linear order statistics); the 999 interior knots are the evidence;
- knots that all share one value are a point mass (crc-sdk returns them without fitting);
- knots with a plateau of at least two at their lowest value get a hurdle fit: a point mass at
  that value with the plateau's largest probability, and the family above it;
- knots without such a plateau get a plain quantile fit of the family (0.11 then censored it at
  0, which leaves every quantile above the atom unchanged);
- the family is tried first, then Gumbel when the family is another one (0.11's
  ``fallback_families``); a curve no family fits keeps its knots (``FitFailure.KEEP_EVIDENCE``,
  0.11's ``parametric_failure_action="tabulated"``).

Each group of curves that needs another fit specification is its own canonical file (a
"part"); with the shipped settings every cell falls in one group and there is one file.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import crc_framework as cf
import h3
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from crc_sdk import (
    Assets,
    CellColumn,
    Dataset,
    FitFailure,
    Period,
    Probability,
    QuantileColumns,
    ReleaseReference,
    ResourceIdentity,
    Scenario,
    SourceIdentity,
    Variable,
    decode_curves,
)

from crc_lab.curves.annual_maxima import GUST, GUST_UNIT, HAIL, HAIL_UNIT, Window
from lab_common.horizons import flat_curve

PATHWAY = "observed"
SOURCE_ID = "crc-lab-storm-events"
RETURN_PERIODS = (2, 5, 10, 20, 50, 100)
LOWER_BOUND = 0.0
#: 0.11's ``sample_quantile_count``: samples are resampled to this many even probabilities
KNOT_COUNT = 1001
_POSITIONS = np.linspace(0.0, 1.0, KNOT_COUNT)
INTERIOR = tuple(float(p) for p in _POSITIONS[1:-1])
HAZARDS = {
    HAIL: {
        "column": "hail_mm",
        "unit": HAIL_UNIT,
        "measurement_unit": cf.LengthUnit.MILLIMETRE,
        "semantics": "annual maximum reported hail size",
    },
    GUST: {
        "column": "gust_ms",
        "unit": GUST_UNIT,
        "measurement_unit": cf.SpeedUnit.METRES_PER_SECOND,
        "semantics": "annual maximum reported thunderstorm wind (gust or sustained, measured or estimated)",
    },
}
FAMILIES = {
    "gumbel_r": cf.DistributionFamily.GUMBEL_RIGHT,
    "genextreme": cf.DistributionFamily.GENERALIZED_EXTREME_VALUE,
}


@dataclass(frozen=True)
class Variant:
    """One way to build the curves; the default is the shipped one."""

    k: int = 1
    start: int = 1996
    family: str = "gumbel_r"
    name: str = field(default="default")

    @property
    def label(self) -> str:
        return f"k{self.k}-from{self.start}-{self.family}"

    @property
    def families(self) -> tuple[str, ...]:
        return (self.family,) if self.family == "gumbel_r" else (self.family, "gumbel_r")


def pooled_samples(
    am: pa.Table, column: str, cells: list[int], window: Window, k: int
) -> list[list[float]]:
    """Per cell, the annual maxima of itself and its k-ring neighbours inside ``window``."""
    years = pc.field("year") >= window.start
    sub = am.filter(years)
    by_cell: dict[int, list[float]] = {}
    for cell, value in zip(sub["cell"].to_pylist(), sub[column].to_pylist(), strict=True):
        by_cell.setdefault(cell, []).append(float(value))
    out = []
    for cell in cells:
        ring = [h3.str_to_int(c) for c in h3.grid_disk(h3.int_to_str(cell), k)] if k else [cell]
        samples: list[float] = []
        for neighbour in ring:
            samples.extend(by_cell.get(neighbour, []))  # cells outside Texas contribute nothing
        out.append(samples)
    return out


def samples_table(am: pa.Table, hazard: str, window: Window, k: int, horizon: int) -> pa.Table:
    cells = sorted(set(am["cell"].to_pylist()))
    samples = pooled_samples(am, HAZARDS[hazard]["column"], cells, window, k)
    return pa.table(
        {
            "cell": pa.array(cells, pa.uint64()),
            "hazard": pa.array([hazard] * len(cells)),
            "horizon": pa.array([horizon] * len(cells), pa.int32()),
            "pathway": pa.array([PATHWAY] * len(cells)),
            "samples": pa.array(samples, pa.list_(pa.float64())),
        }
    )


def interior_knots(samples: list[float]) -> np.ndarray | None:
    """0.11's linear order statistics: sorted samples, clipped at 0, on 1,001 even
    probabilities; the 999 interior values. ``None`` for a cell without samples (0.11 skipped it).
    """
    array = np.asarray(samples, dtype=np.float64)
    if len(array) == 0:
        return None
    array = np.maximum(np.sort(array), LOWER_BOUND)
    if len(array) == 1:
        return np.full(len(INTERIOR), array[0])
    return np.interp(_POSITIONS, np.linspace(0.0, 1.0, len(array)), array)[1:-1]


def variable(hazard: str) -> Variable:
    spec = HAZARDS[hazard]
    return Variable(
        f"crc-lab:{hazard}",
        measurement=cf.Measurement(quantity=hazard, unit=spec["measurement_unit"]),
        label=spec["semantics"],
    )


def _knot_dataset(
    cells: list[int], knots: list[np.ndarray], hazard: str, window: Window
) -> Dataset:
    table = pa.table(
        {
            "support_id": [f"{c:x}" for c in cells],
            "cell": pa.array(cells, pa.uint64()),
            "value": pa.array([k.tolist() for k in knots], pa.list_(pa.float64())),
        }
    )
    return Dataset.from_quantiles(
        table,
        columns=QuantileColumns(cell="cell", probabilities=INTERIOR),
        variable=variable(hazard),
        probability=Probability.annual(tail=cf.Tail.UPPER),
        scenario=Scenario(PATHWAY),
        period=Period.window(window.start, window.end),
    )


def _chain(group: tuple[str, float | None], variant: Variant) -> list[Any]:
    kind, atom = group
    if kind == "hurdle":
        return [
            cf.HurdleQuantileFit(family=FAMILIES[f], atom_location=atom) for f in variant.families
        ]
    return [cf.QuantileFit(family=FAMILIES[f]) for f in variant.families]


def fit_parts(
    am: pa.Table, hazard: str, window: Window, variant: Variant
) -> list[tuple[Any, Dataset]]:
    """The fitted recipes, one per (fit specification, cells); see the module docstring."""
    table = samples_table(am, hazard, window, variant.k, window.end)
    groups: dict[tuple[str, float | None], list[tuple[int, np.ndarray]]] = {}
    for cell, samples in zip(table["cell"].to_pylist(), table["samples"].to_pylist(), strict=True):
        knots = interior_knots(samples)
        if knots is None:
            continue
        plateau = int(np.searchsorted(knots, knots[0], side="right"))
        key = ("hurdle", float(knots[0])) if plateau >= 2 else ("plain", None)
        groups.setdefault(key, []).append((cell, knots))
    parts: list[tuple[Any, Dataset]] = []
    for key in sorted(groups, key=lambda g: (g[0] != "hurdle", g[1] or 0.0)):
        remaining = groups[key]
        chain = _chain(key, variant)
        for i, spec in enumerate(chain):
            if not remaining:
                break
            cells = [c for c, _ in remaining]
            knots = [k for _, k in remaining]
            if i < len(chain) - 1:
                trial = _knot_dataset(cells, knots, hazard, window).fit(
                    spec, on_failure=FitFailure.KEEP_NO_DATA
                )
                failed = {
                    row["cell_id"]
                    for row in trial.read().table.select(["cell_id", "failure"]).to_pylist()
                    if row["failure"] is not None
                }
                done = [(c, k) for c, k in remaining if c not in failed]
                remaining = [(c, k) for c, k in remaining if c in failed]
            else:
                done, remaining = remaining, []
            if done:
                recipe = _knot_dataset(
                    [c for c, _ in done], [k for _, k in done], hazard, window
                ).fit(spec, on_failure=FitFailure.KEEP_EVIDENCE)
                parts.append((spec, recipe))
    return parts


def curve_files(path: Path) -> list[Path]:
    """The canonical file of a hazard, or its parts (``<stem>.part<n>.parquet``)."""
    if path.exists():
        return [path]
    return sorted(path.parent.glob(f"{path.stem}.part*.parquet"))


def fit_hazard(
    am: pa.Table,
    hazard: str,
    window: Window,
    variant: Variant,
    output: Path,
    *,
    diagnostics: Path | None = None,
) -> list[str]:
    """Fit one hazard for one variant into ``output`` (Dataset 2.0 Parquet); return warnings."""
    parts = fit_parts(am, hazard, window, variant)
    output.parent.mkdir(parents=True, exist_ok=True)
    for stale in [output, *output.parent.glob(f"{output.stem}.part*.parquet")]:
        stale.unlink(missing_ok=True)
    targets = (
        [output]
        if len(parts) == 1
        else [output.with_name(f"{output.stem}.part{i}.parquet") for i in range(len(parts))]
    )
    messages: list[str] = []
    for (_, recipe), target in zip(parts, targets, strict=True):
        saved = recipe.write(target)
        result = saved.read()
        _remember(target, result.table)  # the cards and diagnostics read it again
        for diagnostic in result.report.diagnostics:
            messages.append(f"{diagnostic.code} at {diagnostic.support_id}: {diagnostic.message}")
    if diagnostics is not None:
        write_diagnostics(targets, diagnostics)
    return messages


#: Tables read from curve files, keyed by the file's identity on disk (device, inode, size,
#: modification time): reading a file validates every row, which costs seconds, and the build
#: reads each file it writes three times. Files are replaced atomically, so a rewritten file
#: has a new identity and is read again. Only the last few files are kept.
_TABLES: dict[tuple[str, int, int, int, int], pa.Table] = {}
_TABLES_KEPT = 4


def _identity(path: Path) -> tuple[str, int, int, int, int]:
    stat = path.stat()
    return (str(path.resolve()), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)


def _remember(path: Path, table: pa.Table) -> None:
    _TABLES[_identity(path)] = table
    while len(_TABLES) > _TABLES_KEPT:
        del _TABLES[next(iter(_TABLES))]


def _read_table(path: Path) -> pa.Table:
    table = _TABLES.get(_identity(path))
    if table is None:
        table = Dataset.open(path).read().table
        _remember(path, table)
    return table


def _rows(path: Path) -> list[dict[str, Any]]:
    table = _read_table(path)
    curves = decode_curves(table)
    rows = []
    for row, curve in zip(table.to_pylist(), curves, strict=True):
        row["distribution"] = curve
        rows.append(row)
    return rows


def write_diagnostics(paths: list[Path], target: Path) -> None:
    """Per cell: outcome, family, attempts and the selected attempt's normalised RMSE."""
    columns: dict[str, list[Any]] = {
        k: [] for k in ("cell_index", "outcome", "curve_type", "normalized_rmse", "attempted")
    }
    for path in paths:
        for row in _rows(path):
            flat = flat_curve(row)
            record = json.loads(row["fit"]) if row["fit"] else None
            attempts = record["attempts"] if record else []
            chosen = record.get("selected_attempt") if record else None
            columns["cell_index"].append(row["cell_id"])
            columns["outcome"].append(flat["curve_kind"])
            columns["curve_type"].append(flat["curve_type"])
            columns["normalized_rmse"].append(
                attempts[chosen]["diagnostic"].get("normalized_rmse")
                if chosen is not None
                else None
            )
            columns["attempted"].append(
                [f"{a['specification']['kind']}:{a['specification']['family']}" for a in attempts]
            )
    table = pa.table(columns).sort_by("cell_index")
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    os.close(fd)
    pq.write_table(table, tmp)
    os.chmod(tmp, 0o644)
    os.replace(tmp, target)


def evaluate_points(
    dataset_path: Path, points: list[dict[str, Any]], return_periods=RETURN_PERIODS
) -> list[dict[str, Any]]:
    """Return levels at named points (lon/lat): ``evaluate(Assets(...)).return_periods(...)``,
    one row per point with value_rpN columns (the 0.11 wide layout)."""
    assets = Assets(
        {
            "asset_id": [p["name"] for p in points],
            "longitude": [p["lon"] for p in points],
            "latitude": [p["lat"] for p in points],
        }
    )
    return _evaluate(dataset_path, assets, [p["name"] for p in points], return_periods)


def _evaluate(
    dataset_path: Path, assets: Assets, order: list[str], return_periods
) -> list[dict[str, Any]]:
    wide: dict[str, dict[str, Any]] = {name: {"asset_id": name} for name in order}
    for path in curve_files(dataset_path):
        dataset = Dataset.open(path)
        series = dataset.metadata.spec.series[0]
        table = dataset.evaluate(assets).return_periods(list(return_periods)).read().table
        for row in table.to_pylist():
            if row["support_id"] is None:
                continue  # another part covers this point
            entry = wide[row["asset_id"]]
            entry["hazard_name"] = series.variable.id.removeprefix("crc-lab:")
            entry["horizon"] = series.period.end
            entry[f"value_rp{int(row['query_value'])}"] = row["value"]
    keep = ["asset_id", "hazard_name", "horizon"] + [f"value_rp{t}" for t in return_periods]
    return [{k: wide[name].get(k) for k in keep} for name in order]


def curve_kind_counts(dataset_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in curve_files(dataset_path):
        for row in _rows(path):
            flat = flat_curve(row)
            kind = flat["curve_kind"]
            key = f"{kind}:{flat['curve_type']}" if kind in ("fitted", "hurdle") else kind
            counts[key] = counts.get(key, 0) + 1
    return counts


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
    with os.fdopen(fd, "w") as handle:
        json.dump(payload, handle, indent=1, default=str)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def storm_events_source(events: Path) -> SourceIdentity:
    """The source of the curves: the NCEI snapshot (release) and crc-lab's event table built
    from it (resource), both with checksums, licence and attribution."""
    card = json.loads(events.with_suffix(".card.json").read_text())
    retrieved = dt.datetime.fromisoformat(card["retrieved_at"])
    snapshot = hashlib.sha256(
        json.dumps(sorted((k, v["sha256"]) for k, v in card["files"].items())).encode()
    ).hexdigest()
    digest = hashlib.sha256(events.read_bytes()).hexdigest()
    return SourceIdentity(
        provider="NOAA NCEI",
        product="Storm Events Database (bulk CSV), Texas, cleaned by crc-lab",
        release=ReleaseReference(
            id=f"snapshot {card['retrieved_at'][:10]}",
            sha256=f"sha256:{snapshot}",
            retrieved_at=retrieved,
        ),
        resources=(
            ResourceIdentity(
                uri=card["source_url"],
                sha256=f"sha256:{digest}",
                license=card["licence"],
                attribution=card["attribution"],
                retrieved_at=retrieved,
            ),
        ),
    )


def source_card(source: SourceIdentity) -> dict[str, Any]:
    """The source identity as plain JSON for a data card."""
    release = source.release
    return {
        "provider": source.provider,
        "product": source.product,
        "release": None
        if release is None
        else {"id": release.id, "sha256": release.sha256, "retrieved_at": release.retrieved_at},
        "resources": [
            {
                "uri": r.uri,
                "sha256": r.sha256,
                "license": r.license,
                "attribution": r.attribution,
                "retrieved_at": r.retrieved_at,
                "note": "crc-lab's Texas event table (data/storm-events/events.parquet)",
            }
            for r in source.resources
        ],
    }


def data_card(
    hazard: str,
    window: Window,
    variant: Variant,
    source: SourceIdentity,
    dataset_path: Path,
    am_summary: dict[str, Any],
    warnings_: list[str],
) -> dict[str, Any]:
    spec = HAZARDS[hazard]
    resource = source.resources[0]
    metadata = Dataset.open(curve_files(dataset_path)[0]).metadata
    return {
        "name": f"{hazard}: {spec['semantics']}, Texas, H3 r5",
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "source": source_card(source),
        "licence": resource.license,
        "attribution": resource.attribution,
        "coverage": {
            "state": "Texas",
            "years": [window.start, window.end],
            "cells": am_summary["cells"],
        },
        "unit": spec["unit"],
        "variable": metadata.spec.variables[0].id,
        "horizon": window.end,
        "pathway": PATHWAY,
        "probability_semantics": "annual_value_distribution",
        "reduction_rule": (
            f"per cell and year the largest reported value; years without a report are zeros; an event counts in every "
            f"cell its point, path, county or zone touches; pooled over the cell and its {variant.k}-ring neighbours "
            f"(station-year pooling, {7 if variant.k == 1 else 19 if variant.k == 2 else 1} cells); the sorted samples, "
            f"clipped at 0, resampled to 1,001 even probabilities, 999 interior knots fitted by crc-framework "
            f"({variant.family}, hurdle with the atom read from the zero plateau; a curve no family fits keeps its knots)"
        ),
        "curve_kinds": curve_kind_counts(dataset_path),
        "known_biases": [
            "Report-based: an empty cell may be unobserved, not calm. Reports follow people and roads.",
            "Sizes and speeds are mostly estimates (hail: compared with coins and balls; wind: estimated gusts).",
            "Pooling over neighbours smooths real gradients over about 35 km per ring.",
            "Coverage of all event types starts in 1996; reporting practice changed over the window.",
            "Regional screening: a cell is about 253 km².",
        ],
        "crc_sdk_warnings": warnings_,
    }


def verify_shipped(
    dataset_path: Path, shipped_json: Path, *, sample: int = 5, seed: int = 7
) -> dict[str, Any]:
    """The Phase 1 'done' test for these curves: shipped values equal ``evaluate`` at sampled cells."""
    import math
    import random

    shipped = json.loads(shipped_json.read_text())
    tabulated = shipped["kinds"].index("tabulated")
    candidates = [i for i, p in enumerate(shipped["params"]) if p[0] != tabulated]
    chosen = random.Random(seed).sample(candidates, min(sample, len(candidates)))
    names = [f"cell-{i}" for i in chosen]
    assets = Assets(
        {
            "asset_id": names,
            "cell_id": pa.array([int(shipped["cells"][i], 16) for i in chosen], pa.uint64()),
        },
        location=CellColumn(),
    )
    periods = shipped["return_periods"]
    rows = _evaluate(dataset_path, assets, names, periods)
    checked, mismatches = 0, []
    for i, row in zip(chosen, rows, strict=True):
        ours = shipped["values"][i]
        for rp, mine in zip(periods, ours, strict=True):
            theirs = row[f"value_rp{rp}"]
            checked += 1
            if theirs is None and mine is None:
                continue
            if (
                theirs is None
                or mine is None
                or not math.isclose(theirs, mine, rel_tol=1e-5, abs_tol=1e-6)
            ):
                mismatches.append(
                    {"cell": shipped["cells"][i], "rp": rp, "shipped": mine, "evaluate": theirs}
                )
    return {
        "hazard": shipped["hazard"],
        "cells": len(chosen),
        "values_checked": checked,
        "mismatches": mismatches,
    }
