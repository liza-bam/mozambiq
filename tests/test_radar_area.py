"""The radar core box: the pilot box by default, the study area with CRC_RADAR_AREA=north, the whole
state calibrated as the study area with CRC_RADAR_AREA=texas (Stage S)."""

import json
import os
import subprocess
import sys

PROBE = (
    "import json; from crc_lab.radar import area, swaths, lightning, stage_r; "
    "print(json.dumps({'core': area.CORE, 'domains': swaths.DOMAINS, 'window': swaths.WINDOW, "
    "'cache': lightning.CACHE, 'out': str(stage_r.OUT), 'summary': str(stage_r.SUMMARY), "
    "'bands': stage_r.bands(), 'cal_core': area.CAL_CORE, 'keep': swaths.KEEP_BOX, "
    "'focus': swaths.FOCUS}))"
)


def _probe(name: str | None) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "CRC_RADAR_AREA"}
    if name:
        env["CRC_RADAR_AREA"] = name
    out = subprocess.run([sys.executable, "-c", PROBE], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_pilot_box_is_unchanged():
    d = _probe(None)
    assert d["core"] == [-101.0, 32.0, -96.0, 34.5]
    assert d["domains"]["D1"] == [-102.0, 31.0, -95.0, 35.5]
    assert d["domains"]["D2"] == [-103.0, 30.0, -94.0, 36.5]
    assert d["window"] == [-104.0, 29.0, -93.0, 37.0]
    assert d["cache"] == "data/cache/nldn"
    assert d["out"] == "data/assets/radar_r"
    assert d["summary"] == "docs/reports/7-radar-hail.data.json"
    assert d["bands"] == {}


def test_study_area_domains_are_clipped_to_the_radar_caches():
    d = _probe("north")
    assert d["core"] == [-103.1, 31.0, -93.5, 36.5]
    # D1 = study area + 1 degree, cut at 93 W and 37 N where the caches end
    assert d["domains"]["D1"] == [-104.1, 30.0, -93.0, 37.0]
    assert d["domains"]["D2"] == [-105.1, 29.0, -93.0, 37.0]
    assert d["cache"] == "data/cache/nldn-north"
    assert d["out"] == "data/assets/radar_r_north"
    assert d["summary"] == "docs/reports/8-radar-hail-north.data.json"
    edges = [b[0] for b in d["bands"].values()] + [d["bands"]["B3"][2]]
    assert edges == [-103.1, -99.0, -96.0, -93.5]


def test_study_area_calibrates_itself():
    d = _probe("north")
    assert d["cal_core"] == d["core"] == d["focus"]
    assert d["keep"] == d["domains"]["D2"]


def test_statewide_run_keeps_the_north_calibration_and_bands():
    north, d = _probe("north"), _probe("texas")
    assert d["core"] == [-106.65, 25.8, -93.5, 36.5]
    # calibration: the north's box, domains and lightning cache (S-a, S-d)
    assert d["cal_core"] == d["focus"] == north["core"]
    assert d["domains"] == north["domains"]
    assert d["cache"] == "data/cache/nldn-north"
    # the swath catalogue covers the state; outputs are the statewide run's own
    assert d["window"] == d["keep"] == [-107.0, 25.5, -93.0, 37.0]
    assert d["out"] == "data/assets/radar_r_texas"
    assert d["summary"] == "docs/reports/8-radar-hail-texas.data.json"
    # the north's three bands unchanged, the southern bands added (S-b)
    assert {k: d["bands"][k] for k in ("B1", "B2", "B3")} == north["bands"]
    assert set(d["bands"]) == {"B1", "B2", "B3", "W", "S1", "S2", "S3"}


def test_unknown_area_is_refused():
    env = dict(os.environ, CRC_RADAR_AREA="mars")
    out = subprocess.run(
        [sys.executable, "-c", "import crc_lab.radar.area"], env=env, capture_output=True, text=True
    )
    assert out.returncode != 0 and "CRC_RADAR_AREA" in out.stderr
