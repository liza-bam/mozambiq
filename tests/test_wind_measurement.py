# ruff: noqa: E501  (METAR texts read better on one line)
import pandas as pd

from crc_lab.wind import measurement as m


def _table(rows):
    return pd.DataFrame(
        {
            "time": pd.to_datetime([r[0] for r in rows], utc=True),
            "report_type": [r[1] for r in rows],
            "rem": [r[2] for r in rows],
            "wind_speed_ms": [r[3] for r in rows],
            "wind_speed_qc": ["5"] * len(rows),
            "wind_gust_ms": [r[4] for r in rows],
            "wind_gust_qc": ["5"] * len(rows),
        }
    )


ROWS = [
    (
        "2009-06-10 07:53",
        "FM15",
        "MET108 METAR KXNA 100753Z 16005KT 10SM CLR 18/18 A2985 RMK AO2 PK WND 15098/0654 SLP091",
        2.6,
        None,
    ),
    (
        "2008-07-28 23:51",
        "FM16",
        "MET234 SPECI KAMA 282351Z 16034G99KT 1/8SM +TSRAGR OVC070CB 21/18 A2993 RMK AO2 PK WND 19099/2348 $",
        17.5,
        50.9,
    ),
]


def test_reports_read_wind_gust_and_peak_from_the_text():
    met = m.reports(_table(ROWS))
    assert met["sustained_kt"].tolist() == [5, 34]
    assert met["gust_kt"].isna().tolist() == [True, False] and met["gust_kt"].iloc[1] == 99
    assert met["peak_kt"].tolist() == [98, 99]
    assert met["sustained_gh_kt"].tolist() == [5, 34]


def test_high_peaks_note_weather_and_maintenance():
    peaks = m.high_peaks(m.reports(_table(ROWS)))
    clear, storm = peaks
    assert (clear["kt"], clear["weather"], clear["maintenance"]) == (98, False, False)
    assert clear["time"] == "2009-06-10T06:54"
    assert (storm["kt"], storm["weather"], storm["thunder"], storm["maintenance"]) == (
        99,
        True,
        True,
        True,
    )


def test_review_rule_needs_no_weather_and_no_neighbour():
    base = {"kept": True, "weather": False, "maintenance": True, "supporting": 0}
    assert m.suspect(base)
    assert not m.suspect(base | {"weather": True})
    assert not m.suspect(base | {"supporting": 2})
    assert not m.suspect(base | {"kept": False})
