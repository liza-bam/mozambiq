"""Offline tests of the R6 Witt test (crc_lab.radar.r6_witt) on small synthetic arrays."""

from __future__ import annotations

import numpy as np
import pytest

from crc_lab.radar import r6_witt as r6


def _synthetic(coef, n=4000, noise_y=0.05, seed=1):
    rng = np.random.default_rng(seed)
    shi = np.exp(rng.uniform(np.log(60), np.log(2000), n))
    mesh = r6.power(shi, coef) * np.exp(rng.normal(0, noise_y, n))
    return np.log(shi), np.log(mesh)


def test_shi_from_witt_inverts_witt():
    shi = np.array([56.0, 100.0, 1000.0])
    assert np.allclose(r6.shi_from_witt(r6.power(shi, r6.WITT)), shi)


@pytest.mark.parametrize("coef", [r6.WITT, (15.096, 0.206)])
def test_fits_recover_exponent(coef):
    x, y = _synthetic(coef)
    a, b = r6.ols(x, y)
    assert b == pytest.approx(coef[1], abs=0.01)
    assert a == pytest.approx(np.log(coef[0]), abs=0.1)
    assert r6.quantile_fit(x, y)[1] == pytest.approx(coef[1], abs=0.01)
    assert r6.within_ols(x, y, np.arange(len(x)) % 5) == pytest.approx(coef[1], abs=0.01)
    assert r6.rma_slope(x, y) == pytest.approx(coef[1], abs=0.02)
    assert r6.reverse_slope(x, y) == pytest.approx(coef[1], abs=0.03)


def test_errors_in_x_bracket_contains_truth():
    rng = np.random.default_rng(2)
    x_true, y = _synthetic(r6.WITT, noise_y=0.1)
    x = x_true + rng.normal(0, 0.4, len(x_true))
    lo, hi = r6.ols(x, y)[1], r6.reverse_slope(x, y)
    assert lo < 0.5 < hi


def test_tobit_recovers_slope_under_censoring():
    x, y = _synthetic(r6.WITT, n=6000, noise_y=0.2, seed=3)
    c = np.log(30.0)
    y_obs = np.where(y >= c, y, np.log(1e-3))  # below the floor: unknown
    a, b, s = r6.tobit_fit(x, y_obs, c)
    assert b == pytest.approx(0.5, abs=0.03)
    assert s == pytest.approx(0.2, abs=0.03)
    keep = y >= c
    assert r6.ols(x[keep], y[keep])[1] < b  # truncation flattens the plain fit


def test_myrorss_on_cells_takes_the_maximum():
    glat0, glon0 = 30.0 + r6.STEP / 2, -100.0 + r6.STEP / 2
    lat = np.array([30.005, 30.015, 30.035])
    lon = np.array([-99.995, -99.985, -99.995])
    mm = np.array([20.0, 30.0, 25.0])
    dense = r6.myrorss_on_cells(lat, lon, mm, glat0, glon0, (3, 3))
    assert dense[0, 0] == 30.0 and dense[1, 0] == 25.0 and dense.sum() == 55.0
    wide = r6.myrorss_on_cells(lat, lon, mm, glat0, glon0, (3, 3), neighbourhood=1)
    assert wide[2, 1] == 25.0 and wide[1, 1] == 30.0


def test_match_day_and_binned_ratio(tmp_path):
    glat = (30.0 + r6.STEP * (np.arange(4) + 0.5)).astype(np.float32)
    glon = (-100.0 + r6.STEP * (np.arange(4) + 0.5)).astype(np.float32)
    g = tmp_path / "g.npz"
    np.savez(
        g,
        rows=np.array([0, 1], np.uint16),
        cols=np.array([0, 1], np.uint16),
        witt_tenths=np.array([200, 400], np.uint16),
        mesh75_tenths=np.array([380, 440], np.uint16),
        lat=glat,
        lon=glon,
    )
    m = tmp_path / "m.npz"
    # MYRORSS grid: row 0 at 30.105 N going south, column 0 at -99.995
    np.savez(
        m,
        rows=np.array([10, 7, 6], np.uint16),
        cols=np.array([0, 2, 7], np.uint16),
        tenths=np.array([240, 450, 300], np.uint16),
        lat0=30.105,
        lon0=-99.995,
        dlat=-0.01,
        dlon=0.01,
        n_files=np.array(288),
    )
    day = r6.match_day(g, m)
    assert np.allclose(day["myr"], [24.0, 45.0])
    assert int(day["myr_only"]) == 1
    ratio = day["myr"] / day["witt"]
    rows = r6.binned(ratio, day["witt"], r6.SIZE_EDGES)
    assert rows[0]["n"] == 1 and rows[0]["median"] == pytest.approx(1.2)
    assert rows[2]["median"] == pytest.approx(45.0 / 40.0)


def test_bootstrap_interval_covers_synthetic_slope():
    rng = np.random.default_rng(4)
    days = []
    for k in range(30):
        x, y = _synthetic((15.096, 0.206), n=100, seed=10 + k)
        days.append({"x": x, "y": y + rng.normal(0, 0.05)})
    boot = r6.bootstrap_days(days, r6.SLOPES["ols"], 100, rng)
    lo, hi = r6.ci(boot)
    assert lo < 0.206 < hi
