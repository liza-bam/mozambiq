import numpy as np
import pytest

from crc_lab.impacts import hail_curves as hc
from crc_lab.impacts import pv_hail_v1 as v1

D = np.arange(0.0, 121.0, 1.0)


@pytest.mark.parametrize("glass", ["glass_glass_2.0", "glass_backsheet_3.2"])
def test_v7_equals_v0_when_elastic_calm_and_p_stow_08(glass):
    case = v1.Case(glass_class=glass, inelastic=False, p_stow=0.8)
    got = v1.damage_ratio(D, case, v1.Gusts.calm())
    want = hc.pv_plant_hail(D, glass_class=glass, p_stow=0.8, stow_tilt_deg=60)
    assert np.allclose(got, want, atol=1e-12)


def test_v7_fixed_tilt_equals_v0():
    case = v1.Case(
        glass_class="glass_glass_2.0", tracker=False, stow_tilt_deg=25.0, inelastic=False
    )
    got = v1.damage_ratio(D, case, v1.Gusts.calm())
    want = hc.pv_plant_hail(D, glass_class="glass_glass_2.0", p_stow=1.0, stow_tilt_deg=25.0)
    assert np.allclose(got, want, atol=1e-12)


def test_terminal_speed_reference_ball():
    assert v1.terminal_speed(np.array([25.0]))[0] == pytest.approx(23.0)


def test_thicker_glass_breaks_later():
    d = np.array([45.0, 55.0, 65.0])
    bs = v1.break_probability(d, "glass_backsheet_3_2")
    gg = v1.break_probability(d, "glass_glass_3_2_2_0")
    g4 = v1.break_probability(d, "glass_glass_4_0")
    assert np.all(gg <= bs) and np.all(g4 <= gg) and gg[1] < bs[1]


def test_energy_factor_shifts_by_the_energy_exponent():
    # 1.7x the energy at equal breakage: the backsheet value at D appears at D * 1.7^(1/3.5)
    d = 55.0
    assert v1.break_probability(np.array([d * 1.7 ** (1 / 3.5)]), "glass_glass_3_2_2_0")[
        0
    ] == pytest.approx(v1.break_probability(np.array([d]), "glass_backsheet_3_2")[0])


def test_wind_into_the_face_raises_and_away_lowers_the_impact():
    d = np.array([50.0])
    calm = v1.effective_diameter(d, 60.0, 0.0, 0.0, inelastic=None)[0]
    into = v1.effective_diameter(d, 60.0, 15.0, 1.0, inelastic=None)[0]
    away = v1.effective_diameter(d, 60.0, 15.0, -1.0, inelastic=None)[0]
    assert away < calm < into
    assert v1.effective_diameter(d, 0.0, 15.0, 1.0, inelastic=None)[0] == pytest.approx(50.0)


def test_inelastic_factor_at_75_degrees():
    assert v1.inelastic_factor(np.radians([75.0]), 0.69)[0] == pytest.approx(1.69)
    assert v1.inelastic_factor(np.radians([0.0]), 0.69)[0] == pytest.approx(1.0)


def test_p_stow_factors_multiply():
    p = v1.p_stow("nws_warning", time_needed_min=15.0, actuation=0.98)
    assert p["lead"] == pytest.approx(0.766)
    assert p["p_stow"] == pytest.approx(0.931 * 0.766 * 0.98)
    assert v1.p_stow("vendor_alert")["p_stow"] > v1.p_stow("nws_warning")["p_stow"]


def test_wind_first_leaves_hail_stow_at_strong_gusts():
    strong = v1.Gusts(np.array([25.0]), np.array([1.0]))
    hail_first = v1.damage_ratio(np.array([50.0]), v1.Case("glass_glass_2.0", p_stow=1.0), strong)[
        0
    ]
    wind_first = v1.damage_ratio(
        np.array([50.0]), v1.Case("glass_glass_2.0", p_stow=1.0, rule="wind_first"), strong
    )[0]
    assert wind_first > hail_first


def test_gust_table_weights():
    g = v1.Gusts.from_table(0.3, {"q10": 14.0, "q50": 18.5, "q90": 26.0, "q99": 33.0}, 13.2, n=20)
    assert g.weights.sum() == pytest.approx(1.0)
    assert g.values.max() <= 33.0 and (g.values[:20] <= 13.2).all()


def test_sheltered_side_lies_between_away_and_uniform():
    """M-a: a tracker picks the east or west face with the wind behind it."""
    g = v1.Gusts(np.array([20.0]), np.array([1.0]))
    d = np.array([40.0, 50.0, 60.0, 75.0, 90.0])
    r = {
        k: v1.damage_ratio(d, v1.Case(glass_class="glass_glass_2.0", direction=k), g)
        for k in ("uniform", "sheltered_side", "away")
    }
    assert np.all(r["away"] <= r["sheltered_side"] + 1e-12)
    assert np.all(r["sheltered_side"] <= r["uniform"] + 1e-12)
    calm = v1.Gusts.calm()
    same = [
        v1.damage_ratio(d, v1.Case(glass_class="glass_glass_2.0", direction=k), calm)
        for k in ("uniform", "sheltered_side")
    ]
    np.testing.assert_allclose(same[0], same[1], rtol=0, atol=1e-15)


def test_unknown_direction_is_an_error():
    with pytest.raises(ValueError):
        v1.damage_ratio(
            np.array([50.0]), v1.Case(glass_class="glass_glass_2.0", direction="x"), v1.Gusts.calm()
        )
