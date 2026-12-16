"""FR-16: no 2026 file may be readable by tuning code (Mozambique stage M6, offline).

Three guards, each tested here:

1. Static: every tuning module (``holdout.tuning_modules``: ``flood_lab/mozambique/tuning*.py``,
   ``flood_lab/mozambique/tune_*.py`` and ``flood_lab/checks/m8_*.py``) is scanned; it may not
   import a module that reads 2026 truth, name a hold-out path, or contain the year 2026.
2. Runtime: inside ``holdout.tuning_guard()`` any open of a file under a hold-out root raises
   ``PermissionError`` (a Python audit hook); outside it the same open works, so the scorer and
   the page code (M3, M9, the page) still read 2026 extents.
3. Layout: every M6 output about 2026 lies under a ``holdout_2026`` folder.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from flood_lab import paths
from flood_lab.mozambique import holdout as ho


def test_scan_flags_each_kind_of_violation() -> None:
    bad = textwrap.dedent(
        """
        from flood_lab.mozambique import ems
        import flood_lab.checks.m3_chokwe_score
        from flood_lab.mozambique.holdout import holdout_roots
        PATH = "site/flood/data/mozambique/m6/holdout_2026/x.geojson"
        YEAR = 2026
        """
    )
    found = ho.scan_source(bad, "tune_bad.py")
    kinds = sorted({v.kind for v in found})
    assert kinds == ["hold-out import", "hold-out path", "year 2026"]
    assert len([v for v in found if v.kind == "hold-out import"]) == 3


def test_scan_passes_clean_tuning_code() -> None:
    good = textwrap.dedent(
        """
        from flood_lab.mozambique import satellite
        from flood_lab.mozambique.holdout import tuning_guard
        EVENT = "2013"
        def score(extent):
            return extent.sum()
        """
    )
    assert ho.scan_source(good, "tune_ok.py") == []


def test_real_tuning_modules_hold_no_2026_reference() -> None:
    # Vacuous until M8 writes its tuning modules; then each must pass.
    modules = ho.tuning_modules(paths.ROOT / "src")
    violations = [v for m in modules for v in ho.scan_file(m)]
    assert violations == [], violations


def test_tuning_module_patterns_match_the_named_files(tmp_path: Path) -> None:
    src = tmp_path / "src"
    for rel in (
        "flood_lab/mozambique/tuning.py",
        "flood_lab/mozambique/tune_roughness.py",
        "flood_lab/checks/m8_tuning.py",
        "flood_lab/mozambique/satellite.py",
        "flood_lab/checks/m9_heldout.py",
    ):
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text("x = 1\n", encoding="utf-8")
    names = sorted(p.name for p in ho.tuning_modules(src))
    assert names == ["m8_tuning.py", "tune_roughness.py", "tuning.py"]


def test_guard_refuses_hold_out_reads_and_allows_others(tmp_path: Path) -> None:
    held = tmp_path / "holdout_2026" / "extent.geojson"
    held.parent.mkdir()
    held.write_text("{}", encoding="utf-8")
    other = tmp_path / "2013" / "extent.geojson"
    other.parent.mkdir()
    other.write_text("{}", encoding="utf-8")
    roots = [held.parent]
    with ho.tuning_guard(roots):
        assert other.read_text(encoding="utf-8") == "{}"
        with pytest.raises(PermissionError):
            held.read_text(encoding="utf-8")
        with pytest.raises(PermissionError):
            held.open("rb")
    # the scorer and page may read 2026 outside the guard
    assert held.read_text(encoding="utf-8") == "{}"


def test_default_roots_cover_ems_and_m6_hold_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    roots = [str(r) for r in ho.holdout_roots()]
    assert str(tmp_path / "mozambique" / "ems") in roots
    assert str(tmp_path / "mozambique" / "m6" / "holdout_2026") in roots
    assert (
        str(paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m6" / "holdout_2026") in roots
    )
    assert str(paths.ROOT / "site" / "flood" / "tests" / "records" / "m3.json") in roots
    assert ho.is_holdout(tmp_path / "mozambique" / "ems" / "a.zip")
    assert not ho.is_holdout(tmp_path / "mozambique" / "m6" / "2013" / "a.tif")


def test_m6_outputs_about_2026_sit_under_holdout() -> None:
    folder = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m6"
    if not folder.exists():
        pytest.skip("M6 outputs not built in this checkout")
    stray = [
        p
        for p in folder.rglob("*")
        if p.is_file()
        and "2026" in p.relative_to(folder).as_posix()
        and ho.HOLDOUT_DIR not in p.relative_to(folder).parts
    ]
    assert stray == []
