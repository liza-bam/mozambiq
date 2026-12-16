"""Stage M (measures.py, benefit_cost.py): offline, synthetic plants and years."""

import numpy as np
import pandas as pd
import pytest

from crc_lab.impacts import benefit_cost as bc
from crc_lab.impacts import composite, measures
from crc_lab.impacts import pv_hail_v1 as v1
from crc_lab.impacts import pv_hail_v1_loss as L

N = 200
VALUE = 1e8


def calm_draws(n: int = N) -> composite.Draws:
    """No wind and no tornado in any year, so the composite is hail on modules alone."""
    z = np.zeros(n)
    return composite.Draws({}, {}, z, z, z, [0.0] * composite.EF_CLASSES, np.full(n, -1))


def years(hail_ratio_of_value: np.ndarray) -> measures.Years:
    return measures.composite_years(
        VALUE, 50.0, np.asarray(hail_ratio_of_value) * VALUE, calm_draws(len(hail_ratio_of_value))
    )


def test_a_measure_equal_to_the_base_avoids_exactly_zero():
    rng = np.random.default_rng(1)
    h = rng.uniform(0, 0.6, N) * (rng.random(N) < 0.2)
    r = measures.compare(years(h), years(h.copy()))
    for k in ("avoided_eal_usd", "avoided_loss_1_in_100_usd", "avoided_lost_revenue_usd"):
        assert r[k] == 0.0


def test_combinations_are_computed_not_summed():
    """Through the module cap (0.40 of value) two measures cutting a capped year do not add."""
    base = years(np.full(N, 0.5))  # capped at the modules' 0.40
    a, b, ab = years(np.full(N, 0.3)), years(np.full(N, 0.3)), years(np.full(N, 0.1))
    av = {
        k: measures.compare(base, y)["avoided_eal_usd"] / VALUE
        for k, y in (("A", a), ("B", b), ("A+B", ab))
    }
    assert av["A"] == pytest.approx(0.1) and av["B"] == pytest.approx(0.1)
    assert av["A+B"] == pytest.approx(0.3)
    out = [
        {"id": "A", "kind": "single", "avoided_eal_usd": av["A"]},
        {"id": "B", "kind": "single", "avoided_eal_usd": av["B"]},
        {"id": "A+B", "kind": "combination", "parts": ["A", "B"], "avoided_eal_usd": av["A+B"]},
    ]
    c = measures.combinations(out)["A+B"]
    assert c["computed_avoided_eal_usd"] == av["A+B"]
    assert c["sum_of_parts_avoided_eal_usd"] == pytest.approx(0.2)


@pytest.mark.parametrize("rate", [0.07, 0.031])
@pytest.mark.parametrize("life", [15, 20, 30])
def test_present_value_factor_against_the_closed_form(rate, life):
    closed = (1 - (1 + rate) ** -life) / rate
    series = sum((1 + rate) ** -t for t in range(1, life + 1))
    assert bc.annuity_factor(rate, life) == pytest.approx(closed, rel=1e-12)
    assert bc.annuity_factor(rate, life) == pytest.approx(series, rel=1e-12)


def test_present_value_factor_known_values():
    assert bc.annuity_factor(0.07, 15) == pytest.approx(9.107914, abs=1e-6)
    assert bc.annuity_factor(0.07, 20) == pytest.approx(10.594014, abs=1e-6)
    assert bc.annuity_factor(0.07, 30) == pytest.approx(12.409041, abs=1e-6)
    assert bc.annuity_factor(0.0, 20) == 20.0


def test_break_even_is_linear_in_the_avoided_loss():
    for a in (1.0, 3.5e6, -2e5):
        assert bc.break_even(2 * a, 0.07, 20) == pytest.approx(2 * bc.break_even(a, 0.07, 20))
        assert bc.break_even(a, 0.07, 20) == pytest.approx(a * bc.annuity_factor(0.07, 20))
    be = measures.break_evens(1e6, (0.07,), (15, 20, 30))
    assert be["7pct"]["20"] == pytest.approx(1e6 * bc.annuity_factor(0.07, 20))
    assert float(measures.c_per_w(1e6, 100.0)) == pytest.approx(1.0)  # $1 M over 100 MW = 1 c/W


@pytest.mark.parametrize("name", [
    "M1 stow with the wind behind it", "M2 stow at 75°", "M3 stow chance 0.95", "M1+M2", "M1+M3",
])  # fmt: skip
def test_fixed_plants_are_untouched_by_tracker_measures(name):
    change = dict(next(c for n, c, _ in L.CASES if n == name))
    row = pd.Series({"tracker": False, "glass_class": "glass_glass_2.0", "stow_tilt_deg": 25.0})
    row = type("Row", (), dict(row))()
    assert L.case_for(row, change) == L.base_case(row)
    assert not measures.applies("trackers", False, "glass_glass_2.0")
    g = v1.Gusts(np.array([10.0, 25.0]), np.array([0.5, 0.5]))
    d = np.array([30.0, 50.0, 75.0])
    base = v1.damage_ratio(d, L.base_case(row), g)
    assert np.array_equal(v1.damage_ratio(d, L.case_for(row, change), g), base)
    # the vendor alert (M3's main) changes p_stow only, which a fixed plant does not use
    fixed_alert = v1.Case(
        glass_class="glass_glass_2.0", tracker=False, stow_tilt_deg=25.0, trigger="vendor_alert"
    )
    assert np.array_equal(v1.damage_ratio(d, fixed_alert, g), base)


def test_glass_measure_reaches_fixed_plants_of_its_class_only():
    change = dict(next(c for n, c, _ in L.CASES if n.startswith("M4 3.2/2.0")))
    mk = lambda t, gl: type("Row", (), {"tracker": t, "glass_class": gl, "stow_tilt_deg": 25.0})()  # noqa: E731
    assert L.case_for(mk(False, "glass_glass_2.0"), change).glass_class == "glass_glass_3_2_2_0"
    assert L.case_for(mk(False, "glass_backsheet_3.2"), change).glass_class == "glass_backsheet_3.2"
    assert measures.applies("glass_glass_2.0", False, "glass_glass_2.0")
    assert measures.applies("trackers or glass_glass_2.0", True, "glass_backsheet_3.2")
    assert not measures.applies("trackers or glass_glass_2.0", False, "glass_backsheet_3.2")


def test_negative_avoided_loss_passes_through_unclipped():
    worse = measures.compare(years(np.full(N, 0.1)), years(np.full(N, 0.2)))
    assert worse["avoided_eal_usd"] == pytest.approx(-0.1 * VALUE)
    be = measures.break_evens(worse["avoided_eal_usd"], (0.07,), (20,))
    assert be["7pct"]["20"] < 0
    df = pd.DataFrame([{
        "applies": True, "capacity_ac_mw": 50.0, "value_usd": VALUE,
        "avoided_hail_stage_r_usd": -0.1 * VALUE,
        **worse,
    }])  # fmt: skip
    g = measures.group(df, (0.07,), (20,))
    assert g["avoided_eal_usd"] < 0 and g["plants_negative"] == 1
    assert g["break_even_c_per_w_ac"]["7pct"]["20"] < 0
    assert bc.ratio_distribution(np.ones(10), be["7pct"]["20"]) is None


def test_dc_to_ac_range():
    assert measures.dc_to_ac((1.7, 2.7), (1.3, 1.34)) == pytest.approx((2.21, 3.618))


def test_parameters_name_existing_cases():
    p = measures.load()
    assert {m["id"] for m in p["measures"]} >= {
        "M1",
        "M2",
        "M3",
        "M4",
        "M5",
        "M1+M2",
        "M1+M3",
        "M2+M4",
        "M1+M2+M3+M4",
    }
    for k in ("M2", "M4"):
        for c in p["costs"][k]:
            assert c["tag"] and c["source"]
    assert {x["id"] for x in p["not_valued"]} == {"M6", "M7"}
