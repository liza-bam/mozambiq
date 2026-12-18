"""The results page of the Texas hail and wind study (``crc_lab.page_solar``, plan step P1).

Offline. Its figures are the report data files' own, its reference is the statewide v1 hail loss,
the committed results.json is current, and the page's script types no figure.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from crc_lab import page_solar

ROOT = Path(__file__).resolve().parents[1]


def _report(name: str) -> dict:
    return json.loads((ROOT / "docs" / "reports" / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built() -> dict:
    return page_solar.build(ROOT)


def test_lead_figures_are_the_reports(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    lead = {f["id"]: f for f in built["lead"]}
    assert lead["v1"]["value"] == r13["plants"]["state"]["v1_eal_usd"]
    assert lead["composite"]["value"] == r13["composite"]["state"]["eal_usd"]
    four = next(m for m in r13["measures"] if m["id"] == "M1+M2+M3+M4")
    assert lead["avoided"]["value"] == four["avoided_eal_usd"]
    ranges = [r["value"] for r in lead["v1"]["ranges"]]
    night = r13["night"]["hail_v1"]["state"]
    assert ranges == [r13["plants"]["state"]["v0_eal_usd"], night["mix"], night["night"]]


def test_reference_is_the_statewide_v1_hail_loss(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    assert built["reference"]["value"] == r13["plants"]["state"]["v1_eal_usd"]
    assert built["reference"]["id"] == built["lead"][0]["id"]


def test_bands_regions_and_hazards_add_up(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    state = r13["composite"]["state"]
    assert sum(b["eal_usd"] for b in built["bands"]) == pytest.approx(state["eal_usd"], rel=1e-12)
    assert sum(b["plants"] for b in built["bands"]) == state["plants"]
    assert sum(r["eal_usd"] for r in built["regions"].values()) == pytest.approx(
        state["eal_usd"], rel=1e-12
    )
    assert {h["id"]: h["eal_usd"] for h in built["hazards"]} == state["by_hazard"]
    assert built["portfolio"]["plants"] == state["plants"]


def test_measures_are_report_13s_with_report_12s_factors(built: dict) -> None:
    r12, r13 = _report("12-measures.data.json"), _report("13-statewide.data.json")
    rows = {m["id"]: m for m in built["measures"]["rows"]}
    assert list(rows) == [m["id"] for m in r13["measures"]]
    af = r12["annuity_factors"]["7pct"]
    for m in r13["measures"]:
        row = rows[m["id"]]
        assert row["avoided_eal_usd"] == m["avoided_eal_usd"]
        assert row["break_even_c_per_w_ac"]["20"] == pytest.approx(
            m["break_even_c_per_w_ac_7pct_20y"], rel=1e-12
        )
        ratio = row["break_even_c_per_w_ac"]["30"] / row["break_even_c_per_w_ac"]["15"]
        assert ratio == pytest.approx(af["30"] / af["15"], rel=1e-12)
    # in the study area, report 12's own break-evens over 15 and 30 years follow the same factors
    for m in r12["measures"]:
        be = m["break_even_c_per_w_ac"]["7pct"]
        assert be["15"] / be["20"] == pytest.approx(af["15"] / af["20"], rel=1e-9)
    assert rows["M2"]["costs"] and rows["M4"]["costs"] and rows["M1"]["costs"] == []
    assert rows["M2"]["pays"] is True and rows["M1"]["pays"] is None


def test_title_is_one_constant_and_the_header_entry(built: dict) -> None:
    header = (ROOT / "site" / "shared" / "site-header.js").read_text(encoding="utf-8")
    assert built["title"] == page_solar.TITLE
    assert f'id: "solar", name: "{page_solar.TITLE}"' in header


def test_committed_results_are_current() -> None:
    assert page_solar.faults(ROOT) == []


#: a figure typed into the page: dollars, a percentage with decimals, or millions and billions
TYPED = re.compile(r"\$\s?\d|\d+\.\d+\s?%|\d[\d,.]*\s?(?:M|B)\b")


@pytest.mark.parametrize("name", ["solar.js", "index.html"])
def test_page_types_no_figure(name: str) -> None:
    text = (ROOT / "site" / "solar" / name).read_text(encoding="utf-8")
    assert not TYPED.findall(text)
