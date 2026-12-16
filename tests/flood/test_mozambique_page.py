"""The Mozambique river flood page (flood_lab.page_mozambique): data and helpers, offline."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

import numpy as np
import pytest

from flood_lab import facts, paths
from flood_lab import page_mozambique as pm
from flood_lab.checks import m1_jrc_hazard as pm_m1
from flood_lab.mozambique import CHOKWE_EVENT_YEARS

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


def test_frame_mask_takes_cells_whose_centre_is_inside() -> None:
    # a 4 x 4 grid of 1-degree cells over 0..4 E, 0..4 N; centres at 0.5, 1.5, 2.5, 3.5
    cut = pm.frame_mask((0.0, 0.0, 4.0, 4.0), (4, 4), (1.0, 1.0, 3.0, 2.6))
    expected = np.zeros((4, 4), dtype=bool)
    expected[1:3, 1:3] = (
        True  # rows from the north: centres 3.5, 2.5, 1.5, 0.5; 2.5 and 1.5 are inside
    )
    assert (cut == expected).all()


def test_frame_images_are_the_country_images_less_the_chokwe_image() -> None:
    depth, water = _layer("depth-country"), _layer("water-country")
    grid = depth["grid"]
    cut = pm.frame_mask(
        depth["bounds"], (grid["rows"], grid["cols"]), _layer("depth-chokwe")["bounds"]
    )
    assert cut.any() and not cut.all()
    rows = pm.expand_rows(cut.astype(np.uint8), [int(r) for r in grid["row_repeats"]]).astype(bool)
    pairs = [(depth["files"][p], depth["frame_files"][p]) for p in depth["files"]]
    pairs.append((water["file"], water["frame_file"]))
    for full, frame in pairs:
        a = pm.png_read((DATA / full).read_bytes())
        b = pm.png_read((DATA / frame).read_bytes())
        assert a.shape == b.shape, frame
        assert (b[rows] == 0).all(), frame  # nothing left under the 90 m image
        assert (b[~rows] == a[~rows]).all(), frame  # unchanged outside it
        assert (a[rows] != 0).any(), full  # the cut removed something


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
    (copy / "story_hero_country_rp20.png").unlink()
    shutil.copy(copy / "country_rp50.png", copy / "story_hero_country_rp50.png")  # light palette
    shutil.copy(copy / "country_rp10.png", copy / "social_story.png")  # wrong size and palette
    (copy / "stray.png").write_bytes(b"")
    meta = json.loads((copy / "meta.json").read_text(encoding="utf-8"))
    meta["from_record"][0]["value"] += 1
    (copy / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    found = pm.faults(copy, paths.ROOT)
    assert any("missing" in f and "chokwe_rp20.png" in f for f in found)
    assert any("not in layers.json" in f and "stray.png" in f for f in found)
    assert any("differs from m1.json" in f for f in found)
    assert any("missing" in f and "story_hero_country_rp20.png" in f for f in found)
    assert any("story_hero_country_rp50.png" in f and "dark tokens" in f for f in found)
    assert any("social_story.png" in f and "size" in f for f in found)
    assert any("social_story.png" in f and "palette" in f for f in found)


# ---------------------------------------------------------------------------- redesign fields
M2 = json.loads((paths.RECORDS / "m2.json").read_text(encoding="utf-8"))


def _periods() -> list[dict]:
    return [META["computed"]["periods"][str(p)] for p in PERIODS]


def test_land_is_area_less_permanent_water_and_grows_with_return_period() -> None:  # G1
    for p in _periods():
        assert p["land_km2"] == p["area_km2"] - p["area_in_permanent_water_km2"]
    land = [p["land_km2"] for p in _periods()]
    assert land == sorted(land)


def test_reference_area_comes_from_its_facts_file_and_the_ratios_follow() -> None:  # G2
    ref = META["reference_area"]
    assert {"name", "km2", "source_title", "source_url", "read_on", "ratio_100"} <= set(ref)
    source = facts.load(paths.FACTS / "cbs-netherlands-area.toml")
    land = source.fact("land_area")
    assert land is not None and land.outcome == "confirmed"
    assert f'"Land_218":{ref["km2"]}' in land.passage.replace(".0,", ",")
    assert ref["read_on"] == source.checked_on
    land100 = META["computed"]["periods"]["100"]["land_km2"]
    assert ref["ratio_100"] == round(land100 / ref["km2"], 1)
    for p in _periods():
        assert p["reference_ratio"] == round(p["land_km2"] / ref["km2"], 1)


def test_crc_call_is_the_code_that_ran_and_the_count_is_the_records() -> None:  # G3
    crc = META["crc"]
    box = RECORD["tables"]["test_box"]
    assert crc["matched_pixels"] == box["rows_crc_sdk"] == box["deliverable_reader"] == 110392
    assert box["agree"] and crc["box"] == box["bounds"] == list(pm_m1.TEST_BOX)
    assert crc["sdk_version"] == RECORD["software"]["crc-sdk"]
    assert crc["checked_on"] == RECORD["created_at"][:10]
    source = (paths.ROOT / crc["file"]).read_text(encoding="utf-8")
    first, last = crc["lines"]
    written = "\n".join(source.splitlines()[first - 1 : last])
    assert textwrap.dedent(written) == crc["call"]
    indent = written[: len(written) - len(written.lstrip())]
    assert textwrap.indent(crc["call"], indent) in source  # verbatim, as it stands in the file
    assert "JRC(product=JRC.Product.GLOFAS).select(" in crc["call"] and ".read()" in crc["call"]
    assert crc == {**crc, **pm.crc_call()}  # the committed page data is the current code


def test_exposure_is_the_m2_national_rows_and_infrastructure_has_no_value() -> None:  # G4
    e = META["exposure"]
    assert e["status"] == "done" and e["stage"] == "M2" and e["variant"] == "all_depths"
    assert e["permanent_water"] == "excluded" and "not applied" in e["spurious_depth_mask"]
    table = M2["tables"]["national_by_period"]
    keys = {"people": "people", "buildings": "buildings", "cropland": "cropland_ha"}
    items = {it["id"]: it for it in e["items"]}
    assert list(items) == ["people", "buildings", "cropland", "infrastructure"]
    for item_id, key in keys.items():
        for p in PERIODS:
            assert items[item_id]["values"][str(p)] == round(table[str(p)]["all_depths"][key])
    assert "values" not in items["infrastructure"] and "value" not in items["infrastructure"]
    assert "not computed" in items["infrastructure"]["note"].lower()
    caveats = " ".join(e["caveats"])
    assert M2["numbers"]["coverage"]["flagged"] == ["Cabo Delgado"] == e["buildings_incomplete_in"]
    assert "Cabo Delgado" in caveats and "Open Buildings v3" in caveats
    assert "rice not separated" in caveats
    # the story's and the map page's "Source:" link for the counts
    assert e["report"].endswith("/docs/flood/reports/MZ2-exposure.md")
    assert (paths.ROOT / "docs" / "flood" / "reports" / "MZ2-exposure.md").is_file()


def test_chokwe_land_grows_and_equals_a_hand_count_of_its_pixels() -> None:  # G6
    land = [p["chokwe_land_km2"] for p in _periods()]
    assert land == sorted(land) and land[0] > 0
    depth, water = _layer("depth-chokwe"), _layer("water-chokwe")
    grid = depth["grid"]
    first = np.cumsum([0, *map(int, grid["row_repeats"])])[:-1]
    wet = pm.png_read((DATA / depth["files"]["100"]).read_bytes())[first] > 0
    lake = pm.png_read((DATA / water["file"]).read_bytes())[first] > 0
    _, _, _, north = depth["bounds"]
    dy = grid["row_deg"]
    tops = north - np.arange(grid["rows"]) * dy
    r = pm.EARTH_RADIUS_KM
    row_km2 = (
        r * r * math.radians(dy) * np.abs(np.sin(np.radians(tops)) - np.sin(np.radians(tops - dy)))
    )
    by_hand = float(((wet & ~lake) * row_km2[:, None]).sum())
    assert round(by_hand) == META["computed"]["periods"]["100"]["chokwe_land_km2"]


def test_chokwe_events_are_the_requirements_three_floods() -> None:  # G7
    text = (paths.ROOT / "docs" / "flood" / "mozambique_requirements.md").read_text("utf-8")
    sentence = re.search(r"three observed floods at Chókwè on the Limpopo: ([^.]+)\.", text)
    assert sentence is not None
    years = [int(y) for y in re.findall(r"\b(\d{4})\b", sentence.group(1))]
    assert META["chokwe_events"] == years == list(CHOKWE_EVENT_YEARS)


def test_story_hero_images_are_the_country_images_in_the_dark_tokens() -> None:  # G8, step 6
    files = META["story_hero_files"]
    assert sorted(map(int, files)) == PERIODS
    assert META["story_hero"] == files["100"] == pm.STORY_HERO
    tokens = (paths.ROOT / "site" / "shared" / "tokens.css").read_text(encoding="utf-8")
    colours = pm.token_colours(tokens, pm.DARK_TOKENS)
    dark = [(0, 0, 0, 0)] + [(*pm.rgb(colours[t]), 255) for t in pm.DARK_TOKENS]
    for p in PERIODS:
        hero = (DATA / files[str(p)]).read_bytes()
        country = (DATA / _layer("depth-country")["files"][str(p)]).read_bytes()
        assert pm.png_palette(hero) == dark
        assert pm.png_size(hero) == pm.png_size(country)
        assert (pm.png_read(hero) == pm.png_read(country)).all()  # same cells, other colours
    light = pm.token_colours(tokens, pm.CLASS_TOKENS)
    assert set(colours.values()).isdisjoint(light.values())


# ---------------------------------------------------------------------------- social images
def test_pool_max_keeps_the_deepest_class_of_each_block() -> None:
    index = np.array([[0, 1, 0, 0], [2, 0, 0, 3], [0, 0, 0, 0], [0, 4, 0, 0]], dtype=np.uint8)
    assert pm.pool_max(index, 2, 2).tolist() == [[2, 3], [4, 0]]
    assert pm.pool_max(index, 1, 1).tolist() == [[4]]
    assert pm.pool_max(index, 4, 4).tolist() == index.tolist()


def test_social_image_lays_panels_side_by_side_on_the_background() -> None:
    palette = [(9, 9, 9, 255), (1, 1, 1, 255)]
    png = pm.social_image([np.ones((10, 5), np.uint8)] * 2, palette, (100, 30), margin=5, gap=4)
    assert pm.png_size(png) == (100, 30) and pm.png_palette(png) == palette
    canvas = pm.png_read(png)
    assert int(canvas.sum()) == 2 * 20 * 10  # two panels of 20 x 10, the rest background
    assert canvas[:5].sum() == 0 and canvas[-5:].sum() == 0
    with pytest.raises(ValueError, match="wide"):
        pm.social_image([np.ones((10, 50), np.uint8)], palette, (100, 30), margin=5, gap=4)


def test_social_images_are_drawn_from_the_page_images_in_the_tokens() -> None:
    tokens = (paths.ROOT / "site" / "shared" / "tokens.css").read_text(encoding="utf-8")
    names = [*pm.CLASS_TOKENS, pm.WATER_TOKEN, *pm.DARK_TOKENS, *pm.SOCIAL_BACKGROUND.values()]
    palettes = pm.social_palettes(pm.token_colours(tokens, names))
    panels = pm.social_panels(DATA)
    assert set(META["social"]) == {"map", "story"}
    for page, item in META["social"].items():
        png = (DATA / item["file"]).read_bytes()
        assert pm.png_size(png) == (1200, 630) == tuple(item["size"])
        assert png == pm.social_image(panels[page], palettes[page])


@pytest.mark.parametrize(("page", "html"), [("map", "index.html"), ("story", "story/index.html")])
def test_pages_name_their_social_image(page: str, html: str) -> None:
    text = (paths.ROOT / "site" / "mozambique" / html).read_text(encoding="utf-8")
    tag = lambda attr, name: re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)"', text)  # noqa: E731
    image = tag("property", "og:image")
    assert image and image.group(1).endswith(f"/mozambique/data/{META['social'][page]['file']}")
    assert image.group(1).startswith("https://")
    for name in ("og:title", "og:description", "og:url"):
        assert tag("property", name) and tag("property", name).group(1)
    card = tag("name", "twitter:card")
    assert card and card.group(1) == "summary_large_image"
    assert tag("property", "og:image:width").group(1) == "1200"
    assert tag("property", "og:image:height").group(1) == "630"
    # the alt text names the periods the generator drew (step 14), not others
    alt = tag("property", "og:image:alt").group(1)
    drawn = [PERIODS[0], 100, PERIODS[-1]] if page == "story" else [100]
    assert re.findall(r"\b(\d+)(?:,| and| years)", alt) == [str(p) for p in drawn]


# ---------------------------------------------------------------------------- satellite (M3)
def test_satellite_block_copies_the_m3_record() -> None:
    from flood_lab.checks import m3_chokwe_score as m3check

    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    sat = meta["satellite"]
    m3 = json.loads(pm.M3_RECORD.read_text(encoding="utf-8"))
    s = m3["tables"]["scores"][pm.SATELLITE_PRODUCT]
    best = s["best"][pm.EXPOSURE_VARIANT]
    row = s["rows"][f"{pm.EXPOSURE_VARIANT}/{best['period']}"]
    assert sat["period"] == best["period"] and sat["acquired"] == s["acquired"]
    for k, v in row["scores"].items():
        assert sat["scores"][k] == round(v, 3)
        assert sat["intervals"][k]["low"] <= sat["scores"][k] <= sat["intervals"][k]["high"]
    assert sat["terrain_fill"]["csi"] == round(s["terrain_fill"]["scores"]["csi"], 3)
    # the page's colours are M3's
    for _, key, _, token in pm.OUTCOMES:
        assert m3check.MAP_TOKENS[key] == token


def test_satellite_image_keeps_m3s_hits_misses_and_false_alarms() -> None:
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    m3 = json.loads(pm.M3_RECORD.read_text(encoding="utf-8"))
    s = m3["tables"]["scores"][pm.SATELLITE_PRODUCT]
    counts = s["rows"][f"{pm.EXPOSURE_VARIANT}/{s['best'][pm.EXPOSURE_VARIANT]['period']}"][
        "counts"
    ]
    figure = pm.png_read(pm.M3_OUTCOMES.read_bytes())
    for index, key in ((1, "hits"), (2, "misses"), (3, "false_alarms")):
        assert int((figure == index).sum()) == counts[key]  # M3's figure is its score
    page = pm.png_read((DATA / meta["satellite"]["image"]["file"]).read_bytes())
    assert set(np.unique(page)) <= {0, 1, 2, 3}
    assert page.shape[1] == figure.shape[1] and page.shape[0] >= figure.shape[0]
    w, s_, e, n = (
        meta["satellite"]["image"]["coordinates"][i][j] for i, j in ((0, 0), (2, 1), (1, 0), (0, 1))
    )
    b = m3["numbers"]["figure_crop"]["bounds"]
    assert all(math.isclose(x, y, abs_tol=1e-8) for x, y in zip((w, s_, e, n), b, strict=True))
