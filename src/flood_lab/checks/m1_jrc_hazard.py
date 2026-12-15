"""M1 check: JRC river flood maps for Mozambique, through crc-sdk and the independent reader.

    uv run --extra flood python -m flood_lab.checks.m1_jrc_hazard [--area country|gaza]
        [--pieces N] [--sample N] [--offline]

Mozambique stage M1 (docs/flood/mozambique_implementation_plan.md; requirements FR-2, FR-3,
FR-4). Runs, in order:

1. the national (ADM0) and provincial (ADM1) boundaries from COD-AB (``mozambique.boundary``);
2. the publisher's README, tile index and stored directory page; which tiles meet ADM0 and
   whether they cover it; the seven return periods listed for each;
3. the independent reader (``reference.jrc_maps``) on every tile whose seven depth files are held
   or, when the JRC server answers, fetched; the permanent-water and spurious-depth masks when
   held or fetched; counts per tile, inside ADM0, with and without each mask;
4. crc-sdk on the test box of check 0 (Chókwè and Guijá) and on pieces of 0.5 degrees
   (``sources.jrc_mozambique``), each in a child process timed and measured; every piece is
   compared, in counts, with the reader on the same box, and a piece crc-sdk returns empty is
   checked against the publisher's files (finding CRC-024-JRC).

When the JRC server does not answer, crc-sdk reads the local copy of the publisher's files
(``data/cache/flood/mozambique/jrc/``) and only pieces whose tiles are held are read; the record
says so. Writes ``site/flood/tests/records/m1.json``. Nothing is typed: a count that could not be
computed is listed under ``not_obtained`` with the reason.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from flood_lab import cache, net, paths
from flood_lab.mozambique import boundary as boundary_mod
from flood_lab.mozambique import jrc_files
from flood_lab.mozambique import pieces as grid
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.reference import jrc_maps
from flood_lab.sources import jrc_mozambique as crc

RECORD_ID = "m1"
#: check 0's box (M0 inventory section 1): Chókwè and Guijá, inside tile ID153_S20_E30
TEST_BOX = (32.85, -24.70, 33.15, -24.35)
#: Gaza province plus a sample of pieces when crc-sdk is too slow for the country (plan fallback)
FALLBACK_SAMPLE = 10
#: one pixel of 3 arc-seconds (README D02), in square degrees: the coverage tolerance
PIXEL_SQ_DEG = (3 / 3600) ** 2
SEED = 20261215
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)


def jrc_root() -> Path:
    return jrc_files.folder()


def _relative(path: Path) -> str:
    """A path without the machine's own folders: from the repository, else from the cache."""
    for base, prefix in ((paths.ROOT, ""), (cache.root().resolve(), "$FLOOD_CACHE/")):
        try:
            return prefix + str(path.resolve().relative_to(base))
        except ValueError:
            continue
    return f"(outside the repository and cache) {path.name}"


def _input(path: Path, url: str) -> Input:
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url)


def _sum(blocks: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts of several tiles or boxes added (keys of the first block)."""
    out: dict[str, Any] = {}
    for block in blocks:
        for key, value in block.items():
            if isinstance(value, dict):
                inner = out.setdefault(key, {})
                for k, v in value.items():
                    inner[k] = inner.get(k, 0) + v
            else:
                out[key] = out.get(key, 0) + value
    return out


def held_tiles(publisher: jrc_files.Publisher, tiles: list[str]) -> list[str]:
    return [t for t in tiles if publisher.has_tile(t)]


def reader_box(
    publisher: jrc_files.Publisher, index: dict[str, Any], bounds: tuple[float, ...]
) -> dict[str, Any] | None:
    """The reader's counts on a box, over every tile the box meets; None if a tile is not held."""
    tiles = jrc_maps.tiles_meeting(index, tuple(bounds))
    if not tiles or held_tiles(publisher, tiles) != tiles:
        return None
    blocks = []
    for tile in tiles:
        files = [publisher.file(jrc_maps.depth_name(tile, p)) for p in jrc_maps.PERIODS]
        blocks.append(jrc_maps.summarise(files, bounds=bounds)["counts"]["all"])
    return _sum(blocks) | {"tiles": len(tiles)}


def agrees(run: dict[str, Any], ours: dict[str, Any]) -> dict[str, Any]:
    """crc-sdk's counts on a box against the reader's: rows, skipped, requested, dry."""
    counts = run.get("counts", {})
    dry_noted = run.get("diagnostic_codes", {}).get("dry_pixels")
    out = {
        "rows_crc_sdk": run.get("rows"),
        "deliverable_reader": ours["deliverable"],
        "skipped_crc_sdk": counts.get("skipped"),
        "decreasing_reader": ours["decreasing"],
        "requested_crc_sdk": counts.get("requested"),
        "wet_reader": ours["wet"],
        "dry_reader": ours["dry"],
        "dry_note_crc_sdk": bool(dry_noted),
    }
    out["agree"] = (
        out["rows_crc_sdk"] == out["deliverable_reader"]
        and out["skipped_crc_sdk"] == out["decreasing_reader"]
        and out["requested_crc_sdk"] == out["wet_reader"]
        and out["dry_note_crc_sdk"] == bool(ours["dry"])
    )
    return out


def masks_for(
    publisher: jrc_files.Publisher, tile: str, not_obtained: list[dict[str, str]]
) -> dict[str, Path]:
    out = {}
    for name, folder in jrc_maps.MASK_FOLDERS.items():
        try:
            names = jrc_maps.mask_names(publisher.folder(folder), tile)
        except Exception as error:  # noqa: BLE001
            not_obtained.append({"what": f"{folder}/ listing for {tile}",
                                 "why": f"{type(error).__name__}: {str(error)[:160]}"})  # fmt: skip
            continue
        if len(names) != 1:
            why = f"{len(names)} files of the tile in {folder}/: {names}"
            not_obtained.append({"what": f"{name} mask of {tile}", "why": why})
            continue
        try:
            out[name] = publisher.file(f"{folder}/{names[0]}")
        except Exception as error:  # noqa: BLE001
            not_obtained.append({"what": f"{folder}/{names[0]}",
                                 "why": f"{type(error).__name__}: {str(error)[:160]}"})  # fmt: skip
    return out


def build(args: argparse.Namespace) -> Record:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    not_obtained: list[dict[str, str]] = []
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []

    # server status ---------------------------------------------------------------------------
    answered, how = (False, "not asked (--offline)")
    if not args.offline:
        answered, how = net.reachable(f"{jrc_maps.BASE}/README.txt", timeout=30)
    asked_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    numbers["jrc_server"] = {"answered": answered, "how": how, "asked_at": asked_at}
    live = answered
    publisher = jrc_files.Publisher(jrc_root(), live=live)
    read_from = None if live else jrc_root().resolve()
    notes.append(
        f"JRC server at {asked_at}: {how}. "
        + (
            "Files the cache lacks were fetched; crc-sdk read the server."
            if live
            else "Nothing was fetched from JRC; crc-sdk read the local copy of the "
            "publisher's files (its decoding exercised, its downloads not); only tiles held in "
            "the cache could be read."
        )  # fmt: skip
    )

    # 1. boundary -----------------------------------------------------------------------------
    found = None
    try:
        found = boundary_mod.load(live=not args.offline)
    except Exception as error:  # noqa: BLE001
        not_obtained.append(
            {"what": "COD-AB boundaries", "why": f"{type(error).__name__}: {error}"}
        )
    if found is not None:
        source = found.source
        inputs.append(_input(Path(source["file"]["path"]), source["file"]["url"]))
        numbers["boundary"] = {
            "adm0_bounds": [round(v, 5) for v in found.adm0.bounds],
            "adm1_names": list(found.adm1),
            "adm1_count": len(found.adm1),
            "licence": source["licence"],
            "dataset_date": source["dataset_date"],
            "resource": source["resource"],
            "layers_read": {k: source["read"][k] for k in ("adm0", "adm1")},
        }
    checks.append(Check(
        "boundary", "COD-AB ADM0 and ADM1 read; ADM1 has the 11 provinces of the release",
        True if found is not None and len(found.adm1) == 11 else
        (None if found is None else False),
        value={"adm0_features": 1, "adm1": len(found.adm1)} if found else None,
        threshold={"adm0_features": 1, "adm1": 11} if found else "",
        note="" if found else "boundary not obtained: " + not_obtained[-1]["why"][:200],
    ))  # fmt: skip

    # 2. README, tile index, listing, coverage -----------------------------------------------
    readme_path = publisher.file("README.txt")
    index_path = publisher.file("tile_extents.geojson")
    listing_path = jrc_root() / "listing.json"
    readme = readme_path.read_text(encoding="utf-8", errors="replace")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    listing = json.loads(listing_path.read_text(encoding="utf-8"))
    for name in ("README.txt", "tile_extents.geojson"):
        inputs.append(_input(jrc_root() / name, f"{jrc_maps.BASE}/{name}"))
    inputs.append(_input(listing_path, f"{jrc_maps.BASE}/ (directory pages)"))
    dataset_version = jrc_maps.version(readme)
    glofas = jrc_maps.glofas_version(readme)
    sdk = crc.facts()
    numbers["versions"] = {
        "readme_dataset_version": dataset_version,
        "readme_last_update": jrc_maps.readme_line(readme, "G09"),
        "readme_r03": jrc_maps.readme_line(readme, "R03") or "not found",
        "glofas_version_from_r03": glofas,
        "readme_licence_a02": jrc_maps.readme_line(readme, "A02"),
        "crc_sdk_release": sdk["version"],
        "crc_sdk_return_periods": sdk["return_periods"],
        "listing_retrieved_at": listing.get("retrieved_at", ""),
    }
    version_ok = {
        "readme_is_2_1_2": int(dataset_version == "2.1.2"),
        "glofas_is_4_0": int(glofas == "4.0"),
        "crc_sdk_reads_readme_release": int(sdk["version"] == dataset_version),
    }
    checks.append(Check(
        "versions", "README G01 states 2.1.2; R03 names GloFAS v4.0; crc-sdk's release equals "
        "the README's (1 = holds)", all(version_ok.values()), value=version_ok,
        threshold=dict.fromkeys(version_ok, 1),
    ))  # fmt: skip

    tiles: list[str] = []
    if found is not None:
        tiles = jrc_maps.tiles_meeting(index, found.adm0)
        cover = jrc_maps.coverage(index, tiles, found.adm0)
        numbers["tiles_meeting_adm0"] = tiles
        numbers["coverage"] = cover
        checks.append(Check(
            "tiles_cover_boundary", "the part of ADM0 outside the union of the tiles meeting it "
            "(publisher's tile index) is smaller than one pixel; the index's tile edges differ "
            "in the 8th decimal, so seams leave slivers", cover["outside_sq_deg"] < PIXEL_SQ_DEG,
            value=cover["outside_sq_deg"], threshold=PIXEL_SQ_DEG, unit="square degrees",
        ))  # fmt: skip
    periods = jrc_maps.periods_listed(listing)
    listed = {row["name"] for rows in listing.get("folders", {}).values() for row in rows}
    missing = [
        jrc_maps.depth_name(t, p) for t in tiles for p in jrc_maps.PERIODS
        if jrc_maps.depth_name(t, p).split("/")[1] not in listed
    ]  # fmt: skip
    numbers["periods_listed"] = periods
    checks.append(Check(
        "seven_return_periods", "the directory lists RP10 to RP500 and a depth file of each "
        "tile meeting ADM0 in each", periods == list(jrc_maps.PERIODS) and not missing and
        bool(tiles), value={"periods": len(periods), "files_missing": len(missing)},
        threshold={"periods": 7, "files_missing": 0},
        note="" if tiles else "no tiles: the boundary was not obtained",
    ) if tiles else Check("seven_return_periods", "as above", None,
                          note="the boundary was not obtained: tiles not known"))  # fmt: skip

    # 3. the reader on each tile --------------------------------------------------------------
    per_tile: dict[str, Any] = {}
    for tile in tiles:
        try:
            files = [publisher.file(jrc_maps.depth_name(tile, p)) for p in jrc_maps.PERIODS]
        except FileNotFoundError:
            why = "depth files not held and the JRC server did not answer"
            not_obtained.append({"what": f"reader counts of {tile}", "why": why})
            continue
        masks = masks_for(publisher, tile, not_obtained)
        summary = jrc_maps.summarise(files, geometry=found.adm0, masks=masks)
        per_tile[tile] = summary
        for p, path in zip(jrc_maps.PERIODS, files, strict=True):
            inputs.append(_input(path, f"{jrc_maps.BASE}/{jrc_maps.depth_name(tile, p)}"))
        for name, path in masks.items():
            folder = jrc_maps.MASK_FOLDERS[name]
            inputs.append(_input(path, f"{jrc_maps.BASE}/{folder}/{path.name}"))
    tables["reader_per_tile"] = {
        t: {k: s[k] for k in ("counts", "masks", "mask_values_seen", "grid", "seconds", "notes")}
        for t, s in per_tile.items()
    }
    numbers["reader_tiles_read"] = f"{len(per_tile)} of {len(tiles)}"
    if per_tile and len(per_tile) == len(tiles):
        numbers["reader_country"] = _sum([s["counts"]["boundary"] for s in per_tile.values()])
    else:
        not_obtained.append({"what": "country totals of the reader",
                             "why": f"{len(per_tile)} of {len(tiles)} tiles read"})  # fmt: skip
    checks.append(Check(
        "reader_all_tiles", "the reader counted every tile meeting ADM0",
        True if tiles and len(per_tile) == len(tiles) else None,
        value=len(per_tile) if tiles and len(per_tile) == len(tiles) else None,
        threshold=len(tiles) if tiles and len(per_tile) == len(tiles) else "",
        unit="tiles",
        note="" if tiles and len(per_tile) == len(tiles) else
        f"{len(per_tile)} of {len(tiles)} tiles read; the others are not held and the JRC "
        "server did not answer",
    ))  # fmt: skip
    with_masks = {t: s for t, s in per_tile.items() if len(s["masks"]) == 2}
    checks.append(Check(
        "masks_counted", "every count is given with and without the spurious-depth mask (FR-3) "
        "for every tile meeting ADM0", True if tiles and len(with_masks) == len(tiles) else None,
        value=len(with_masks) if tiles and len(with_masks) == len(tiles) else None,
        threshold=len(tiles) if tiles and len(with_masks) == len(tiles) else "", unit="tiles",
        note="" if tiles and len(with_masks) == len(tiles) else
        f"masks read for {len(with_masks)} of {len(tiles)} tiles: the mask files were not "
        "fetched (the JRC server did not answer; their names are not known until its "
        "directory pages are read)",
    ))  # fmt: skip

    # 4. crc-sdk: test box and pieces ----------------------------------------------------------
    out = crc.folder()
    test_run = crc.run_piece(TEST_BOX, out / "test_box.json", publisher=read_from)
    test_ours = reader_box(publisher, index, TEST_BOX)
    if test_ours is not None and not test_run.get("error"):
        result = agrees(test_run, test_ours)
        tables["test_box"] = {"bounds": list(TEST_BOX), **result,
                              "seconds": test_run["seconds"], "peak_mb": test_run["peak_mb"],
                              "read_from": "local copy" if read_from else "server"}  # fmt: skip
        checks.append(Check(
            "agreement_test_box", "on the Chókwè and Guijá box crc-sdk's skipped count equals the "
            "reader's decreasing pixels, its rows the deliverable ones and its requested count "
            "the wet ones", result["agree"],
            value={"skipped": result["skipped_crc_sdk"], "rows": result["rows_crc_sdk"],
                   "requested": result["requested_crc_sdk"]},
            threshold={"skipped": str(result["decreasing_reader"]),
                       "rows": str(result["deliverable_reader"]),
                       "requested": str(result["wet_reader"])}, unit="pixels",
        ))  # fmt: skip
    else:
        why = test_run.get("error") or "the reader's tile is not held"
        checks.append(Check("agreement_test_box", "as above", None, note=why[:300]))

    country_pieces = grid.grid(found.adm0) if found is not None else []
    numbers["pieces_in_country"] = len(country_pieces)
    piece_runs: dict[str, Any] = {}
    if found is not None:
        area = found.adm0 if args.area == "country" else found.adm1["Gaza"]
        chosen = grid.grid(area)
        if args.sample:
            chosen = grid.sample(chosen, args.sample, SEED)
        if args.pieces:
            chosen = chosen[: args.pieces]

        def can_read(piece: tuple[float, ...]) -> bool:
            meets = jrc_maps.tiles_meeting(index, piece)
            return live or held_tiles(publisher, meets) == meets

        readable = [b for b in chosen if can_read(b)]
        if len(readable) < len(chosen):
            not_obtained.append({"what": f"crc-sdk on {len(chosen) - len(readable)} of "
                                         f"{len(chosen)} chosen pieces",
                                 "why": "their tiles are not held and the JRC server did not "
                                        "answer"})  # fmt: skip
        piece_runs = crc.run_pieces(readable, out, total_pieces=len(country_pieces),
                                    publisher=read_from)  # fmt: skip
        if piece_runs["stopped"] and args.area == "country":
            notes.append(f"crc-sdk on the country stopped: {piece_runs['stopped']}. Fallback "
                         f"(plan M1): Gaza province and {FALLBACK_SAMPLE} pieces drawn with "
                         f"seed {SEED}.")  # fmt: skip
            fallback = grid.grid(found.adm1["Gaza"])
            fallback += [b for b in grid.sample(country_pieces, FALLBACK_SAMPLE, SEED)
                         if b not in fallback]  # fmt: skip
            done = {tuple(r["bounds"]) for r in piece_runs["pieces"]}
            unread = [b for b in fallback if not can_read(b)]
            if unread:
                not_obtained.append({"what": f"crc-sdk on {len(unread)} fallback pieces",
                                     "why": "their tiles are not held and the JRC server did "
                                            "not answer"})  # fmt: skip
            fallback = [b for b in fallback if can_read(b) and tuple(b) not in done]
            more = crc.run_pieces(fallback, out, total_pieces=len(country_pieces),
                                  publisher=read_from, max_minutes=float("inf"))  # fmt: skip
            piece_runs["fallback"] = {k: v for k, v in more.items() if k != "pieces"}
            piece_runs["pieces"] += more["pieces"]
        numbers["pieces_chosen"] = {"area": args.area, "chosen": len(chosen),
                                    "readable": len(readable), "sample": args.sample or 0,
                                    "first": args.pieces or 0}  # fmt: skip

    compared: list[dict[str, Any]] = []
    for run in piece_runs.get("pieces", []):
        if run.get("error"):
            continue
        ours = reader_box(publisher, index, tuple(run["bounds"]))
        if ours is None:
            continue
        compared.append({"piece": grid.label(run["bounds"]), **agrees(run, ours),
                         "seconds": run["seconds"], "peak_mb": run["peak_mb"],
                         "reused": run.get("reused", False)})  # fmt: skip
    tables["pieces"] = compared
    tables["piece_errors"] = [
        {"piece": grid.label(r["bounds"]), "error": r["error"][:300]}
        for r in piece_runs.get("pieces", []) if r.get("error")
    ]  # fmt: skip
    if compared:
        disagree = [c["piece"] for c in compared if not c["agree"]]
        checks.append(Check(
            "agreement_pieces", "on every piece read, crc-sdk's rows, skipped and requested "
            "counts equal the reader's deliverable, decreasing and wet pixels (counts per piece, "
            "not pixel by pixel; pixel-level agreement was shown on the Chókwè box in check 0)",
            not disagree, value=len(disagree), threshold=0, unit="pieces that differ",
            note=f"{len(compared)} pieces compared" + (f"; differ: {disagree[:10]}" if disagree
                                                       else ""),
        ))  # fmt: skip
        empty = [c for c in compared if c["rows_crc_sdk"] == 0]
        unconfirmed = [c["piece"] for c in empty if c["wet_reader"] != 0]
        checks.append(Check(
            "empty_pieces_confirmed", "a piece crc-sdk returns empty has no wet pixel in the "
            "publisher's files (CRC-024-JRC)", not unconfirmed, value=len(unconfirmed),
            threshold=0, unit="empty pieces with wet pixels",
            note=f"{len(empty)} of {len(compared)} pieces empty",
        ))  # fmt: skip
    else:
        for name in ("agreement_pieces", "empty_pieces_confirmed"):
            checks.append(Check(name, "see agreement_test_box", None,
                                note="no piece was read through crc-sdk"))  # fmt: skip
    timed = [c for c in compared if not c["reused"]]
    if piece_runs.get("pieces"):
        numbers["timing"] = {k: v for k, v in piece_runs.items() if k != "pieces"}
        numbers["timing"]["pieces_timed_this_run"] = len(timed)
        stopped = piece_runs["stopped"]
        enough = len(compared) >= crc.MIN_FOR_EXTRAPOLATION
        # Plan M1: over 90 min or 8 GB, the fallback is the expected route, not a failure. The
        # check passes when either the country fits the limits or the fallback ran in full and
        # every piece agreed; the measured time and memory are recorded either way.
        fallback = piece_runs.get("fallback") or {}
        fallback_done = (
            bool(fallback) and fallback.get("failed") == 0 and fallback.get("read", 0) > 0
        )
        all_agree = all(c["agree"] for c in compared)
        route_ok = (not stopped) or (fallback_done and all_agree)
        checks.append(Check(
            "timing", "the country fits the limits (no piece above 8 GB, 90 minutes extrapolated "
            "to every piece; plan M1 step 2), or the plan's fallback ran in full with every "
            "piece agreeing",
            route_ok if enough else None,
            value={"peak_mb_max": piece_runs["peak_mb_max"],
                   "extrapolated_minutes": piece_runs["extrapolated_minutes"]} if enough else None,
            threshold={"peak_mb_max": crc.MAX_PEAK_MB, "extrapolated_minutes": crc.MAX_MINUTES}
            if enough else "",
            note=((stopped + "; fallback taken as the plan expects. ") if stopped else "")
            + (" Pieces read from the local copy: download time excluded." if read_from else ""),
        ))  # fmt: skip
    else:
        checks.append(Check("timing", "as above", None, note="no piece was read"))
    checks.append(jrc_regression_check(paths.ROOT))

    parameters = [
        Parameter("return_periods", list(jrc_maps.PERIODS), "S",
                  "publisher's directory (RP folders) and crc-sdk 1.2.0's layout table"),
        Parameter("piece_step_deg", grid.STEP, "I",
                  "plan M1 step 2 (pieces of at most 1 million pixels with a depth): 0.5 deg is "
                  "600 x 600 pixels"),
        Parameter("coverage_tolerance_sq_deg", PIXEL_SQ_DEG, "I",
                  "one pixel of 3 arc-seconds (README D02); seams of the tile index"),
        Parameter("max_peak_mb", crc.MAX_PEAK_MB, "S", "plan M1 step 2 (8 GB)"),
        Parameter("max_minutes", crc.MAX_MINUTES, "S", "plan M1 step 2"),
        Parameter("test_box", list(TEST_BOX), "S", "M0 inventory section 1 (check 0)"),
        Parameter("fallback_sample_and_seed", [FALLBACK_SAMPLE, SEED], "P",
                  "plan M1 fallback names a random sample, not its size"),
        Parameter("pixel_in_boundary_rule", "pixel centre inside ADM0", "I",
                  "a choice of this stage; crc-sdk selects by box, not by boundary"),
        Parameter("mask_rule", "value finite, not nodata, not 0", "P",
                  "the README does not state the masks' encoding; values seen are recorded"),
    ]  # fmt: skip
    notes += [
        "Classification as the validated reader of the source validation project: missing "
        "depths of a wet pixel read as 0 m; decreasing pixels are skipped by crc-sdk "
        "(CRC-023-JRC); dry pixels get no row and are not counted as skipped since crc-sdk 1.1.0.",
        "Boundary scopes count wet pixels whose centre lies inside COD-AB ADM0; dry pixels inside "
        "the boundary are not counted.",
        f"Licence: the README (A02) states {numbers['versions']['readme_licence_a02']!r}; the JRC "
        "catalogue states CC BY 4.0: differs (data card jrc-glofas-flood-maps).",
    ]
    numbers["not_obtained"] = not_obtained
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    return Record(
        id=RECORD_ID, stage="M1",
        title="Mozambique: JRC river flood maps through crc-sdk, in pieces, with the reader",
        inputs=inputs, parameters=parameters, numbers=numbers, tables=tables, checks=checks,
        notes=notes,
    )  # fmt: skip


REPORT = paths.DOCS / "reports" / "MZ1-jrc-hazard.md"


def _n(value: Any) -> str:
    return f"{value:,}" if isinstance(value, int) and not isinstance(value, bool) else str(value)


def report(doc: dict[str, Any]) -> str:
    """The MZ1 report, every number read from the record ``doc``."""
    from flood_lab.records import condition_line

    numbers, tables = doc["numbers"], doc["tables"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    server = numbers["jrc_server"]
    lines = [
        "# MZ1. JRC river flood maps for Mozambique (stage M1)",
        "",
        f"Generated by `python -m flood_lab.checks.m1_jrc_hazard` from the record "
        f"`site/flood/tests/records/m1.json` (written {doc['created_at']}); every number below "
        f"is read from it. Verdict: **{verdict}**.",
        "",
        DISCLAIMER,
        "",
        "## Checks",
        "",
        *[
            f"- {condition_line(c)}" + (f". {c['note'].strip()}" if c.get("note") else "")
            for c in doc["checks"]
        ],
        "",
        "## What ran",
        "",
        f"- JRC server at {server['asked_at']}: {server['how']}"
        + (" (answered)." if server["answered"] else " (did not answer)."),
        f"- Software: crc-sdk {doc['software'].get('crc-sdk')}, crc-framework "
        f"{doc['software'].get('crc-framework')}, Python {doc['software'].get('python')}.",
        f"- Run time of the check: {numbers.get('seconds')} s.",
    ]
    versions = numbers.get("versions", {})
    lines += [
        "",
        "## Versions",
        "",
        f"- README G01 dataset version: {versions.get('readme_dataset_version')}; README last "
        f"updated {versions.get('readme_last_update')}.",
        f"- README R03: {versions.get('readme_r03')} (GloFAS version read: "
        f"{versions.get('glofas_version_from_r03')}).",
        f"- crc-sdk's release for GloFAS: {versions.get('crc_sdk_release')}; return periods "
        f"{versions.get('crc_sdk_return_periods')}.",
        f"- Licence in README A02: {versions.get('readme_licence_a02')}; the copyright statement "
        "it points to (A03) gives CC BY 4.0: recorded as differs on the data card.",
    ]
    if "boundary" in numbers:
        b = numbers["boundary"]
        lines += [
            "",
            "## Boundary and coverage",
            "",
            f"- COD-AB ({b['licence'].get('id')}), dataset date {b['dataset_date']}: ADM0 bounds "
            f"{b['adm0_bounds']}; {b['adm1_count']} provinces.",
            f"- Tiles meeting ADM0: {', '.join(numbers.get('tiles_meeting_adm0', []))}; share of "
            f"ADM0 outside them: {numbers.get('coverage', {}).get('outside_sq_deg')} square "
            f"degrees ({numbers.get('coverage', {}).get('outside_fraction')} of its area).",
            f"- Pieces of 0.5 degrees meeting ADM0: {numbers.get('pieces_in_country')}.",
        ]
    lines += ["", "## Independent reader, per tile", ""]
    lines.append(f"Tiles read: {numbers.get('reader_tiles_read')}.")
    for tile, summary in tables.get("reader_per_tile", {}).items():
        counts = summary["counts"]
        a, inside = counts["all"], counts.get("boundary", {})
        lines += [
            "",
            f"**{tile}** ({summary['seconds']} s): pixels {_n(a['pixels'])}, dry {_n(a['dry'])}, "
            f"wet {_n(a['wet'])}, deliverable {_n(a['deliverable'])}, decreasing (crc-sdk skips) "
            f"{_n(a['decreasing'])}, one depth {_n(a['one_depth'])}.",
            f"Inside ADM0 (wet pixels): wet {_n(inside.get('wet'))}, deliverable "
            f"{_n(inside.get('deliverable'))}, decreasing {_n(inside.get('decreasing'))}.",
            "With a depth per return period inside ADM0: "
            + ", ".join(f"RP{k} {_n(v)}" for k, v in inside.get("with_depth", {}).items())
            + ".",
        ]
        masked = [k for k in counts if k.startswith("boundary_without_")]
        for key in masked:
            lines.append(
                f"Inside ADM0 {key.removeprefix('boundary_').replace('_', ' ')}: wet "
                f"{_n(counts[key]['wet'])}, deliverable {_n(counts[key]['deliverable'])}."
            )
        if not masked:
            lines.append("Masks: not read for this tile (see Not obtained).")
    if "reader_country" in numbers:
        c = numbers["reader_country"]
        lines += ["", f"Country (all tiles, inside ADM0): wet {_n(c['wet'])}, deliverable "
                      f"{_n(c['deliverable'])}, decreasing {_n(c['decreasing'])}."]  # fmt: skip
    test = tables.get("test_box")
    lines += ["", "## crc-sdk against the reader", ""]
    if test:
        lines.append(
            f"- Test box {test['bounds']} (read from the {test['read_from']}): crc-sdk rows "
            f"{_n(test['rows_crc_sdk'])}, skipped {_n(test['skipped_crc_sdk'])}, requested "
            f"{_n(test['requested_crc_sdk'])}; reader deliverable "
            f"{_n(test['deliverable_reader'])}, "
            f"decreasing {_n(test['decreasing_reader'])}, wet {_n(test['wet_reader'])}; "
            f"{test['seconds']} s, {test['peak_mb']} MB peak."
        )
    pieces = tables.get("pieces", [])
    if pieces:
        rows = sum(p["rows_crc_sdk"] for p in pieces)
        skipped = sum(p["skipped_crc_sdk"] for p in pieces)
        lines.append(
            f"- Pieces compared: {len(pieces)}; agree: {sum(p['agree'] for p in pieces)}; rows "
            f"{_n(rows)}; skipped {_n(skipped)}; empty pieces "
            f"{sum(p['rows_crc_sdk'] == 0 for p in pieces)}."
        )
    timing = numbers.get("timing")
    if timing:
        lines += [
            "",
            "## Timing and memory",
            "",
            f"- Pieces read: {timing['read']} of {timing['total_pieces']} in the country "
            f"({timing['failed']} failed); seconds inside crc-sdk's read, summed: "
            f"{timing['seconds_read']}; largest peak: {timing['peak_mb_max']} MB.",
            f"- Extrapolated to every piece of the country: {timing['extrapolated_minutes']} min "
            f"(limit {timing['limits']['max_minutes']} min); stopped: "
            f"{timing['stopped'] or 'no'}.",
        ]
        if "fallback" in timing:
            fb = timing["fallback"]
            lines.append(f"- Fallback pieces read: {fb['read']} ({fb['failed']} failed).")
    lines += ["", "## Not obtained", ""]
    lines += [f"- {x['what']}: {x['why']}" for x in numbers.get("not_obtained", [])] or ["- none"]
    lines += ["", "## Notes", "", *[f"- {n}" for n in doc["notes"][1:]], ""]
    return "\n".join(lines)


#: the source validation project's JRC records: the accepted one and a staged re-run
#: (`just validation-monitor-rerun --only jrc-flood`); read as files, since flood_lab may not
#: import data_source_check
JRC_PUBLISHED = Path("site/validation/data/records/jrc-flood.json")
JRC_STAGED = Path("data/cache/validation/staging/page-data/records/jrc-flood.json")


def jrc_regression_check(root: Path) -> Check:
    """FR-2: the JRC regression unchanged. Passes when a staged re-run exists, newer than the
    accepted record, with the same checks and the same outcome for each."""
    what = "the source validation project's JRC regression unchanged (FR-2)"
    published, staged = root / JRC_PUBLISHED, root / JRC_STAGED
    if not staged.exists() or not published.exists():
        return Check(
            "jrc_regression",
            what,
            None,
            note="no staged re-run: run `just validation-monitor-rerun --only jrc-flood`",
        )
    before = json.loads(published.read_text(encoding="utf-8"))
    now = json.loads(staged.read_text(encoding="utf-8"))
    if now.get("run_at", "") <= before.get("run_at", ""):
        return Check("jrc_regression", what, None, note="the staged re-run is not newer than the "
                     "accepted record: run the regression again")  # fmt: skip
    old = {c["check"]: c.get("outcome") for c in before["checks"]}
    new = {c["check"]: c.get("outcome") for c in now["checks"]}
    moved = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
    return Check(
        "jrc_regression",
        what,
        not moved,
        value=len(moved),
        threshold=0,
        unit="checks whose outcome moved",
        note=f"re-run of {now['run_at']} ({now.get('profile', '')} profile), {len(new)} checks, "
        f"against the accepted record of {before.get('run_at', '')}"
        + (f"; moved: {moved[:10]}" if moved else ""),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--area", choices=("country", "gaza"), default="country")
    parser.add_argument("--pieces", type=int, help="read only the first N pieces of the area")
    parser.add_argument("--sample", type=int, help="read N pieces of the area drawn at random")
    parser.add_argument("--offline", action="store_true", help="ask no server")
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    args = parser.parse_args(argv)
    record = build(args)
    path = record.write(args.records)
    if args.records == paths.RECORDS:
        from lab_common.io import write_text_atomic

        write_text_atomic(REPORT, report(json.loads(path.read_text(encoding="utf-8"))))
    print(json.dumps({"record": str(path), "passed": record.passed,
                      "checks": {c.name: c.passed for c in record.checks}}, indent=1))  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
