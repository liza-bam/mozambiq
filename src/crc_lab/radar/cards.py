# ruff: noqa: E501
"""Data cards of Stage R (AGENTS.md: every dataset gets a card), written by ``stage_r``.

One Markdown file per dataset under ``docs/data-cards/radar/``: source, date fetched, licence,
coverage, how it was cut, known biases. Counts come from the caches' manifests and the build.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from crc_lab.radar import area
from lab_common.io import write_text_atomic

FOLDER = Path(f"docs/data-cards/radar{area.SUFFIX.replace('_', '-')}")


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


def _nldn(root: Path) -> str:
    from crc_lab.radar import lightning

    path = root / lightning.CACHE / "manifest.json"
    if not path.exists():
        return "not fetched"
    m = json.loads(path.read_text())
    return (
        f"{m['days']} days, {m['hours']} hours, {m['files']} files read, {m['missing_files']} missing on the server, "
        f"{m['bytes'] / 1e6:.0f} MB over the network, {m['seconds'] / 60:.0f} min with 8 threads"
    )


def _card(title: str, rows: list[tuple[str, str]], notes: list[str]) -> str:
    out = [f"# Data card: {title}", "", "| Field | Value |", "| --- | --- |"]
    out += [f"| {k} | {v} |" for k, v in rows]
    if notes:
        out += ["", "Known biases and limits:", ""] + [f"- {n}" for n in notes]
    return "\n".join(out) + "\n"


def _fetched(root: Path) -> str:
    """Date of the NLDN manifest (written when the pull ends)."""
    import datetime as dt

    from crc_lab.radar import lightning

    path = root / lightning.CACHE / "manifest.json"
    return (
        dt.date.fromtimestamp(path.stat().st_mtime).isoformat() if path.exists() else "not fetched"
    )


def _glm(root: Path) -> str | None:
    from crc_lab.radar import glm

    path = root / glm.CACHE / "manifest.json"
    if not path.exists():
        return None
    m = json.loads(path.read_text())
    return _card(
        "GOES GLM lightning flashes (Level 2 LCFA), hours of the calibration pairs",
        [
            (
                "Source",
                f"NOAA Open Data, AWS {', '.join('`' + b + '`' for b in glm.BUCKETS)}, `{glm.PRODUCT}/YYYY/DDD/HH/` (20-s files, full disk)",
            ),
            (
                "Fetched",
                f"{m['fetched']} ({m['days']} days, {m['hours']} hours, {m['files']:,} files, {m['bytes'] / 1e9:.1f} GB streamed and dropped, "
                f"satellites {', '.join(m['satellites'])}, {m['hours_without_files']} hours without files, {m['seconds'] / 60:.0f} min)",
            ),
            ("Licence", glm.SOURCE["licence"]),
            ("Citation", glm.SOURCE["citation"]),
            (
                "Coverage",
                f"only the hours in which a pixel of a masked pairing unit of the {area.CAL_LABEL} has its daytime MESH maximum >= 19 mm, 2020-10-15 to 2025-12-31; flashes with quality flag 0 inside {_crop()}, on the 0.01 degree grid of the NLDN cache; only flashed cells kept",
            ),
            (
                "Use",
                "R3 lightning rule, second source beside NLDN (report 8 §2b): a flash within 40 km in the hour of the pixel's maximum",
            ),
        ],
        [
            "Total lightning (in-cloud and cloud-to-ground) seen from orbit; NLDN counts cloud-to-ground only.",
            "Detection efficiency below NLDN's and storm-dependent (reported low for small, dim flashes in West Texas); the rule needs only one flash within 40 km in an hour, so it is less sensitive to this than a flash count.",
            "Flash positions as navigated by the GLM ground system (lightning ellipsoid); no parallax correction here.",
            "GOES-16 until its folders end in April 2025, then GOES-19 (tried in that order for each hour).",
        ],
    )


def _crop() -> str:
    from crc_lab.radar import lightning

    c = lightning.CROP
    return f"{c[1]:g}-{c[3]:g} N, {-c[2]:g}-{-c[0]:g} W"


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
                    "single-polarisation WSR-88D, WDSS-II, RUC environments (R6); MESH assumed to be the Witt et al. (1998) formula: no source read states it (run 3 check #55), open item in report 7",
                ),
                ("Days read", str(eras.get("myrorss", {}).get("days_read", "n/a"))),
            ],
            [
                "MESH is an upper-quantile index of hail size, not observed size (R1).",
                "The grid corner (55.005 N, -130.005) is taken as the first pixel centre, which places the pixels on the MRMS centres; if it were the outer edge, the pixels are 0.005 degree off.",
                "Reprocessed with the algorithms and environments of its time; its MESH distribution differs from MRMS (era table in report 7). It is used only for the swath library, after quantile mapping, never for frequency.",
                "A day folder with no MESH files is a gap, not a hail-free day; it is not counted as read. The 120 empty folders are the nine dates the OSF wiki lists as missing (19980613, 19990116, 19990127, 19990829, 19991001, 20000101, 20000504, 20020417, 20040106; folder dates, labelled one day later here) and the 111 label days 1998-01-02 to 1998-04-22 before the archive starts (run 3 check #57).",
                "Eight day folders fail to decode on every try (some files unreadable) and are gaps, accepted by Yuri on 2026-12-13: 2003-05-10, 2004-06-07, 2006-07-06, 2007-06-04, 2007-06-10, 2007-10-19, 2008-07-27, 2009-10-13 (label dates).",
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
                "Retention risk: the Iowa Environmental Mesonet announced on 2026-08-09 that it is scaling back its MRMS archive and may reprocess it (run 3 check #65; still listed on 2026-12-13). The cached daily cuts under `data/cache/mrms-isu/` and their manifest are kept so that a rebuild does not depend on the server; they cannot be fetched again if the archive goes.",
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
                    f"only days whose 24-hour file has MESH >= 19 mm in the {area.LABEL} (the pilot box pull of 2026-12-13, then the Texas box pull of the same night); stored for the Texas box, >= 19 mm",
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
                ("Coverage", f"global tiles; used over the {area.LABEL}"),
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
        "nldn-lightning.md": _card(
            "MRMS NLDN cloud-to-ground lightning density, 5-min, hours of the calibration pairs",
            [
                (
                    "Source",
                    "NOAA Open Data, AWS `noaa-mrms-pds`, `CONUS/NLDN_CG_005min_AvgDensity_00.00/` (MRMS gridding of Vaisala NLDN CG flashes; flashes per min per km², 0.01 degree CONUS grid)",
                ),
                ("Fetched", f"{_fetched(root)} ({_nldn(root)})"),
                (
                    "Licence",
                    "NOAA open data (NODD): open to the public and can be used as desired; cite NLDN (Vaisala) and MRMS",
                ),
                (
                    "Coverage",
                    f"product from 2020-10-14 21:14 UTC; fetched only for the hours (12 files each, :05 to :00) in which a pixel of the {area.CAL_LABEL} has its daytime MESH maximum >= 19 mm, 2020-10-15 to 2025-12-31; cut to {_crop()} (that box + 0.6 degree); only flashed cells kept",
                ),
                (
                    "Use",
                    "R3 lightning rule for the calibration pairs: a MESH pixel counts only with a CG flash within 40 km in the hour of its maximum [S] (Wendt & Jirak 2021)",
                ),
            ],
            [
                "MRMS's real-time NLDN ingest, not Vaisala's quality-controlled archive: flashes that NLDN later reclassifies or relocates are as received.",
                "Cloud-to-ground only (no intra-cloud), as Wendt & Jirak used; no polarity.",
                "Window convention measured, not documented: the 5-min field at t is the mean of the 1-min fields t-4 ... t (correlation 0.996 on 2024-05-16 22:00 UTC); the grib message says only 'instant'.",
                "Hours before the product starts (the first hours of 2020-10-15) have no data; pixels there are kept.",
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
                    f"{built} by `python -m crc_lab.radar.stage_r` into `data/assets/radar_r{area.SUFFIX}/` (git-ignored)",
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
                f"MYRORSS MESH is mapped to MRMS with the {results.get('era_map_used', 'n/a')} quantile map. The freezing levels behind each archive's MESH come from different models: RUC (MYRORSS), MERRA-2 (GridRad-Severe) and MRMS's own analyses (RAP, later HRRR: [L]) (run 3 check, conflict 4).",
                "Every converted size is a quantile of reported size given MESH: it inherits the reports' size biases (coins and balls, rounding).",
            ],
        ),
    }
    paths = []
    glm_card = _glm(root)
    if glm_card:
        cards["glm-lightning.md"] = glm_card
    for name, text in cards.items():
        p = folder / name
        write_text_atomic(p, text)
        paths.append(p)
    return paths
