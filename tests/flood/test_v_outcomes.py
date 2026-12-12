"""B4 outcomes analysis: the pure parts on small hand-built inputs, each with a planted case."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from flood_lab.checks import v_outcomes as vo


def test_sandy_window_inclusive():
    days = pd.Series(["2012-10-27", "2012-10-28", "2012-11-10", "2012-11-11", "2021-09-01"])
    assert vo.in_window(days, vo.SANDY).tolist() == [False, True, True, False, False]


def test_place_claims_paths():
    geoids = pd.Series(["A20", "B10", "C??", None], dtype="string")
    out = vo.place_claims(geoids, {"A20", "Z20"}, {"B10": "Z20", "A20": "A20"})
    assert out["bg2020"].tolist()[:3] == ["A20", "Z20", pd.NA] or out["bg2020"].iloc[2] is pd.NA
    assert out["bg2020"].iloc[0] == "A20"
    assert out["bg2020"].iloc[1] == "Z20"
    assert pd.isna(out["bg2020"].iloc[2])
    assert out["how"].tolist() == ["2020", "2010 to 2020", "not placed", "no geoid"]


def test_per_group_count_and_sum():
    keys = pd.Series(["a", "b", "a", None])
    assert vo.per_group(keys).to_dict() == {"a": 2, "b": 1}
    sums = vo.per_group(keys, pd.Series([1.0, np.nan, 2.5, 100.0]))
    assert sums.to_dict() == {"a": 3.5, "b": 0.0}


def test_spearman_planted():
    a = np.array([1, 2, 3, 4, 5.0])
    assert vo.spearman(a, a**3) == pytest.approx(1.0)
    assert vo.spearman(a, -a) == pytest.approx(-1.0)
    assert vo.spearman(a, np.ones(5)) is None
    assert vo.spearman(a[:2], a[:2]) is None


def test_top_mask_excludes_zero_and_keeps_ties():
    v = np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 5.0])
    assert vo.top_mask(v, 0.2).tolist() == [False] * 8 + [True, True]
    # all zero: no unit in the top
    assert not vo.top_mask(np.zeros(10), 0.2).any()
    # ties at the cut are all in
    assert vo.top_mask(np.array([1, 2, 3, 3, 3.0]), 0.2).sum() == 3


def test_hit_miss_table():
    model = np.array([10, 9, 0, 0, 0, 0, 0, 0, 0, 0.0])
    obs = np.array([3, 0, 1, 0, 0, 0, 0, 0, 0, 0.0])
    h = vo.hit_miss(model, obs, 0.2)
    assert (h["hit"], h["false_alarm"], h["miss"], h["quiet"]) == (1, 1, 1, 7)
    assert h["share_top_with_obs"] == pytest.approx(0.5)
    assert h["share_rest_with_obs"] == pytest.approx(1 / 8)
    assert h["lift"] == pytest.approx(4.0)
    assert h["recall"] == pytest.approx(0.5)
    assert h["obs_share_in_top"] == pytest.approx(0.75)
    assert vo.categories(model, obs, 0.2)[:3].tolist() == ["hit", "false alarm", "miss"]


def test_compare_aligns_on_index_missing_as_zero():
    model = pd.Series({"a": 3.0, "b": 2.0, "c": 1.0})
    obs = pd.Series({"a": 5.0, "c": 1.0, "d": 0.0})
    c = vo.compare(model, obs)
    assert c["hit_miss"]["units"] == 4
    assert c["observed_total"] == 6.0
    assert c["spearman"] == pytest.approx(vo.spearman([3, 2, 1, 0], [5, 0, 1, 0]))


def test_rho_difference_planted():
    rng = np.random.default_rng(1)
    obs = rng.random(200)
    good = obs + 0.01 * rng.random(200)
    bad = rng.random(200)
    d = vo.rho_difference(good, bad, obs, n=200)
    assert d["difference"] > 0.5
    assert d["low"] > 0
    same = vo.rho_difference(good, good, obs, n=50)
    assert same["difference"] == 0 and same["low"] == 0 and same["high"] == 0


def _requests():
    return pd.DataFrame(
        {
            "unique_key": ["1", "2", "3", "4", "5"],
            "created_date": [
                "2023-09-29T10:00:00",
                "2023-09-29T10:03:00",
                "2023-09-29T10:00:00",
                "2023-09-29T13:00:00",
                "2023-09-29T10:01:00",
            ],
            "kind": ["sewer backup"] * 4 + ["street flooding"],
            "scheme": ["current", "legacy", "current", "legacy", "legacy"],
            "incident_address": ["1 MAIN ST", "1 MAIN ST", "9 ELM ST", "9 ELM ST", "1 MAIN ST"],
        }
    )


def test_twin_keys_planted():
    t = _requests()
    x = pd.Series([0.0, 5.0, 1000.0, 1000.0, 0.0])
    y = pd.Series([0.0, 0.0, 0.0, 0.0, 0.0])
    # 1-2: same kind, same address, 3 min -> twin; 3-4: 3 h apart -> not; 5: other kind -> not
    assert vo.twin_keys(t, x, y) == {"2"}


def test_points_in_groups_and_geom():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import box

    groups = gpd.GeoDataFrame(
        {"GEOID": ["L", "R"]}, geometry=[box(0, 0, 1, 1), box(1, 0, 2, 1)], crs="EPSG:4326"
    )
    got = vo.points_in_groups(np.array([0.5, 1.5, 5.0]), np.array([0.5, 0.5, 0.5]), groups)
    assert got.tolist() == ["L", "R", None]
    # a 2010 polygon spanning both: carried to the group of its representative point
    old = gpd.GeoDataFrame({"GEOID": ["O"]}, geometry=[box(1.2, 0.2, 1.8, 0.8)], crs="EPSG:4326")
    assert vo.map_2010_to_2020(old, groups) == {"O": "R"}


def test_points_in_geom():
    gpd = pytest.importorskip("geopandas")
    from shapely.geometry import box

    zone = gpd.GeoSeries([box(-74.0, 40.6, -73.9, 40.7)], crs="EPSG:4326").to_crs(vo.UTM).iloc[0]
    inside = vo.points_in_geom(np.array([-73.95, -73.5]), np.array([40.65, 40.65]), zone)
    assert inside.tolist() == [True, False]
