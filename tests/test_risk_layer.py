"""The Risk tab's data files: class breaks, and the committed files against each other."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from crc_lab import risk_layer

SITE = Path(__file__).resolve().parents[1] / "site" / "data" / "assets"


def test_nice_rounds_to_the_series() -> None:
    assert risk_layer.nice(0.118) == 0.1
    assert risk_layer.nice(0.26) == 0.3
    assert risk_layer.nice(640.0) == 700.0
    assert risk_layer.nice(0.0) == 0.0


def test_class_breaks_increase_and_stay_inside_the_data() -> None:
    values = [0.01 * i for i in range(1, 200)] + [None, 0.0]
    breaks = risk_layer.class_breaks(values)
    assert 1 <= len(breaks) <= 4
    assert breaks == sorted(set(breaks))
    assert min(v for v in values if v) < breaks[0] and breaks[-1] < max(v for v in values if v)
    assert risk_layer.class_breaks([None, 0.0]) == []
    assert risk_layer.class_breaks([5.0] * 10) == []  # one value: no break lies inside the data


def test_committed_plant_files_agree() -> None:
    payload = json.loads((SITE / "plants.json").read_text())
    detail = json.loads((SITE / "plants_detail.json").read_text())
    plants = payload["plants"]
    assert payload["totals"]["plants"] == len(plants) == len(detail)
    assert payload["totals"]["loss_usd"] == sum(p["loss_usd"] for p in plants)
    assert payload["totals"]["loss_usd_c"] == sum(p["loss_usd_c"] or 0 for p in plants)
    for key in ("v1_usd", "v1_100_usd", "v0r_usd", "v0r_100_usd", "comp_usd"):
        assert payload["totals"][key] == sum(p[key] for p in plants)
    ids = [m["id"] for m in payload["measures"]]
    # S-e: v1 (radar) first, the page opens on it; the report-based v0 measures stay
    assert ids[:2] == ["v1_usd", "v1_ratio"] and len(set(ids)) == len(ids)
    assert {"loss_ratio", "loss_usd", "p2in", "radar_days"} <= set(ids)
    by_id = {m["id"]: m for m in payload["measures"]}
    assert not by_id["v1_usd"]["has_basis"] and not by_id["v1_ratio"]["has_basis"]
    assert by_id["loss_usd"]["has_basis"] and "v0" in by_id["loss_usd"]["label"]
    assert "v1" in by_id["v1_usd"]["label"] and payload["v1"]["label"] == "regional screening"
    for m in payload["measures"]:
        assert m["breaks"] == sorted(set(m["breaks"])) and 1 <= len(m["breaks"]) <= 4
        values = [p[f] * m["scale"] for p in plants for f in m["fields"] if p[f] is not None]
        assert min(values) < m["breaks"][0] and m["breaks"][-1] < max(values)
        assert m["has_basis"] == (m["fields"][0] != m["fields"][1])
        assert len(m["fields"]) == 3
    for p in plants:
        d = detail[p["id"]]
        assert d["circle"]["reports"] == len(d["reports"]) == p["reports"]
        assert bool(d["outline"]) == p["polygon"]
        assert set(d["hail_days"]) == {"reports", "reports_corrected", "mrms", "signatures"}
        assert d["more"]["hail_size_largest_mm"] == max(r[2] for r in d["reports"])
        assert len(d["curve"]["d_mm"]) == len(d["curve"]["damage_ratio"])
        assert d["curve"]["damage_ratio"] == sorted(d["curve"]["damage_ratio"])
        assert len(d["curve"]["v1_damage_ratio"]) == len(d["curve"]["d_mm"])
        assert p["v1_ratio"] == pytest.approx(p["v1_usd"] / p["value"], rel=1e-4, abs=1e-6)
        assert p["v1_100_usd"] >= p["v1_usd"] >= 0 and p["v0r_usd"] >= 0
        # the composite holds the hail v1 loss on modules plus wind and tornado
        assert p["comp_usd"] == pytest.approx(
            p["comp_hail_usd"] + p["comp_wind_usd"] + p["comp_tornado_usd"], abs=2
        )
        if p["factor"] is not None:
            assert p["factor_warning"] == (p["factor"] > payload["factor_warning_above"])
            assert p["loss_ratio_c"] == pytest.approx(p["loss_ratio"] * p["factor"], rel=0.02)


def test_plant_curves_match_the_curve_module_at_the_spec_vector() -> None:
    from crc_lab.impacts import hail_curves as hc

    payload = json.loads((SITE / "plants.json").read_text())
    detail = json.loads((SITE / "plants_detail.json").read_text())
    tracker = next(
        p for p in payload["plants"] if p["mount"] == "tracker" and p["glass"] == "glass_glass_2.0"
    )
    curve = detail[tracker["id"]]["curve"]
    at_50 = curve["damage_ratio"][curve["d_mm"].index(50.0)]
    assert at_50 == pytest.approx(hc.pv_plant_hail(50.0), abs=1e-5)


def test_plant_v1_curves_match_the_v1_module() -> None:
    """The shipped v1 curve is pv_plant_hail_v1's main case with the plant's glass, mounting and
    tilt and the gust given hail recorded in plants.json (as Stage R builds its impacts)."""
    import numpy as np

    from crc_lab.impacts import pv_hail_v1 as v1

    payload = json.loads((SITE / "plants.json").read_text())
    detail = json.loads((SITE / "plants_detail.json").read_text())
    g = payload["v1"]["gust_given_hail"]
    gusts = v1.Gusts.from_table(g["share_below_floor"], g["peak_quantiles_ms"], g["floor_ms"])
    tracker = next(
        p for p in payload["plants"] if p["mount"] == "tracker" and p["glass"] == "glass_glass_2.0"
    )
    curve = detail[tracker["id"]]["curve"]
    case = v1.Case(glass_class=tracker["glass"])
    expected = v1.damage_ratio(np.asarray(curve["d_mm"]), case, gusts)
    assert curve["v1_damage_ratio"] == pytest.approx(list(expected), abs=1e-5)


def test_plant_totals_match_report_13() -> None:
    """The Risk tab's v1, radar v0 and composite totals are report 13's, to per-plant rounding."""
    payload = json.loads((SITE / "plants.json").read_text())
    report_file = SITE.parents[2] / "docs" / "reports" / "13-statewide.data.json"
    report = json.loads(report_file.read_text())
    totals, n = payload["totals"], payload["totals"]["plants"]
    assert totals["v1_usd"] == pytest.approx(report["plants"]["state"]["v1_eal_usd"], abs=n)
    assert totals["v0r_usd"] == pytest.approx(report["plants"]["state"]["v0_eal_usd"], abs=n)
    assert totals["comp_usd"] == pytest.approx(report["composite"]["state"]["eal_usd"], abs=n)


def test_missing_statewide_files_stop_with_the_command(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="just statewide"):
        risk_layer.build(tmp_path, tmp_path / "events.parquet", tmp_path, tmp_path)
    (tmp_path / risk_layer.V1_TABLE).parent.mkdir(parents=True)
    import pyarrow as pa
    import pyarrow.parquet as pq

    pq.write_table(pa.table({"asset_id": ["x"]}), tmp_path / risk_layer.V1_TABLE)
    (tmp_path / risk_layer.V1_SUMMARY).write_text("{}")
    with pytest.raises(SystemExit, match="just components texas"):
        risk_layer.build(tmp_path, tmp_path / "events.parquet", tmp_path, tmp_path)


def same(a: object, b: object) -> None:
    """Equal structure, numbers equal to 1e-6 relative."""
    if isinstance(a, dict) and isinstance(b, dict):
        assert a.keys() == b.keys()
        for key in a:
            same(a[key], b[key])
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b)
        for x, y in zip(a, b, strict=True):
            same(x, y)
    elif isinstance(a, float) or isinstance(b, float):
        assert a == pytest.approx(b, rel=1e-6, abs=1e-12)
    else:
        assert a == b


REPORT13 = SITE.parents[2] / "docs" / "reports" / "13-statewide.data.json"


def built_curves() -> dict:
    v1_meta = json.loads((SITE / "plants.json").read_text())["v1"]
    return risk_layer.curves_payload(v1_meta, REPORT13)


def test_curves_file_matches_the_curve_module() -> None:
    from crc_lab.impacts import hail_curves as hc

    built = built_curves()
    # the committed file was built on another machine: floats may differ in the last digit
    same(json.loads((SITE / "curves.json").read_text()), json.loads(json.dumps(built)))
    i = built["d_mm"].index(50.0)
    defaults = built["solar"]["defaults"]
    key = f"{defaults['stow_tilt_deg']}|{defaults['p_stow']:g}"
    assert built["solar"]["plant"][defaults["glass_class"]][key][i] == pytest.approx(
        hc.pv_plant_hail(50.0), rel=1e-5
    )
    assert built["buildings"]["swiss"]["damage_ratio"][i] == pytest.approx(
        hc.bld_hail_swiss(50.0), rel=1e-5
    )
    assert built["solar"]["meta"]["placeholders"] == [
        "stow_tilt_deg",
        "p_stow",
        "module_cost_share",
    ]


def test_curves_file_v1_block_matches_pv_hail_v1() -> None:
    """The Methods tab's v1 curves are pv_hail_v1.damage_ratio on the gust given hail of
    plants.json; the main case equals the Risk tab's plant curve (Case with the file's stow
    chance)."""
    import numpy as np

    from crc_lab.impacts import pv_hail_v1 as v1

    shipped = json.loads((SITE / "curves.json").read_text())
    c = shipped["v1"]
    meta = json.loads((SITE / "plants.json").read_text())["v1"]
    g = meta["gust_given_hail"]
    gusts = v1.Gusts.from_table(g["share_below_floor"], g["peak_quantiles_ms"], g["floor_ms"])
    d = np.asarray(shipped["d_mm"])
    assert c["curve_id"] == "pv_plant_hail_v1" and c["main"]["p_stow"] == meta["p_stow"]["p_stow"]
    assert {0.0, 1.0, c["main"]["p_stow"]} <= set(c["stow_chances"])
    assert c["directions"] == ["uniform", "sheltered_side", "away"]
    assert set(c["plant"]) == set(v1.load()["glass_classes"]) == set(c["glass"])
    for glass, by_dir in c["plant"].items():
        assert list(by_dir) == c["directions"]
        for direction, curves in by_dir.items():
            assert len(curves) == len(c["stow_chances"])
            for p, ys in zip(c["stow_chances"], curves, strict=True):
                assert len(ys) == len(d)
                if p in (0.0, 1.0) or glass == c["main"]["glass_class"]:
                    case = v1.Case(glass_class=glass, p_stow=p, direction=direction)
                    expected = v1.damage_ratio(d, case, gusts)
                    assert ys == pytest.approx(list(expected), rel=1e-5, abs=1e-9)
    main = c["plant"][c["main"]["glass_class"]][c["main"]["direction"]]
    main = main[c["stow_chances"].index(c["main"]["p_stow"])]
    risk_tab = v1.damage_ratio(d, v1.Case(glass_class=c["main"]["glass_class"]), gusts)
    assert main == pytest.approx(list(risk_tab), rel=1e-5, abs=1e-9)
    # v0 comparison: the two classes v0 has map to its curves in the same file
    for info in c["glass"].values():
        assert info["v0"] is None or info["v0"] in shipped["solar"]["plant"]


def test_curves_file_statewide_facts_are_report_13s() -> None:
    shipped = json.loads((SITE / "curves.json").read_text())["statewide"]
    report = json.loads(REPORT13.read_text())
    check = report["s_a_check"]
    assert shipped["synthetic_years"] == report["event_set"]["synthetic_years"]
    assert [b["band"] for b in shipped["bands"]] == [b["band"] for b in report["bands"]]
    assert (
        shipped["s_a_check"]["south_share_at_or_below_median"]
        == (check["south_no_lightning"]["share_at_or_below_conversion"]["0.5"])
    )
    assert (
        shipped["s_a_check"]["north_share_at_or_below_median"]
        == (check["north_main"]["share_at_or_below_conversion"]["0.5"])
    )


def test_regional_rate_is_reports_over_reporting_weighted_area() -> None:
    import numpy as np

    from crc_lab.assets import regional

    # two cells of 250 km2: one reports everything, one reports a quarter; 30 years; 150 reports
    rate = regional.regional_rate(150, np.array([1.0, 0.25]), np.array([250.0, 250.0]), 30)
    assert rate == pytest.approx(150 / (30 * (250 + 62.5)))
    assert regional.regional_rate(0, np.array([0.5]), np.array([250.0]), 30) == 0.0
    assert regional.regional_rate(10, np.array([0.0]), np.array([250.0]), 30) == 0.0
    payload = json.loads((SITE / "plants.json").read_text())
    by_region: dict[str, set[float]] = {}
    detail = json.loads((SITE / "plants_detail.json").read_text())
    for p in payload["plants"]:
        by_region.setdefault(p["region"], set()).add(
            detail[p["id"]]["region"]["rate_per_100km2_year"]
        )
    assert all(len(rates) == 1 for rates in by_region.values())  # one rate per region
