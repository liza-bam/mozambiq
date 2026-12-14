"""GOES GLM as a second lightning source: flashes parsed, cached in the NLDN format, read back."""

import datetime as dt
import io

import h5py
import numpy as np

from crc_lab.radar import glm, lightning


def _lcfa(lat, lon, quality) -> bytes:
    buf = io.BytesIO()
    with h5py.File(buf, "w") as f:
        f["flash_lat"] = np.asarray(lat, np.float32)
        f["flash_lon"] = np.asarray(lon, np.float32)
        f["flash_quality_flag"] = np.asarray(quality, np.int16)
    return buf.getvalue()


def test_only_quality_zero_flashes_are_kept():
    la, lo = glm.flashes(_lcfa([33.0, 34.0], [-97.0, -98.0], [0, 1]))
    assert la.tolist() == [33.0] and lo.tolist() == [-97.0]


def test_a_cached_glm_day_is_read_by_the_lightning_reader(tmp_path, monkeypatch):
    day = dt.date(2023, 6, 1)
    flash_lat, flash_lon = 33.0, -97.0
    raw = _lcfa([flash_lat], [flash_lon], [0])
    monkeypatch.setattr(glm, "list_hour", lambda start: ("noaa-goes16", ["k"]))
    monkeypatch.setattr(glm, "_get", lambda url: raw)

    class Pool:
        def map(self, f, xs):
            return [f(x) for x in xs]

    r = glm.fetch_day(day, [5], tmp_path, Pool())
    assert r["status"] == "ok" and r["flashes_in_crop"] == 1
    grid = {"lat0": 37.0, "lon0": -107.0, "dlat": -0.01, "dlon": 0.01}
    # 10 km from the flash in its hour: confirmed; 100 km away, or another hour: not
    rows = np.rint((np.array([33.09, 33.9]) - 37.0) / -0.01).astype(int)
    cols = np.rint((np.array([-97.0, -97.0]) + 107.0) / 0.01).astype(int)
    ok = lightning.Lightning(tmp_path).confirmed(day, grid, rows, cols, np.array([5, 5]))
    assert ok.tolist() == [True, False]
    other_hour = lightning.Lightning(tmp_path).confirmed(
        day, grid, rows[:1], cols[:1], np.array([6])
    )
    assert other_hour.tolist() == [False]
