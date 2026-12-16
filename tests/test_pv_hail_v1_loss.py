import json

import pandas as pd

from crc_lab.impacts import pv_hail_v1_loss as L


def test_case_names_are_unique_and_main_first():
    names = [n for n, _, _ in L.CASES]
    assert len(names) == len(set(names)) and names[0] == L.MAIN


def test_alternatives_give_every_plant_an_impact(tmp_path):
    (tmp_path / "data/joint").mkdir(parents=True)
    g = {
        "share_below_floor": 0.35,
        "peak_quantiles_ms": {"q10": 14.4, "q50": 18.5, "q90": 26.4, "q99": 33.9},
        "floor_ms": 13.2,
        "events": 10,
    }
    (tmp_path / "data/joint/summary.json").write_text(
        json.dumps({"gust_given_hail_mrms": g, "gust_given_hail_all_eras": g, "built_at": "x"})
    )
    plants = pd.DataFrame(
        {
            "asset_id": ["a", "b", "c"],
            "glass_class": ["glass_glass_2.0", "glass_backsheet_3.2", "glass_glass_2.0"],
            "tracker": [True, True, False],
            "stow_tilt_deg": [60.0, 60.0, 25.0],
            "impact": ["v0a", "v0b", "v0c"],
        }
    )
    alts = L.alternatives(tmp_path, plants)
    assert set(alts) == {n for n, _, _ in L.CASES}
    df, impacts = alts[L.MAIN]
    assert set(df["impact"]) <= set(impacts) and len(impacts) == 3
