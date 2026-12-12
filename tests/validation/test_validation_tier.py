"""Validation tier (plan-validation-tier.md §3, §4): every check flags a planted defect and
leaves a clean input alone. Offline, on tiny constructed inputs."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from data_source_check.core.records import CheckRecord, RecordError
from data_source_check.validation_tier import checks as c
from data_source_check.validation_tier import record

GRID = c.Grid("T", left=0.0, top=10.0, dx=0.1, dy=0.1)
PERIODS = (10, 100, 500)


def stack(h: int = 5, w: int = 5) -> np.ndarray:
    """Depths rising with the return period, smooth in space; NaN (dry) on the first row."""
    base = np.linspace(0.5, 1.5, h * w).reshape(h, w)
    out = np.stack([base, base + 0.2, base + 0.4]).astype(float)
    out[:, 0, :] = np.nan
    return out


# ---------------------------------------------------------------------------- JRC
def test_monotone_publisher_flags_a_falling_pixel() -> None:
    clean = stack()
    assert c.jrc_monotone_publisher(clean, PERIODS, GRID).flagged == 0
    bad = clean.copy()
    bad[2, 3, 3] = 0.1  # 500-year depth below the 100-year one
    bad[1, 2, 2] = np.nan  # a missing depth between two depths counts as 0 m
    r = c.jrc_monotone_publisher(bad, PERIODS, GRID)
    assert r.flagged == 2 and r.examined == 20
    assert {(i["row"], i["column"]) for i in r.flagged_items} == {(3, 3), (2, 2)}


def test_monotone_delivered_flags_a_falling_curve_only_within_a_row() -> None:
    # two rows; the step from row 0's last knot to row 1's first falls but is not a curve
    values, lengths = np.array([0.5, 1.0, 2.0, 0.3, 0.4]), np.array([3, 2])
    assert c.jrc_monotone_delivered(values, lengths).flagged == 0
    r = c.jrc_monotone_delivered(np.array([0.5, 1.0, 0.9, 0.3, 0.4]), lengths, ["a", "b"])
    assert r.flagged == 1 and r.flagged_items[0]["support_id"] == "a"


def test_ceiling_flags_a_50_m_pixel_and_says_if_delivered() -> None:
    clean = stack()
    assert c.jrc_ceiling(clean, PERIODS, GRID).flagged == 0
    bad = clean.copy()
    bad[:, 2, 2] = [48.0, 49.0, 50.0]
    delivered = np.ones(bad.shape[1:], bool)
    r = c.jrc_ceiling(bad, PERIODS, GRID, delivered)
    assert r.flagged == 1 and r.tag == "P"
    assert r.flagged_items[0]["size"] == 50.0 and r.flagged_items[0]["delivered_by_crc_sdk"]
    assert r.flagged_items[0]["lat"] == pytest.approx(9.75)


def test_spike_flags_an_isolated_deep_pixel_not_the_border() -> None:
    clean = stack(6, 6)
    assert c.jrc_spike(clean, PERIODS, GRID).flagged == 0
    bad = clean.copy()
    bad[1, 3, 3] = 9.0  # far above every neighbour at 100 years
    bad[0, 5, 5] = 30.0  # on the border: not examined
    r = c.jrc_spike(bad, PERIODS, GRID)
    assert r.flagged == 1
    item = r.flagged_items[0]
    assert (item["row"], item["column"], item["return_period"]) == (3, 3, 100)
    assert item["depth_m"] == 9.0 and item["neighbours_max_m"] < 2.0


def test_spike_counts_a_dry_neighbour_as_zero() -> None:
    lone = np.full((1, 3, 3), np.nan)
    lone[0, 1, 1] = 3.5
    assert c.jrc_spike(lone, (100,), GRID).flagged == 1
    lone[0, 1, 1] = 2.5
    assert c.jrc_spike(lone, (100,), GRID).flagged == 0


def test_merge_adds_counts_over_tiles() -> None:
    a = c.jrc_ceiling(np.full((1, 3, 3), 20.0), (100,), GRID)
    b = c.jrc_ceiling(np.full((1, 2, 2), 1.0), (100,), GRID)
    m = c.merge([a, b])
    assert (m.examined, m.flagged, m.numbers["deepest_m"]) == (13, 9, 20.0)


def test_fema_overlap_carries_numbers_without_a_pass_mark() -> None:
    r = c.fema_overlap("x", [["Share of the A zone that GloFAS floods", "35.5%"]], "a record")
    assert r.kind == "comparison" and record.outcome(r) == "reported"
    assert r.numbers["Share of the A zone that GloFAS floods"] == "35.5%"


# ---------------------------------------------------------------------------- NEX
CELLS = c.Cells(["2014-01-01", "2014-01-02", "2014-01-03"], [30.0, 30.25], [-100.0, -99.75])


def nex_arrays() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    tmax = np.full((3, 2, 2), 20.0)
    tmin = np.full((3, 2, 2), 10.0)
    pr = np.full((3, 2, 2), 5.0)
    return tmax, tmin, pr


def test_tmax_below_tmin_is_flagged() -> None:
    tmax, tmin, _ = nex_arrays()
    assert c.nex_tmax_ge_tmin(tmax, tmin, CELLS).flagged == 0
    tmax[1, 0, 1] = 9.0
    r = c.nex_tmax_ge_tmin(tmax, tmin, CELLS)
    assert r.flagged == 1 and r.flagged_items[0]["date"] == "2014-01-02"
    assert (r.flagged_items[0]["lat"], r.flagged_items[0]["lon"]) == (30.0, -99.75)


def test_negative_rain_is_flagged() -> None:
    _, _, pr = nex_arrays()
    assert c.nex_pr_nonnegative(pr, CELLS).flagged == 0
    pr[2, 1, 1] = -0.01
    assert c.nex_pr_nonnegative(pr, CELLS).flagged == 1


def test_range_flags_values_beyond_the_world_records() -> None:
    tmax, _, _ = nex_arrays()
    r = c.in_range("tasmax", tmax, c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", CELLS)
    assert r.flagged == 0 and r.tag == "S"
    tmax[0, 0, 0] = 60.0
    tmax[0, 1, 1] = -95.0
    r = c.in_range("tasmax", tmax, c.WMO_LOWEST_C, c.WMO_HIGHEST_C, "°C", CELLS)
    assert r.flagged == 2 and r.flagged_items[0]["value"] == -95.0  # 5.8 °C out beats 3.3


def test_rain_extreme_and_unit_conversion() -> None:
    _, _, pr = nex_arrays()
    assert c.nex_pr_extreme(pr, CELLS).flagged == 0
    pr[1, 1, 0] = 0.006 * 86400  # 0.006 kg m-2 s-1 is 518.4 mm/day
    r = c.nex_pr_extreme(pr, CELLS)
    assert r.flagged == 1 and r.flagged_items[0]["pr_mm_day"] == pytest.approx(518.4)


def test_tasmax_jump_flags_the_second_day() -> None:
    tmax, _, _ = nex_arrays()
    assert c.nex_tasmax_jump(tmax, CELLS).flagged == 0
    tmax[2, 0, 0] = -6.0  # 26 °C below the day before
    r = c.nex_tasmax_jump(tmax, CELLS)
    assert r.flagged == 1
    assert r.flagged_items[0]["date"] == "2014-01-03"
    assert r.flagged_items[0]["day_before_c"] == 20.0


def ensemble(values: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"model": [f"m{i}" for i in range(len(values))], "cell": "x",
                         "year": 2014, "value": values})  # fmt: skip


def test_ensemble_outlier_flags_one_far_model_and_needs_enough_models() -> None:
    clean = ensemble([50, 52, 49, 51, 53, 48, 50.5])
    assert c.nex_ensemble_outlier(clean).flagged == 0
    r = c.nex_ensemble_outlier(ensemble([50, 52, 49, 51, 53, 48, 300]))
    assert r.flagged == 1 and r.flagged_items[0]["model"] == "m6"
    few = c.nex_ensemble_outlier(ensemble([50, 300]))
    assert few.examined == 0 and few.numbers["too_few_models"] == 2


# ---------------------------------------------------------------------------- GHCNh
def reports(values: list[float], hours: list[float] | None = None,
            station: str = "S1") -> pd.DataFrame:  # fmt: skip
    hours = hours if hours is not None else list(range(len(values)))
    time = pd.Timestamp("2015-07-01", tz="UTC") + pd.to_timedelta(hours, unit="h")
    return pd.DataFrame({"station": station, "time": time, "value": values, "quality": ""})


def test_station_range_flags_an_impossible_temperature() -> None:
    f = reports([20.0, 21.0, 22.0])
    assert c.station_range(f, "temperature", -89.2, 56.7, "°C").flagged == 0
    f.loc[1, "value"] = 99.9
    r = c.station_range(f, "temperature", -89.2, 56.7, "°C")
    assert r.flagged == 1 and r.flagged_items[0]["value"] == 99.9


def test_station_step_flags_a_jump_but_not_across_a_gap() -> None:
    f = reports([20.0, 21.0, 22.0, 23.0])
    assert c.station_step(f, "temperature", 10.0, "°C").flagged == 0
    jump = reports([20.0, 35.0, 22.0, 40.0], hours=[0, 1, 2, 10])  # last one after an 8 h gap
    r = c.station_step(jump, "temperature", 10.0, "°C")
    assert r.flagged == 2 and r.examined == 2  # 20->35 and 35->22; 22->40 is not consecutive


def test_stuck_sensor_needs_24_hours_of_one_value() -> None:
    varied = reports([20.0 + (i % 3) for i in range(30)])
    assert c.station_stuck(varied).flagged == 0
    stuck = reports([20.0] * 25 + [21.0])  # hours 0..24 hold 20.0: a run of 24 h
    r = c.station_stuck(stuck)
    assert r.flagged == 1 and r.flagged_items[0]["span_h"] == 24.0
    broken = reports([20.0] * 25, hours=[*range(12), *range(16, 29)])  # a 5 h gap ends the run
    assert c.station_stuck(broken).flagged == 0


def annual(values: list[float]) -> pd.DataFrame:
    n = len(values)
    return pd.DataFrame({"station": [f"S{i}" for i in range(n)], "year": 2015,
                         "lat": [30.0 + 0.1 * i for i in range(n)], "lon": -97.0,
                         "value": values})  # fmt: skip


def test_neighbour_outlier_flags_a_station_far_above_its_neighbours() -> None:
    assert c.station_neighbour_outlier(annual([38.0, 38.5, 37.9, 38.2, 38.4])).flagged == 0
    r = c.station_neighbour_outlier(annual([38.0, 38.5, 37.9, 38.2, 55.0]))
    assert r.flagged == 1 and r.flagged_items[0]["station"] == "S4"
    far = annual([38.0, 38.5, 37.9, 38.2, 55.0])
    far.loc[4, "lat"] = 40.0  # more than 100 km from the others: too few neighbours
    r = c.station_neighbour_outlier(far)
    assert r.flagged == 0 and r.numbers["too_few_neighbours"] == 1


# ---------------------------------------------------------------------------- IBTrACS
def track(lats: list[float], lons: list[float], hours: list[float],
          agency: str = "USA") -> pd.DataFrame:  # fmt: skip
    time = pd.Timestamp("2005-08-28") + pd.to_timedelta(hours, unit="h")
    return pd.DataFrame({"sid": "S", "name": "X", "agency": agency, "time": time,
                         "lat": lats, "lon": lons})  # fmt: skip


def test_track_speed_flags_an_impossible_move() -> None:
    clean = track([25.0, 25.3, 25.6], [-89.0, -89.2, -89.4], [0, 3, 6])
    assert c.track_speed(clean).flagged == 0
    bad = track([25.0, 25.3, 30.0], [-89.0, -89.2, -89.4], [0, 3, 6])  # ~520 km in 3 h
    r = c.track_speed(bad)
    assert r.flagged == 1 and r.flagged_items[0]["speed_kmh"] > 150


def test_track_speed_works_across_the_dateline() -> None:
    f = track([10.0, 10.0], [179.9, -179.9], [0, 6])
    r = c.track_speed(f)
    assert r.flagged == 0 and r.examined == 1


def test_agency_spread_flags_positions_far_apart() -> None:
    usa = track([25.0, 25.3], [-89.0, -89.2], [0, 6])
    tokyo = track([25.1, 28.0], [-89.0, -89.2], [0, 6], agency="TOKYO")  # 300 km at hour 6
    r = c.agency_spread(pd.concat([usa, tokyo]))
    assert (r.examined, r.flagged) == (2, 1)
    assert set(r.flagged_items[0]["agencies"]) == {"USA", "TOKYO"}
    assert c.agency_spread(pd.concat([usa, usa.assign(agency="CMA")])).flagged == 0


def test_great_circle_distance_of_one_degree_of_latitude() -> None:
    assert c.great_circle_km(0.0, 0.0, 1.0, 0.0) == pytest.approx(111.195, abs=0.01)


# ---------------------------------------------------------------------------- records, report
def test_outcomes_follow_the_kind() -> None:
    inv = c.Result("i", "invariant", "consistency", "r", "0", examined=3, flagged=0)
    assert record.outcome(inv) == "confirmed"
    inv.flagged = 1
    assert record.outcome(inv) == "differs"
    assert record.outcome(c.Result("s", "screen", "extremes", "r", "1", "P", flagged=5)) == (
        "reported")  # fmt: skip
    skipped = c.not_checked("n", "screen", "validation", "r", "t", "P", "no data")
    assert record.outcome(skipped) == "not checked"


def test_reported_is_refused_outside_the_validation_tier() -> None:
    made = CheckRecord(source="s", check="c", tier="verification", category="extremes",
                       method="m", outcome="reported", run_at="2026-12-12T00:00:00Z",
                       versions={"x": "1"}, result={"n": 1})  # fmt: skip
    with pytest.raises(RecordError):
        made.validate()


def test_records_and_report_are_written_from_results(tmp_path: Path) -> None:
    tmax, tmin, _ = nex_arrays()
    tmax[1, 0, 1] = 9.0
    run = {
        "versions": {"crc-sdk": "1.2.0"}, "inputs": [{"role": "test", "url": "u"}],
        "checks": [c.nex_tmax_ge_tmin(tmax, tmin, CELLS),
                   c.not_checked("x", "screen", "uncertainty", "rule", "t", "P", "why not")],
    }  # fmt: skip
    path = record.write("nex-gddp-cmip6", run, "constructed", "2026-12-12T00:00:00Z", tmp_path)
    data = json.loads(path.read_text())
    assert data["tier"] == "validation" and data["tally"] == {"differs": 1, "not checked": 1}
    first = data["checks"][0]
    assert first["tier"] == "validation" and first["result"]["flagged"] == 1
    out = record.write_report(tmp_path, tmp_path / "report.md")
    text = out.read_text()
    assert "`tasmax-at-least-tasmin`" in text and "differs" in text and "why not" in text
