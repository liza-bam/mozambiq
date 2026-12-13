# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""Stage W: METAR parsing, thunderstorm separation, standardisation, fits, NIST reader (offline)."""

from __future__ import annotations

import datetime as dt
import zipfile
from pathlib import Path

import numpy as np
import pyarrow as pa
import pytest

from crc_lab.wind import fit, ghcnh, metar, nist, separate
from crc_lab.wind.box import FOCUS, Box

UTC = dt.UTC


def test_peak_wind_minute_only_and_hour_minute() -> None:
    report = dt.datetime(2015, 1, 4, 10, 53)
    peak = metar.peak_wind("METAR KDFW 041053Z 34024G31KT RMK AO2 PK WND 35031/1051 SLP251", report)
    assert peak == metar.Peak(dt.datetime(2015, 1, 4, 10, 51), 350, 31)
    late = metar.peak_wind(
        "METAR KX 041005Z 00000KT RMK AO2 PK WND 20045/58", dt.datetime(2015, 1, 4, 10, 5)
    )
    assert late is not None and late.time == dt.datetime(2015, 1, 4, 9, 58)
    big = metar.peak_wind("SPECI KX RMK PK WND 330102/2231", dt.datetime(2015, 1, 4, 22, 39))
    assert big is not None and big.speed_kt == 102
    assert metar.peak_wind("METAR KX 041053Z RMK AO2 SLP251", report) is None
    assert metar.peak_wind("METAR PK WND 35031/1051 KX 041053Z 00000KT", report) is None


def test_thunder_marks() -> None:
    text = "METAR KABI 222253Z 19007KT 6SM -RA BR RMK AO2 TSB22E50RAB34 PRESRR TS EAST MOV E"
    report = dt.datetime(2009, 5, 22, 22, 53)
    assert not metar.thunder_in_body(text)  # "TS EAST" is in the remarks only
    assert metar.thunder_times(text, report) == [
        dt.datetime(2009, 5, 22, 22, 22),
        dt.datetime(2009, 5, 22, 22, 50),
    ]
    assert metar.thunder_in_body("METAR KABI 222239Z 28024G36KT 1 1/2SM +TSRA BR FEW008 RMK AO2")
    assert metar.thunder_in_body("METAR KABI 222239Z 28024KT 10SM VCTS FEW008 RMK AO2")
    assert not metar.thunder_in_body("METAR KABI 222239Z 28024KT 10SM RA FEW008 RMK AO2 TSNO")
    assert metar.thunder_in_codes("MW1:TS:95 MW2:SHRA:80")
    assert metar.thunder_in_codes("AU1:VCTS")
    assert not metar.thunder_in_codes("MW1:RA:61 AU1:BR:1")
    assert not metar.thunder_in_codes(None)


def _table(rows: list[dict]) -> pa.Table:
    full = []
    for r in rows:
        full.append({name: r.get(name) for name in ghcnh.SCHEMA.names})
    return pa.Table.from_pylist(full, schema=ghcnh.SCHEMA)


def _complete_year(year: int, wind: float = 5.0) -> list[dict]:
    """One automated routine report a day, so the year is complete."""
    start = dt.datetime(year, 1, 1, 12, 53, tzinfo=UTC)
    return [
        {
            "station": "USW00099999",
            "time": start + dt.timedelta(days=d),
            "report_type": "FM15",
            "wind_speed_ms": wind,
            "automated": "AO2",
        }
        for d in range(365)
    ]


def test_separation_classes_dedup_and_corroboration() -> None:
    t0 = dt.datetime(2015, 6, 1, 20, 53, tzinfo=UTC)
    rows = _complete_year(2015)
    rows += [
        # a thunderstorm 70 min after a 45-kt peak: thunderstorm peak (1.5 h window)
        {
            "station": "USW00099999",
            "time": t0,
            "report_type": "FM15",
            "wind_speed_ms": 15.0,
            "automated": "AO2",
            "rem": "METAR KX 012053Z 27030G45KT 10SM RMK AO2 PK WND 27045/2040",
        },
        {
            "station": "USW00099999",
            "time": t0 + dt.timedelta(minutes=10),
            "report_type": "FM16",
            "wind_speed_ms": 12.0,
            "rem": "SPECI KX 012103Z 27025KT 10SM RMK AO2 PK WND 27045/2040",  # repeated
        },
        {
            "station": "USW00099999",
            "time": t0 + dt.timedelta(minutes=60),
            "report_type": "FM16",
            "wind_speed_ms": 8.0,
            "rem": "SPECI KX 012153Z 27015KT 3SM +TSRA RMK AO2",
        },
        # a calm-hour 75-kt peak: not corroborated, dropped
        {
            "station": "USW00099999",
            "time": t0 + dt.timedelta(days=30),
            "report_type": "FM15",
            "wind_speed_ms": 3.0,
            "automated": "AO2",
            "rem": "METAR KX 012053Z 16005KT 10SM CLR RMK AO2 PK WND 33075/2011",
        },
        # a dry 40-kt peak far from any thunder: non-thunderstorm
        {
            "station": "USW00099999",
            "time": t0 + dt.timedelta(days=60),
            "report_type": "FM15",
            "wind_speed_ms": 14.0,
            "automated": "AO2",
            "rem": "METAR KX 012053Z 36028G40KT 10SM CLR RMK AO2 PK WND 36040/2033",
        },
    ]
    peaks = separate.extract(_table(rows))
    assert [(p["speed_kt"], p["class"]) for p in peaks.peaks] == [(45, "T"), (40, "NT")]
    assert len(peaks.dropped_uncorroborated) == 1
    assert peaks.peaks[0]["gust_3s_ms"] == pytest.approx(45 * metar.KNOT_MS * 1.03)
    am = separate.annual_maxima(peaks)
    assert len(am) == 1 and am[0]["year"] == 2015
    assert am[0]["T_ms"] == pytest.approx(45 * metar.KNOT_MS * 1.03)
    assert am[0]["NT_ms"] == pytest.approx(40 * metar.KNOT_MS * 1.03)
    assert not am[0]["T_censored"]


def test_incomplete_year_and_custom_factor() -> None:
    rows = _complete_year(2016)[:200] + [
        {
            "station": "USW00099999",
            "time": dt.datetime(2016, 3, 1, 12, 53, tzinfo=UTC),
            "report_type": "FM15",
            "wind_speed_ms": 15.0,
            "rem": "METAR KX RMK AO2 PK WND 18040/1230",
        }
    ]
    peaks = separate.extract(_table(rows), factor=lambda _: 1.0)
    assert peaks.years[2016]["complete"] is False
    assert separate.annual_maxima(peaks) == []
    assert peaks.peaks[0]["gust_3s_ms"] == pytest.approx(40 * metar.KNOT_MS)


def test_decluster_keeps_the_largest_of_each_run() -> None:
    base = dt.datetime(2020, 5, 1)
    peaks = [
        {"time": base, "speed_kt": 40},
        {"time": base + dt.timedelta(hours=6), "speed_kt": 52},
        {"time": base + dt.timedelta(hours=17), "speed_kt": 45},  # 11 h after the last: same run
        {"time": base + dt.timedelta(days=2), "speed_kt": 30},
    ]
    kept = separate.decluster(peaks, dt.timedelta(days=0.5))
    assert [p["speed_kt"] for p in kept] == [52, 30]
    assert len(separate.decluster(peaks, dt.timedelta(days=4))) == 1


def test_station_list_selection() -> None:
    lines = [
        "USW00013962  32.4106  -99.6819  544.7 TX ABILENE RGNL AP                        72266 US",
        "USC00410013  32.4318  -99.6326  549.2 TX ABILENE 6ESE                                 US",
        "USW00012345  29.0000  -95.0000   10.0 TX FAR AWAY                                     US",
        "USW00054321  34.8000  -97.0000  300.0 OK NEAR NORTH                                   US",
    ]
    found = ghcnh.parse_station_list(lines)
    assert [s.id for s in found] == ["USW00013962", "USW00054321"]
    assert found[0].distance_km == 0.0 and found[0].name == "ABILENE RGNL AP"
    assert 30 < found[1].distance_km < 36


def test_compact_keeps_rows_and_remarks_that_matter() -> None:
    raw = pa.table(
        {
            "STATION": ["X", "X"],
            "DATE": ["2015-01-04T10:53:00", "2015-01-04T11:53:00"],
            "LATITUDE": [32.0, 32.0],
            "LONGITUDE": [-97.0, -97.0],
            "ELEVATION": [100.0, 100.0],
            "wind_speed": [3.0, 12.0],
            "wind_gust": [None, 16.0],
            "REM": [
                "METAR KX 041053Z 05006KT RMK AO2 SLP1",
                "METAR KX 041153Z G31KT RMK AO2 PK WND 35031/1151",
            ],
            "REM_Report_Type": ["FM15", "FM15"],
            "pres_wx_MW1": [None, "TS:95"],
        }
    )
    out = ghcnh.compact(raw)
    assert out.schema == ghcnh.SCHEMA
    assert out["rem"].to_pylist() == [None, raw["REM"][1].as_py()]
    assert out["automated"].to_pylist() == ["AO2", "AO2"]
    assert out["pres_wx"].to_pylist() == [None, "MW1:TS:95"]
    assert out["time"][0].as_py() == dt.datetime(2015, 1, 4, 10, 53, tzinfo=UTC)


def test_box_distance_and_area() -> None:
    assert FOCUS.contains(33.0, -98.0) and not FOCUS.contains(31.9, -98.0)
    assert FOCUS.distance_km(33.0, -98.0) == 0.0
    assert FOCUS.distance_km(31.0, -98.0) == pytest.approx(111.2, rel=0.01)
    one = Box(0.0, 1.0, 0.0, 1.0).area_km2()
    assert one == pytest.approx(12364, rel=0.01)


def test_gev_and_gumbel_fits_through_crc_framework() -> None:
    rng = np.random.default_rng(3)
    sample = 25.0 + 3.0 * rng.gumbel(size=40)
    fits = fit.fit_both(sample)
    for family in ("gev", "gumbel"):
        levels = fits[family]["levels"]
        assert levels["rp2"] < levels["rp50"] < levels["rp100"]
    gumbel = fits["gumbel"]
    expected = gumbel["location"] - gumbel["scale"] * np.log(-np.log(1 - 1 / 50))
    assert gumbel["levels"]["rp50"] == pytest.approx(expected, rel=1e-6)
    gev = fits["gev"]
    assert gev["xi"] == pytest.approx(-gev["shape_crc"])


def test_idw_takes_the_nearest_stations() -> None:
    stations = [
        {"station": "a", "latitude": 33.0, "longitude": -98.0, "v": 40.0},
        {"station": "b", "latitude": 33.0, "longitude": -97.0, "v": 50.0},
        {"station": "c", "latitude": 30.0, "longitude": -90.0, "v": 99.0},
        {"station": "d", "latitude": 33.1, "longitude": -98.0, "v": None},
    ]
    got = fit.idw(33.0, -98.0, stations, "v", k=2)
    assert got["stations"] == ["a", "b"]
    assert 40.0 <= got["value"] < 40.1  # 1 km floor on distance, a dominates


def _xlsx(path: Path) -> None:
    strings = [
        "Station Description: TEST AP",
        "Changed to ASOS: 01-May-1996",
        "Changed to Sonic: 29-Jan-2009",
        "Anemometer Height Change Dates: ",
        "Anemometer Heights (ft):",
    ]
    sst = "".join(f"<si><t>{s}</t></si>" for s in strings)
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rows = [
        '<row r="1"><c r="A1" t="s"><v>0</v></c></row>',
        '<row r="2"><c r="A2" t="s"><v>1</v></c></row>',
        '<row r="3"><c r="A3" t="s"><v>2</v></c></row>',
        '<row r="4"><c r="A4" t="s"><v>3</v></c><c r="B4"><v>12967</v></c><c r="C4"><v>35186</v></c></row>',
        '<row r="5"><c r="A5" t="s"><v>4</v></c><c r="B5"><v>20</v></c><c r="C5"><v>32.8</v></c></row>',
        # 2005-06-01 12:00, 50 kt, 61 mph, thunderstorm and its annual maximum
        '<row r="9"><c r="A9"><v>38504.5</v></c><c r="B9"><v>50</v></c><c r="C9"><v>61</v></c>'
        '<c r="D9"><v>270</v></c><c r="E9"><v>0</v></c><c r="F9"><v>0</v></c><c r="G9"><v>1</v></c>'
        '<c r="H9"><v>1</v></c><c r="I9"><v>1</v></c><c r="J9"><v>0</v></c><c r="K9"><v>0</v></c>'
        '<c r="L9"><v>1</v></c><c r="M9"><v>1</v></c></row>',
    ]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>{sst}</sst>")
        z.writestr(
            "xl/worksheets/sheet1.xml",
            f"<worksheet {ns}><sheetData>{''.join(rows)}</sheetData></worksheet>",
        )


def test_nist_reader(tmp_path: Path) -> None:
    path = tmp_path / "station_matrix_000000.xlsx"
    _xlsx(path)
    station = nist.read_xlsx(path, "000000")
    assert station.date("Changed to Sonic") == dt.date(2009, 1, 29)
    assert station.height_m(dt.date(1990, 1, 1)) == pytest.approx(20 * 0.3048)
    assert station.height_m(dt.date(2005, 1, 1)) == pytest.approx(32.8 * 0.3048)
    assert station.annual_maxima("T") == {2005: pytest.approx(61 * nist.MPH_MS)}
    assert station.rows[0]["time"] == dt.datetime(2005, 6, 1, 12, 0)
    assert station.annual_maxima("NT") == {}


def test_parse_extent_and_centred_box() -> None:
    from crc_lab.wind.box import FOCUS, TEXAS, parse_extent

    assert parse_extent("focus") == FOCUS and parse_extent("texas") == TEXAS
    assert parse_extent("30,31,-100,-99").north == 31.0
    with pytest.raises(ValueError):
        parse_extent("31,30,-100,-99")
    c = FOCUS.centred(30.0, -98.0)
    assert c.north - c.south == pytest.approx(2.5) and c.east - c.west == pytest.approx(5.0)
    assert c.contains(30.0, -98.0) and TEXAS.contains(31.0, -99.0)


def test_site_layer_payloads() -> None:
    from crc_lab.wind import site_layer

    layer = {
        "built_at": "x",
        "years": [2006, 2025],
        "resolution": 5,
        "cells": [
            {"cell": "b", "MG": 2, "EG": 0, "MG_max": 30.0, "MG_per_year": 0.1, "EG_per_year": 0.0},
            {"cell": "a", "MG": 0, "EG": 4, "MG_max": None, "MG_per_year": 0.0, "EG_per_year": 0.2},
        ],
    }
    cells = site_layer.cells_payload(layer)
    assert cells["cells"] == ["a", "b"]
    assert cells["sources"]["EG"]["values"] == [0.2, 0.0]
    assert cells["extra"]["values"] == [None, 30.0]
    assert "unobserved" in cells["notes"] and "occurrence only" in cells["notes"]
    fit = {"n": 20, "xi": -0.1, "levels": {f"rp{t}": float(t) for t in (2, 5, 10, 20, 50, 100)}}
    summary = {
        "qualifying": ["S1"],
        "regional_pooled_T": {"gev": fit, "gumbel": fit},
        "stations": [
            {
                "id": "S1",
                "name": "ONE AP",
                "latitude": 33.0,
                "longitude": -98.0,
                "fits_T": {"gev": fit, "gumbel": fit},
            },
            {"id": "S2", "name": "TWO AP", "latitude": 33.0, "longitude": -98.0},
        ],
    }
    geo = site_layer.stations_payload(summary)
    assert len(geo["features"]) == 1
    props = geo["features"][0]["properties"]
    assert (
        props["label"] == "One Ap"
        and props["gev_rp50"] == 50.0
        and props["regional_gev_rp50"] == 50.0
    )
    assert props["curve"]["return_periods"][-1] == 50


def test_lmoment_ratios_and_heterogeneity() -> None:
    import numpy as np

    from crc_lab.wind import lmoments as lm

    mean, lcv, t3, t4 = lm.ratios([1.0, 2.0, 3.0, 4.0, 5.0])
    assert mean == 3.0 and lcv == pytest.approx(1.0 / 3.0) and t3 == pytest.approx(0.0, abs=1e-12)
    # the kappa with h = 0 is the GEV; k = 0 is the Gumbel: L-skewness 0.1699, L-kurtosis 0.1504
    _, _, g3, g4 = lm.kappa_lmoments(1e-12, 1e-12)
    assert g3 == pytest.approx(0.1699, abs=1e-3) and g4 == pytest.approx(0.1504, abs=1e-3)
    k, h = lm.fit_kappa(g3, g4)
    assert abs(k) < 1e-3 and abs(h) < 1e-3
    rng = np.random.default_rng(1)
    same = [25 + 3 * rng.gumbel(size=25) for _ in range(8)]
    mixed = [25 + s * rng.gumbel(size=25) for s in (0.5, 1, 2, 4, 6, 8, 10, 12)]
    assert lm.heterogeneity(same, nsim=200)["H1"] < 2 < lm.heterogeneity(mixed, nsim=200)["H1"]
    assert len(lm.discordancy(same)) == 8


def test_regions_merge_small_divisions_into_a_neighbour() -> None:
    import geopandas as gpd
    import numpy as np
    from shapely.geometry import box as rect

    from crc_lab.wind import regions

    divisions = gpd.GeoDataFrame(
        {
            "division": ["A", "B", "C"],
            "label": ["XX-01 A", "XX-02 B", "XX-03 C"],
            "ST_ABBRV": ["XX"] * 3,
        },
        geometry=[rect(-100, 32, -99, 33), rect(-99, 32, -98, 33), rect(-97, 32, -96, 33)],
        crs=4326,
    )
    rng = np.random.default_rng(2)
    stations, samples = [], {}
    for i, (lon, n) in enumerate([(-99.5, 3), (-98.5, 1), (-96.5, 3)]):
        for j in range(n):
            sid = f"S{i}{j}"
            stations.append(
                {
                    "station": sid,
                    "latitude": 32.5,
                    "longitude": lon + 0.01 * j,
                    "T_gev_rp50": 30.0 + j,
                    "T_gev_rp100": 31.0 + j,
                }
            )
            samples[sid] = list(25 + 3 * rng.gumbel(size=20))
    plants = [{"asset_id": "p1", "latitude": 32.5, "longitude": -97.5}]  # outside every division
    out = regions.build(stations, samples, plants, divisions, nsim=50)
    assert len(out["regions"]) == 2
    assert (
        out["station_region"]["S10"] == out["station_region"]["S00"]
    )  # B (1 station) joined its neighbour A
    assert out["merges"][0]["neighbours"] == "touching"
    assert all(r["station_years"] >= 60 and len(r["stations"]) >= 3 for r in out["regions"])
    region = next(r for r in out["regions"] if r["id"] == out["plant_region"]["p1"])
    assert (
        region["curve_T"]["gev"]["levels"]["rp50"] > 0
        and region["station_spread"]["gev_rp50"]["min"] == 30.0
    )
    # main curve: index flood [D] 2026-12-13; the plant's index is the region's, the mean of the pool
    pooled = [v for sid in region["stations"] for v in samples[sid]]
    index = region["index_flood"]["index_ms"]
    assert index == pytest.approx(sum(pooled) / len(pooled))
    for family in ("gev", "gumbel"):
        growth = region["index_flood"]["growth_T"][family]["levels"]
        assert region["curve_T"][family]["levels"]["rp50"] == pytest.approx(growth["rp50"] * index)
    # raw pooling stays as the sensitivity
    assert region["raw_pooled_T"]["gev"]["n"] == len(pooled)
    fields = regions.plant_fields({"asset_id": "p1"}, out)
    assert fields["R_gev_rp50"] == region["curve_T"]["gev"]["levels"]["rp50"]
    assert fields["R_raw_gev_rp50"] == region["raw_pooled_T"]["gev"]["levels"]["rp50"]
    assert not any("mean annual maximum" in f for r in out["regions"] for f in r["flags"])
    samples["S00"] = [
        v * 1.5 for v in samples["S00"]
    ]  # a station 50% above its neighbours is flagged
    flagged = regions.build(stations, samples, plants, divisions, nsim=50)
    assert any(
        f.startswith("S00: mean annual maximum") for r in flagged["regions"] for f in r["flags"]
    )


def test_default_exclusion_drops_altus_and_stays_overridable() -> None:
    from crc_lab.wind import build

    assert "USW00013902" in build.DEFAULT_EXCLUDE
    assert "[D] 2026-12-13" in build.DEFAULT_EXCLUDE["USW00013902"]
    both = build.exclusions(["USW00099999"])
    assert set(both) == {"USW00013902", "USW00099999"}
    assert build.exclusions([], use_default=False) == {}
    assert set(build.exclusions(["USW00013902"], use_default=False)) == {"USW00013902"}
