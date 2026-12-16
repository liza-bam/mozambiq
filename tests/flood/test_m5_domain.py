"""M5: domain, terrain correction, channel and structures, on synthetic inputs (offline)."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from flood_lab.mozambique import channel as ch
from flood_lab.mozambique import domain as dm
from flood_lab.mozambique import structures as st
from flood_lab.mozambique import terrain as tr


# ---------------------------------------------------------------------------- domain
def test_points_carry_sources() -> None:
    names = {p.name for p in dm.POINTS}
    assert {"Combomune", "Massingir Dam", "Chókwè", "Guijá", "Macarretane barrage"} <= names
    assert all(p.tag == "S" and p.source for p in dm.POINTS)
    assert "Xai-Xai" not in names


def test_snap_and_keep_between() -> None:
    lon = np.array([0.0, 0.1, 0.2, 0.3])
    lat = np.zeros(4)
    assert dm.snap(0.19, 0.01, lon, lat) == 2
    assert dm.keep_between([5, 6, 7, 8], 6, 8) == [6, 7, 8]
    with pytest.raises(ValueError):
        dm.keep_between([5, 6, 7, 8], 8, 6)


def test_segment_mask_cuts_at_right_angles() -> None:
    # a river along row 5, nodes every column; keep columns 3 to 6
    candidate = np.ones((11, 10), dtype=bool)
    nodes = np.array([[5, c] for c in range(10)])
    keep = np.array([3 <= c <= 6 for c in range(10)])
    m = dm.segment_mask(candidate, nodes, keep, (1.0, 1.0))
    assert m[:, 3:7].all()
    assert not m[:, :3].any() and not m[:, 7:].any()


def test_largest_part_and_area() -> None:
    import shapely

    m = np.zeros((10, 10), dtype=bool)
    m[1:6, 1:6] = True
    m[3, 3] = False  # a hole, filled
    m[8, 8] = True  # a speck, dropped
    big = dm.largest_part(m)
    assert big[3, 3] and not big[8, 8]
    # one degree square at the equator is about 12,364 km²
    area = dm.geodesic_km2(shapely.box(0, 0, 1, 1))
    assert area == pytest.approx(12308, rel=0.01)


# ---------------------------------------------------------------------------- terrain
def test_correction_lowers_trees_to_the_ground_within_canopy() -> None:
    dsm = np.full((40, 40), 10.0, dtype=np.float32)
    dsm[10:20, 10:20] += 8.0  # an 8 m surface excess over a stand
    tree = np.zeros_like(dsm)
    tree[10:20, 10:20] = 1.0
    canopy = np.zeros_like(dsm)
    canopy[10:20, 10:20] = 12.0
    built = np.zeros_like(dsm)
    out, masks = tr.correct_surface(
        dsm, tree, built, canopy, share_min=0.5, grow=1, search_px=20, built_max=10.0
    )
    assert np.allclose(out[12:18, 12:18], 10.0, atol=1e-4)
    assert np.allclose(out[:8], 10.0) and (out <= dsm + 1e-6).all()
    assert masks["lowered"][15, 15] and not masks["lowered"][0, 0]


def test_correction_never_lowers_more_than_canopy_height() -> None:
    dsm = np.full((30, 30), 10.0, dtype=np.float32)
    dsm[10:20, 10:20] = 20.0
    tree = np.zeros_like(dsm)
    tree[10:20, 10:20] = 1.0
    canopy = np.zeros_like(dsm)
    canopy[10:20, 10:20] = 3.0  # canopy says 3 m, the surface excess is 10 m
    out, _ = tr.correct_surface(
        dsm, tree, np.zeros_like(dsm), canopy, share_min=0.5, grow=0, search_px=20, built_max=10.0
    )
    assert np.allclose(out[12:18, 12:18], 17.0)
    no_canopy, _ = tr.correct_surface(
        dsm,
        tree,
        np.zeros_like(dsm),
        np.zeros_like(dsm),
        share_min=0.5,
        grow=0,
        search_px=20,
        built_max=10.0,
    )
    assert np.allclose(no_canopy, dsm)


def test_correction_built_bound_and_unreached() -> None:
    dsm = np.full((30, 30), 5.0, dtype=np.float32)
    dsm[5:25, 5:25] = 9.0
    built = np.zeros_like(dsm)
    built[5:25, 5:25] = 1.0
    out, masks = tr.correct_surface(
        dsm,
        np.zeros_like(dsm),
        built,
        np.zeros_like(dsm),
        share_min=0.5,
        grow=0,
        search_px=3,
        built_max=2.0,
    )
    assert out[6, 6] == pytest.approx(7.0)  # bounded by built_max
    assert masks["unreached"][15, 15] and out[15, 15] == 9.0  # beyond the search distance


def test_correction_keeps_traced_lines() -> None:
    dsm = np.full((20, 20), 5.0, dtype=np.float32)
    dsm[10, :] = 8.0  # a road embankment classed built-up
    built = np.zeros_like(dsm)
    built[9:12, :] = 1.0
    keep = np.zeros(dsm.shape, bool)
    keep[10, :] = True
    out, masks = tr.correct_surface(
        dsm,
        np.zeros_like(dsm),
        built,
        np.zeros_like(dsm),
        share_min=0.5,
        grow=0,
        search_px=10,
        built_max=5.0,
        keep=keep,
    )
    assert np.allclose(out[10], 8.0) and not masks["target"][10].any()


def test_difference_stats() -> None:
    a = np.array([[1.0, 2.0], [3.0, np.nan]])
    b = np.array([[1.0, 1.0], [1.0, 1.0]])
    s = tr.difference_stats(a, b, np.ones((2, 2), bool), 0.5)
    assert s["pixels"] == 3 and s["changed_pixels"] == 2
    assert s["mean_m"] == pytest.approx(1.0) and s["area_km2"] == 1.5
    assert s["changed_area_km2"] == 1.0


def test_tile_names() -> None:
    assert tr.worldcover_tiles((32.1, -25.0, 33.4, -23.4)) == [
        "S27E030",
        "S27E033",
        "S24E030",
        "S24E033",
    ]
    assert tr.glad_tiles((32.1, -25.0, 33.4, -23.4)) == ["20S_030E"]


# ---------------------------------------------------------------------------- channel
def test_annual_maxima_hydrological_year_and_median() -> None:
    start = date(2000, 10, 1)
    days = [start + timedelta(d) for d in range(365 * 3 + 1)]
    flows = [float(i % 365) for i in range(len(days))]
    flows[100] = 1000.0  # in the 2000 hydrological year
    m = ch.annual_maxima(days, flows)
    assert m[2000] == 1000.0 and set(m) == {2000, 2001, 2002}
    assert ch.median_flow([1, 5, 3]) == 3.0
    # the Gumbel 2-year flow sits below the mean (EV1 median)
    x = [100.0, 200.0, 300.0, 400.0]
    assert ch.gumbel_flow(x, 2) < np.mean(x)


def test_normal_depth_inverts_manning() -> None:
    q, w, s, n = 500.0, 200.0, 2e-4, 0.03
    h = ch.normal_depth(q, w, s, n)
    assert ch.friction_slope(q, w, h, n) == pytest.approx(s, rel=1e-6)


def test_gvf_recovers_uniform_flow() -> None:
    q, w, s, n = 800.0, 250.0, 3e-4, 0.035
    hn = ch.normal_depth(q, w, s, n)
    x = np.arange(0, 20000.0, 500.0)
    surface = 50.0 - s * x
    got = ch.gvf_depths(x, surface, np.full(x.size, w), q, n, min_slope=1e-5, max_depth=50.0)
    assert got.converged
    assert np.allclose(got.depth, hn, rtol=1e-3)
    assert not got.critical.any() and not got.capped.any()


def test_gvf_balances_friction_and_energy_slope_where_width_changes() -> None:
    # a narrowing reach: velocity head rises downstream, so the depth that balances friction
    # against the energy slope differs from the uniform-flow depth at the surface slope
    q, n, s = 800.0, 0.035, 2e-4
    x = np.arange(0, 20000.0, 500.0)
    w = np.interp(x, [0, 8000, 12000, 20000], [400.0, 400.0, 150.0, 150.0])
    surface = 50.0 - s * x
    got = ch.gvf_depths(x, surface, w, q, n, min_slope=1e-6, max_depth=50.0, tol=1e-7)
    assert got.converged
    v = q / (w * got.depth)
    se = -np.gradient(surface + v * v / (2 * ch.G), x)
    sf = np.array([ch.friction_slope(q, w[i], got.depth[i], n) for i in range(x.size)])
    assert np.allclose(sf, se, rtol=1e-3)
    k = 20  # inside the narrowing
    assert abs(got.depth[k] / ch.normal_depth(q, w[k], s, n) - 1) > 0.01


def test_gvf_caps_a_flat_surface() -> None:
    x = np.arange(0, 5000.0, 500.0)
    got = ch.gvf_depths(
        x,
        np.full(x.size, 10.0),
        np.full(x.size, 50.0),
        2000.0,
        0.035,
        min_slope=1e-7,
        max_depth=20.0,
    )
    assert got.capped.all() and np.allclose(got.depth, 20.0)


def test_bank_profile_is_non_increasing() -> None:
    z = np.array([10.0, 10.5, 9.0, 9.4, 8.0, 8.2, 7.0])
    out = ch.bank_profile(z, median_window=1, mean_window=1, min_drop=0.0)
    assert np.all(np.diff(out) <= 0)
    smooth = ch.bank_profile(z, median_window=3, mean_window=3, min_drop=0.01)
    assert np.all(np.diff(smooth) <= -0.01 + 1e-12)


def test_decreasing_fit_pools_a_pit() -> None:
    # a pit is pooled with the nodes below it (mean 17/3), not carried down as a running
    # minimum would carry it (2 m to the end)
    z = [10.0, 9.0, 2.0, 8.0, 7.0]
    fit = ch.decreasing_fit(z)
    assert np.all(np.diff(fit) <= 0)
    assert fit[:2].tolist() == [10.0, 9.0]
    assert np.allclose(fit[2:], 17 / 3)


def test_burn_and_connects() -> None:
    t = np.full((20, 20), 10.0)
    out, mask = ch.burn(t, [2.5, 17.5], [2.5, 17.5], [1.0, 1.0], [5.0, 4.0])
    assert mask[2, 2] and mask[17, 17] and out[10, 10] < 10.0
    assert ch.connects(mask, [(2, 2), (17, 17)])
    gap = mask.copy()
    gap[9:12, :] = False
    assert not ch.connects(gap, [(2, 2), (17, 17)])


def test_chainage() -> None:
    d = ch.chainage([0.0, 1.0], [0.0, 0.0], 6371.0088)
    assert d[-1] == pytest.approx(111195, rel=1e-3)


# ---------------------------------------------------------------------------- structures
def _overpass() -> dict:
    def way(i, tags, pts):
        return {
            "type": "way",
            "id": i,
            "tags": tags,
            "geometry": [{"lon": x, "lat": y} for x, y in pts],
        }

    return {
        "elements": [
            way(1, {"man_made": "dyke", "name": "Dique"}, [(0, 0), (0.01, 0)]),
            way(2, {"waterway": "canal"}, [(0, 0), (0, 0.01)]),
            way(3, {"highway": "primary", "embankment": "yes"}, [(0, 0), (0.01, 0.01)]),
            way(4, {"waterway": "weir", "name": "Macarretane"}, [(0, 0), (0.001, 0)]),
            way(5, {"building": "yes"}, [(0, 0), (0.001, 0)]),
            way(6, {"railway": "rail"}, [(0, 0)]),
            {"type": "node", "id": 7, "lat": 0, "lon": 0},
        ]
    }


def test_parse_and_kinds() -> None:
    got = st.parse(_overpass())
    assert [(s.id, s.kind) for s in got] == [
        ("osm-way-1", "dike"),
        ("osm-way-2", "canal"),
        ("osm-way-3", "road"),
        ("osm-way-4", "dam_or_weir"),
    ]
    assert got[0].name == "Dique"
    assert "-25.0000,32.0000,-24.0000,33.0000" in st.query((32, -25, 33, -24))


def _ridge_terrain() -> np.ndarray:
    z = np.full((80, 80), 20.0)
    z[:, 40:] -= 0.0
    z[40, 10:70] += 2.5  # a dike along row 40
    z[39, 10:70] += 1.0
    z[41, 10:70] += 1.0
    return z


def test_detector_finds_a_dike_and_not_flat_ground() -> None:
    z = _ridge_terrain()
    r = st.ridges(
        z,
        np.ones_like(z, bool),
        pixel_m=30.0,
        window_px=11,
        rel_min=1.0,
        min_length_m=600.0,
        min_elongation=3.0,
    )
    assert len(r.candidates) == 1
    c = r.candidates[0]
    assert c["length_m"] >= 1500 and abs(c["centre_rc"][0] - 40) < 1
    flat = st.ridges(
        np.full((50, 50), 5.0),
        np.ones((50, 50), bool),
        pixel_m=30.0,
        window_px=11,
        rel_min=1.0,
        min_length_m=600.0,
        min_elongation=3.0,
    )
    assert flat.candidates == []


def test_reconcile_both_and_dem_only() -> None:
    labels = np.zeros((50, 50), dtype=int)
    labels[10, 5:45] = 1  # traced and detected
    labels[30, 5:45] = 2  # detected only
    traced = [
        np.column_stack([np.full(40, 10.5), np.arange(5, 45) + 0.5]),
        np.column_stack([np.arange(5, 45) + 0.5, np.full(40, 45.5)]),
    ]
    per_line, explained = st.reconcile(traced, labels, tol_px=2, match_share=0.5)
    assert per_line[0]["share"] == 1.0 and per_line[0]["labels"] == [1]
    assert per_line[1]["share"] < 0.5
    assert explained[1] == [0] and explained[2] == []


def test_crest_profile() -> None:
    off = np.arange(-300.0, 301.0, 15.0)
    z = np.where(np.abs(off) <= 15, 12.5, np.where(off < 0, 10.0, 9.0))
    c = st.crest(off, z, crest_half_m=45, plain_from_m=100, plain_to_m=300)
    assert c["crest_m"] == 12.5 and c["height_m"] == pytest.approx(2.5)
    assert c["height_low_side_m"] == pytest.approx(3.5)
    slope = st.crest(off, 20.0 - off / 100.0, crest_half_m=45, plain_from_m=100, plain_to_m=300)
    assert slope["height_m"] < 0 < slope["height_low_side_m"]  # a slope is not a ridge


def test_crest_along_a_traced_line() -> None:
    z = _ridge_terrain()
    pts = st.resample_line(np.array([40.5, 40.5]), np.array([15.0, 65.0]), 1.0)
    prof = st.crest_along(
        z, pts, pixel_m=30.0, step_m=300.0, crest_half_m=45.0, plain_from_m=150.0, plain_to_m=400.0
    )
    s = st.summary(prof)
    assert s["profiles"] >= 5 and s["height_m"] == pytest.approx(2.5)
    assert s["raised_share"] == 1.0


def test_decisions() -> None:
    kw = {"dike_min": 0.5, "road_min": 1.0}
    assert st.decide("dike", 2.0, found_by_dem=True, **kw).startswith("line weir")
    assert st.decide("dike", 0.1, found_by_dem=False, **kw).startswith("fallback")
    assert st.decide("road", 0.3, found_by_dem=False, **kw).startswith("excluded")
    assert st.decide("road", 1.5, found_by_dem=True, **kw).startswith("line weir")
    assert st.decide("canal", 0.2, found_by_dem=False, **kw).startswith("excluded")
    assert st.decide("dam_or_weir", 1.0, found_by_dem=False, **kw).startswith("line weir")
    assert st.decide("dam_or_weir", -0.2, found_by_dem=False, **kw).startswith("excluded")
    assert st.decide("river", None, found_by_dem=False, **kw).startswith("not a structure")
    with pytest.raises(ValueError):
        st.decide("bridge", 1.0, found_by_dem=False, **kw)
