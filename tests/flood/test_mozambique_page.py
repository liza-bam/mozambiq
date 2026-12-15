"""The Mozambique river flood page (flood_lab.page_mozambique): data and helpers, offline."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from flood_lab import page_mozambique as pm
from flood_lab import paths

DATA = paths.ROOT / "site" / "mozambique" / "data"
RECORD = json.loads((paths.RECORDS / "m1.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((DATA / "layers.json").read_text(encoding="utf-8"))
META = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
PERIODS = [10, 20, 50, 75, 100, 200, 500]


def _layer(layer_id: str) -> dict:
    return next(x for x in MANIFEST["layers"] if x["id"] == layer_id)


# ---------------------------------------------------------------------------- manifest
def test_manifest_has_sources_and_layers_of_the_agreed_shape() -> None:
    assert MANIFEST["periods"] == PERIODS and MANIFEST["default_period"] == 100
    source_keys = {"id", "title", "provider", "short", "licence", "status", "added", "updated",
                   "caveats", "origin"}  # fmt: skip
    for s in MANIFEST["sources"]:
        assert source_keys <= set(s), s["id"]
        assert s["status"] == "draft" and s["origin"] == "crc-lab"
    ids = {s["id"] for s in MANIFEST["sources"]}
    assert ids == {"jrc-flood-maps", "cod-ab-moz"}
    for layer in MANIFEST["layers"]:
        assert {"id", "source_id", "title", "bounds", "kind", "legend"} <= set(layer)
        assert ("file" in layer) != ("files" in layer), layer["id"]
        assert layer["source_id"] in ids
    groups = {(x["group"], x["view"]) for x in MANIFEST["layers"]}
    assert groups == {("depth", "country"), ("depth", "chokwe"), ("water", "country"),
                      ("water", "chokwe"), ("provinces", None)}  # fmt: skip
    for view in ("country", "chokwe"):
        assert sorted(map(int, _layer(f"depth-{view}")["files"])) == PERIODS


def test_jrc_caveats_name_the_limitations_that_apply() -> None:
    caveats = " ".join(
        next(s for s in MANIFEST["sources"] if s["id"] == "jrc-flood-maps")["caveats"]
    )
    for words in ("no flood protection", "500 km²", "GloFAS v4.0", "licence"):
        assert words in caveats


# ---------------------------------------------------------------------------- dates
def test_dates_are_iso_and_added_not_after_updated() -> None:
    for s in MANIFEST["sources"]:
        assert pm.DATE.match(s["added"]) and pm.DATE.match(s["updated"])
        assert s["added"] <= s["updated"]


def _git(repo: Path, *args: str, when: str | None = None) -> None:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.org",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}  # fmt: skip
    if when:
        env |= {
            "GIT_AUTHOR_DATE": f"{when}T12:00:00+00:00",
            "GIT_COMMITTER_DATE": f"{when}T12:00:00+00:00",
        }
    subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)


def test_dates_rule_follows_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if shutil.which("git") is None:
        pytest.skip("git not installed")
    # A git hook (the pre-push run of tools/ci.sh) sets GIT_DIR and others: without this the
    # test would commit into the repository being pushed instead of its own temporary one.
    for name in [n for n in os.environ if n.startswith("GIT_")]:
        monkeypatch.delenv(name)
    _git(tmp_path, "init", "-q")
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    a.write_bytes(b"1")
    today = "2030-01-09"
    assert pm.git_dates(tmp_path, [a], today) == {"added": today, "updated": today}  # new file
    _git(tmp_path, "add", "a.png")
    _git(tmp_path, "commit", "-qm", "a", when="2030-01-02")
    assert pm.git_dates(tmp_path, [a], today) == {"added": "2030-01-02", "updated": "2030-01-02"}
    b.write_bytes(b"2")
    _git(tmp_path, "add", "b.png")
    _git(tmp_path, "commit", "-qm", "b", when="2030-01-05")
    assert pm.git_dates(tmp_path, [a, b], today) == {"added": "2030-01-02", "updated": "2030-01-05"}
    a.write_bytes(b"3")  # differs from the last commit
    assert pm.git_dates(tmp_path, [a, b], today) == {"added": "2030-01-02", "updated": today}


# ---------------------------------------------------------------------------- legend
def test_legend_is_the_publishers_four_classes_in_token_colours() -> None:
    legend = _layer("depth-country")["legend"]
    assert legend["edges"] == [1.0, 3.0, 10.0]
    assert [c["label"] for c in legend["classes"]] == [
        "under 1 m",
        "1 to 3 m",
        "3 to 10 m",
        "over 10 m",
    ]
    assert [c["token"] for c in legend["classes"]] == ["--c1", "--c2", "--c3", "--c4"]
    assert [c["index"] for c in legend["classes"]] == [1, 2, 3, 4]


def test_classes_follow_the_edges() -> None:
    depths = np.array([np.nan, 0.01, 0.99, 1.0, 2.99, 3.0, 9.99, 10.0, 25.0], dtype=np.float32)
    assert pm.classify(depths).tolist() == [0, 1, 1, 2, 2, 3, 3, 4, 4]


# ---------------------------------------------------------------------------- images
@pytest.mark.parametrize("width", [1, 3, 7, 8, 9])
@pytest.mark.parametrize("colours", [2, 4, 5, 16, 200])
def test_png_round_trip(width: int, colours: int) -> None:
    rng = np.random.default_rng(width * 1000 + colours)
    index = rng.integers(0, colours, size=(6, width)).astype(np.uint8)
    index[3] = index[2]  # a repeated row is written with the Up filter
    palette = [(k, k, k, 0 if k == 0 else 255) for k in range(colours)]
    data = pm.png_indexed(index, palette)
    assert pm.png_size(data) == (width, 6)
    assert pm.png_palette(data) == palette
    assert (pm.png_read(data) == index).all()


@pytest.mark.parametrize("view", ["country", "chokwe"])
def test_images_have_the_manifest_size_corners_and_palette(view: str) -> None:
    depth, water = _layer(f"depth-{view}"), _layer(f"water-{view}")
    grid = depth["grid"]
    assert water["grid"] == grid and water["coordinates"] == depth["coordinates"]
    w, s, e, n = depth["bounds"]
    assert depth["coordinates"] == [[w, n], [e, n], [e, s], [w, s]]
    assert math.isclose(n - s, grid["rows"] * grid["row_deg"], abs_tol=1e-6)
    expected = (grid["cols"], sum(int(r) for r in grid["row_repeats"]))
    assert len(grid["row_repeats"]) == grid["rows"] and set(grid["row_repeats"]) <= {"1", "2"}
    for name in [*depth["files"].values(), water["file"]]:
        assert pm.png_size((DATA / name).read_bytes()) == expected, name
    assert pm.png_palette((DATA / depth["files"]["100"]).read_bytes())[0][3] == 0  # transparent


def test_country_images_cover_the_boundary_and_chokwe_the_box() -> None:
    w, s, e, n = _layer("depth-country")["bounds"]
    bw, bs, be, bn = RECORD["numbers"]["boundary"]["adm0_bounds"]
    assert w <= bw and s <= bs and e >= be and n >= bn
    cell = _layer("depth-country")["grid"]["row_deg"]
    assert bw - w < cell and bs - s < cell and e - be < cell and n - bn < cell
    w, s, e, n = _layer("depth-chokwe")["bounds"]
    px = _layer("depth-chokwe")["grid"]["row_deg"]
    for got, want in zip((w, s, e, n), pm.CHOKWE, strict=True):
        assert abs(got - want) < px
    assert _layer("depth-chokwe")["grid"]["pixels_per_cell"] == 1


def test_row_repeats_space_rows_evenly_in_web_mercator() -> None:
    north, row_deg, rows = -10.0, 0.01, 1700
    repeats = pm.row_repeats(north, row_deg, rows)
    assert len(repeats) == rows and min(repeats) >= 1
    count = sum(repeats)
    y_n, y_s = pm.mercator_y(north), pm.mercator_y(north - rows * row_deg)
    first = np.cumsum([0, *repeats])[:-1]
    centres = y_n - (first + 0.5) * (y_n - y_s) / count
    lat = np.degrees(2 * np.arctan(np.exp(centres)) - np.pi / 2)
    assert (np.floor((north - lat) / row_deg).astype(int) == np.arange(rows)).all()


# ---------------------------------------------------------------------------- numbers
def test_every_number_from_the_record_equals_it() -> None:
    assert META["from_record"]
    for item in META["from_record"]:
        value = RECORD
        for part in item["path"].split("."):
            value = value[part]
        assert value == item["value"], item["name"]
    with_depth = RECORD["numbers"]["reader_country"]["with_depth"]
    for p in PERIODS:
        assert META["computed"]["periods"][str(p)]["wet_pixels"] == with_depth[str(p)]


def test_meta_carries_disclaimer_and_limitations() -> None:
    assert META["disclaimer"].startswith("Independent screening study using public data.")
    text = " ".join(META["limitations"])
    for words in ("no flood protection", "500 km²", "GloFAS v4.0", "licence"):
        assert words in text
    assert META["how_computed"].endswith("docs/flood/reports/MZ1-jrc-hazard.md")


def test_reference_is_the_wet_cells_of_the_100_year_image() -> None:
    ref = META["reference"]
    depth = _layer("depth-country")
    cells = pm.png_read((DATA / depth["files"]["100"]).read_bytes())
    first = np.cumsum([0, *map(int, depth["grid"]["row_repeats"])])[:-1]
    assert int(np.count_nonzero(cells[first])) == ref["value"]
    assert ref["value"] == META["computed"]["periods"]["100"]["wet_cells_1km"]
    wet = [META["computed"]["periods"][str(p)]["wet_cells_1km"] for p in PERIODS]
    assert wet == sorted(wet)  # a rarer flood wets no fewer cells


# ---------------------------------------------------------------------------- site check
def test_site_check_passes_and_reports_faults(tmp_path: Path) -> None:
    assert pm.faults(DATA, paths.ROOT) == []
    copy = tmp_path / "data"
    shutil.copytree(DATA, copy)
    (copy / "chokwe_rp20.png").unlink()
    (copy / "stray.png").write_bytes(b"")
    meta = json.loads((copy / "meta.json").read_text(encoding="utf-8"))
    meta["from_record"][0]["value"] += 1
    (copy / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    found = pm.faults(copy, paths.ROOT)
    assert any("missing" in f and "chokwe_rp20.png" in f for f in found)
    assert any("not in layers.json" in f and "stray.png" in f for f in found)
    assert any("differs from m1.json" in f for f in found)
