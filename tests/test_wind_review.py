# ruff: noqa: E501  (METAR texts read better on one line)
import datetime as dt

from crc_lab.wind import separate
from crc_lab.wind.box import haversine_km

T0 = dt.datetime(2009, 6, 10, 6, 54)
CLEAR = "METAR KXNA 100753Z 16005KT 10SM CLR 18/18 A2985 RMK AO2 PK WND 15098/0654"
STORM = "SPECI KAMA 282351Z 16034G99KT 1/8SM +TSRAGR OVC070CB 21/18 A2993 RMK AO2 PK WND 19099/2348"


def _peak(time, kt, text, cls="T"):
    return {"time": time, "speed_kt": kt, "class": cls, "metar": text}


def _stations(neighbour_kt):
    a = separate.StationPeaks("A", peaks=[_peak(T0, 98, CLEAR), _peak(T0, 60, STORM)])
    b = separate.StationPeaks("B", peaks=[_peak(T0 + dt.timedelta(hours=1), neighbour_kt, STORM)])
    return {"A": a, "B": b}, {"A": (36.0, -94.0), "B": (36.5, -94.5)}


def test_dry_unsupported_thunderstorm_peak_goes_to_review():
    stations, where = _stations(neighbour_kt=26)
    moved = separate.review(stations, where, haversine_km)
    assert [(m["station"], m["speed_kt"]) for m in moved] == [("A", 98)]
    assert [p["speed_kt"] for p in stations["A"].peaks] == [60]
    assert stations["A"].reviewed[0]["speed_kt"] == 98


def test_a_neighbour_peak_keeps_it_in_the_sample():
    stations, where = _stations(neighbour_kt=35)
    assert separate.review(stations, where, haversine_km) == []
    assert len(stations["A"].peaks) == 2


def test_non_thunderstorm_peaks_are_not_reviewed():
    stations, where = _stations(neighbour_kt=26)
    stations["A"].peaks[0]["class"] = "NT"
    assert separate.review(stations, where, haversine_km) == []


def test_blowing_dust_or_haze_counts_as_weather():
    dust = "METAR KLBB 152053Z 25045G58KT 1/2SM BLDU HZ CLR 27/M07 A2970 RMK AO2 PK WND 25058/2041"
    stations, where = _stations(neighbour_kt=26)
    stations["A"].peaks[0]["metar"] = dust
    assert separate.review(stations, where, haversine_km) == []


def test_thunder_or_rain_times_in_the_remarks_count_as_weather():
    lubbock = "METAR KLBB 220453Z 15020G24KT 9SM OVC026 19/17 A2982 RMK AO2 PK WND 16055/0355 TSE45RAB0355E20 SLP051 OCNL LTG"
    stations, where = _stations(neighbour_kt=26)
    stations["A"].peaks[0]["metar"] = lubbock
    assert separate.review(stations, where, haversine_km) == []


def test_remark_weather_times():
    from crc_lab.wind import metar

    assert metar.weather_in_remarks("METAR X RMK AO2 TSE45RAB0355E20")
    assert metar.weather_in_remarks("METAR X RMK AO2 PK WND 17052/0120 RAE39 SLP1")
    assert metar.weather_in_remarks("METAR X RMK AO2 SHRAB05")
    assert metar.weather_in_remarks("METAR X RMK AO2 TSRAB10")
    assert not metar.weather_in_remarks("METAR X RMK AO2 PK WND 27068/1428 WSHFT 1350 PRESFR")
    assert not metar.weather_in_remarks("METAR X RMK AO2 LTG DSNT ALQDS RAEMMB")
    assert not metar.weather_in_remarks("METAR X 10SM CLR TSB05")  # body only, no remarks
