# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""Stage T: SPC reader, sub-swaths, Weibull fits and the crossing probability (offline)."""

from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

import numpy as np
import pytest

from crc_lab.tornado import crossing as cx
from crc_lab.tornado import spc

HEADER = "om,yr,mo,dy,date,time,tz,st,stf,stn,mag,inj,fat,loss,closs,slat,slon,elat,elon,len,wid,ns,sn,sg,f1,f2,f3,f4,fc,edat,etime"


def _csv(tmp_path: Path, rows: list[str]) -> Path:
    path = tmp_path / "t.csv"
    path.write_text("\n".join([HEADER, *rows]) + "\n")
    return path


def test_reader_units_missing_ends_and_era(tmp_path: Path) -> None:
    path = _csv(
        tmp_path,
        [
            "1,2010,5,1,2010-05-01,17:00:00,3,TX,48,1,2,0,0,0,0,33.0,-98.0,33.1,-97.9,10.0,100,1,1,1,0,0,0,0,0,,",
            "0710162316-01,2006,4,1,2006-04-01,17:00:00,3,TX,48,1,-9,0,0,0,0,33.0,-98.0,0.0,0.0,0.1,10,1,1,1,0,0,0,0,0,,",
            "3,2010,5,1,2010-05-01,17:00:00,3,TX,48,1,1,0,0,0,0,0.0,0.0,0.0,0.0,1.0,10,1,1,1,0,0,0,0,0,,",
        ],
    )
    tracks = spc.read(path)
    assert len(tracks) == 2  # the row without a start point is skipped
    first, second = tracks
    assert first.length_km == pytest.approx(16.09344)
    assert first.width_m == pytest.approx(91.44)
    assert first.ef_era and not second.ef_era
    assert second.elat is None and second.rating == -9 and cx.rating(second) == 0


def test_reader_refuses_segment_rows(tmp_path: Path) -> None:
    path = _csv(
        tmp_path,
        [
            "1,2010,5,1,2010-05-01,17:00:00,3,TX,48,1,2,0,0,0,0,33.0,-98.0,33.1,-97.9,10.0,100,2,1,2,0,0,0,0,0,,"
        ],
    )
    with pytest.raises(ValueError, match="segment"):
        spc.read(path)


def test_zone_fractions() -> None:
    assert cx.zone_fraction(0, 0) == 1.0
    assert [cx.zone_fraction(2, k) for k in range(4)] == [1.0, 2 / 3, 1 / 3, 0.0]
    assert [cx.zone_fraction(4, k) for k in range(5)] == pytest.approx([1, 0.8, 0.6, 0.4, 0.2])


def test_hit_area_is_disc_plus_band_plus_rim() -> None:
    assert cx.hit_area_km2(0.0, 10.0, 0.2) == pytest.approx(2.0)
    assert cx.hit_area_km2(1.0, 0.0, 0.0) == 0.0
    r, length, width = 0.5, 4.0, 0.1
    expected = math.pi * r**2 + length * width + 2 * r * (length + width)
    assert cx.hit_area_km2(r, length, width) == pytest.approx(expected)


def test_hit_area_matches_monte_carlo() -> None:
    """Random start points and directions: the share that touch the disc times the sampled area."""
    rng = np.random.default_rng(11)
    r, length, width, half = 0.6, 3.0, 0.4, 5.0
    n = 400_000
    x0, y0 = rng.uniform(-half, half, n), rng.uniform(-half, half, n)
    angle = rng.uniform(0, 2 * np.pi, n)
    ux, uy = np.cos(angle), np.sin(angle)
    # distance from the origin (disc centre) to the band: project onto the band's frame
    along = -(x0 * ux + y0 * uy)
    across = -(-x0 * uy + y0 * ux)
    da = np.maximum(np.maximum(-along, along - length), 0.0)
    dc = np.maximum(np.abs(across) - width / 2, 0.0)
    hit = np.hypot(da, dc) <= r
    estimate = hit.mean() * (2 * half) ** 2
    assert estimate == pytest.approx(cx.hit_area_km2(r, length, width), rel=0.02)


def test_weibull_fit_recovers_parameters() -> None:
    rng = np.random.default_rng(5)
    sample = 150.0 * rng.weibull(0.9, 600)
    fit = cx.fit_weibull([*sample.tolist(), 0.0])
    assert fit.zeros_dropped == 1 and fit.n == 600
    assert fit.shape == pytest.approx(0.9, rel=0.1)
    assert fit.scale == pytest.approx(150.0, rel=0.12)
    assert fit.mean == pytest.approx(fit.scale * math.gamma(1 + 1 / fit.shape))


def _track(rating: int, length: float, width_m: float, lat: float = 33.0) -> spc.Track:
    return spc.Track(
        "1", dt.date(2010, 5, 1), "TX", rating, lat, -98.0, None, None, length, width_m
    )


def test_crossing_rates_empirical_by_hand() -> None:
    tracks = [_track(2, 10.0, 300.0), _track(0, 2.0, 50.0)]
    models = cx.build_models(tracks, dt.date(2010, 1, 1), dt.date(2010, 12, 31), pool_ef3=False)
    r = 1.0
    rates = cx.crossing_rates(models, r, method="empirical")
    area = models["EF2"].area_km2
    years = models["EF2"].years
    ef2 = [cx.hit_area_km2(r, 10.0, 0.3 * cx.zone_fraction(2, k)) for k in range(5)]
    ef0 = [cx.hit_area_km2(r, 2.0, 0.05 * cx.zone_fraction(0, k)) for k in range(5)]
    expected = [(a + b) / (area * years) for a, b in zip(ef2, ef0, strict=True)]
    assert rates == pytest.approx(expected)
    probs = cx.probabilities(rates)
    assert probs[0] > probs[1] > probs[2] > 0 and probs[3] == 0
    full = cx.crossing_rates(models, r, method="empirical", full_width=True)
    assert full[2] > rates[2] and full[0] == pytest.approx(rates[0])


def test_ef3_pooling_uses_the_wider_region() -> None:
    tracks = [_track(3, 20.0, 500.0, lat=33.0), _track(3, 20.0, 500.0, lat=35.5)]
    first, last = dt.date(2010, 1, 1), dt.date(2010, 12, 31)
    pooled = cx.build_models(tracks, first, last)["EF3+"]
    alone = cx.build_models(tracks, first, last, pool_ef3=False)["EF3+"]
    assert len(pooled.tracks) == 2 and len(alone.tracks) == 1
    assert pooled.area_km2 > 2 * alone.area_km2
