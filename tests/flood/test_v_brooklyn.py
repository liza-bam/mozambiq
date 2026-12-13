"""B3 checks of Brooklyn's outputs: a planted defect per invariant, a clean case, the screens.

The toy below is worked by hand: three catalogue years (weights 1, 9 and 990 of M = 1,000), two
buildings with losses (B1 without basement, B2 read at the -4 ft clamp), one dry building (B3),
one failed building (B4), one substation (S1, one family). Every published figure is written as
the study would publish it, so the clean case flags nothing.
"""

from __future__ import annotations

import copy
import math

import numpy as np
import pandas as pd
import pytest

from flood_lab.checks import v_brooklyn as vb

A20 = vb.annuity(0.07, 20)
A15 = vb.annuity(0.07, 15)
A30 = vb.annuity(0.07, 30)
A50 = vb.annuity(0.07, 50)


def toy() -> vb.Data:
    ev = ["E1", "E2", "E3"]
    weights = [1, 9, 990]
    mass = [w / 1000 for w in weights]
    events = pd.DataFrame(
        {
            "event_id": ["E1", "E2", "E1"],
            "component_id": ["B1", "B1", "B2"],
            "intensity": [0.5, 0.0, vb.MINUS_4FT_M],
            "damage_ratio": [0.3, 0.1, 0.05],
            "loss": [300.0, 100.0, 100.0],
        }
    )
    nan = float("nan")
    buildings = pd.DataFrame(
        {
            "LocNumber": ["B1", "B2", "B3", "B4"],
            "curve_id": ["c1", "c2", "c1", ""],
            "ffh_m": [0.5, 2.0, 0.3, nan],
            "basement": ["N", "Y", "N", ""],
            "value_mid_usd_2026": [1000.0, 2000.0, 500.0, 800.0],
            "value_substitute": [False, True, False, False],
            "failure": ["", "", "", "no structure curve (A-12) and wet"],
            "runs_read": [2, 1, 0, 0],
            "runs_no_loss": [1, 2, 3, 0],
            "runs_failed": [0, 0, 0, 3],
            "eal_event_table": [1.2, 0.1, 0.0, nan],
            "eal_point": [1.2, 0.1, 0.0, nan],
            "depth_10y_point": [0.0, 0.0, 0.0, nan],
            "loss_10y_point": [0.0, 0.0, 0.0, nan],
            "depth_100y_point": [0.5, 0.0, 0.0, nan],
            "loss_100y_point": [100.0, 0.0, 0.0, nan],
            "depth_500y_point": [1.0, 0.3, 0.0, nan],
            "loss_500y_point": [300.0, 100.0, 0.0, nan],
        }
    )
    substations = pd.DataFrame(
        {
            "LocNumber": ["S1"],
            "family": ["low"],
            "value_mid_usd_2026": [10000.0],
            "eal_event_table": [1.0],
            **{f"depth_{t}y_point": [0.3 if t == 500 else 0.0] for t in (10, 100, 500)},
            **{f"ratio_{t}y_point": [0.1 if t == 500 else 0.0] for t in (10, 100, 500)},
            **{f"loss_{t}y_point": [1000.0 if t == 500 else 0.0] for t in (10, 100, 500)},
        }
    )
    sub_events = pd.DataFrame(
        {
            "event_id": ev,
            "LocNumber": ["S1"] * 3,
            "family": ["low"] * 3,
            "depth_raw_m": [0.3, 0.02, 0.0],
            "depth_used_m": [0.3, 0.0, 0.0],
            "damage_ratio": [0.1, 0.0, 0.0],
            "loss_usd_2026": [1000.0, 0.0, 0.0],
        }
    )
    annual = pd.DataFrame(
        {
            "event_id": ev,
            "weight_years": weights,
            "mass": mass,
            "main__low": [1400.0, 100.0, 0.0],
            "main__buildings": [400.0, 100.0, 0.0],
        }
    )
    metrics6 = {
        "catalogue": {"M_synthetic_years": 1000},
        "results": {"main": {"buildings_eal": 1.3, "families": {"low": {"eal": 2.3}}}},
        "exceedance_main": {"low": [[0.0, 0.01, 1.0], [100.0, 0.001, 0.01], [1400.0, 0.0, 0.001]]},
        "loss_by_return_period_main": {
            "low": {
                "10": {"var_crc": 0.0, "one_in_t_tools": 0.0},
                "100": {"var_crc": 0.0, "one_in_t_tools": 100.0},
                "1000": {"var_crc": 100.0, "one_in_t_tools": 1400.0},
            }
        },
    }
    fm8 = pd.DataFrame(
        {
            "LocNumber": ["B1", "B2"],
            "occupancy": ["COM1", "RES3A"],
            "non_residential": [True, False],
            "curve_id": ["c1", "c2"],
            "value_mid_usd_2026": [1000.0, 2000.0],
            "perimeter_m": [40.0, 60.0],
            "eal_baseline": [1.2, 0.1],
            "avoided_FM8_H0_zero": [0.0, 0.0],
            "avoided_FM8_H0.3_zero": [0.9, 0.0],
            "avoided_FM8_H0.9_zero": [1.2, 0.0],
            "avoided_FM8_H0.3_hold": [0.5, 0.0],
            "avoided_FM8_H0.9_hold": [0.6, 0.0],
        }
    )
    be = {}
    for scope, avoided, perim in (("all", 1.2, 100.0), ("nonres", 1.2, 40.0)):
        for end, a in (("main", A20), ("low", A15), ("high", A30)):
            be[f"break_even_{scope}_0.07_{end}"] = avoided * a
            be[f"break_even_per_m_{scope}_0.07_{end}"] = avoided * a / perim
    metrics7 = {
        "lives": {"FM1": [30, 15, 50], "FM8": [20, 15, 30]},
        "rates": [0.07],
        "fm8": {
            "portfolio": {
                "FM8_H0.9_zero": {
                    "avoided_eal_all": 1.2,
                    "avoided_eal_nonres": 1.2,
                    "buildings_with_benefit_all": 1,
                    "eal_measure_all": 0.1,
                    "eal_baseline": 1.3,
                    "perimeter_all_m": 100.0,
                    "perimeter_nonres_m": 40.0,
                    "buildings_all": 2,
                    **be,
                }
            }
        },
        "fm7_grid": {"S1": {"annuity": {"0.07|30": A30}}},
    }
    sub_measures = pd.DataFrame(
        {
            "LocNumber": ["S1", "S1"],
            "family": ["low", "low"],
            "measure": ["FM1_h0.3", "FM1_h0.9"],
            "kind": ["FM1", "FM1"],
            "height_m": [0.3, 0.9],
            "value_level": ["mid", "mid"],
            "value_usd_2026": [10000.0, 10000.0],
            "eal_baseline": [1.0, 1.0],
            "eal_measure": [0.5, 0.0],
            "avoided_eal": [0.5, 1.0],
            "avoided_eal_per_value": [0.5e-4, 1e-4],
            "break_even_0.07_main": [0.5 * A30, A30],
            "break_even_0.07_low": [0.5 * A15, A15],
            "break_even_0.07_high": [0.5 * A50, A50],
        }
    )
    avoided = pd.DataFrame(
        {
            "event_id": ev,
            "stratum": ["T1", "T2", "T3"],
            "mass": mass,
            "sub|S1|low|FM1_h0.3|avoided": [500.0, 0.0, 0.0],
            "sub|S1|low|baseline": [1000.0, 0.0, 0.0],
            "fm8|FM8_H0.9_zero|all|avoided": [300.0, 100.0, 0.0],
            "fm8|baseline|all": [400.0, 100.0, 0.0],
        }
    )
    trig = {
        "a_share": {
            "attach_return_period_y": 25.0,
            "attachment": 0.1,
            "attachment_rule": "smallest positive value (25-year level is 0)",
            "level_attach": 0.0,
            "exhaustion_100y": 0.1,
            "level_100y": 0.1,
            "share_of_years_positive": 0.01,
        }
    }
    results8 = {
        "limit_usd_2026": 1000.0,
        "loss_year_level_usd_2026": 100.0,
        "triggers": {"solver": trig},
        "frequency": {
            "solver": {
                "solver_triggers": {
                    "a_share": {
                        "p_pay": 0.01,
                        "pure_premium": 10.0,
                        "p_loss_year": 0.01,
                        "paid_and_loss": 0.01,
                        "paid_no_loss": 0.0,
                        "unpaid_loss": 0.0,
                        "coverage_ratio": 10000.0 / 2300.0,
                        "expected_overpayment": 8.1,
                        "expected_shortfall": 0.4,
                    }
                }
            }
        },
        "storm_panel": {
            "2021-09-01": {
                "indices": {
                    "a_share": {
                        "value": 0.2,
                        "attachment": 0.1,
                        "exhaustion": 0.1,
                        "paid": True,
                        "payout_share_of_limit": 1.0,
                    }
                }
            }
        },
        "scores": {
            "a_share": {
                "column": "a_share",
                "days": 3,
                "flood_days": 1,
                "days_paid": 2,
                "precision": 0.5,
                "recall": 1.0,
                "pr_auc": 1.0,
                "table": {
                    "paid_flood": 1,
                    "paid_no_flood": 1,
                    "unpaid_flood": 0,
                    "unpaid_no_flood": 1,
                },
            }
        },
    }
    days = ["d1", "d2", "d3", "d4"]
    day_indices = pd.DataFrame({"day": days, "a_share": [0.2, 0.0, 0.1, nan]})
    fused = pd.DataFrame(
        {"day": days, "p_flood": [0.9, 0.1, 0.2, 0.6], "vote_two_of_n": [1, 0, 0, 0]}
    )
    day_by_source = pd.DataFrame(
        {
            "day": days,
            "nfip": [1, 0, 0, 0],
            "s311": [1, 0, 1, 0],
            "floodnet": [nan, nan, nan, nan],
            "storm_events": [0, 0, 0, 0],
            "groundsource": [nan, nan, nan, 1],
        }
    )
    scores9 = {
        "scores": {
            "test": {
                "csi_0.1": 0.5,
                "counts_0.1": {"hits": 50, "misses": 25, "false_alarms": 25},
                "reliability": [
                    {"cells": 100, "mean_p": 0.1, "solver_wet_share": 0.2},
                    {"cells": 300, "mean_p": 0.5, "solver_wet_share": 0.5},
                ],
                "ece": 0.025,
            }
        }
    }
    extended9 = {
        "labels": {"solver": ev, "extended": [*ev, "X4"]},
        "annual_totals_low": {
            "solver": [1400.0, 100.0, 0.0],
            "extended": [1400.0, 100.0, 0.0, 50.0],
        },
        "results": {
            "solver": {
                "families": {"low": {"eal": 2.3}},
                "exceedance_low": metrics6["exceedance_main"]["low"],
            },
            "extended": {
                "families": {"low": {"eal": 387.5}},
                "exceedance_low": [
                    [0.0, 0.75, 1.0],
                    [50.0, 0.5, 0.75],
                    [100.0, 0.25, 0.5],
                    [1400.0, 0.0, 0.25],
                ],
            },
        },
    }
    years = {
        "solver": pd.DataFrame({"label": ev, "weight_years": weights, "a_share": [0.5, 0.1, 0.0]})
    }
    coords = pd.DataFrame(
        {"LocNumber": ["B1", "B2", "B3", "B4"], "x": [0.0, 10.0, 1000.0, 20.0], "y": 0.0}
    )
    return vb.Data(
        buildings=buildings,
        substations=substations,
        sub_events=sub_events,
        annual=annual,
        metrics6=metrics6,
        fm8=fm8,
        sub_measures=sub_measures,
        avoided=avoided,
        metrics7=metrics7,
        results8=results8,
        years=years,
        day_indices=day_indices,
        fused=fused,
        day_by_source=day_by_source,
        scores9=scores9,
        extended9=extended9,
        events=events,
        coords=coords,
    )


def _set(df: pd.DataFrame, key: str, col: str, value: object, by: str = "LocNumber") -> None:
    df.loc[df[by] == key, col] = value


INVARIANTS = [
    vb.f6_loss_without_wet_run,
    vb.f6_loss_without_any_storm,
    vb.f6_event_loss_dry_wall,
    vb.f6_loss_at_t_without_depth,
    vb.f6_substation_dry,
    vb.f6_ratio_bounds,
    vb.f6_loss_is_ratio_times_value,
    vb.f6_ratio_monotone_in_depth,
    vb.f6_rarity_order,
    vb.f6_event_sums,
    vb.f6_building_eal,
    vb.f6_year_table,
    vb.f6_exceedance,
    vb.f6_one_in_t,
    vb.f7_avoided_nonnegative,
    vb.f7_avoided_bounds,
    vb.f7_break_even,
    vb.f7_sums,
    vb.f7_monotone_in_height,
    vb.f8_trigger_levels,
    vb.f8_payouts,
    vb.f8_storm_panel,
    vb.f8_day_scores,
    vb.f9_scores_from_counts,
    vb.f9_extended_year_table,
]


@pytest.mark.parametrize("check", INVARIANTS, ids=lambda f: f.__name__)
def test_clean_toy_flags_nothing(check) -> None:
    r = check(toy())
    assert r.kind == "invariant" and r.checked
    assert r.n_examined > 0
    assert r.n_flagged == 0, r.flagged.to_dict("records")


def _plant_dry_building_with_loss(d: vb.Data) -> None:
    _set(d.buildings, "B3", "eal_event_table", 5.0)


def _plant_wall_dry(d: vb.Data) -> None:
    _set(d.buildings, "B1", "ffh_m", -0.3)  # E2: wall = 0.0 - 0.3 < 0.05 m, loss 100


def _plant_clamp_no_basement(d: vb.Data) -> None:
    _set(d.buildings, "B2", "basement", "N")


def _plant_loss_at_t(d: vb.Data) -> None:
    _set(d.buildings, "B1", "depth_100y_point", 0.01)


def _plant_sub_dry_loss(d: vb.Data) -> None:
    _set(d.sub_events, "E2", "loss_usd_2026", 5.0, by="event_id")


def _plant_sub_depth_used(d: vb.Data) -> None:
    _set(d.sub_events, "E1", "depth_used_m", 0.2, by="event_id")


def _plant_ratio_above_one(d: vb.Data) -> None:
    d.events.loc[0, "damage_ratio"] = 1.5


def _plant_loss_off(d: vb.Data) -> None:
    d.events.loc[0, "loss"] = 301.0


def _plant_ratio_falls(d: vb.Data) -> None:
    d.events.loc[1, "damage_ratio"] = 0.4  # shallower than E1's row, larger ratio


def _plant_rarity(d: vb.Data) -> None:
    _set(d.buildings, "B1", "loss_500y_point", 50.0)


def _plant_event_sum(d: vb.Data) -> None:
    _set(d.annual, "E1", "main__buildings", 401.0, by="event_id")


def _plant_building_eal(d: vb.Data) -> None:
    _set(d.buildings, "B1", "eal_event_table", 1.3)


def _plant_runs(d: vb.Data) -> None:
    _set(d.buildings, "B1", "runs_read", 3)


def _plant_eal(d: vb.Data) -> None:
    d.metrics6["results"]["main"]["buildings_eal"] = 1.4


def _plant_mass(d: vb.Data) -> None:
    _set(d.annual, "E2", "mass", 0.008, by="event_id")


def _plant_exceedance(d: vb.Data) -> None:
    d.metrics6["exceedance_main"]["low"][1] = [100.0, 0.02, 0.01]


def _plant_one_in_t(d: vb.Data) -> None:
    d.metrics6["loss_by_return_period_main"]["low"]["100"]["one_in_t_tools"] = 1400.0


def _plant_negative_avoided(d: vb.Data) -> None:
    _set(d.fm8, "B1", "avoided_FM8_H0.3_zero", -0.5)


def _plant_negative_year(d: vb.Data) -> None:
    d.avoided.loc[1, "fm8|FM8_H0.9_zero|all|avoided"] = -1.0


def _plant_avoided_above_baseline(d: vb.Data) -> None:
    _set(d.fm8, "B1", "avoided_FM8_H0.9_zero", 2.0)


def _plant_eal_measure(d: vb.Data) -> None:
    d.sub_measures.loc[0, "eal_measure"] = 0.6


def _plant_break_even(d: vb.Data) -> None:
    d.sub_measures.loc[0, "break_even_0.07_main"] = 0.5 * A20  # a wrong life


def _plant_fm8_break_even(d: vb.Data) -> None:
    d.metrics7["fm8"]["portfolio"]["FM8_H0.9_zero"]["break_even_all_0.07_main"] = 1.2 * A30


def _plant_portfolio(d: vb.Data) -> None:
    d.metrics7["fm8"]["portfolio"]["FM8_H0.9_zero"]["avoided_eal_all"] = 1.5


def _plant_f7_baseline_year(d: vb.Data) -> None:
    d.avoided.loc[0, "fm8|baseline|all"] = 399.0


def _plant_height(d: vb.Data) -> None:
    _set(d.fm8, "B1", "avoided_FM8_H0.9_zero", 0.8)


def _plant_hold(d: vb.Data) -> None:
    _set(d.fm8, "B1", "avoided_FM8_H0.9_hold", 1.25)
    _set(d.fm8, "B1", "eal_baseline", 1.3)


def _plant_trigger(d: vb.Data) -> None:
    d.results8["triggers"]["solver"]["a_share"]["attachment"] = 0.2
    d.results8["storm_panel"]["2021-09-01"]["indices"]["a_share"]["attachment"] = 0.2


def _plant_payout_below_trigger(d: vb.Data) -> None:
    # a payment in E3, whose index (0) does not meet the attachment (0.1)
    f = d.results8["frequency"]["solver"]["solver_triggers"]["a_share"]
    f["pure_premium"] = 10.0 + 990.0
    f["p_pay"] = 1.0


def _plant_panel(d: vb.Data) -> None:
    d.results8["storm_panel"]["2021-09-01"]["indices"]["a_share"]["value"] = 0.05


def _plant_day_paid(d: vb.Data) -> None:
    d.results8["scores"]["a_share"]["days_paid"] = 3


def _plant_vote(d: vb.Data) -> None:
    _set(d.fused, "d3", "vote_two_of_n", 1, by="day")


def _plant_label(d: vb.Data) -> None:
    _set(d.fused, "d3", "p_flood", 0.7, by="day")


def _plant_csi(d: vb.Data) -> None:
    d.scores9["scores"]["test"]["csi_0.1"] = 0.6


def _plant_ece(d: vb.Data) -> None:
    d.scores9["scores"]["test"]["ece"] = 0.05


def _plant_extended_eal(d: vb.Data) -> None:
    d.extended9["results"]["extended"]["families"]["low"]["eal"] = 400.0


def _plant_solver_year(d: vb.Data) -> None:
    d.extended9["annual_totals_low"]["solver"][1] = 101.0


PLANTS = [
    (vb.f6_loss_without_wet_run, _plant_dry_building_with_loss),
    (vb.f6_loss_without_any_storm, _plant_dry_building_with_loss),
    (vb.f6_event_loss_dry_wall, _plant_wall_dry),
    (vb.f6_event_loss_dry_wall, _plant_clamp_no_basement),
    (vb.f6_loss_at_t_without_depth, _plant_loss_at_t),
    (vb.f6_substation_dry, _plant_sub_dry_loss),
    (vb.f6_substation_dry, _plant_sub_depth_used),
    (vb.f6_ratio_bounds, _plant_ratio_above_one),
    (vb.f6_loss_is_ratio_times_value, _plant_loss_off),
    (vb.f6_ratio_monotone_in_depth, _plant_ratio_falls),
    (vb.f6_rarity_order, _plant_rarity),
    (vb.f6_event_sums, _plant_event_sum),
    (vb.f6_building_eal, _plant_building_eal),
    (vb.f6_building_eal, _plant_runs),
    (vb.f6_year_table, _plant_eal),
    (vb.f6_year_table, _plant_mass),
    (vb.f6_exceedance, _plant_exceedance),
    (vb.f6_one_in_t, _plant_one_in_t),
    (vb.f7_avoided_nonnegative, _plant_negative_avoided),
    (vb.f7_avoided_nonnegative, _plant_negative_year),
    (vb.f7_avoided_bounds, _plant_avoided_above_baseline),
    (vb.f7_avoided_bounds, _plant_eal_measure),
    (vb.f7_break_even, _plant_break_even),
    (vb.f7_break_even, _plant_fm8_break_even),
    (vb.f7_sums, _plant_portfolio),
    (vb.f7_sums, _plant_f7_baseline_year),
    (vb.f7_monotone_in_height, _plant_height),
    (vb.f7_monotone_in_height, _plant_hold),
    (vb.f8_trigger_levels, _plant_trigger),
    (vb.f8_payouts, _plant_payout_below_trigger),
    (vb.f8_storm_panel, _plant_panel),
    (vb.f8_day_scores, _plant_day_paid),
    (vb.f8_day_scores, _plant_vote),
    (vb.f8_day_scores, _plant_label),
    (vb.f9_scores_from_counts, _plant_csi),
    (vb.f9_scores_from_counts, _plant_ece),
    (vb.f9_extended_year_table, _plant_extended_eal),
    (vb.f9_extended_year_table, _plant_solver_year),
]


@pytest.mark.parametrize(
    ("check", "plant"), PLANTS, ids=[f"{c.__name__}-{p.__name__[7:]}" for c, p in PLANTS]
)
def test_planted_defect_is_flagged(check, plant) -> None:
    d = copy.deepcopy(toy())
    plant(d)
    r = check(d)
    assert r.n_flagged >= 1


def test_every_invariant_has_a_fault_test() -> None:
    planted = {c.__name__ for c, _ in PLANTS}
    assert planted == {c.__name__ for c in INVARIANTS}


def test_tiny_negative_avoided_is_rounding_not_a_flag() -> None:
    d = toy()
    _set(d.fm8, "B2", "avoided_FM8_H0.3_zero", -4.5e-15)
    r = vb.f7_avoided_nonnegative(d)
    assert r.n_flagged == 0 and r.numbers["negative_within_rounding"] == 1


def test_event_checks_not_checked_without_event_table() -> None:
    d = toy()
    d.events = None
    for check in (vb.f6_event_loss_dry_wall, vb.f6_loss_without_any_storm):
        r = check(d)
        assert not r.checked and "not found or not read" in r.note
    # the others still run on the published files alone
    assert vb.f6_ratio_bounds(d).n_flagged == 0 and vb.f6_ratio_bounds(d).note


def test_f9_predictions_not_checked() -> None:
    r = vb.f9_scores_from_predictions()
    assert not r.checked and "not published" in r.note


def test_payout_structure() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0, 9.0])
    assert np.allclose(vb.payout(x, 1.0, 3.0, 100.0), [0.0, 10.0, 55.0, 100.0, 100.0])
    assert vb.payout(x, 1.0, 1.0, 100.0).tolist() == [0.0, 100.0, 100.0, 100.0, 100.0]


def test_levels_and_annuity() -> None:
    losses = np.array([1400.0, 100.0, 0.0])
    mass = np.array([0.001, 0.009, 0.99])
    assert vb.tools_level(losses, mass, 100) == 100.0
    assert vb.var_lower(losses, mass, 0.999) == 100.0
    assert math.isclose(vb.annuity(0.07, 30), 12.409041183505861, rel_tol=1e-12)
    assert math.isclose(
        vb.average_precision(np.array([3.0, 2.0, 1.0]), np.array([1, 0, 1]) == 1), (1 + 2 / 3) / 2
    )


def test_fill_screen_counts_buildings_below_the_floor() -> None:
    r = vb.f7_fill_zero_at_high_end(toy())
    assert r.kind == "screen" and r.n_flagged == 1
    assert r.flagged["item"].tolist() == ["B2"]
    assert r.numbers["flagged_with_every_loss_below_the_floor"] == 1


def test_top_losses() -> None:
    d = toy()
    top = vb.top_losses(d)
    assert top.n_flagged == 1 and top.flagged["item"].tolist() == ["B1"]


def test_version_2_drops_robust_z() -> None:
    # V12 decision 6 (2026-12-13): no robust z screen for Brooklyn; the version is recorded
    assert vb.CHECK_VERSION == 2
    assert not hasattr(vb, "robust_z_wet")
    assert "robust_z_wet" not in {r.id for r in vb.run_checks(toy())}
    assert vb.EVENT_LOSSES.is_relative_to(vb.SITE_DATA)


def test_lone_wet() -> None:
    d = toy()
    assert vb.lone_wet(d).n_flagged == 0  # B1 and B2 wet, 10 m apart
    _set(d.buildings, "B2", "runs_read", 0)
    r = vb.lone_wet(d)
    assert r.flagged["item"].tolist() == ["B1"]


def test_record_from_toy(tmp_path) -> None:
    results = vb.run_checks(toy())
    rec = vb.build_record(results, tmp_path, None, tmp_path / "x.csv")
    doc = rec.document()
    assert doc["id"] == "v-brooklyn" and doc["stage"] == "B3"
    assert all(c["passed"] is not False for c in doc["checks"])
