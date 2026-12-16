"""Stage CA: the plant as components (crc_lab.assets.components, crc_lab.impacts.composite).

Offline, synthetic inputs; nothing here reads data/.
"""

from __future__ import annotations

import numpy as np
import pytest

from crc_lab.assets import components as comp
from crc_lab.impacts import composite as cx

VALUE = 250e6
YEARS = 2000


def _rng(seed: int = 7) -> np.random.Generator:
    return np.random.default_rng(seed)


def _year_losses(rng: np.random.Generator, top: float) -> np.ndarray:
    """Synthetic plant year losses: most years none, the rest up to ``top`` of value."""
    hit = rng.random(YEARS) < 0.4
    return np.where(hit, rng.random(YEARS) * top * VALUE, 0.0)


def _all_hazards(rng: np.random.Generator) -> dict[str, dict[str, np.ndarray]]:
    gust = rng.gamma(20.0, 1.3, YEARS)
    ef = cx.highest_ef([0.3, 0.2, 0.1, 0.05, 0.02], YEARS, rng)
    return {
        "hail": cx.hail_ratios(_year_losses(rng, 0.4), VALUE),
        "wind": cx.wind_ratios(cx.wind_plant_ratio(gust, tracker=True)),
        "tornado": cx.tornado_ratios(ef),
    }


def test_shares_sum_to_one():
    assert sum(c.share for c in comp.COMPONENTS) == pytest.approx(1.0, abs=1e-12)
    comp.check_shares(comp.COMPONENTS)
    assert {c.name for c in comp.COMPONENTS if not c.hazards} == {"tie_line", "remainder"}
    assert sum(c.share for c in comp.with_share(comp.COMPONENTS, "racking", 0.20)) == pytest.approx(
        1.0
    )
    with pytest.raises(ValueError):
        comp.check_shares([comp.COMPONENTS[0]])


def test_component_losses_sum_to_plant_loss_every_year():
    rng = _rng()
    out = cx.compose(VALUE, _all_hazards(rng))
    plant = out.plant
    assert out.loss.shape == (3, len(comp.COMPONENTS), YEARS)
    np.testing.assert_allclose(out.by_component().sum(axis=0), plant, rtol=1e-9, atol=0)
    np.testing.assert_allclose(out.by_hazard().sum(axis=0), plant, rtol=1e-9, atol=0)
    assert np.all(plant <= VALUE)


@pytest.mark.parametrize(
    "top", [0.4, 0.15]
)  # v1-like and v0-like year losses, at most the modules' value
def test_hail_only_gives_back_the_plant_year_losses(top):
    y = _year_losses(_rng(3), top)
    for cap in (1.0, None):
        got = cx.compose(VALUE, {"hail": cx.hail_ratios(y, VALUE)}, cap=cap)
        np.testing.assert_allclose(got.plant, y, rtol=1e-12, atol=1e-6)
        assert np.all(got.loss[:, 1:] == 0)  # only modules carry hail


def test_hail_above_module_value_module_cap_against_plant_cap():
    y = _year_losses(_rng(5), 1.0)  # some years above 0.4 of value (several events)
    over = np.clip(y - cx.HAIL_MODULE_SHARE * VALUE, 0, None)
    assert over.sum() > 0
    ratios = {"hail": cx.hail_ratios(y, VALUE)}
    np.testing.assert_allclose(cx.compose(VALUE, ratios, cap=None).plant, y, rtol=1e-12, atol=1e-6)
    np.testing.assert_allclose(cx.compose(VALUE, ratios).plant, y - over, rtol=1e-12, atol=1e-6)


def test_component_without_hazard_carries_zero():
    out = cx.compose(VALUE, _all_hazards(_rng(11)))
    for name in ("tie_line", "remainder"):
        j = out.components.index(name)
        assert np.all(out.loss[:, j] == 0)
    j = out.components.index("inverters")
    assert np.all(out.loss[0, j] == 0) and np.all(out.loss[1, j] == 0)  # no hail, no wind
    with pytest.raises(ValueError, match="does not reach"):
        cx.compose(VALUE, {"hail": {"racking": np.ones(3)}})


def test_cap_shares_a_full_year_pro_rata():
    ones = np.ones(1)
    out = cx.compose(VALUE, {"hail": {"modules": 0.9 * ones}, "wind": {"modules": 0.3 * ones}})
    j = out.components.index("modules")
    assert out.loss[:, j].sum() == pytest.approx(0.40 * VALUE)
    assert out.loss[0, j, 0] / out.loss[1, j, 0] == pytest.approx(3.0)


def test_wind_split_gives_back_the_plant_curve():
    v = np.linspace(0, 80, 41)
    for tracker in (True, False):
        plant = cx.wind_plant_ratio(v, tracker)
        ratios = cx.wind_ratios(plant)
        out = cx.compose(VALUE, {"wind": ratios})
        np.testing.assert_allclose(
            out.plant, np.minimum(plant / cx.WIND_C, 1) * cx.WIND_C * VALUE, rtol=1e-12
        )
        np.testing.assert_allclose(ratios["modules"], ratios["racking"])  # F(v) on both


def test_tornado_ratio_on_exposed_components():
    ef = np.array([-1, 0, 1, 2, 3, 4])
    r = cx.tornado_ratios(ef)
    assert set(r) == {"modules", "racking", "inverters", "electrical_bos", "substation"}
    np.testing.assert_allclose(r["substation"], [0.0, *cx.EF_RATIOS])


def test_highest_ef_matches_crossing_probabilities():
    p_ge = [0.2, 0.1, 0.04, 0.01, 0.002]
    ef = cx.highest_ef(p_ge, 400_000, _rng(1))
    for k, p in enumerate(p_ge):
        got = (ef >= k).mean()
        assert got == pytest.approx(p, abs=4 * np.sqrt(p * (1 - p) / 400_000))


def test_downtime_tiers_at_boundaries():
    r = np.array([0.0, 0.00499, 0.005, 0.0499, 0.05, 0.1499, 0.15, 0.2999, 0.30, 1.0])
    np.testing.assert_array_equal(cx.days_out(r), [0, 0, 30, 30, 90, 90, 200, 200, 240, 240])
    np.testing.assert_array_equal(cx.days_out(r, 0.5), [0, 0, 15, 15, 45, 45, 100, 100, 120, 120])
    np.testing.assert_array_equal(cx.days_out(r, 1.5)[-1], 360)


def test_lost_revenue_zero_below_half_a_percent_and_formula():
    r = np.array([0.0, 0.001, 0.0049999])
    assert np.all(cx.lost_revenue(r, 100.0) == 0)
    assert np.all(cx.lost_revenue(r, 100.0, 1.5) == 0)
    # ratio 0.55 or more: all output lost at the start; linear recovery over 240 days
    mwh = cx.lost_mwh(np.array([0.6]), 100.0, np.array([240.0]))
    assert mwh[0] == pytest.approx(100.0 * 0.25 * 24 * 240 / 2)
    assert cx.lost_revenue(np.array([0.6]), 100.0)[0] == pytest.approx(mwh[0] * 23.0)
    half = cx.lost_mwh(np.array([0.275]), 100.0, np.array([200.0]))
    assert half[0] == pytest.approx(100.0 * 0.25 * 24 * 200 * 0.5 / 2)
