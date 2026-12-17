"""FABDEM stays local: the M5 guard against FABDEM-derived numbers and the local reference command
(offline; owner's decision of 16 Dec 2026)."""

from __future__ import annotations

from pathlib import Path

import pytest

# ---------------------------------------------------------------------------- FABDEM stays local
_GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX")


@pytest.fixture
def no_git_env(monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    for k in list(os.environ):
        if k.startswith("GIT_"):
            monkeypatch.delenv(k, raising=False)
    for k in _GIT_VARS:
        monkeypatch.delenv(k, raising=False)


def test_fabdem_leaks_finds_keys_and_numbers() -> None:
    from flood_lab.mozambique import fabdem_local as fl

    doc = {
        "numbers": {"benchmark_fabdem": {"glo30_minus_fabdem": {"mean_m": 0.25}}},
        "notes": ["GLO-30 minus FABDEM has a mean of 0.25 m"],
        "figures": ["$FLOOD_CACHE/mozambique/m5/benchmark/m5_fabdem_difference.png"],
    }
    found = fl.leaks(doc, "| corrected_minus_fabdem | 0.021 | 0.736 |\nno number here\n")
    assert any("record key numbers.benchmark_fabdem" in f for f in found)
    assert any("notes[0]" in f for f in found)
    assert any("figures[0]" in f for f in found)
    assert "report line 1" in found
    assert not any("report line 2" in f for f in found)


def test_fabdem_leaks_allow_the_not_used_line() -> None:
    from flood_lab.mozambique import fabdem_local as fl

    assert not any(
        ch.isdigit()
        for ch in fl.NOT_USED_LINE.replace("4.0", "").replace("16", "").replace("2026", "")
    )
    doc = {
        "numbers": {"terrain_note": fl.NOT_USED_LINE, "terrain": {"mean_m": 0.4}},
        "notes": [fl.NOT_USED_LINE, "FABDEM v1-2, CC BY-NC-SA 4.0"],
        "checks": [{"name": "benchmark_not_shipped", "value": 0}],
    }
    assert fl.leaks(doc, f"## 2. Terrain\n\n{fl.NOT_USED_LINE}\n| x | 1.5 |\n") == []


def test_committed_m5_record_and_report_hold_no_fabdem_number() -> None:
    import json

    from flood_lab import paths
    from flood_lab.checks import m5_domain_terrain as m5
    from flood_lab.mozambique import fabdem_local as fl

    doc = json.loads((paths.RECORDS / "m5.json").read_text(encoding="utf-8"))
    assert fl.leaks(doc, m5.REPORT.read_text(encoding="utf-8")) == []


def test_fabdem_local_refuses_docs_and_site(no_git_env: None) -> None:
    from flood_lab import paths
    from flood_lab.mozambique import fabdem_local as fl

    for bad in (
        paths.ROOT / "docs" / "flood" / "fabdem",
        paths.ROOT / "site" / "flood" / "data",
        fl.main_checkout() / "docs" / "x",
        fl.main_checkout() / "site",
        paths.ROOT / "local" / ".." / "site" / "x",
        Path("/tmp/fabdem-anywhere"),
    ):
        with pytest.raises(ValueError, match="refused"):
            fl.safe_out(bad)
        with pytest.raises(ValueError, match="refused"):
            fl.main(["--out", str(bad)])
        with pytest.raises(ValueError, match="refused"):
            fl.run(bad)
    assert fl.safe_out(fl.default_out()) == fl.default_out().resolve()
    assert fl.default_out().parts[-3:] == ("local", "mozambique", "fabdem")


def test_fabdem_local_needs_the_archive(
    no_git_env: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from flood_lab.mozambique import fabdem_local as fl

    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path / "cache"))
    out = tmp_path / "cache" / "mozambique" / "m5" / "benchmark" / "local"
    assert fl.main(["--out", str(out)]) == 1
    assert not out.exists()


def test_fabdem_window_is_small_and_on_chokwe() -> None:
    from flood_lab.mozambique import domain as dm
    from flood_lab.mozambique import fabdem_local as fl

    w, s, e, n = fl.window_bounds()
    town = dm.point("Chókwè")
    assert e - w == pytest.approx(0.25) and n - s == pytest.approx(0.25)
    assert (w + e) / 2 == pytest.approx(town.lon) and (s + n) / 2 == pytest.approx(town.lat)
    assert fl.members((w, s, e, n)) == ["S25E032_FABDEM_V1-2.tif", "S25E033_FABDEM_V1-2.tif"]


def test_fabdem_leaks_finds_file_names() -> None:
    from flood_lab.mozambique import fabdem_local as fl

    found = fl.leaks({"figures": ["docs/flood/figures/m5/fabdem.png"]})
    assert found == ["record text at figures[0]"]
    assert fl.leaks({}, "![x](fabdem_difference.png)") == ["report line 1"]
