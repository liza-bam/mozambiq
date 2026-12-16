# ruff: noqa: E501
"""``pv_plant_hail_v1``: hail damage to a solar plant from the energy the module glass receives.

Specified by requirements V1-V7 of ``docs/requirements-hail-wind-v2.md``; parameters with their tags in
``pv_hail_v1.json``. Like v0 (``hail_curves.py``) this module imports numpy and the v0 module only, so
it can be lifted with its data files and tests.

What changes from v0:

* **Glass classes (V1, V5).** Four classes. Two keep v0's Kiwa PVEL tables; 3.2/2.0 glass-glass and
  4.0 mm are the 3.2 mm glass-backsheet table moved by an energy factor f: P(D) = P_bs(D / f^(1/3.5)).
* **Effective normal impact (V1, V3).** A stone of diameter D falls at v_t(D) and drifts with the wind
  at u. On a module tilted θ whose face points at an angle φ from where the wind comes from, the normal
  speed is v_n = v_t cos θ + u sin θ cos φ (zero or less: the front glass is not struck). The normal
  energy relative to the lab's normal impact at terminal speed is (v_n/v_t)^2, so the lab table is read
  at D_eff = D (v_n/v_t)^(2/3.5). Momentum (sensitivity): D_eff = D (v_n/v_t)^(1/3.25).
* **Inelastic correction (V2).** The delivered energy is the elastic value times 1 + a s(ψ), with ψ the
  angle of incidence and a = 0.69 at 75° [S]; reading and shape [P].
* **Stow chance (V4).** p_stow = POD x P(lead >= time needed) x actuation, per alert trigger.
* **Wind (J-b, J-c).** The gust comes from the MRMS-era distribution of gust given hail (report 9); the
  wind direction relative to the stow face is uniform. Hail first: a stowed tracker stays stowed; wind
  first: at a gust at or above the trigger the tracker goes to wind stow (flat) and the hail falls on it.

The result for a diameter is the expectation over stow outcome, gust and direction, times the modules'
share of plant value: a function of D alone, tabulated for crc-framework like v0 (``table``).
V7: with the inelastic correction off, calm wind and p_stow 0.8, v1 equals v0 (tests).
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from crc_lab.impacts import hail_curves as hc

PARAMETERS = Path(__file__).with_name("pv_hail_v1.json")
SCHEMA = "pv-hail-curve/v1"
GLASS_V0 = {"glass_glass_2.0": "glass_glass_2_0", "glass_backsheet_3.2": "glass_backsheet_3_2"}
_cache: dict[Path, dict[str, Any]] = {}


def load(path: Path = PARAMETERS) -> dict[str, Any]:
    if path not in _cache:
        doc = json.loads(path.read_text())
        if doc.get("schema") != SCHEMA:
            raise ValueError(f"expected schema {SCHEMA!r}")
        for name, g in doc["glass_classes"].items():
            if g["energy_factor"] <= 0:
                raise ValueError(f"{name}: energy_factor must be positive")
        _cache[path] = doc
    return _cache[path]


def _v(doc: Mapping[str, Any], *keys: str) -> Any:
    x: Any = doc
    for k in keys:
        x = x[k]
    return x["value"] if isinstance(x, dict) and "value" in x else x


def terminal_speed(d_mm: np.ndarray, path: Path = PARAMETERS) -> np.ndarray:
    """v_t(D) = 23.0 (D/25)^((3.5-3)/2) m/s: the IEC reference ball and the v0 energy exponent [I]."""
    doc = load(path)
    ref = doc["impact_physics"]["reference_ball"]
    k = _v(doc, "impact_physics", "ke_diameter_exponent")
    m = _v(doc, "impact_physics", "mass_diameter_exponent")
    d = np.asarray(d_mm, dtype=float)
    return ref["speed_ms"] * np.power(np.maximum(d, 1e-9) / ref["diameter_mm"], (k - m) / 2.0)


def glass_key(glass_class: str) -> str:
    return GLASS_V0.get(glass_class, glass_class)


def break_probability(
    d_eff_mm: np.ndarray, glass_class: str, path: Path = PARAMETERS
) -> np.ndarray:
    """Breakage at normal incidence for a class: its base Kiwa table at D / f^(1/3.5)."""
    doc = load(path)
    g = doc["glass_classes"][glass_key(glass_class)]
    k = _v(doc, "impact_physics", "ke_diameter_exponent")
    d = np.maximum(np.asarray(d_eff_mm, dtype=float), 0.0)
    return np.asarray(
        hc.pv_break_probability(d / g["energy_factor"] ** (1.0 / k), g["base"]), dtype=float
    )


def inelastic_factor(psi_rad: np.ndarray, a75: float) -> np.ndarray:
    s = np.minimum(1.0, (np.sin(psi_rad) / math.sin(math.radians(75.0))) ** 2)
    return 1.0 + a75 * s


def effective_diameter(
    d_mm: np.ndarray,
    tilt_deg: float,
    u_ms: float,
    cos_phi: float,
    *,
    inelastic: float | None,
    mode: str = "energy",
    path: Path = PARAMETERS,
) -> np.ndarray:
    """D_eff for a module tilted ``tilt_deg``, wind drift ``u_ms``, face at cos φ to the wind's origin.

    ``inelastic``: the factor a at 75° (None: elastic). ``mode``: "energy" or "momentum".
    """
    doc = load(path)
    k = _v(doc, "impact_physics", "ke_diameter_exponent")
    m = _v(doc, "impact_physics", "mass_diameter_exponent")
    d = np.asarray(d_mm, dtype=float)
    vt = terminal_speed(d, path)
    th = math.radians(tilt_deg)
    vn = vt * math.cos(th) + u_ms * math.sin(th) * cos_phi
    vn = np.maximum(vn, 0.0)
    ratio = vn / vt
    if mode == "momentum":
        return d * ratio ** (1.0 / (m + (k - m) / 2.0))
    energy = ratio**2
    if inelastic:
        speed = np.hypot(vt, u_ms)
        psi = np.arccos(np.clip(vn / speed, 0.0, 1.0))
        energy = energy * inelastic_factor(psi, inelastic)
    return d * energy ** (1.0 / k)


def p_stow(
    trigger: str | None = None,
    time_needed_min: float | None = None,
    actuation: float | None = None,
    path: Path = PARAMETERS,
) -> dict[str, float]:
    """The three factors and their product (V4)."""
    doc = load(path)["p_stow"]
    trigger = trigger or doc["main_trigger"]["value"]
    t = doc["triggers"][trigger]
    need = doc["time_needed_min"]["value"] if time_needed_min is None else time_needed_min
    act = doc["actuation"]["value"] if actuation is None else actuation
    xs = [0.0, *[float(x) for x in t["lead_ge_min"]]]
    ys = [1.0, *t["lead_ge_min"].values()]
    lead = float(np.interp(need, xs, ys))
    return {
        "alert": t["pod"],
        "lead": round(lead, 4),
        "actuation": act,
        "p_stow": t["pod"] * lead * act,
    }


@dataclass(frozen=True)
class Gusts:
    """A discrete gust distribution (m/s) for hail events: values and weights summing to 1."""

    values: np.ndarray
    weights: np.ndarray

    @staticmethod
    def calm() -> Gusts:
        return Gusts(np.array([0.0]), np.array([1.0]))

    @staticmethod
    def from_table(
        share_below_floor: float, quantiles: Mapping[str, float], floor_ms: float, n: int = 60
    ) -> Gusts:
        """Below the floor: uniform on [0, floor] [P]; peaks: piecewise-linear inverse of the quantiles,
        from the floor at 0 to the highest quantile, flat beyond it."""
        ps = [0.0, *[int(k[1:]) / 100.0 for k in quantiles], 1.0]
        qs = [floor_ms, *quantiles.values(), list(quantiles.values())[-1]]
        mids = (np.arange(n) + 0.5) / n
        peaks = np.interp(mids, ps, qs)
        below = floor_ms * mids
        values = np.concatenate([below, peaks])
        weights = np.concatenate(
            [np.full(n, share_below_floor / n), np.full(n, (1 - share_below_floor) / n)]
        )
        return Gusts(values, weights)


@dataclass(frozen=True)
class Case:
    """One plant case of v1. Fixed-tilt plants: ``tracker=False`` and their tilt as ``stow_tilt_deg``."""

    glass_class: str
    tracker: bool = True
    stow_tilt_deg: float | None = None
    rule: str = "hail_first"
    trigger: str | None = None
    time_needed_min: float | None = None
    actuation: float | None = None
    p_stow: float | None = None  # overrides the three factors (V7 and sensitivities)
    inelastic: bool | float = True  # True: the file's 0.69; a number: that factor; False: elastic
    mode: str = "energy"
    drift: float | None = None
    module_cost_share: float | None = None
    wind_trigger_ms: float | None = None
    directions: int = 36
    #: "uniform": the face at a uniform angle to the wind [P]; "away": facing away from the wind (VDE);
    #: "sheltered_side": a single-axis tracker turns its face to whichever of its two sides (east or west)
    #: has the wind behind it, the wind at a uniform angle to the axis (decision M-a) [P]
    direction: str = "uniform"
    extra: dict[str, Any] = field(default_factory=dict)


def damage_ratio(d_mm: np.ndarray, case: Case, gusts: Gusts, path: Path = PARAMETERS) -> np.ndarray:
    """Expected damage ratio of plant value at each diameter for ``case`` (module doc)."""
    doc = load(path)
    d = np.asarray(d_mm, dtype=float)
    tilt = _v(doc, "stow", "stow_tilt_deg") if case.stow_tilt_deg is None else case.stow_tilt_deg
    flat = _v(doc, "impact_physics", "unstowed_tilt_deg")
    wind_tilt = _v(doc, "impact_physics", "wind_stow_tilt_deg")
    share = (
        _v(doc, "module_cost_share") if case.module_cost_share is None else case.module_cost_share
    )
    drift = _v(doc, "impact_physics", "stone_drift_factor") if case.drift is None else case.drift
    trigger_ms = (
        doc["rules"]["wind_first"]["trigger_ms"]
        if case.wind_trigger_ms is None
        else case.wind_trigger_ms
    )
    a = (
        doc["inelastic"]["at_75_deg"]["value"]
        if case.inelastic is True
        else (case.inelastic or None)
    )
    if not case.tracker:
        p = 1.0
    elif case.p_stow is not None:
        p = case.p_stow
    else:
        p = p_stow(case.trigger, case.time_needed_min, case.actuation, path)["p_stow"]
    phis = (np.arange(case.directions) + 0.5) * 2 * math.pi / case.directions
    if case.direction == "uniform":
        cos_phis = np.cos(phis)
    elif case.direction == "sheltered_side":
        # the two faces are at phi and phi + pi to the wind's origin; the tracker picks the one turned away
        cos_phis = -np.abs(np.cos(phis))
    elif case.direction == "away":
        cos_phis = np.array([-1.0])
    else:
        raise ValueError(f"unknown direction {case.direction!r}")
    out = np.zeros_like(d)
    for g, w in zip(gusts.values, gusts.weights, strict=True):
        u = drift * g

        def br(t: float, u: float = u) -> np.ndarray:
            if u == 0.0:
                return break_probability(
                    effective_diameter(d, t, 0.0, 0.0, inelastic=a, mode=case.mode, path=path),
                    case.glass_class,
                    path,
                )
            return np.mean(
                [
                    break_probability(
                        effective_diameter(d, t, u, c, inelastic=a, mode=case.mode, path=path),
                        case.glass_class,
                        path,
                    )
                    for c in cos_phis
                ],
                axis=0,
            )

        if not case.tracker:
            b = br(tilt)
        elif case.rule == "wind_first" and g >= trigger_ms:
            b = br(wind_tilt)
        else:
            b = p * br(tilt) + (1.0 - p) * br(flat)
        out += w * b
    return share * out


def table(
    case: Case, gusts: Gusts, step_mm: float = 1.0, to_mm: float = 150.0, path: Path = PARAMETERS
) -> list[list[float]]:
    """(diameter, damage ratio) points every ``step_mm`` for crc-framework's tabulated impact."""
    d = np.arange(0.0, to_mm + step_mm / 2, step_mm)
    r = damage_ratio(d, case, gusts, path)
    return [[float(x), float(y)] for x, y in zip(d, r, strict=True)]
