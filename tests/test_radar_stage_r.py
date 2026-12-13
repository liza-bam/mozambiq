# ruff: noqa: E501
"""Stage R (radar hail): offline tests on small synthetic inputs."""

from __future__ import annotations

import datetime as dt
import gzip
import io
import math

import numpy as np
import pandas as pd
import pytest

from crc_lab.radar import (
    convert,
    daytime,
    envfilter,
    events,
    mrms_isu,
    myrorss,
    pairs,
    popmask,
    swaths,
)


def _sparse_nc(x: list[int], y: list[int], mesh: list[float], count: list[int]) -> bytes:
    from scipy.io import netcdf_file

    buf = io.BytesIO()
    f = netcdf_file(buf, "w")
    f.createDimension("pixel", len(x))
    for name, values, kind in (
        ("MESH", mesh, "f"),
        ("pixel_x", x, "h"),
        ("pixel_y", y, "h"),
        ("pixel_count", count, "i"),
    ):
        v = f.createVariable(name, kind, ("pixel",))
        v[:] = values
    f.flush()
    data = buf.getvalue()
    f.close()
    return gzip.compress(data)


def test_myrorss_decode_cuts_box_threshold_and_expands_runs():
    # (x, y) = (latitude index, longitude index); ROW0/COL0 map them onto the MRMS cache grid
    raw = _sparse_nc(
        x=[myrorss.ROW0 + 10, myrorss.ROW0 + 11, 5, myrorss.ROW0 + 12],
        y=[myrorss.COL0 + 20, myrorss.COL0 + 30, 5, myrorss.COL0 + 40],
        mesh=[25.0, 40.0, 60.0, 10.0],
        count=[1, 3, 1, 1],
    )
    r, c, v = myrorss.decode(raw)
    # the third pixel is outside the box, the fourth below 19 mm; the second is a run of 3
    assert list(r) == [10, 11, 11, 11]
    assert list(c) == [20, 30, 31, 32]
    assert list(v) == [25.0, 40.0, 40.0, 40.0]


def test_myrorss_window_and_label():
    keys = [
        f"2008/05/02/MESH/00.25/2008050{d}-{t}.netcdf.gz"
        for d, t in ((2, "113507"), (2, "120002"), (3, "115959"), (3, "120501"))
    ]
    kept = myrorss.in_window(keys, dt.date(2008, 5, 2))
    assert [k.split("/")[-1][:15] for k in kept] == ["20080502-120002", "20080503-115959"]


def test_myrorss_pixels_sit_on_mrms_centres():
    lat = 55.005 - 0.01 * (myrorss.ROW0 + 7)
    lon = -130.005 + 0.01 * (myrorss.COL0 + 9)
    assert lat == pytest.approx(myrorss.LAT0 + myrorss.DLAT * 7)
    assert lon == pytest.approx(myrorss.LON0 + myrorss.DLON * 9)


def test_isu_pick_nearest_noon():
    listing = 'href="MRMS_Max_1440min_00.50_20200501-122636.grib2.gz" href="MRMS_Max_1440min_00.50_20200501-115000.grib2.gz" href="MRMS_Max_1440min_00.50_20200501-160000.grib2.gz"'
    name, offset = mrms_isu.pick(listing, dt.date(2020, 5, 1))
    assert name.endswith("115000.grib2.gz") and offset == -10
    assert (
        mrms_isu.pick('href="MRMS_Max_1440min_00.50_20200501-160000.grib2.gz"', dt.date(2020, 5, 1))
        is None
    )


def test_daytime_hours_cover_12_to_03_utc():
    t = daytime.valid_times(dt.date(2023, 6, 2))
    assert (
        t[0] == dt.datetime(2023, 6, 1, 13) and t[-1] == dt.datetime(2023, 6, 2, 3) and len(t) == 15
    )


def test_report_day_and_daytime():
    s = pd.Series(
        pd.to_datetime(
            ["2023-06-01 11:59", "2023-06-01 12:00", "2023-06-02 03:14", "2023-06-02 03:15"],
            utc=True,
        )
    )
    assert list(pairs.convective_day(s)) == [
        dt.date(2023, 6, 1),
        dt.date(2023, 6, 2),
        dt.date(2023, 6, 2),
        dt.date(2023, 6, 2),
    ]
    assert list(pairs.is_daytime(s)) == [False, True, True, False]


def test_lightning_hook_keeps_all_without_a_reader():
    r = np.array([1, 2])
    assert pairs.lightning_ok(None, dt.date(2023, 6, 1), {}, r, r, r).all()


def _flash_cache(tmp_path, day, lat, lon, hour):
    from crc_lab.radar import lightning

    rs, cs = lightning._crop_slices()
    lat0 = lightning.CONUS_LAT0 - lightning.CONUS_D * rs.start
    lon0 = lightning.CONUS_LON0 + lightning.CONUS_D * cs.start
    i, j = round((lat0 - lat) / 0.01), round((lon - lon0) / 0.01)
    folder = tmp_path / "days" / f"{day:%Y}"
    folder.mkdir(parents=True)
    np.savez(
        folder / f"{day:%Y%m%d}.npz",
        rows=np.array([i], np.uint16),
        cols=np.array([j], np.uint16),
        hour_index=np.array([hour], np.uint8),
        hours_fetched=np.array([hour], np.uint8),
        crop_lat0=lat0,
        crop_lon0=lon0,
        n_files=12,
        n_missing=0,
    )


def test_lightning_rule_40_km_same_hour(tmp_path):
    from crc_lab.radar import lightning

    day = dt.date(2023, 6, 1)
    _flash_cache(tmp_path, day, 33.0, -98.0, 5)
    grid = {"lat0": 36.995, "lon0": -106.995, "dlat": -0.01, "dlon": 0.01, "shape": (1150, 1400)}
    # pixels: 30 km north (same hour), 50 km north (same hour), 30 km north (other hour)
    lats = np.array([33.0 + 30 / 111.2, 33.0 + 50 / 111.2, 33.0 + 30 / 111.2])
    rows = np.rint((lats - grid["lat0"]) / grid["dlat"]).astype(int)
    cols = np.full(3, int(round((-98.0 - grid["lon0"]) / grid["dlon"])))
    ok = lightning.Lightning(tmp_path).confirmed(day, grid, rows, cols, np.array([5, 5, 6]))
    assert list(ok) == [True, False, False]


def test_lightning_keeps_pixels_before_the_product_starts(tmp_path):
    from crc_lab.radar import lightning

    day = dt.date(2020, 10, 15)  # hour index 0 ends 2020-10-14 13:00 UTC, before 21:14
    _flash_cache(tmp_path, day, 33.0, -98.0, 10)
    grid = {"lat0": 36.995, "lon0": -106.995, "dlat": -0.01, "dlon": 0.01, "shape": (1150, 1400)}
    reader = lightning.Lightning(tmp_path)
    ok = reader.confirmed(day, grid, np.array([400]), np.array([899]), np.array([0]))
    assert ok.all() and reader.kept_without_data == 1


def test_population_mask_rule():
    people = np.zeros((40, 40))
    people[5:20, 5:20] = 150  # 225 km² dense block
    people[30, 30] = 500  # a lone village: 9 km² after dilation
    m200 = popmask.mask_raster(people, 200.0)
    assert m200[10, 10] and not m200[30, 30]
    assert m200.sum() == 17 * 17  # block grown by one cell on each side
    assert popmask.mask_raster(people, 5.0)[30, 30]


def test_quantile_regression_recovers_a_line():
    rng = np.random.default_rng(3)
    x = rng.uniform(1, 4, 400)
    y = 0.5 + 0.8 * x + rng.normal(0, 0.1, 400)
    a, b = convert.quantile_line(x, y, 0.5)
    assert a == pytest.approx(0.5, abs=0.05) and b == pytest.approx(0.8, abs=0.03)


def test_conversion_quantiles_are_sorted_and_monotone_in_u():
    rng = np.random.default_rng(4)
    mesh = rng.uniform(19, 100, 300)
    obs = mesh * np.exp(rng.normal(-0.4, 0.3, 300))
    conv = convert.Conversion.fit(mesh, obs)
    q = conv.quantiles(np.array([25.0, 60.0]))
    assert (np.diff(q, axis=1) >= 0).all()
    s = conv.size(np.full(5, 60.0), np.array([0.0, 0.1, 0.5, 0.9, 1.0]))
    assert (np.diff(s) >= 0).all() and s[0] == pytest.approx(s[1]) and s[3] == pytest.approx(s[4])


def test_scores():
    pred = np.array([1, 1, 0, 0, 1], bool)
    obs = np.array([1, 0, 1, 0, 1], bool)
    s = convert.scores(pred, obs)
    assert (s["hits"], s["misses"], s["false_alarms"], s["correct_negatives"]) == (2, 1, 1, 1)
    assert s["CSI"] == 0.5 and s["FAR"] == pytest.approx(0.333, abs=1e-3)


def test_parse_opendap_ascii():
    text = "Dataset {\n} x;\n---\npr_wtr.pr_wtr[2][1][3]\n[0][0], 1.0, 2.0, 3.0\n[1][0], 4.0, 5.0, 6.0\n\npr_wtr.time[2]\n"
    a = envfilter.parse_ascii(text, "pr_wtr.pr_wtr")
    assert a.shape == (2, 1, 3) and a[1, 0, 2] == 6.0


def test_logistic_filter_and_auc():
    rng = np.random.default_rng(5)
    pw = rng.uniform(10, 50, 2000)
    shear = rng.uniform(5, 30, 2000)
    p = 1 / (1 + np.exp(-(-1 + 0.08 * (shear - 15))))
    y = (rng.random(2000) < p).astype(float)
    beta = envfilter.fit_logistic(pw, shear, y)
    assert beta[2] > 0.4
    assert envfilter.auc(np.array([0.1, 0.4, 0.35, 0.8]), np.array([0, 0, 1, 1])) == 0.75


def test_beam_height():
    assert swaths.beam_height_m(np.array([0.0]))[0] == pytest.approx(0.0, abs=1e-6)
    assert 1400 < swaths.beam_height_m(np.array([100.0]))[0] < 1500


def test_era_map_is_identity_when_distributions_match():
    table = {"myrorss_mm": [19, 25, 40, 80], "mrms_mm": [19, 25, 40, 80]}
    assert np.allclose(swaths.apply_era_map(np.array([30.0, 50.0]), table), [30.0, 50.0])


def _tiny_world():
    grid = {"shape": (1150, 1400), "lat0": 36.995, "lon0": -106.995, "dlat": -0.01, "dlon": 0.01}
    lib = events.Library(
        anchor=pd.DataFrame({"era": ["mrms_aws"]}),
        start=np.array([0, 9]),
        drow=np.repeat(np.arange(-1, 2), 3).astype(np.int16),
        dcol=np.tile(np.arange(-1, 2), 3).astype(np.int16),
        mesh=np.full(9, 50.0, np.float32),
        prob=np.array([1.0]),
        rho=2e-3,
        domain="D1",
    )
    rr, cc = events.disc_pixels(33.0, -98.0, 0.5, grid)
    targets = events.make_targets([("plant-a", "plant", rr, cc)])
    return grid, lib, targets


def test_simulated_hit_rate_matches_geometry():
    grid, lib, targets = _tiny_world()
    conv = convert.Conversion({q: (0.0, 1.0) for q in convert.LEVELS}, 1)  # identity
    sim = events.simulate(lib, targets, grid, years=4000, seed=7, conv=conv)
    # a 3 x 3 swath reaches a 1-pixel plant from 9 anchors; placements are uniform over T's pixels
    tbox = (-102.0, 31.0, -95.0, 35.5)
    r0, r1, c0, c1 = daytime.window_rows_cols(grid, tbox)
    expected = sim.rate_per_year * 9 * len(targets.rows) / ((r1 - r0 + 1) * (c1 - c0 + 1))
    got = len(sim.events) / sim.years
    assert got == pytest.approx(expected, rel=0.1)
    assert sim.hits["mesh_mm"].between(30, 80).all()


def test_loss_through_crc_event_loss():
    from crc_lab.impacts import crc_adapter

    grid, lib, targets = _tiny_world()
    conv = convert.Conversion({q: (0.0, 1.0) for q in convert.LEVELS}, 1)
    sim = events.simulate(lib, targets, grid, years=500, seed=8, conv=conv)
    impacts = {"pv": crc_adapter.tabulated(crc_adapter.pv_plant_knots())}
    plants = pd.DataFrame({"asset_id": ["plant-a"], "value_usd": [1e6], "impact": ["pv"]})
    ev, elt, annual, per_plant = events.loss(
        sim, targets, plants, impacts, label="t", description="test", provenance={}
    )
    assert len(ev.event_ids) == len(sim.events)
    assert per_plant["plant-a"]["eal_usd"] <= per_plant["plant-a"]["eal_usd_uncapped"] + 1e-9
    assert math.isfinite(per_plant["plant-a"]["eal_usd"]) and per_plant["plant-a"]["eal_usd"] > 0


def test_perturbation_off_keeps_mesh():
    grid, lib, targets = _tiny_world()
    conv = convert.Conversion({q: (0.0, 1.0) for q in convert.LEVELS}, 1)
    sim = events.simulate(lib, targets, grid, years=300, seed=9, conv=conv, sigmas=(0.0, 0.0))
    assert np.allclose(sim.hits["mesh_mm"], 50.0)


def test_overlapping_targets_both_get_hits():
    grid, lib, _ = _tiny_world()
    rr, cc = events.disc_pixels(33.0, -98.0, 0.5, grid)
    targets = events.make_targets(
        [
            ("plant-a", "plant", rr, cc),
            ("cell", "cell", np.concatenate([rr, rr + 1]), np.concatenate([cc, cc])),
        ]
    )
    conv = convert.Conversion({q: (0.0, 1.0) for q in convert.LEVELS}, 1)
    sim = events.simulate(lib, targets, grid, years=2000, seed=10, conv=conv)
    per = sim.hits.groupby("target")["placement"].nunique()
    assert per.get(0, 0) > 0 and per.get(1, 0) >= per.get(0, 0)
