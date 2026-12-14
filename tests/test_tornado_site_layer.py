"""Stage T.1 on the hail page: tornado plant layer, card and registry entries (offline)."""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from crc_lab.tornado import site_layer as sl

TOKENS = ":root { --c0: #86b6ef; --c1: #5598e7; --c2: #2a78d6; --c3: #1c5cab; --c4: #0d366b; }"


def _row(i: int, p2: float) -> dict:
    row = {
        "asset_id": f"eia-{i}",
        "name": f"Plant {i}",
        "latitude": 30.0 + i / 10,
        "longitude": -98.0,
        "area_source": "polygon",
        "radius_km": 0.5,
        "box_centre": [30.0, -98.0],
    }
    for k in range(5):
        p = p2 * 4 ** (2 - k) if k < 4 else 0.0
        row[f"p_ge_ef{k}"] = p
        row[f"empirical_p_ge_ef{k}"] = p * 1.1
    row["f_era_p_ge_ef2"] = p2 / 2
    row["full_width_p_ge_ef2"] = p2 * 2
    return row


def _inputs(tmp_path: Path) -> Path:
    folder = tmp_path / "tornado"
    folder.mkdir()
    rows = [_row(i, p) for i, p in enumerate([1e-5, 2e-5, 5e-5, 1e-4, 3e-4, 1e-3])]
    pq.write_table(pa.Table.from_pylist(rows), folder / "plant_crossing.parquet")
    fit = {"fitted_by": "crc-framework"}
    summary = {
        "built_at": "2026-12-13T00:00:00+00:00",
        "versions": {"crc-sdk": "1.2.0", "crc-framework": "1.2.0"},
        "extent": "texas",
        "centred": True,
        "plants": len(rows),
        "counts": {
            "2007-2025": {"total": 3, "by_rating": {"EF0": 3}},
            "1995-2006": {"total": 1, "by_rating": {"F0": 1}},
        },
        "models": {"main": [{"width_weibull": fit, "length_weibull": {"fitted_by": "scipy"}}]},
    }
    (folder / "summary.json").write_text(json.dumps(summary))
    card = {
        "source": {"url": "https://example/x.csv", "retrieved_at": "2026-12-13T22:14:12Z"},
        "licence": "public domain",
        "attribution": "NOAA/NWS Storm Prediction Center",
        "coverage": summary["counts"],
        "known_biases": ["ratings from damage"],
        "placeholders": ["EFU counted as EF0 [P]"],
        "derived": "per plant",
    }
    (folder / "plant_crossing.card.json").write_text(json.dumps(card))
    return folder


def test_formatting() -> None:
    assert sl.one_in(1 / 5321) == "1 in 5,300 years"
    assert sl.percent(0.000188) == "0.019%"
    assert sl.both(0.0).startswith("0: no track")
    assert sl.token_colours(TOKENS)[0] == [0x86, 0xB6, 0xEF]


def test_generator_writes_layer_card_and_registry(tmp_path: Path) -> None:
    folder = _inputs(tmp_path)
    site = tmp_path / "site"
    registry = tmp_path / "layers.json"
    original = {
        "sources": [{"id": "gust_regions"}, {"id": "study_area"}],
        "layers": [{"id": "gust_region_plants"}, {"id": "study_area"}],
    }
    registry.write_text(json.dumps(original, indent=2))
    tokens = tmp_path / "tokens.css"
    tokens.write_text(TOKENS)
    args = ["--tornado", str(folder), "--site", str(site), "--registry", str(registry)]
    assert sl.main([*args, "--tokens", str(tokens)]) == 0

    geo = json.loads((site / "plants.geojson").read_text())
    feats = geo["features"]
    assert len(feats) == 6
    top = feats[0]["properties"]  # sorted by P(>=EF2), largest first
    assert top["p_ge_ef2"] == 1e-3 and top["ef2"] == "0.1% · 1 in 1,000 years"
    assert top["empirical_ef2"].endswith("1 in 910 years")
    assert top["ef4"].startswith("0: no track")
    assert top["color"] == [0x0D, 0x36, 0x6B] and feats[-1]["properties"]["color"][0] == 0x86
    legend = geo["legend"]
    assert sum(c["n"] for c in legend["classes"]) == 6
    assert "regional screening" in legend["unit"] and "6 plants" in legend["unit"]
    assert "2007–2025" in legend["unit"]

    card = json.loads((site / "card.json").read_text())
    assert card["coverage"]["plants"] == 6 and card["versions"]["crc-sdk"] == "1.2.0"
    assert card["weibull_check"]["box_wide_fits_by_fitter"] == {"crc-framework": 1, "scipy": 1}
    assert any("centred" in b for b in card["known_biases"])
    assert card["source"]["retrieved_at"].startswith("2026-12-13")

    text = registry.read_text()
    assert not text.endswith("\n")
    reg = json.loads(text)
    assert [s["id"] for s in reg["sources"]] == ["gust_regions", "tornado", "study_area"]
    assert [x["id"] for x in reg["layers"]] == [
        "gust_region_plants",
        "tornado_plants",
        "study_area",
    ]
    assert "6 plants" in reg["sources"][1]["coverage"]
    # a second run replaces the entries in place
    assert sl.main([*args, "--tokens", str(tokens)]) == 0
    assert registry.read_text() == text
