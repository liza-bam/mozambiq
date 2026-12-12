"""B2b what-if analysis: the pure parts on small hand-built inputs, each with a planted case."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from flood_lab.checks import v_sensitivity as vs

# --- 1. fill-N curves ----------------------------------------------------------------------------

N_PTS = [[-1.0, 0.05], [-0.5, 0.05], [0.0, 0.15], [0.5, 0.25], [1.0, 0.30]]
B_PTS = [[-1.0, 0.0], [-0.5, 0.04], [0.0, 0.12], [0.5, 0.20], [1.0, 0.28]]


def _curves() -> dict:
    def c(pts):
        return {"occupancy": "RES3", "depth_m": [p[0] for p in pts], "ratio": [p[1] for p in pts]}

    return {
        "lut": {"R3A1N": 204, "R3A1B": 205, "R4N": 209, "R4B": 209, "C1N": 341},
        "curves": {"204": c(N_PTS), "205": c(B_PTS), "209": c(N_PTS), "341": c(B_PTS)},
    }


def test_n_key():
    assert vs.n_key("R3A1B") == "R3A1N"
    assert vs.n_key("R3A1N") is None


def test_fill_n_points_zero_below_floor_n_curve_above():
    pts = vs.fill_n_points(N_PTS)
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    # the N curve has damage below the floor (0.05); fill-N must give none there
    assert np.all(ys[xs < 0] == 0)
    assert np.interp(0.0, xs, ys) == pytest.approx(0.15)
    assert np.interp(0.5, xs, ys) == pytest.approx(0.25)
    assert np.interp(0.75, xs, ys) == pytest.approx(0.275)


def test_fill_n_curves_rewrites_b_keys_and_counts_same_ids():
    curves = _curves()
    out, info = vs.fill_n_curves(curves)
    assert out["lut"]["R3A1B"] == "fillN-204"
    assert out["lut"]["R4B"] == "fillN-209"
    assert out["lut"]["R3A1N"] == 204  # N keys untouched
    assert info["same_id"] == ["R4B"]
    assert info["no_n_twin"] == []
    assert curves["lut"]["R3A1B"] == 205  # the input is not changed
    ratios = out["curves"]["fillN-204"]["ratio"]
    depths = out["curves"]["fillN-204"]["depth_m"]
    assert max(r for x, r in zip(depths, ratios, strict=True) if x < 0) == 0


def test_fill_n_curves_lists_a_b_key_without_twin():
    curves = _curves()
    curves["lut"]["X9B"] = 205  # planted: no X9N
    _, info = vs.fill_n_curves(curves)
    assert info["no_n_twin"] == ["X9B"]


def test_break_even_stats_on_positive_only():
    s = vs.break_even_stats(np.array([0.0, np.nan, 1.0, 2.0, 3.0, -5.0]))
    assert s["with_figure"] == 5
    assert s["positive"] == 3
    assert s["median_usd"] == 2.0


# --- 2. first damage -----------------------------------------------------------------------------

GRID = np.array([1.0, 10.0, 100.0, 500.0, 501.0, 700.0, 1000.0])


def test_zero_damage_depth():
    assert vs.zero_damage_depth([[0, 0], [0.05, 0], [0.1, 0.2]]) == 0.05
    assert vs.zero_damage_depth([[0, 0], [1, 0]]) == float("inf")


def test_first_damage_and_category_confirmed():
    dmg = np.array([0, 0, 0, 0, 0, 0.1, 0.2])
    t = vs.first_damage(GRID, dmg)
    assert t == 700.0
    assert vs.classify_first(t, 1000.0) == "first damage in (500, 1000] y"


def test_first_damage_planted_before_500_is_other():
    dmg = np.array([0, 0, 0.01, 0.02, 0.02, 0.03, 0.04])  # planted: damage at 100 y
    t = vs.first_damage(GRID, dmg)
    assert t == 100.0
    assert vs.classify_first(t, 1000.0) == "damage at or before 500 y"


def test_first_damage_none_on_grid():
    assert vs.first_damage(GRID, np.zeros(GRID.size)) is None
    assert vs.classify_first(None, 1000.0) == "no damage on the grid"


def test_onset_return_period_interpolates_in_non_exceedance():
    depth = np.array([0, 0, 0, 0, 0, 1.0, 2.0])
    # d0 = 0.5 halfway between 501 y and 700 y in u = 1 - 1/T
    u = 0.5 * ((1 - 1 / 501) + (1 - 1 / 700))
    assert vs.onset_return_period(GRID, depth, 0.5) == pytest.approx(1 / (1 - u))
    assert vs.onset_return_period(GRID, depth, 5.0) is None


# --- 3. two tiers --------------------------------------------------------------------------------


def test_tier_stats_counts_and_ratio():
    det = np.array([10.0, 1.0, 0.0, 5.0, 0.0, 3.0, 2.0])
    scr = np.array([10.0, 20.0, 0.0, 0.0, 4.0, np.nan, 200.0])
    s = vs.tier_stats(det, scr)
    assert s["both_positive"] == 3
    assert s["both_zero"] == 1
    assert s["detailed_only"] == 1
    assert s["screening_only"] == 1
    assert s["screening_missing"] == 1
    # ratios 1, 0.05, 0.01: within 2x one, within 10x one, outside 10x two (planted)
    assert s["share_within_2x"] == pytest.approx(1 / 3)
    assert s["share_within_10x"] == pytest.approx(1 / 3)
    assert s["outside_10x"] == 2
    assert s["below_1_over_10x"] == 2
    assert s["detailed_usd_where_screening_zero"] == 5.0


def test_spearman():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    assert vs.spearman(a, a**3) == pytest.approx(1.0)
    assert vs.spearman(a, -a) == pytest.approx(-1.0)
    assert vs.spearman(a[:2], a[:2]) is None


# --- 4. wet-only z-score -------------------------------------------------------------------------


def test_wet_z_screens_wet_only_and_flags_planted_spike():
    rng = np.arange(12, dtype=float)
    wet = 100.0 + rng  # 12 wet buildings, MAD > 0
    wet[0] = 10_000.0  # planted spike
    dry = np.zeros(50)  # a dry majority that would make the MAD 0 on all buildings
    small = np.array([5.0, 6.0])  # an NTA with 2 wet buildings: not screened
    df = pd.DataFrame(
        {
            "bin": [str(i) for i in range(64)],
            "nta2020": ["A"] * 62 + ["B"] * 2,
            "x": np.concatenate([wet, dry, small]),
        }
    )
    res = vs.wet_z(df, "x", min_wet=10)
    assert res["wet"] == 14
    assert res["ntas_not_screened"] == ["B"]
    assert res["screened"] == 12
    assert res["flagged"] == 1
    assert bool(res["hit"][0])
    assert res["groups_mad_zero"] == 0


def test_wet_z_clean_case_flags_nothing():
    df = pd.DataFrame(
        {"bin": [str(i) for i in range(12)], "nta2020": ["A"] * 12, "x": 100.0 + np.arange(12)}
    )
    assert vs.wet_z(df, "x")["flagged"] == 0


# --- 5. sensitivity helpers ----------------------------------------------------------------------


def test_compare_totals():
    nta = np.array(["A", "A", "B", "C", ""], dtype=object)
    base = np.array([1.0, 1.0, 3.0, 5.0, 100.0])
    alt = np.array([2.0, 2.0, 3.0, 5.0, 100.0])
    r = vs.compare_totals(nta, base, alt)
    assert r["baseline_usd"] == 110.0
    assert r["change_pct"] == pytest.approx(2 / 110 * 100)
    assert r["ntas"] == 3
    assert r["nta_spearman"] == pytest.approx(0.5)  # A moves from first to second
