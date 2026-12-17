# ruff: noqa: E501
"""R13 night-conversion sensitivity: the mix formula, the night-swath rule and the new switches (offline)."""

import numpy as np
import pandas as pd
import pytest

from crc_lab.impacts import report13
from crc_lab.radar import night


def test_mix_is_the_stated_formula():
    assert night.mix(100.0, 60.0, 0.25) == pytest.approx(0.75 * 100.0 + 0.25 * 60.0)
    assert night.mix(100.0, 60.0, 0.0) == 100.0
    assert night.mix(100.0, 60.0, 1.0) == 60.0
    with pytest.raises(ValueError):
        night.mix(1.0, 2.0, 1.5)


def _summaries(day: float, nite: float):
    """Synthetic v1_loss, composite and measures summaries with the same structure as the real ones."""

    def v1(x):
        return {
            "cases": {"v1": {"by_band": {"B1": x, "S1": 2 * x}}},
            "v0": {"by_band": {"B2": x, "W": x}},
        }

    def cs(x):
        return {
            "portfolio": {"eal_usd": 3 * x},
            "by_region": {"north": {"eal_usd": x}, "rest": {"eal_usd": 2 * x}},
        }

    def ms(x):
        m = {"id": "M1", "label": "m", "kind": "single", "avoided_eal_usd": 3 * x,
             "by_region": {"north": {"avoided_eal_usd": x}, "rest": {"avoided_eal_usd": 2 * x}}}  # fmt: skip
        return {"measures": [m]}

    return (v1(day), v1(nite)), (cs(day), cs(nite)), (ms(day), ms(nite))


def test_report13_applies_the_mix_to_every_figure():
    f = 0.3
    r13 = {"f": {"value": f}, "night_share": {}, "conversion_day": {}, "conversion_night": {},
           "day_check": {}, "cases": [], "timings_s": {}, "built": "x"}  # fmt: skip
    (v1d, v1n), (csd, csn), (msd, msn) = _summaries(10.0, 6.0)
    b = report13.night_block(r13, v1d, v1n, csd, csn, msd, msn)
    expect = {"state": (30.0, 18.0), "north": (10.0, 6.0), "rest": (20.0, 12.0)}
    for block in (b["hail_v1"], b["composite"], b["measures"][0]["avoided_eal_usd"]):
        for k, (d, n) in expect.items():
            assert block[k]["day"] == d and block[k]["night"] == n
            assert block[k]["mix"] == pytest.approx((1 - f) * d + f * n)
    assert b["hail_v0"]["state"]["mix"] == pytest.approx((1 - f) * 20.0 + f * 12.0)


def test_report13_renders_without_the_night_run():
    lines = report13.night_section(None)
    assert any("Not run" in x for x in lines)
    assert report13.night_short(None) == []


def test_a_swath_is_night_when_its_largest_pixel_is():
    # two swaths of 4 pixels (8-connected), one isolated pixel (too small)
    rows = np.array([0, 0, 1, 1, 5, 6, 6, 7, 10])
    cols = np.array([0, 1, 1, 2, 5, 6, 5, 7, 10])
    mesh = np.array([20, 40, 25, 22, 30, 21, 22, 23, 60.0])
    nite = np.array([0, 1, 0, 0, 0, 1, 1, 1, 1], bool)
    assert night.swath_night_flags(rows, cols, mesh, nite, 4) == (2, 1)
    assert night.swath_night_flags(rows, cols, mesh, nite, 1) == (3, 2)
    assert night.swath_night_flags(rows[:0], cols[:0], mesh[:0], nite[:0], 4) == (0, 0)


def test_composite_and_measures_switch_to_the_night_run():
    from crc_lab.impacts import composite, measures

    try:
        measures.use_area("texas", night=True)
        assert str(composite.YEAR_LOSS) == "data/assets/radar_r_texas/night/plant_year_loss.parquet"
        assert str(composite.V1_LOSS) == "data/assets/radar_r_texas/night/v1_loss.json"
        assert str(composite.PLANTS_V1) == "data/assets/radar_r_texas/night/plant_loss_v1.parquet"
        assert str(composite.OUT) == "data/assets/composite_texas_night"
        assert str(composite.CARD) == "data/assets/composite_texas_night/card.md"
        assert str(measures.OUT) == "data/assets/measures_texas_night"
        assert str(measures.CARD) == "data/assets/measures_texas_night/card.md"
        assert composite.DATA is None and measures.DATA is None
        assert (
            str(measures.COMPOSITE_PLANTS)
            == "data/assets/composite_texas_night/plant_composite.parquet"
        )
        measures.use_area("texas")
        assert str(composite.YEAR_LOSS) == "data/assets/radar_r_texas/plant_year_loss.parquet"
        assert str(measures.OUT) == "data/assets/measures_texas"
    finally:
        measures.use_area("north")
    assert str(composite.YEAR_LOSS) == "data/assets/radar_r_north/plant_year_loss.parquet"
    assert str(composite.DATA) == "docs/reports/11-components.data.json"


def test_year_losses_go_to_the_folder_given(tmp_path):
    from crc_lab.radar import stage_r

    (tmp_path / "night").mkdir()
    stage_r.write_year_losses(
        tmp_path, {"v1": {"a": np.array([0.0, 2.0])}}, 2, out=tmp_path / "night"
    )
    t = pd.read_parquet(tmp_path / "night" / "plant_year_loss.parquet")
    assert t["loss_usd"].tolist() == [0.0, 2.0] and set(t["case"]) == {"v1"}
    assert not (tmp_path / stage_r.OUT).exists()


def test_night_run_computes_the_cases_composite_and_measures_need():
    from crc_lab.impacts import measures, pv_hail_v1_loss

    cases = night.needed_cases()
    assert pv_hail_v1_loss.MAIN in cases
    for m in measures.load()["measures"]:
        assert m["case"] in cases and m.get("base", pv_hail_v1_loss.MAIN) in cases
