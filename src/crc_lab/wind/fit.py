"""W.2: GEV and Gumbel fits of annual maximum 3-s gusts through crc-framework, both reported.

``crc_framework.fit_samples(values, SampleFit(family=..., estimator=MAXIMUM_LIKELIHOOD))``. The
GEV ``shape`` is crc-framework's (scipy's ``c``): positive means a bounded upper tail. The usual
climatological shape is ``xi = -shape``; the review's "shape about -0.1" [L] is in ``xi``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import crc_framework as cf
import numpy as np

from crc_lab.wind.box import haversine_km

RETURN_PERIODS = (2, 5, 10, 20, 50, 100)
FAMILIES = {
    "gev": cf.DistributionFamily.GENERALIZED_EXTREME_VALUE,
    "gumbel": cf.DistributionFamily.GUMBEL_RIGHT,
}
#: [P] a station's curves need this many complete years
MIN_YEARS = 15
#: [P] plants take the inverse-distance-squared mean of this many nearest qualifying stations
NEAREST = 3


def fit(values: Sequence[float], family: str) -> dict[str, Any]:
    """One family's MLE fit: parameters, return levels, fit diagnostics, or the failure."""
    sample = np.asarray(values, dtype=np.float64)
    try:
        result = cf.fit_samples(sample, cf.SampleFit(family=FAMILIES[family]))
    except cf.FitError as error:
        return {"family": family, "n": len(sample), "failed": str(error)}
    params = dict(result.distribution._data)
    attempt = result.record.attempts[result.record.selected_attempt]
    levels = result.distribution.quantile([1.0 - 1.0 / t for t in RETURN_PERIODS])
    out = {
        "family": family,
        "n": len(sample),
        "location": params["location"],
        "scale": params["scale"],
        "shape_crc": params.get("shape"),
        "xi": -params["shape"] if "shape" in params else 0.0,
        "ks_pvalue": attempt.diagnostic.ks_pvalue,
        "levels": {f"rp{t}": float(v) for t, v in zip(RETURN_PERIODS, levels, strict=True)},
        "engine": result.record.engine_version,
    }
    return out


def fit_both(values: Sequence[float]) -> dict[str, dict[str, Any]]:
    return {family: fit(values, family) for family in FAMILIES}


def idw(
    lat: float, lon: float, stations: list[dict[str, Any]], key: str, k: int = NEAREST
) -> dict[str, Any]:
    """Inverse-distance-squared mean of ``key`` over the ``k`` nearest stations that have it."""
    ranked = sorted(
        (
            (haversine_km(lat, lon, s["latitude"], s["longitude"]), s)
            for s in stations
            if s.get(key) is not None
        ),
        key=lambda pair: pair[0],
    )[:k]
    if not ranked:
        return {"value": None, "stations": []}
    weights = [1.0 / max(d, 1.0) ** 2 for d, _ in ranked]
    value = sum(w * s[key] for w, (_, s) in zip(weights, ranked, strict=True)) / sum(weights)
    return {
        "value": value,
        "stations": [s["station"] for _, s in ranked],
        "distances_km": [round(d, 1) for d, _ in ranked],
    }


def finite(x: float | None) -> bool:
    return x is not None and math.isfinite(x)
