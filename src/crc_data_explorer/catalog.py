"""E1: the CRC Open catalogue as one JSON file, from the release's own index (``inspect()``)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lab_common.horizons import _unit, horizon_of
from lab_common.texas import write_json_atomic


def catalog_payload(inspection: Any) -> dict[str, Any]:
    """Every variable with unit, meaning, tail, probability meaning, scenarios and periods.

    crc-sdk 1.x lists series (variable, scenario, period); the H3 resolution, partition,
    row and byte counts of 0.11's catalogue are not part of it (``h3_resolution`` is filled
    in by the build from each variable's read).
    """
    metadata = inspection.metadata
    release = inspection.releases[0] if inspection.releases else None
    resource = (
        metadata.source.resources[0] if metadata.source and metadata.source.resources else None
    )
    hazards: dict[str, dict[str, Any]] = {}
    for series in inspection.series:
        name = series.variable.id.removeprefix("crc:")
        entry = hazards.setdefault(
            name,
            {
                "variable_id": series.variable.id,
                "unit": _unit(getattr(series.measurement, "unit", None)),
                "value_semantics": series.variable.label
                or getattr(series.measurement, "quantity", None),
                "tail": None
                if series.probability is None or series.probability.tail is None
                else series.probability.tail.value,
                "h3_resolution": None,
                "probability_semantics": None
                if series.probability is None
                else series.probability.kind.value,
                "pathways": [],
                "horizons": [],
                "periods": [],
                "notes": series.variable.label,
            },
        )
        scenario = None if series.scenario is None else series.scenario.id
        if scenario not in entry["pathways"]:
            entry["pathways"].append(scenario)
        if series.period is not None:
            entry["periods"].append([series.period.start, series.period.end])
            if horizon_of(series.period) is not None:
                entry["horizons"].append(horizon_of(series.period))
    for entry in hazards.values():
        entry["periods"] = sorted({tuple(p) for p in entry["periods"]}, key=str)
        entry["horizons"] = sorted(set(entry["horizons"]))
    return {
        "release": None if release is None else release.id,
        "release_sha256": None if release is None else release.sha256,
        "schema_version": metadata.schema_version,
        "licence": None if resource is None else resource.license,
        "attribution": None if resource is None else resource.attribution,
        "retrieved_at": None if release is None else release.retrieved_at.isoformat(),
        "pathways": sorted({p for h in hazards.values() for p in h["pathways"] if p}),
        "hazards": dict(sorted(hazards.items())),
    }


def write_catalog(payload: dict[str, Any], path: Path) -> dict[str, Any]:
    write_json_atomic(path, payload)
    return payload
