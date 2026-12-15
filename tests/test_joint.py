import datetime as dt

import numpy as np
import pandas as pd

from crc_lab.joint import match, stow

DAY = dt.date(2023, 5, 10)


def _catalogue():
    # swath 0: three pixels at the station A (36.0, -100.0); swath 1: far away
    sw = pd.DataFrame(
        {
            "swath_id": ["mrms_aws-20230510-0", "mrms_aws-20230510-1"],
            "era": ["mrms_aws", "mrms_aws"],
            "day": [DAY, DAY],
            "max_mesh_mm": [60.0, 30.0],
        }
    )
    lat = np.array([36.0, 36.05, 36.1, 33.0])
    lon = np.array([-100.0, -100.0, -100.0, -97.0])
    mesh = np.array([25.0, 60.0, 40.0, 30.0], np.float32)
    return match.Catalogue(sw, np.array([0, 3, 4]), lat, lon, mesh)


def _stations():
    return pd.DataFrame(
        {
            "station": ["A", "B"],
            "latitude": [36.0, 30.0],
            "longitude": [-100.0, -95.0],
            "in_study_area": [True, True],
        }
    )


def test_swath_hits_and_station_days():
    hits = match.swath_hits(_catalogue(), _stations())
    assert list(hits["station"]) == ["A"]
    ev = match.station_days(hits)
    assert ev.loc[0, "mesh_mm"] == 60.0
    assert ev.loc[0, "distance_km"] == 0.0


def test_gust_states_follow_the_convective_day():
    ev = match.station_days(match.swath_hits(_catalogue(), _stations()))
    t_in = pd.Timestamp("2023-05-09 23:10", tz="UTC")  # inside 05-09 12 UTC .. 05-10 12 UTC
    t_out = pd.Timestamp("2023-05-10 13:00", tz="UTC")  # next convective day
    peaks = pd.DataFrame(
        {
            "station": ["A", "A", "A"],
            "time": [t_in, t_out, t_in],
            "speed_kt": [58, 70, 40],
            "direction_deg": [270.0, 270.0, 250.0],
            "class": ["T", "T", "NT"],
            "gust_3s_ms": [30.7, 37.0, 21.2],
        }
    )
    got = match.attach_gusts(ev, peaks, {"A": {2023}})
    assert got.loc[0, "gust_state"] == "peak"
    assert got.loc[0, "gust_ms"] == 30.7
    none = match.attach_gusts(ev, peaks.iloc[:0], {"A": {2023}})
    assert none.loc[0, "gust_state"] == "below_floor"
    unmeasured = match.attach_gusts(ev, peaks.iloc[:0], {})
    assert unmeasured.loc[0, "gust_state"] == "not_measured"


def test_timing_against_the_daytime_hour(tmp_path):
    ev = match.station_days(match.swath_hits(_catalogue(), _stations()))
    ev["gust_state"] = "peak"
    ev["gust_time"] = pd.Timestamp("2023-05-09 23:10", tz="UTC")
    folder = tmp_path / "days" / "2023"
    folder.mkdir(parents=True)
    # one pixel at the station; hour index 10 -> valid 23 UTC on 05-09
    np.savez(
        folder / "20230510.npz",
        rows=np.array([0], np.uint16),
        cols=np.array([0], np.uint16),
        tenths=np.array([600], np.uint16),
        hour_index=np.array([10], np.uint8),
        lat0=36.0,
        lon0=-100.0,
        dlat=-0.01,
        dlon=0.01,
    )
    got = match.attach_timing(ev, _stations(), tmp_path)
    assert got.loc[0, "timing"] == "coincident"
    assert got.loc[0, "gust_minus_mesh_hour_end_min"] == 10.0
    ev["gust_time"] = pd.Timestamp("2023-05-10 02:30", tz="UTC")
    assert match.attach_timing(ev, _stations(), tmp_path).loc[0, "timing"] == "apart"


def test_stow_cases_and_j4():
    ev = pd.DataFrame(
        {
            "station": ["A", "A", "B", "B"],
            "day": [DAY] * 4,
            "mesh_mm": [60.0, 30.0, 20.0, 58.0],
            "gust_state": ["peak", "peak", "below_floor", "not_measured"],
            "gust_ms": [31.0, 15.0, None, None],
        }
    )
    c = stow.cases(ev)
    assert c["hail_stow_events"] == 3
    assert c["hail_first"]["gust_at_or_above_vde_67mph"]["events"] == 1
    assert c["wind_first"]["leaves_hail_stow_at_30mph"]["events"] == 2
    assert c["wind_first"]["leaves_hail_stow_at_37_3mph"]["events"] == 1
    j = stow.j4_check(ev)
    assert j["mesh_55_65_events"] == 1 and j["gust_at_or_above_67mph"] == 1
    rows = {r["mesh_class"]: r for r in stow.table(ev)}
    assert rows["55-65"]["events"] == 1 and rows["all"]["events"] == 3


def test_thresholds_are_the_sourced_speeds():
    th = stow.THRESHOLDS
    assert th["vde_hail_stow"]["ms"] == 30.0  # 67 mph
    assert th["wind_trigger_low"]["ms"] == 13.4  # 30 mph
    assert stow.FLOOR_MS < th["wind_trigger_low"]["ms"]
