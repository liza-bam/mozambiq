"""M1: the check's record, built on a synthetic publisher folder with crc-sdk stood in (offline).

crc-sdk is replaced by a stand-in that answers with the reader's own counts, so the test checks
the record's shape, the agreement logic and the honesty rules (not obtained, not judged), not
crc-sdk.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pytest
from m1_fixtures import publisher
from shapely.geometry import box

from flood_lab import gallery
from flood_lab.checks import m1_jrc_hazard as m1
from flood_lab.mozambique import boundary
from flood_lab.reference import jrc_maps


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    root = publisher(tmp_path / "jrc")
    geometry = box(0.1, -0.9, 0.9, -0.1)
    adm1 = {f"P{i}": box(0.1, -0.9, 0.9, -0.1) for i in range(10)} | {
        "Gaza": box(0.1, -0.5, 0.5, -0.1)
    }
    gdb = tmp_path / "cod.zip"
    gdb.write_bytes(b"x")
    found = boundary.Boundaries(geometry, adm1, {
        "file": {"path": str(gdb), "url": "https://example.invalid/cod.zip"},
        "licence": {"id": "cc-by-igo"}, "dataset_date": "d", "resource": {},
        "read": {"adm0": {}, "adm1": {}},
    })  # fmt: skip
    monkeypatch.setattr(m1, "jrc_root", lambda: root)
    monkeypatch.setattr(m1.boundary_mod, "load", lambda live: found)
    monkeypatch.setattr(m1.crc, "folder", lambda: tmp_path / "crc")
    monkeypatch.setattr(m1.crc, "facts", lambda: {"version": "2.1.2", "return_periods": [10]})
    calls: list[Any] = []

    def stand_in(bounds, out, *, publisher=None, reuse=True):  # noqa: ANN001, ANN202
        calls.append(bounds)
        files = [root / jrc_maps.depth_name("ID1_S0_E0", p) for p in jrc_maps.PERIODS]
        ours = jrc_maps.summarise(files, bounds=bounds)["counts"]["all"]
        return {"bounds": list(bounds), "error": "", "rows": ours["deliverable"],
                "counts": {"requested": ours["wet"], "produced": ours["deliverable"],
                           "skipped": ours["decreasing"], "no_data": 0},
                "diagnostic_codes": {"dry_pixels": 1} if ours["dry"] else {},
                "seconds": 1.0, "peak_mb": 100.0}  # fmt: skip

    monkeypatch.setattr(m1.crc, "run_piece", stand_in)
    return {"root": root, "calls": calls}


def args(**kw: Any) -> argparse.Namespace:
    return argparse.Namespace(**({"area": "country", "pieces": None, "sample": None,
                                  "offline": True} | kw))  # fmt: skip


def test_record_shape_and_verdicts(
    setup: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(m1, "JRC_STAGED", tmp_path / "no-staged-rerun.json")  # not the repo's
    record = m1.build(args())
    document = record.document()
    assert gallery.record_faults(document, "m1") == []
    assert gallery.condition_faults(document, "m1") == []
    verdicts = {c.name: c.passed for c in record.checks}
    assert verdicts["versions"] is True
    assert verdicts["tiles_cover_boundary"] is True
    assert verdicts["seven_return_periods"] is True
    assert verdicts["reader_all_tiles"] is True
    assert verdicts["agreement_test_box"] is None  # the test box lies outside the toy tile
    assert verdicts["agreement_pieces"] is True
    assert verdicts["timing"] is True
    # no mask listing was stored and the server was not asked: not judged, and said why
    assert verdicts["masks_counted"] is None
    assert any("Permanent_WaterBodies" in n["what"] for n in record.numbers["not_obtained"])
    assert verdicts["jrc_regression"] is None and record.passed is None
    assert len(setup["calls"]) == 1 + 4  # the test box, then four pieces of 0.5 degrees
    country = record.numbers["reader_country"]
    assert country["deliverable"] + country["decreasing"] == country["wet"]
    assert record.write(tmp_path).exists()


def test_a_disagreeing_piece_fails(setup: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    honest = m1.crc.run_piece

    def off_by_one(bounds, out, **kw):  # noqa: ANN001, ANN202, ANN003
        run = honest(bounds, out, **kw)
        run["counts"]["skipped"] += 1
        return run

    monkeypatch.setattr(m1.crc, "run_piece", off_by_one)
    record = m1.build(args(pieces=2))
    verdicts = {c.name: c.passed for c in record.checks}
    assert verdicts["agreement_pieces"] is False and record.passed is False
    assert verdicts["timing"] is None  # two pieces are too few to extrapolate


def test_agrees_compares_all_four_counts() -> None:
    ours = {"deliverable": 5, "decreasing": 1, "wet": 6, "dry": 3}
    run = {
        "rows": 5,
        "counts": {"skipped": 1, "requested": 6},
        "diagnostic_codes": {"dry_pixels": 1},
    }
    assert m1.agrees(run, ours)["agree"]
    assert not m1.agrees(run | {"rows": 4}, ours)["agree"]
    assert not m1.agrees(run | {"diagnostic_codes": {}}, ours)["agree"]


def test_a_slow_country_read_falls_back_to_gaza(
    setup: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    honest = m1.crc.run_piece

    def slow(bounds, out, **kw):  # noqa: ANN001, ANN202, ANN003
        return honest(bounds, out, **kw) | {"seconds": 3000.0}

    monkeypatch.setattr(m1.crc, "run_piece", slow)
    record = m1.build(args())
    verdicts = {c.name: c.passed for c in record.checks}
    # over the limit, but the plan's fallback ran in full and agreed: the expected route passes
    assert verdicts["timing"] is True and verdicts["agreement_pieces"] is True
    timing = next(c for c in record.checks if c.name == "timing")
    assert "fallback taken" in timing.note
    assert any("Fallback" in note for note in record.notes)
    pieces = [row["piece"] for row in record.tables["pieces"]]
    assert len(pieces) == len(set(pieces)) == 4  # three before the stop, then Gaza's one more


def test_the_report_reads_its_numbers_from_the_record(setup: dict[str, Any]) -> None:
    record = m1.build(args())
    text = m1.report(record.document())
    country = record.numbers["reader_country"]
    assert f"deliverable {country['deliverable']:,}" in text
    assert "## Not obtained" in text and "Permanent_WaterBodies" in text


def _jrc_record(path, run_at, outcomes):
    path.parent.mkdir(parents=True, exist_ok=True)
    checks = [{"check": k, "outcome": v} for k, v in outcomes.items()]
    path.write_text(json.dumps({"run_at": run_at, "profile": "full", "checks": checks}))


def test_jrc_regression_reads_the_staged_rerun(tmp_path):
    from flood_lab.checks import m1_jrc_hazard as m1

    assert m1.jrc_regression_check(tmp_path).passed is None  # nothing staged: not judged
    _jrc_record(tmp_path / m1.JRC_PUBLISHED, "2026-12-12T00:00:00Z", {"a": "confirmed"})
    _jrc_record(tmp_path / m1.JRC_STAGED, "2026-12-15T00:00:00Z", {"a": "confirmed"})
    assert m1.jrc_regression_check(tmp_path).passed is True
    _jrc_record(tmp_path / m1.JRC_STAGED, "2026-12-15T00:00:00Z", {"a": "differs"})
    assert m1.jrc_regression_check(tmp_path).passed is False
    _jrc_record(tmp_path / m1.JRC_STAGED, "2026-12-01T00:00:00Z", {"a": "confirmed"})
    assert m1.jrc_regression_check(tmp_path).passed is None  # older than the accepted record
