"""B2a plausibility checks: one fault test per invariant, a clean case, one test per screen."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from flood_lab.checks import v_plausibility as vp

#: Hazus Table 6-2 RES3A in 2026 USD by the 4Q26/4Q22 index ratio: inside the check's bound
RES3A_2026 = 134.57 * 1207.05 / 1143.96
META = {
    "release": "test-release",
    "commit": "abc",
    "frequency_sets": {
        "baseline": [
            {"scenario": "anchor", "aep": 0.5, "tag": "P", "source": "x"},
            {"scenario": "limited-current", "aep": 0.2, "tag": "S", "source": "x"},
            {"scenario": "moderate-current", "aep": 0.1, "tag": "S", "source": "x"},
            {"scenario": "extreme-2080", "aep": 0.01, "tag": "P", "source": "x"},
        ],
        "atlas14": [
            {"scenario": "anchor", "aep": 0.5, "tag": "P", "source": "x"},
            {"scenario": "limited-current", "aep": 0.14, "tag": "S", "source": "x"},
            {"scenario": "moderate-current", "aep": 0.055, "tag": "S", "source": "x"},
            {"scenario": "extreme-2080", "aep": 0.01, "tag": "P", "source": "x"},
        ],
    },
    "measures": {"fill": {"annuity_factor": 10.0}},
}
# Hand sums of the integration rule (trapezoid over AEP from the anchor, plus the tail) for
# storm ratios low (0.1, 0.2, 0.3) and high (0.2, 0.3, 0.4):
# baseline low  0.3*0.05 + 0.1*0.15 + 0.09*0.25 + 0.01*0.3 = 0.0555
# baseline high 0.3*0.10 + 0.1*0.25 + 0.09*0.35 + 0.01*0.4 = 0.0905
# atlas14 low   0.36*0.05 + 0.085*0.15 + 0.045*0.25 + 0.01*0.3 = 0.045
# atlas14 high  0.36*0.10 + 0.085*0.25 + 0.045*0.35 + 0.01*0.4 = 0.077
WET_EAL = {"low": 0.0555, "high": 0.0905, "low_atlas14": 0.045, "high_atlas14": 0.077}


def clean(n: int = 6, wet: int = 3, nta: str = "BK01", lat0: float = 40.70) -> pd.DataFrame:
    rows = []
    for i in range(n):
        w = i < wet
        value = RES3A_2026 * 1000.0
        r: dict[str, object] = {
            "bin": str(3000000 + i),
            "lat": lat0 + i * 0.0002,  # about 22 m apart
            "lon": -73.95,
            "nta2020": nta,
            "occupancy": "RES3A",
            "occupancy_group": "residential",
            "basement": "Y",
            "ffh_m": 0.5,
            "curve_id": "105",
            "floor_area_sqft": 1000.0,
            "value_usd": value,
            "value_why": "",
            "rain_class_carried": False,
            "rain_eal_why": "",
            "coast_area": 1,
            "coast_zone": "AE",
            "coast_eal_ratio": 0.001,
            "coast_eal_ratio_high": 0.002,
            "coast_ratio_10": 0.0,
            "coast_ratio_100": 0.05,
            "coast_ratio_500": 0.1,
            "coast_why": "",
            "tier": "screening",
            "detailed_eal_usd": np.nan,
            "detailed_why": "",
        }
        classes = (1, 1, 2, 2) if w else (0, 0, 0, 0)
        lows = (0.1, 0.2, 0.2, 0.3) if w else (0, 0, 0, 0)
        highs = (0.2, 0.3, 0.3, 0.4) if w else (0, 0, 0, 0)
        for s, c, lo, hi in zip(vp.STORMS, classes, lows, highs, strict=True):
            r[f"rain_{s}_class"] = c
            r[f"rain_{s}_ratio_low"] = float(lo)
            r[f"rain_{s}_ratio_high"] = float(hi)
            r[f"rain_{s}_why"] = ""
        for k, v in WET_EAL.items():
            r[f"rain_eal_ratio_{k}"] = v if w else 0.0
        r["rain_eal_ratio_high_class2_3ft"] = 0.1 if w else 0.0
        rows.append(r)
    df = pd.DataFrame(rows)
    twins = [f"rain_{s}_{e}_usd" for s in vp.STORMS for e in ("low", "high")]
    twins += [c.replace("rain_eal_ratio_", "rain_eal_") + "_usd" for c in vp.EAL_COLS]
    twins += ["coast_eal_usd", "coast_eal_high_usd", "coast_10_usd", "coast_100_usd"]
    twins += ["coast_500_usd"]
    df = df.assign(**{c: 0.0 for c in twins})
    for usd, ratio in vp.usd_pairs(df):
        df[usd] = df[ratio] * df["value_usd"]
    return df


def by_id(results: list[vp.Result]) -> dict[str, vp.Result]:
    return {r.id: r for r in results}


def flagged_bins(result: vp.Result) -> set[str]:
    return set(result.flagged["bin"])


# --- clean case and the integration rule ---------------------------------------------------------


def test_clean_frame_flags_no_invariant() -> None:
    results = vp.run_checks(clean(), META)
    for r in results:
        if r.kind == "invariant" and r.checked:
            assert r.n_flagged == 0, (r.id, r.flagged.head().to_dict("records"))
            if r.id not in ("value_without_occupancy", "figure_without_reason"):
                assert r.n_examined > 0, r.id  # both examine only rows that lack something


def test_rules_the_table_cannot_answer_are_not_checked() -> None:
    results = by_id(vp.run_checks(clean(), META))
    for name in ("coast_loss_above_water", "damage_below_curve_start", "annual_at_most_peak"):
        assert results[name].checked is False and results[name].note.startswith("not checked")


def test_expected_annual_matches_hand_sum() -> None:
    aeps = np.array([0.5, 0.2, 0.1, 0.01])
    got = vp.expected_annual(aeps, np.array([[0.0, 0.1, 0.2, 0.3], [0.0, 0.2, 0.3, 0.4]]))
    assert got == pytest.approx([0.0555, 0.0905], abs=1e-15)


def test_eal_uses_carried_classes_and_ratio_order_reports_the_fall() -> None:
    df = clean(2, wet=1)
    # classes 2, 1, 2: the release carries class 2 forward (D-20); limited's ratio counts twice
    df.loc[0, [f"rain_{s}_class" for s in vp.USED]] = [2, 1, 2]
    df.loc[0, [f"rain_{s}_ratio_low" for s in vp.USED]] = [0.3, 0.1, 0.3]
    df.loc[0, [f"rain_{s}_ratio_high" for s in vp.USED]] = [0.4, 0.2, 0.4]
    df.loc[0, "rain_class_carried"] = True
    aeps = np.array([0.5, 0.2, 0.1, 0.01])
    df.loc[0, "rain_eal_ratio_low"] = 0.3 * 0.15 + 0.1 * 0.3 + 0.09 * 0.3 + 0.01 * 0.3
    df.loc[0, "rain_eal_ratio_high"] = float(
        vp.expected_annual(aeps, np.array([[0, 0.4, 0.4, 0.4]]))[0]
    )
    aeps14 = np.array([0.5, 0.14, 0.055, 0.01])
    df.loc[0, "rain_eal_ratio_low_atlas14"] = float(
        vp.expected_annual(aeps14, np.array([[0, 0.3, 0.3, 0.3]]))[0]
    )
    df.loc[0, "rain_eal_ratio_high_atlas14"] = float(
        vp.expected_annual(aeps14, np.array([[0, 0.4, 0.4, 0.4]]))[0]
    )
    assert vp.eal_recomputation(df, META).n_flagged == 0
    assert vp.class_order(df).n_flagged == 0
    order = vp.ratio_order(df)
    assert order.n_flagged == 1
    assert set(order.flagged["reason"]) <= {
        "ratio_low falls with severity where the mapped class falls",
        "ratio_high falls with severity where the mapped class falls",
    }


# --- 5.1 fault tests -----------------------------------------------------------------------------


def test_fault_rain_loss_without_rain() -> None:
    df = clean()
    df.loc[4, "rain_eal_ratio_low"] = 0.01
    r = vp.rain_loss_without_rain(df)
    assert r.n_flagged == 1 and flagged_bins(r) == {df.loc[4, "bin"]}


def test_fault_rain_dollars_without_rain() -> None:
    df = clean()
    df.loc[5, "rain_eal_high_usd"] = 12.0
    assert vp.rain_loss_without_rain(df).n_flagged == 1


def test_fault_coast_loss_outside_area() -> None:
    df = clean()
    df.loc[1, "coast_area"] = 0
    r = vp.coast_loss_outside_area(df)
    assert flagged_bins(r) == {df.loc[1, "bin"]}


def test_fault_coast_loss_without_damage() -> None:
    df = clean()
    df.loc[2, ["coast_ratio_10", "coast_ratio_100", "coast_ratio_500"]] = 0.0
    r = vp.coast_loss_without_damage(df)
    assert flagged_bins(r) == {df.loc[2, "bin"]}


@pytest.mark.parametrize("group", ["unknown", ""])
def test_fault_value_without_occupancy(group: str) -> None:
    df = clean()
    df.loc[0, "occupancy_group"] = group
    r = vp.value_without_occupancy(df)
    assert r.n_flagged == 1 and r.n_examined == 1


def test_fault_figure_without_reason() -> None:
    df = clean()
    df.loc[0, "rain_eal_ratio_low"] = np.nan  # no figure, empty rain_eal_why
    df.loc[1, "coast_eal_ratio"] = np.nan  # inside the coastal area, empty coast_why
    df.loc[2, "value_usd"] = np.nan  # empty value_why
    r = vp.figure_without_reason(df)
    assert flagged_bins(r) == set(df.loc[[0, 1, 2], "bin"])


def test_figure_with_a_reason_or_outside_scope_is_not_flagged() -> None:
    df = clean()
    df.loc[0, "rain_eal_ratio_low"] = np.nan
    df.loc[0, "rain_eal_why"] = "occupancy not known"
    df.loc[1, ["coast_area", "coast_eal_ratio"]] = [0, np.nan]
    assert vp.figure_without_reason(df).n_flagged == 0


# --- 5.2 fault tests -----------------------------------------------------------------------------


def test_fault_ratio_above_one() -> None:
    df = clean()
    df.loc[0, "rain_extreme_2080_ratio_high"] = 1.2
    r = vp.ratio_bounds(df)
    assert r.n_flagged == 1 and "rain_extreme_2080_ratio_high" in r.numbers["flagged_by_column"]


def test_fault_ratio_below_zero() -> None:
    df = clean()
    df["measure_fill_avoided_eal_ratio_low"] = [0.0, 0.0, -1e-18, 0.0, 0.0, 0.0]
    assert vp.ratio_bounds(df).n_flagged == 1


def test_fault_high_below_low() -> None:
    df = clean()
    df.loc[1, "rain_eal_ratio_high"] = 0.05  # low is 0.0555
    df.loc[2, "coast_eal_high_usd"] = df.loc[2, "coast_eal_usd"] / 2
    r = vp.high_at_least_low(df)
    assert flagged_bins(r) == set(df.loc[[1, 2], "bin"])


def test_high_equal_to_low_within_tolerance_is_not_flagged() -> None:
    df = clean()
    df.loc[1, "rain_eal_ratio_high"] = df.loc[1, "rain_eal_ratio_low"] * (1 - 1e-12)
    assert vp.high_at_least_low(df).n_flagged == 0


def test_fault_class_falls_without_carry_flag() -> None:
    df = clean()
    df.loc[0, "rain_moderate_current_class"] = 0
    df.loc[3, "rain_class_carried"] = True  # flag without a fall
    r = vp.class_order(df)
    assert flagged_bins(r) == set(df.loc[[0, 3], "bin"])
    assert r.numbers["raw_class_order_broken"] == 1


def test_fault_ratio_falls_where_class_does_not() -> None:
    df = clean()
    df.loc[0, "rain_moderate_current_ratio_low"] = 0.05  # limited 0.1, class 1 at both
    r = vp.ratio_order(df)
    assert r.n_flagged == 1
    assert r.numbers["low_where_class_does_not_fall"] == 1


def test_fault_eal_does_not_match_integration() -> None:
    df = clean()
    df.loc[1, "rain_eal_ratio_high_atlas14"] += 0.001
    r = vp.eal_recomputation(df, META)
    assert flagged_bins(r) == {df.loc[1, "bin"]}
    assert r.numbers["largest_abs_difference"]["rain_eal_ratio_high_atlas14"] == pytest.approx(
        0.001
    )


def test_fault_eal_missing_on_one_side() -> None:
    df = clean()
    df.loc[0, "rain_limited_current_ratio_low"] = np.nan  # recomputation NaN, table has a figure
    assert vp.eal_recomputation(df, META).n_flagged == 1


def test_fault_dollars_do_not_match_ratio() -> None:
    df = clean()
    df.loc[0, "rain_eal_high_usd"] *= 1.01
    df.loc[1, "value_usd"] = np.nan  # dollars stay while the value is gone
    r = vp.dollars_match_ratio(df, META)
    assert flagged_bins(r) == set(df.loc[[0, 1], "bin"])


def test_fault_break_even_not_avoided_times_annuity() -> None:
    df = clean()
    df["measure_fill_avoided_eal_ratio_low"] = 0.01
    df["measure_fill_avoided_eal_usd"] = 0.01 * df["value_usd"]
    df["measure_fill_break_even_usd"] = df["measure_fill_avoided_eal_usd"] * 10.0
    assert vp.dollars_match_ratio(df, META).n_flagged == 0
    df.loc[3, "measure_fill_break_even_usd"] *= 2
    assert flagged_bins(vp.dollars_match_ratio(df, META)) == {df.loc[3, "bin"]}


def test_fault_negative_amount() -> None:
    df = clean()
    df["measure_dfp3ft_break_even_usd"] = [0.0, -9.7e-11, 5.0, np.nan, 0.0, 0.0]
    df.loc[4, "coast_eal_usd"] = -1.0
    r = vp.negative_amounts(df)
    assert flagged_bins(r) == set(df.loc[[1, 4], "bin"])
    assert r.numbers["most_negative"] == -1.0


def test_fault_value_per_sqft_outside_unit_cost() -> None:
    df = clean()
    df.loc[0, "value_usd"] *= 2
    df.loc[1, "occupancy"] = "RES2"  # no Table 6-2 figure
    r = vp.value_per_sqft(df)
    assert flagged_bins(r) == set(df.loc[[0, 1], "bin"])
    assert r.numbers["distribution_by_occupancy"]["RES3A"]["n"] == 5


def test_res1_bound_is_the_whole_table_6_3_range() -> None:
    low, high = vp.unit_cost_bounds()["RES1"]
    assert low < 111.49 * 1207.05 / 1143.96 < high
    assert low < 274.34 * 1207.05 / 1143.96 < high


# --- 5.3 screens ---------------------------------------------------------------------------------


def test_screen_top_rain_cost_lists_the_planted_spike() -> None:
    df = pd.concat([clean(600, wet=300, lat0=40.60 + k * 0.5) for k in range(2)], ignore_index=True)
    df["bin"] = [str(i) for i in range(len(df))]
    df.loc[17, "rain_eal_high_usd"] = 1e9
    r = vp.top_rain_cost(df)
    assert r.n_flagged == 2  # ceil(0.1% of 1,200)
    assert "17" in flagged_bins(r)


def test_screen_nta_outlier_lists_the_planted_building() -> None:
    df = clean(40, wet=40)
    rng = np.random.default_rng(0)
    df["rain_eal_high_usd"] = rng.uniform(900, 1100, len(df))
    df.loc[7, "rain_eal_high_usd"] = 50_000.0
    r = vp.nta_outliers(df, "rain_eal_high_usd")
    assert flagged_bins(r) == {df.loc[7, "bin"]}


def test_screen_nta_with_zero_mad_is_counted_not_screened() -> None:
    df = clean(10, wet=0)
    df.loc[0, "rain_eal_high_usd"] = 5.0
    r = vp.nta_outliers(df, "rain_eal_high_usd")
    assert r.n_flagged == 0 and r.numbers["not_screened_mad_zero_off_median"] == 1


def test_screen_lone_wet_building() -> None:
    near = clean(4, wet=2)  # wet buildings with a wet neighbour: not lone
    lone = clean(3, wet=0, lat0=40.80)
    lone.loc[1, "rain_extreme_2080_class"] = 1  # dry neighbours 22 m away on both sides
    alone = clean(1, wet=1, lat0=40.90)  # no building within 50 m: counted, not listed
    df = pd.concat([near, lone, alone], ignore_index=True)
    df["bin"] = [str(i) for i in range(len(df))]
    r = vp.lone_wet(df)
    assert flagged_bins(r) == {"5"}
    assert r.numbers["wet_without_any_building_within_r"] == 1


def test_screen_coast_far_above_rain() -> None:
    df = clean()
    df.loc[0, "coast_eal_usd"] = 11 * df.loc[0, "rain_eal_high_usd"]
    r = vp.coast_far_above_rain(df)
    assert df.loc[0, "bin"] in flagged_bins(r)
    assert df.loc[1, "bin"] not in flagged_bins(r)


# --- end to end ----------------------------------------------------------------------------------


def test_main_writes_record_csv_and_summary(tmp_path) -> None:
    release = tmp_path / "release"
    release.mkdir()
    df = clean()
    df.loc[0, "rain_extreme_2080_ratio_high"] = 1.2
    df.to_parquet(release / vp.TABLE)
    (release / vp.META).write_text(json.dumps(META))
    out, records = tmp_path / "out", tmp_path / "records"
    assert vp.main(["--release", str(release), "--out", str(out), "--records", str(records)]) == 0
    doc = json.loads((records / f"{vp.RECORD_ID}.json").read_text())
    checks = {c["name"]: c for c in doc["checks"]}
    assert checks["ratio_bounds"]["passed"] is False and checks["ratio_bounds"]["value"] >= 1
    assert checks["top_rain_cost"]["passed"] is None
    assert doc["passed"] is False
    assert {i["path"] for i in doc["inputs"]} == {
        "test-release/" + vp.TABLE,
        "test-release/" + vp.META,
    }
    flagged = pd.read_csv(out / vp.CSV_NAME, dtype={"bin": str})
    assert "ratio_bounds" in set(flagged["check"])
    assert "ratio_bounds" in (out / vp.MD_NAME).read_text()
    from flood_lab.gallery import condition_faults, record_faults

    assert record_faults(doc, "x") == [] and condition_faults(doc, "x") == []
