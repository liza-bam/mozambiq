"""Wind impact functions v0: 3-second gust (m/s) or EF rating to a damage ratio in [0, 1].

Specified in ``docs/requirements-wind-impact-v0.md``; parameters in ``wind_v0.json`` (the spec's
machine-readable block). Like ``hail_curves``, this module imports only the standard library
and numpy, nothing from crc-lab or crc-sdk. Every critical wind speed and damage ratio is a
placeholder; callers carry ``placeholders`` into anything they publish.

Curves:

- ``pv_tracker_wind_v0``: ``p_stow * F(v; theta_stowed) + (1 - p_stow) * F(v; theta_unstowed)``,
  times ``consequence_share``, with ``F`` the lognormal CDF ``Phi(ln(v / theta) / beta)``;
- ``pv_fixed_wind_v0``: ``F(v; theta) * consequence_share``;
- ``pv_plant_tornado_v0``: ``ef_damage_ratio[EF] * share`` (share of the footprint in the swath).
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

PARAMETERS = Path(__file__).with_name("wind_v0.json")
SCHEMA = "wind-impact-curves/v0"
HAZARD_INPUT = "gust_3s_10m_open_ms"
CURVES = ("pv_tracker_wind_v0", "pv_fixed_wind_v0", "pv_plant_tornado_v0")
MPH_MS = 0.44704

Array = NDArray[np.float64]
_cache: dict[Path, dict[str, Any]] = {}


def _unit(name: str, value: float) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must lie in [0, 1]")


def validate(document: Mapping[str, Any]) -> None:
    """Raise ValueError unless the parameter document is well formed."""
    if document.get("schema") != SCHEMA:
        raise ValueError(f"expected schema {SCHEMA!r}, got {document.get('schema')!r}")
    curves = document["curves"]
    tracker = curves["pv_tracker_wind_v0"]
    for kind, states in tracker["tracker_types"].items():
        for state in ("stowed", "unstowed"):
            p = states[state]
            lo, hi = p["range_ms"]
            if not 0 < lo <= p["theta_ms"] <= hi:
                raise ValueError(f"{kind}.{state}: need 0 < range low <= theta <= range high")
        if states["unstowed"]["theta_ms"] > states["stowed"]["theta_ms"]:
            raise ValueError(f"{kind}: unstowed theta must not exceed stowed theta")
    d = tracker["defaults"]
    if d["tracker_type"] not in tracker["tracker_types"]:
        raise ValueError("unknown default tracker type")
    if not d["beta"] > 0:
        raise ValueError("beta must be positive")
    _unit("p_stow", d["p_stow"])
    _unit("consequence_share", d["consequence_share"])
    fixed = curves["pv_fixed_wind_v0"]
    lo, hi = fixed["range_ms"]
    if not (0 < lo <= fixed["theta_ms"] <= hi and fixed["beta"] > 0):
        raise ValueError("pv_fixed_wind_v0: bad theta, range or beta")
    _unit("consequence_share", fixed["consequence_share"])
    ratios = curves["pv_plant_tornado_v0"]["ef_damage_ratio"]
    values = [ratios[str(k)] for k in range(6)]
    for v in values:
        _unit("ef_damage_ratio", v)
    if any(b < a for a, b in zip(values, values[1:], strict=False)):
        raise ValueError("ef_damage_ratio must not decrease with rating")


def load(path: Path = PARAMETERS) -> dict[str, Any]:
    if path not in _cache:
        document = json.loads(path.read_text())
        validate(document)
        _cache[path] = document
    return _cache[path]


def metadata(curve_id: str, path: Path = PARAMETERS) -> dict[str, Any]:
    curve = load(path)["curves"][curve_id]
    keys = ("asset", "form", "native_metric", "calibration_region", "confidence", "source")
    return {k: curve[k] for k in keys} | {
        "curve_id": curve_id,
        "hazard_input": "ef_rating_at_footprint" if "tornado" in curve_id else HAZARD_INPUT,
        "value_semantics": "damage ratio",
        "placeholders": list(curve.get("placeholders", [])),
    }


def _gust(v_ms: ArrayLike) -> Array:
    v = np.asarray(v_ms, dtype=np.float64)
    if not np.all(np.isfinite(v)):
        raise ValueError("gust must be finite (missing values are not treated as zero)")
    if np.any(v < 0):
        raise ValueError("gust must be non-negative")
    return v


def lognormal_cdf(v_ms: ArrayLike, theta_ms: float, beta: float) -> Array:
    """``Phi(ln(v / theta) / beta)``, 0 at v = 0."""
    v = _gust(v_ms)
    out = np.zeros_like(v)
    positive = v > 0
    z = np.log(v[positive] / theta_ms) / beta
    out[positive] = 0.5 * (1.0 + np.vectorize(math.erf, otypes=[np.float64])(z / math.sqrt(2.0)))
    return out


def tracker_failure(
    v_ms: ArrayLike,
    *,
    tracker_type: str | None = None,
    stowed: bool,
    beta: float | None = None,
    path: Path = PARAMETERS,
) -> Array:
    """Share of rows failing at gust ``v`` for one stow state."""
    p = load(path)["curves"]["pv_tracker_wind_v0"]
    kind = tracker_type or p["defaults"]["tracker_type"]
    theta = p["tracker_types"][kind]["stowed" if stowed else "unstowed"]["theta_ms"]
    return lognormal_cdf(v_ms, theta, beta if beta is not None else p["defaults"]["beta"])


def pv_tracker_wind_v0(
    v_ms: ArrayLike,
    *,
    tracker_type: str | None = None,
    p_stow: float | None = None,
    beta: float | None = None,
    consequence_share: float | None = None,
    path: Path = PARAMETERS,
) -> Array:
    """Plant damage ratio of a single-axis tracker plant at gust ``v`` (stow mixture)."""
    d = load(path)["curves"]["pv_tracker_wind_v0"]["defaults"]
    p = d["p_stow"] if p_stow is None else p_stow
    share = d["consequence_share"] if consequence_share is None else consequence_share
    _unit("p_stow", p)
    _unit("consequence_share", share)
    stowed = tracker_failure(v_ms, tracker_type=tracker_type, stowed=True, beta=beta, path=path)
    loose = tracker_failure(v_ms, tracker_type=tracker_type, stowed=False, beta=beta, path=path)
    return share * (p * stowed + (1.0 - p) * loose)


def pv_fixed_wind_v0(v_ms: ArrayLike, *, path: Path = PARAMETERS) -> Array:
    p = load(path)["curves"]["pv_fixed_wind_v0"]
    return p["consequence_share"] * lognormal_cdf(v_ms, p["theta_ms"], p["beta"])


def pv_plant_tornado_v0(ef: ArrayLike, share: ArrayLike = 1.0, *, path: Path = PARAMETERS) -> Array:
    """Damage ratio for the EF rating over a ``share`` of the footprint (0 to 1)."""
    ratios = load(path)["curves"]["pv_plant_tornado_v0"]["ef_damage_ratio"]
    e = np.asarray(ef)
    s = np.asarray(share, dtype=np.float64)
    if not np.all(np.isfinite(s)) or np.any((s < 0) | (s > 1)):
        raise ValueError("share must lie in [0, 1]")
    if not np.all(np.isin(e, np.arange(6))):
        raise ValueError("EF rating must be an integer 0 to 5")
    table = np.asarray([ratios[str(k)] for k in range(6)])
    return table[e.astype(int)] * s


def ef_band_ms(ef: int, path: Path = PARAMETERS) -> tuple[float, float | None]:
    """The EF rating's 3-s gust range in m/s (SPC)."""
    lo, hi = load(path)["curves"]["pv_plant_tornado_v0"]["ef_gust_3s_mph"][str(ef)]
    return lo * MPH_MS, None if hi is None else hi * MPH_MS


def band_mean(curve, ef: int, points: int = 201, path: Path = PARAMETERS) -> float:
    """[I] cross-check: a gust curve averaged over the EF band (EF5 to 1.2 times its floor)."""
    lo, hi = ef_band_ms(ef, path)
    grid = np.linspace(lo, hi if hi is not None else 1.2 * lo, points)
    return float(np.mean(curve(grid)))
