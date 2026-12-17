"""M6: satellite inventory, extents and the FLEXTH wrapper, on synthetic inputs (offline)."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from flood_lab.mozambique import extents as xt
from flood_lab.mozambique import flexth as fx
from flood_lab.mozambique import satellite as sat


# ---------------------------------------------------------------------------- events
def test_events_carry_sourced_or_inferred_peaks() -> None:
    assert sorted(sat.EVENTS) == ["2000", "2013", "2026"]
    for e in sat.EVENTS.values():
        assert e.peak_first <= e.peak_last
        assert e.window_start <= e.peak_first and e.peak_last <= e.window_end
        assert e.peak_tag in ("S", "I") and e.peak_source


def test_days_from_peak_uses_the_middle_of_the_peak_window() -> None:
    e = sat.EVENTS["2026"]  # 15 to 16 Jan: reference 16 Jan 00:00 UTC
    assert sat.reference_peak(e) == datetime(2026, 1, 16, tzinfo=UTC)
    assert sat.days_from_peak(e, datetime(2026, 1, 18, 12, tzinfo=UTC)) == pytest.approx(2.5)
    assert sat.days_from_peak(e, datetime(2026, 1, 14, tzinfo=UTC)) == pytest.approx(-2.0)
    one = sat.EVENTS["2013"]  # one day: reference at noon
    assert sat.reference_peak(one).hour == 12


def test_parse_time_accepts_the_forms_met() -> None:
    assert sat.parse_time("2026-01-16T16:22:00") == datetime(2026, 1, 16, 16, 22, tzinfo=UTC)
    assert sat.parse_time("2013-01-23T07:45:45.179542Z").minute == 45
    assert sat.parse_time("2000-03-01T07:36:01Z").tzinfo is not None


# ---------------------------------------------------------------------------- inventory
def _feature(i: str, t: str, box: tuple[float, float, float, float], cloud: float | None) -> dict:
    w, s, e, n = box
    ring = [[w, s], [e, s], [e, n], [w, n], [w, s]]
    props = {"datetime": t, "platform": "landsat-7"}
    if cloud is not None:
        props["eo:cloud_cover"] = cloud
    return {"id": i, "properties": props, "geometry": {"type": "Polygon", "coordinates": [ring]}}


def test_stac_rows_and_domain_share() -> None:
    import shapely

    domain = shapely.box(0.0, 0.0, 1.0, 1.0)
    feats = [
        _feature("a", "2013-01-23T07:45:21Z", (0.0, 0.0, 0.5, 1.0), 14.0),
        _feature("b", "2013-01-23T07:45:45Z", (0.5, 0.0, 2.0, 1.0), 46.0),
        _feature("c", "2013-02-08T07:45:45Z", (5.0, 5.0, 6.0, 6.0), 5.0),
    ]
    rows = sat.stac_rows(feats, event="2013", source="Landsat C2 L2", sensor="ETM+",
                         access="open", domain=domain)  # fmt: skip
    assert [r.product for r in rows] == ["a", "b"]  # c misses the domain
    assert rows[0].domain_share == pytest.approx(0.5, abs=0.01)
    assert rows[0].cloud == 14.0


def test_stac_rows_date_a_composite_at_its_start() -> None:
    import shapely

    domain = shapely.box(0.0, 0.0, 1.0, 1.0)
    feat = _feature("m", "2013-01-17T00:00:00Z", (0.0, 0.0, 1.0, 1.0), None)
    feat["properties"]["datetime"] = None
    feat["properties"]["start_datetime"] = "2013-01-17T00:00:00Z"
    feat["properties"]["end_datetime"] = "2013-01-24T23:59:59Z"
    rows = sat.stac_rows([feat], event="2013", source="M", sensor="MODIS", access="open",
                         domain=domain)  # fmt: skip
    assert rows[0].time.day == 17
    assert rows[0].note == "composite of 2013-01-17 to 2013-01-24"


def test_passes_group_scenes_within_minutes() -> None:
    import shapely

    domain = shapely.box(0.0, 0.0, 1.0, 1.0)
    feats = [
        _feature("a", "2013-01-23T07:45:21Z", (0.0, 0.0, 0.5, 1.0), 10.0),
        _feature("b", "2013-01-23T07:45:45Z", (0.5, 0.0, 1.0, 1.0), 30.0),
        _feature("c", "2013-02-08T07:45:45Z", (0.0, 0.0, 1.0, 1.0), 5.0),
    ]
    rows = sat.stac_rows(feats, event="2013", source="L", sensor="ETM+", access="open",
                         domain=domain)  # fmt: skip
    passes = sat.passes(rows, minutes=5)
    assert len(passes) == 2
    first = passes[0]
    assert first.product == "a + b"
    assert first.domain_share == pytest.approx(1.0, abs=0.01)
    assert first.cloud == pytest.approx(20.0)  # mean of the scenes, not area-weighted


def test_cmr_rows_read_polygons_and_boxes() -> None:
    import shapely

    domain = shapely.box(0.0, 0.0, 1.0, 1.0)
    entries = [
        {"title": "g1", "time_start": "2026-01-17T03:42:32.000Z",
         "polygons": [["0 0 1 0 1 0.5 0 0.5 0 0"]]},  # lat lon pairs
        {"title": "g2", "time_start": "2026-01-20T15:59:30.000Z", "boxes": ["0 0 1 1"]},
    ]  # fmt: skip
    rows = sat.cmr_rows(entries, event="2026", source="NISAR", sensor="L-SAR",
                        access="needs an account: NASA Earthdata Login", domain=domain)  # fmt: skip
    assert [r.product for r in rows] == ["g1", "g2"]
    assert rows[0].domain_share == pytest.approx(0.5, abs=0.01)
    assert rows[1].domain_share == pytest.approx(1.0, abs=0.01)


# ---------------------------------------------------------------------------- extents
def test_landsat_qa_bits() -> None:
    qa = np.array([0b1, 0b10, 0b1000, 0b10000, 0b1000000, 0b10000000, 0b100], dtype=np.uint16)
    bad = xt.qa_invalid(qa, cirrus=False)
    assert bad.tolist() == [True, True, True, True, False, False, False]
    assert xt.qa_invalid(qa, cirrus=True).tolist()[-1] is True


def test_landsat_water_by_mndwi() -> None:
    # reflectance r = dn * 2.75e-5 - 0.2; water has green above swir
    def dn(r: float) -> int:
        return round((r + 0.2) / 2.75e-5)

    green = np.array([[dn(0.08), dn(0.05), 0, dn(0.05)]], dtype=np.uint16)
    swir = np.array([[dn(0.02), dn(0.20), 0, dn(0.04)]], dtype=np.uint16)
    qa = np.array([[0b1000000, 0b1000000, 0b1, 0b1000]], dtype=np.uint16)
    water, valid = xt.landsat_water(green, swir, qa, threshold=0.0, cirrus=False)
    assert valid.tolist() == [[True, True, False, False]]
    assert water.tolist() == [[True, False, False, False]]


def test_gfm_values() -> None:
    flood = np.array([[0, 1, 255, 1]], dtype=np.uint8)
    excl = np.array([[0, 0, 0, 1]], dtype=np.uint8)
    f, valid = xt.gfm_layers(flood, excl)
    assert valid.tolist() == [[True, True, False, False]]
    assert f.tolist() == [[False, True, False, False]]


def test_gsw_permanent_classes() -> None:
    t = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 255], dtype=np.uint8)
    assert np.nonzero(xt.gsw_permanent(t))[0].tolist() == [1, 2, 7]


def test_utm_grid_window_and_rasterize() -> None:
    import shapely

    g = xt.UtmGrid(west=500000.0, north=7300000.0, res=30.0, width=100, height=50)
    assert g.bounds == (500000.0, 7298500.0, 503000.0, 7300000.0)
    sub = g.window((500300.0, 7299000.0, 500600.0, 7299400.0))
    assert (sub.width, sub.height) == (10, 14)
    assert sub.west == 500300.0 and sub.north == 7299400.0
    m = xt.rasterize_utm(shapely.box(500000, 7299700, 500090, 7300000), g)
    assert m.sum() == 3 * 10


def test_outline_simplifies_and_drops_specks() -> None:
    import shapely

    m = np.zeros((40, 40), dtype=bool)
    m[5:30, 5:30] = True
    m[35, 35] = True  # one pixel, below the area floor
    g = xt.UtmGrid(west=0.0, north=1200.0, res=30.0, width=40, height=40)
    shape = xt.outline(m, g, tolerance_m=30.0, min_area_m2=2 * 900.0)
    assert shape.area == pytest.approx(25 * 25 * 900.0, rel=0.02)
    assert len(shapely.get_parts(shape)) == 1


def test_outline_on_majority_blocks() -> None:
    m = np.zeros((9, 9), dtype=bool)
    m[0:3, 0:3] = True  # a full block
    m[3, 3] = m[3, 4] = True  # 2 of 9 in the middle block: below the majority
    c = xt.coarsen(m, 3)
    assert c.tolist() == [[True, False, False], [False, False, False], [False, False, False]]
    g = xt.UtmGrid(west=0.0, north=270.0, res=30.0, width=9, height=9)
    shape = xt.outline(m, g, tolerance_m=10.0, min_area_m2=100.0, block=3)
    assert shape.area == pytest.approx(90.0 * 90.0)
    hole = np.ones((30, 30), dtype=bool)
    hole[10:12, 10:12] = False  # a 60 m hole, under the area floor
    s = xt.outline(hole, xt.UtmGrid(0.0, 900.0, 30.0, 30, 30), tolerance_m=1.0, min_area_m2=5000.0)
    assert s.area == pytest.approx(900.0 * 900.0)


def test_share_of_domain() -> None:
    dom = np.zeros((10, 10), dtype=bool)
    dom[:, :5] = True
    cov = np.zeros((10, 10), dtype=bool)
    cov[:5, :] = True
    assert xt.share(cov, dom) == pytest.approx(0.5)
    assert xt.share(cov, np.zeros_like(dom)) == 0.0


# ---------------------------------------------------------------------------- FLEXTH wrapper
SCRIPT = """
param_tiling      = False   # x
param_threshold_slope               =  0.1     # S_max
param_max_propagation_distance      = 10       # D_max
param_WD_star                       = 10       # WD*
input_dir  = Path(r'E:\\...\\...\\input' )
output_dir = Path(r'E:\\...\\...\\output' )
"""


def test_flexth_script_paths_rewritten_once(tmp_path) -> None:
    out = fx.prepare(SCRIPT, tmp_path / "in", tmp_path / "out")
    assert f"input_dir  = Path(r'{tmp_path / 'in'}')" in out
    assert f"output_dir = Path(r'{tmp_path / 'out'}')" in out
    assert "E:\\" not in out
    with pytest.raises(ValueError):
        fx.prepare(SCRIPT.replace("input_dir", "in_dir"), tmp_path, tmp_path)


def test_flexth_parameters_read_from_the_script() -> None:
    p = fx.parameters(SCRIPT)
    assert p == {
        "param_tiling": False,
        "param_threshold_slope": 0.1,
        "param_max_propagation_distance": 10,
        "param_WD_star": 10,
    }


def test_flexth_depth_in_metres() -> None:
    wd = np.array([[0, 10, 250, 9999]], dtype=np.uint16)
    d = fx.depth_m(wd)
    assert np.isnan(d[0, 0]) and np.isnan(d[0, 3])
    assert d[0, 1] == pytest.approx(0.1) and d[0, 2] == pytest.approx(2.5)


def test_depth_summary() -> None:
    d = np.array([[np.nan, 0.5, 1.0, 2.0, 4.0]], dtype=np.float32)
    s = fx.summary(d, np.array([[True, True, True, True, False]]))
    assert s["pixels"] == 3 and s["median_m"] == pytest.approx(1.0)
    assert s["max_m"] == pytest.approx(2.0)
