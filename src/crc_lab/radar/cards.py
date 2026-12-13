# ruff: noqa: E501
"""Data cards of Stage R (AGENTS.md: every dataset gets a card), written by ``stage_r``.

One Markdown file per dataset under ``docs/data-cards/radar/``: source, date fetched, licence,
coverage, how it was cut, known biases. Counts come from the caches' manifests and the build.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

FOLDER = Path("docs/data-cards/radar")


def _manifest(path: Path) -> dict[str, Any]:
    counts: dict[str, int] = {}
    first = last = None
    nbytes = 0
    if not path.exists():
        return {"counts": counts}
    for line in path.read_text().splitlines():
        e = json.loads(line)
        counts[e["status"]] = counts.get(e["status"], 0) + 1
        nbytes += int(e.get("bytes", 0))
        if e["status"] in ("ok", "empty"):
            first = min(first or e["day"], e["day"])
            last = max(last or e["day"], e["day"])
    return {"counts": counts, "first": first, "last": last, "bytes": nbytes}


def _card(title: str, rows: list[tuple[str, str]], notes: list[str]) -> str:
    out = [f"# Data card: {title}", "", "| Field | Value |", "| --- | --- |"]
    out += [f"| {k} | {v} |" for k, v in rows]
    if notes:
        out += ["", "Known biases and limits:", ""] + [f"- {n}" for n in notes]
    return "\n".join(out) + "\n"


def write_all(root: Path, results: dict[str, Any]) -> list[Path]:
    from crc_lab.radar import envfilter, popmask

    folder = root / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    built = results.get("built", "")[:10]
    m_myr = _manifest(root / "data/cache/myrorss/manifest.jsonl")
    m_isu = _manifest(root / "data/cache/mrms-isu/manifest.jsonl")
    m_day = _manifest(root / "data/cache/mrms-daytime/manifest.jsonl")
    eras = {e["era"]: e for e in results.get("eras", [])}
    cards = {
        "myrorss-mesh.md": _card(
            "MYRORSS MESH 1998-2011, Texas box cut",
            [
                (
                    "Source",
                    "NOAA Open Data, AWS bucket `noaa-oar-myrorss-pds`, key `YYYY/MM/DD/MESH/00.25/YYYYMMDD-HHMMSS.netcdf.gz` (NSSL / NCEI, Multi-Year Reanalysis of Remotely Sensed Storms)",
                ),
                (
                    "Fetched",
                    f"2026-12-13 (pull log `data/cache/myrorss/manifest.jsonl`; {m_myr['counts']})",
                ),
                ("Licence", "NOAA open data, no restrictions; attribution to NOAA/NSSL asked"),
                (
                    "Coverage",
                    f"convective days {m_myr.get('first')} to {m_myr.get('last')} (12 UTC to 12 UTC, labelled by end date); box 25.5-37 N, 107-93 W; pixels >= 19 mm only",
                ),
                (
                    "Bytes over the network",
                    f"{m_myr.get('bytes', 0) / 1e9:.2f} GB; kept on disk: the daily maximum per pixel and the UTC hour of that maximum (`data/cache/myrorss/days/`)",
                ),
                (
                    "Era",
                    "single-polarisation WSR-88D, WDSS-II, RUC environments (R6); MESH by Witt et al. 1998",
                ),
                ("Days read", str(eras.get("myrorss", {}).get("days_read", "n/a"))),
            ],
            [
                "MESH is an upper-quantile index of hail size, not observed size (R1).",
                "The grid corner (55.005 N, -130.005) is taken as the first pixel centre, which places the pixels on the MRMS centres; if it were the outer edge, the pixels are 0.005 degree off.",
                "Reprocessed with the algorithms and environments of its time; its MESH distribution differs from MRMS (era table in report 7). It is used only for the swath library, after quantile mapping, never for frequency.",
                "A day folder with no MESH files is a gap, not a hail-free day; it is not counted as read.",
            ],
        ),
        "mrms-isu-mesh-max-1440min.md": _card(
            "MRMS MESH_Max_1440min, Iowa State mtarchive, 2019-09-28 to 2020-10-13",
            [
                (
                    "Source",
                    "Iowa Environmental Mesonet mtarchive, `https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/MESH_Max_1440min/` (NOAA NSSL/NCEP MRMS products, archived by Iowa State University)",
                ),
                (
                    "Fetched",
                    f"2026-12-13 ({m_isu['counts']}; days without a file within 60 min of 12 UTC are missing)",
                ),
                (
                    "Licence",
                    "NOAA product, public domain; archive by Iowa State University, attribution asked",
                ),
                (
                    "Coverage",
                    f"{m_isu.get('first')} to {m_isu.get('last')}; Texas box 25.5-37 N, 107-93 W, >= 19 mm",
                ),
                (
                    "Cut",
                    "one file per day, the one nearest 12 UTC; its offset in minutes is stored per day",
                ),
            ],
            [
                "Window shifted by up to 60 minutes on some days (irregular file times).",
                "Before MRMS v12.0 (2020-10-14); MESH formula unchanged as far as the release notes say (checked #1).",
            ],
        ),
        "mrms-daytime-mesh.md": _card(
            "MRMS daytime MESH maximum 12-03 UTC (from MESH_Max_60min), 2020-10-15 to 2025-12-31",
            [
                (
                    "Source",
                    "NOAA Open Data, AWS `noaa-mrms-pds`, `CONUS/MESH_Max_60min_00.50/`, files valid 13:00-03:00 UTC",
                ),
                ("Fetched", f"2026-12-13 ({m_day['counts']})"),
                ("Licence", "NOAA open data, no restrictions"),
                (
                    "Coverage",
                    "only days whose 24-hour file has MESH >= 19 mm in the focus box 32-34.5 N, 96-101 W; stored for the Texas box, >= 19 mm",
                ),
                (
                    "Use",
                    "calibration pairs only (decision R-e: daytime pairs, all hours for the hazard)",
                ),
            ],
            [
                "Hours missing on the server are replaced by the file up to 4 minutes later; counts per day in the manifest."
            ],
        ),
        "ghs-pop-2020.md": _card(
            "GHS-POP R2023A, epoch 2020, 1 km (population mask)",
            [
                ("Source", popmask.SOURCE["url"]),
                ("Citation", popmask.SOURCE["citation"] + f", doi:{popmask.SOURCE['doi']}"),
                (
                    "Fetched",
                    "2026-12-13, tiles "
                    + ", ".join(popmask.TILES)
                    + " (Mollweide ESRI:54009); SHA-256 of the zips in the Stage R report",
                ),
                ("Licence", popmask.SOURCE["licence"]),
                ("Coverage", "global tiles; used over the focus box"),
                (
                    "Mask (R2)",
                    f"> {popmask.MIN_PEOPLE:g} people per 1 km cell, 3 x 3 km dilation, contiguous >= {popmask.MIN_AREA_KM2:g} km² [P], Texas only; area {results.get('mask', {}).get('area_mask_km2', 'n/a')} km² of {results.get('mask', {}).get('area_box_texas_km2', 'n/a')} km² of Texas in the box",
                ),
            ],
            [
                "A modelled grid: census counts disaggregated with built-up surfaces, not a count per cell.",
                "Epoch 2020 is used for every year 2020-2025.",
            ],
        ),
        "narr-environment.md": _card(
            "NARR precipitable water and 500 hPa / 10 m wind, 21 UTC daily, 1997-2011 and 2019-2025",
            [
                (
                    "Source",
                    f"NOAA PSL THREDDS/OPeNDAP `{envfilter.BASE}` (monolevel `pr_wtr`, `uwnd.10m`, `vwnd.10m`; pressure `uwnd`, `vwnd` at 500 hPa)",
                ),
                (
                    "Provider",
                    "NCEP North American Regional Reanalysis (Mesinger et al. 2006), served by NOAA PSL",
                ),
                (
                    "Fetched",
                    "2026-12-13; cut on the server to the NARR grid window y 50-107, x 168-227 (24.5-38 N, 108-92 W)",
                ),
                ("Licence", "NOAA data, no restrictions; PSL asks for acknowledgement"),
                ("Fields", "PW (kg m-2); 0-6 km shear approximated as |V500 - V10m| (m/s) [P]"),
            ],
            [
                "32 km grid, 3-hourly: an environment, not a storm; one time per day (21 UTC of the first date) [P]."
            ],
        ),
        "nexrad-sites.md": _card(
            "WSR-88D sites (NCEI HOMR list)",
            [
                ("Source", "https://www.ncei.noaa.gov/access/homr/file/nexrad-stations.txt"),
                (
                    "Fetched",
                    "2026-12-13, SHA-256 fbfb8285ebfd01daacd4b602eafb94d98e502c60b7267cc015c2cfab40781c6a",
                ),
                ("Licence", "NOAA, public domain"),
                (
                    "Use",
                    "R11: range to the nearest radar and 0.5 degree beam height for every swath pixel",
                ),
            ],
            [
                "Today's network, applied to every era; the research radars KCRI and KOUN are left out [P]."
            ],
        ),
        "radar-swath-catalogue.md": _card(
            "Stage R swath catalogue and transposed event set (derived)",
            [
                (
                    "Built",
                    f"{built} by `python -m crc_lab.radar.stage_r` into `data/assets/radar_r/` (git-ignored)",
                ),
                (
                    "Inputs",
                    "the four radar and environment cuts above, NOAA Storm Events (Texas table), GHS-POP, the plant table",
                ),
                (
                    "Contents",
                    "`swaths.parquet` (one row per swath: era, day, anchor, area, max MESH, orientation, length, width, range, beam height, environment, weight), `swath_pixels.npz`, `pairs.parquet`, `event_set.json` (crc_event_loss EventSet), `event_loss_table.parquet`, `plant_loss.parquet`, `validation_targets.parquet`",
                ),
                (
                    "Licence",
                    "derived from NOAA and JRC data; CC BY 4.0 applies through GHS-POP to the mask",
                ),
            ],
            [
                "Frequency from 6.2 years of MRMS: short; the event set inherits that sampling error.",
                "Transposition assumes a homogeneous domain; see the domain sensitivity in report 7.",
                "Every converted size is a quantile of reported size given MESH: it inherits the reports' size biases (coins and balls, rounding).",
            ],
        ),
    }
    paths = []
    for name, text in cards.items():
        p = folder / name
        write_text_atomic(p, text)
        paths.append(p)
    return paths
