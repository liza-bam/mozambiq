# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""Wind impact functions v0 against the spec's test vectors (docs/requirements-wind-impact-v0.md)."""

from __future__ import annotations

import ast
import copy
import json
import re
from pathlib import Path

import numpy as np
import pytest

from crc_lab.impacts import wind_curves as w

SPEC = Path(__file__).parents[1] / "docs" / "requirements-wind-impact-v0.md"

# (gust m/s, tracker 1P stowed failure, 1P unstowed failure, 1P plant ratio, 2P plant ratio, fixed)
VECTORS = [
    (25.0, 0.0000, 0.0009, 0.0001, 0.0008, 0.0000),
    (30.0, 0.0000, 0.0276, 0.0030, 0.0125, 0.0000),
    (35.0, 0.0013, 0.1867, 0.0211, 0.0506, 0.0001),
    (40.0, 0.0169, 0.5000, 0.0624, 0.1136, 0.0019),
    (45.0, 0.0905, 0.7838, 0.1260, 0.2086, 0.0152),
    (50.0, 0.2626, 0.9316, 0.2180, 0.3284, 0.0617),
    (55.0, 0.5000, 0.9831, 0.3281, 0.4342, 0.1545),
    (60.0, 0.7191, 0.9966, 0.4260, 0.5006, 0.2750),
    (70.0, 0.9461, 0.9999, 0.5263, 0.5445, 0.4664),
]


def _close(a: float, b: float) -> bool:
    """1% relative, plus the rounding of vectors printed to 4 decimals."""
    return abs(a - b) <= max(0.01 * abs(b), 6e-5)


def test_parameter_file_is_the_spec_block_and_validates() -> None:
    text = SPEC.read_text()
    block = re.search(r"```json\n(.*?)\n```", text, re.S)
    assert block is not None
    assert json.loads(block.group(1)) == json.loads(w.PARAMETERS.read_text())
    w.validate(w.load())


@pytest.mark.parametrize("row", VECTORS)
def test_wind_vectors(row: tuple[float, ...]) -> None:
    v, stowed, loose, plant_1p, plant_2p, fixed = row
    assert _close(float(w.tracker_failure(v, stowed=True)), stowed)
    assert _close(float(w.tracker_failure(v, stowed=False)), loose)
    assert _close(float(w.pv_tracker_wind_v0(v)), plant_1p)
    assert _close(float(w.pv_tracker_wind_v0(v, tracker_type="2P")), plant_2p)
    assert _close(float(w.pv_fixed_wind_v0(v)), fixed)


def test_extra_checks_from_the_spec() -> None:
    p = w.load()["curves"]
    for kind, states in p["pv_tracker_wind_v0"]["tracker_types"].items():
        for state in ("stowed", "unstowed"):
            theta = states[state]["theta_ms"]
            got = w.tracker_failure(theta, tracker_type=kind, stowed=state == "stowed")
            assert float(got) == pytest.approx(0.5)
    assert float(w.pv_tracker_wind_v0(0.0)) == 0.0
    assert float(w.pv_tracker_wind_v0(500.0)) == pytest.approx(0.55)
    assert float(w.pv_tracker_wind_v0(40.0, p_stow=1.0)) == pytest.approx(0.55 * 0.0169, abs=1e-4)
    ratios = w.pv_plant_tornado_v0(np.arange(6))
    assert ratios.tolist() == [0.02, 0.15, 0.4, 0.8, 1.0, 1.0]
    assert float(w.pv_plant_tornado_v0(3, 0.25)) == pytest.approx(0.2)
    lo, hi = w.ef_band_ms(2)
    assert lo == pytest.approx(111 * 0.44704) and hi == pytest.approx(135 * 0.44704)


def test_curves_are_monotone_and_bounded() -> None:
    grid = np.linspace(0, 120, 1201)
    for values in (
        w.pv_tracker_wind_v0(grid),
        w.pv_tracker_wind_v0(grid, tracker_type="2P"),
        w.pv_fixed_wind_v0(grid),
    ):
        assert np.all(np.diff(values) >= -1e-15)
        assert values.min() >= 0 and values.max() <= 1


def test_bad_input_is_rejected_not_zeroed() -> None:
    for bad in (np.nan, -1.0, np.inf):
        with pytest.raises(ValueError):
            w.pv_tracker_wind_v0(bad)
    with pytest.raises(ValueError):
        w.pv_plant_tornado_v0(6)
    with pytest.raises(ValueError):
        w.pv_plant_tornado_v0(1, 1.5)
    with pytest.raises(ValueError):
        w.pv_tracker_wind_v0(40.0, p_stow=1.2)


def test_validation_catches_inverted_parameters(tmp_path: Path) -> None:
    document = copy.deepcopy(w.load())
    document["curves"]["pv_tracker_wind_v0"]["tracker_types"]["1P"]["unstowed"]["theta_ms"] = 60.0
    document["curves"]["pv_tracker_wind_v0"]["tracker_types"]["1P"]["unstowed"]["range_ms"] = [
        50,
        70,
    ]
    with pytest.raises(ValueError, match="unstowed"):
        w.validate(document)
    document = copy.deepcopy(w.load())
    document["curves"]["pv_plant_tornado_v0"]["ef_damage_ratio"]["3"] = 0.1
    with pytest.raises(ValueError, match="decrease"):
        w.validate(document)


def test_metadata_carries_placeholders() -> None:
    for curve in w.CURVES:
        meta = w.metadata(curve)
        assert meta["placeholders"], curve
        assert meta["value_semantics"] == "damage ratio"


def test_module_imports_nothing_from_crc() -> None:
    tree = ast.parse(Path(w.__file__).read_text())
    names = [
        n.module if isinstance(n, ast.ImportFrom) else a.name
        for n in ast.walk(tree)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in (n.names if isinstance(n, ast.Import) else [n])
    ]
    assert not [n for n in names if n and n.startswith(("crc", "lab_common"))]
