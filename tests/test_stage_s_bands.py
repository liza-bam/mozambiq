"""Stage S band assignment and the composite's area switch, on synthetic plants (offline)."""

import os
import subprocess
import sys

import pandas as pd

# the band code reads CRC_RADAR_AREA at import: run it in a child process per area
PROBE = """
import json, sys
import pandas as pd
from crc_lab.radar import stage_r
plants = pd.read_json(sys.stdin)
bands = stage_r.assign_bands(plants)
print(json.dumps(bands.tolist()))
"""

#: synthetic plants: name, latitude, longitude, band statewide, band for the north run
PLANTS = [
    ("panhandle", 35.2, -101.8, "B1", "B1"),
    ("west_edge", 32.0, -103.1, "B1", "B1"),
    ("b1_b2_edge", 33.0, -99.0, "B2", "B2"),
    ("dallas", 32.8, -96.8, "B2", "B2"),
    ("tyler", 32.3, -95.3, "B3", "B3"),
    ("east_edge", 31.0, -93.5, "B3", "B3"),
    ("el_paso", 31.8, -106.4, "W", None),
    ("reeves", 31.7, -104.45, "W", None),
    ("pecos_north_of_31", 31.18, -103.16, "S1", None),
    ("w_s1_edge", 31.5, -104.0, "S1", None),
    ("del_rio", 29.4, -100.9, "S1", None),
    ("san_antonio", 29.4, -98.5, "S2", None),
    ("s1_s2_edge", 28.0, -99.0, "S2", None),
    ("houston", 29.8, -95.4, "S3", None),
    ("brownsville", 25.9, -97.5, "S2", None),
]


def _run(area: str, plants: pd.DataFrame) -> tuple[int, str, str]:
    env = dict(os.environ, CRC_RADAR_AREA=area)
    out = subprocess.run(
        [sys.executable, "-c", PROBE],
        env=env,
        input=plants.to_json(),
        capture_output=True,
        text=True,
    )
    return out.returncode, out.stdout, out.stderr


def _frame(rows) -> pd.DataFrame:
    return pd.DataFrame(
        [{"asset_id": r[0], "latitude": r[1], "longitude": r[2]} for r in rows]
    ).reset_index(drop=True)


def test_every_plant_has_exactly_one_band_statewide():
    import json

    code, out, err = _run("texas", _frame(PLANTS))
    assert code == 0, err
    assert json.loads(out) == [r[3] for r in PLANTS]


def test_north_plants_keep_their_north_bands():
    import json

    north = [r for r in PLANTS if r[4] is not None]
    code_n, out_n, err_n = _run("north", _frame(north))
    code_t, out_t, err_t = _run("texas", _frame(north))
    assert code_n == 0 and code_t == 0, err_n + err_t
    assert json.loads(out_n) == json.loads(out_t) == [r[4] for r in north]


def test_a_plant_outside_every_band_is_refused():
    code, _, err = _run("texas", _frame([("gulf", 24.0, -90.0, None, None)]))
    assert code != 0 and "without exactly one band" in err
    # the north run has no band for a plant outside the study area either
    code, _, err = _run("north", _frame([("el_paso", 31.8, -106.4, None, None)]))
    assert code != 0 and "without exactly one band" in err


def test_seeds_of_the_north_plants_do_not_depend_on_the_other_plants():
    import numpy as np

    from crc_lab.impacts import composite

    north = pd.DataFrame({"asset_id": ["c", "a", "b"], "band": ["B2", "B1", "B3"]})
    both = pd.concat(
        [north, pd.DataFrame({"asset_id": ["aa", "0"], "band": ["S1", "W"]})], ignore_index=True
    )

    def draw(seeds):
        return [np.random.default_rng(s).random() for s in seeds]

    alone = dict(zip(north["asset_id"], draw(composite.plant_seeds_for(north)), strict=True))
    state = dict(zip(both["asset_id"], draw(composite.plant_seeds_for(both)), strict=True))
    assert all(alone[a] == state[a] for a in alone)
    # the study area alone: plant_seeds in asset_id order, as before Stage S
    by_id = north.sort_values("asset_id")
    assert draw(composite.plant_seeds_for(by_id)) == draw(composite.plant_seeds(3))
    assert len(set(state.values())) == len(state)


def test_composite_and_measures_switch_area_paths():
    from crc_lab.impacts import composite, measures

    try:
        measures.use_area("texas")
        assert str(composite.YEAR_LOSS) == "data/assets/radar_r_texas/plant_year_loss.parquet"
        assert str(composite.OUT) == "data/assets/composite_texas"
        assert composite.DATA is None and measures.DATA is None
        assert (
            str(measures.COMPOSITE_PLANTS) == "data/assets/composite_texas/plant_composite.parquet"
        )
    finally:
        measures.use_area("north")
    assert str(composite.YEAR_LOSS) == "data/assets/radar_r_north/plant_year_loss.parquet"
    assert str(composite.DATA) == "docs/reports/11-components.data.json"
    assert str(measures.DATA) == "docs/reports/12-measures.data.json"
    assert str(measures.COMPOSITE_PLANTS) == "data/assets/composite/plant_composite.parquet"
