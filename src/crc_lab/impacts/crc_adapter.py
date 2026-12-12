"""The v0 hail curves as crc-framework impacts, where the form fits.

crc-framework's sigmoid is a logistic, not the Emanuel cubic, and its built-in contexts carry no
glass class, stow or roof class. So every curve is offered as a tabulated impact
(``crc_framework.Impact.tabulated``): exact for the piecewise-linear solar curves, sampled every
millimetre for the Swiss and roof curves. The solar plant curve depends on the plant's glass,
mounting and stow; its cases are gathered in one ``crc_sdk.ContextualImpact`` keyed by a
``ResponseContext`` with those three fields. The plain callables in ``hail_curves`` stay the
reference.

crc-framework 1.x refuses an exposure outside a table (crc-sdk 0.11 clamped it), so each table
starts at 0 mm and ends at ``DOMAIN_MAX_MM`` with its end values: the same clamped function.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import crc_framework as cf
import numpy as np
from crc_sdk import ColumnBinding, ContextualImpact, ResponseContext

from crc_lab.impacts import hail_curves as hc

#: the input every curve takes: observed hail diameter, kept distinct from any radar hail metric
INPUT = cf.Measurement(quantity=hc.HAZARD_INPUT, unit=cf.LengthUnit.MILLIMETRE)
#: damage ratio, a fraction of value
OUTPUT = cf.Ratio()
SAMPLED_TO_MM = 150
DOMAIN_MAX_MM = 500.0


@dataclass(frozen=True)
class PlantHailContext(ResponseContext):
    """The cases of the solar plant curve: glass class, mounting and stow assumption."""

    glass_class: str | ColumnBinding
    mounting: str | ColumnBinding
    stow: str | ColumnBinding


def pv_plant_knots(**parameters: Any) -> list[list[float]]:
    """Exact knots of the stow mixture: the breakage knots and the same knots divided by the
    stow multiplier (the mixture of two piecewise-linear curves is piecewise linear)."""
    curve = hc.load()["curves"]["pv_plant_hail_v0"]
    glass = parameters.get("glass_class") or curve["defaults"]["glass_class"]
    tilt = parameters.get("stow_tilt_deg")
    k = hc.stow_multiplier(curve["defaults"]["stow_tilt_deg"] if tilt is None else tilt)
    xs = sorted(
        {float(x) for x, _ in curve["break_probability"][glass]}
        | {x / k for x, _ in curve["break_probability"][glass]}
    )
    return [[x, float(hc.pv_plant_hail(x, **parameters))] for x in xs]


def plant_cases() -> list[tuple[PlantHailContext, dict[str, Any]]]:
    """Each glass class on a tracker (the spec's stow defaults, placeholders) and on a flat
    fixed mount (fixed tilt with no angle reported), with the ``pv_plant_hail`` arguments."""
    curve = hc.load()["curves"]["pv_plant_hail_v0"]
    defaults = curve["defaults"]
    tilt, chance = float(defaults["stow_tilt_deg"]), float(defaults["p_stow"])
    cases = []
    for glass in curve["break_probability"]:
        cases.append(
            (
                PlantHailContext(glass, "tracker", f"stows to {tilt:g} deg with chance {chance:g}"),
                {"glass_class": glass, "stow_tilt_deg": tilt, "p_stow": chance},
            )
        )
        cases.append(
            (
                PlantHailContext(glass, "fixed_tilt", "flat, always"),
                {"glass_class": glass, "stow_tilt_deg": 0.0, "p_stow": 1.0},
            )
        )
    return cases


def definitions() -> dict[str, dict[str, Any]]:
    """Curve id -> points, whether they are exact, and the function they stand for."""
    curve = hc.load()["curves"]["pv_plant_hail_v0"]
    grid = [float(x) for x in range(SAMPLED_TO_MM + 1)]
    out: dict[str, dict[str, Any]] = {}
    for glass, knots in curve["break_probability"].items():
        out[f"pv_break_probability_{glass}"] = {
            "points": [[float(x), float(y)] for x, y in knots],
            "exact": True,
            "function": lambda d, g=glass: hc.pv_break_probability(d, g),
            "metadata": hc.metadata("pv_plant_hail_v0"),
        }
    out["pv_plant_hail_v0"] = {
        "points": pv_plant_knots(),
        "exact": True,
        "function": hc.pv_plant_hail,
        "metadata": hc.metadata("pv_plant_hail_v0"),
    }
    for context, arguments in plant_cases():
        out[f"pv_plant_hail_v0[{context.glass_class}, {context.mounting}]"] = {
            "points": pv_plant_knots(**arguments),
            "exact": True,
            "function": lambda d, a=arguments: hc.pv_plant_hail(d, **a),
            "metadata": hc.metadata("pv_plant_hail_v0") | {"case": arguments},
        }
    for name in ("bld_hail_swiss_v0", "bld_hail_roof_v0", "car_hail_swiss_v0"):
        function = hc.CURVES[name]
        out[name] = {
            "points": [[x, float(function(x))] for x in grid],
            "exact": False,
            "function": function,
            "metadata": hc.metadata(name),
        }
    return out


def tabulated(points: list[list[float]]) -> cf.Impact:
    """A tabulated impact over [0, DOMAIN_MAX_MM], flat beyond the given points."""
    table = [(float(x), float(y)) for x, y in points]
    if table[0][0] > 0.0:
        table.insert(0, (0.0, table[0][1]))
    if table[-1][0] < DOMAIN_MAX_MM:
        table.append((DOMAIN_MAX_MM, table[-1][1]))
    return cf.Impact.tabulated(table, input=INPUT, output=OUTPUT)


def plant_model() -> ContextualImpact:
    """The solar plant curve per glass class, mounting and stow."""
    return ContextualImpact(
        [(context, tabulated(pv_plant_knots(**arguments))) for context, arguments in plant_cases()]
    )


def expressions() -> dict[str, dict[str, Any]]:
    """Build each impact with crc-framework and measure its largest gap to the callable."""
    fine = np.linspace(0.0, 200.0, 20001)
    out: dict[str, dict[str, Any]] = {}
    for name, spec in definitions().items():
        impact = tabulated(spec["points"])
        values = np.asarray(impact.evaluate(fine), dtype=float)
        gap = float(np.max(np.abs(values - spec["function"](fine))))
        ys = [y for _, y in spec["points"]]
        out[name] = {
            "expression": impact,
            "points": len(spec["points"]),
            "exact": spec["exact"],
            "max_abs_gap": gap,
            "definition_hash": impact.sha256,
            "monotonicity": "non_decreasing" if all(np.diff(ys) >= 0) else "not_monotone",
            "metadata": spec["metadata"],
        }
    return out
