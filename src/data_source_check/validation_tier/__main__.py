"""Run the validation-tier checks on the regression runs' caches; write records and report."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from ..core import compare
from . import record

REPO = record.REPO
CACHE = REPO / "data" / "cache" / "validation" / "staging" / "cache"
EVIDENCE = REPO / "site" / "validation" / "data" / "records" / "0.11.2" / "jrc-flood.json"

READ = {
    "jrc-flood": (
        "the publisher's GeoTIFFs of the four regression boxes, read by the reference reader "
        "(data_source_check.reference.jrc_flood), and crc-sdk's rows of the same boxes. The "
        "regression run of 12 December (V10) found 0 of crc-sdk's depths different from the "
        "publisher's, so the grid checks run on the publisher's grid and say for each flagged "
        "pixel whether crc-sdk delivers it; the order check runs on both."
    ),
    "nex-gddp-cmip6": (
        "NASA's daily files of ACCESS-CM2 r1i1p1f1 (historical 2014, ssp585 2050; v2.0) over the "
        "Texas box, read by the reference reader (h5py). crc-sdk delivers annual indicators made "
        "from these daily values, not the daily values themselves; in "
        "the V9 re-run 0 of its 17,264 indicator values differed from the reference's. "
        "The ranges are also run on crc-sdk's delivered "
        "indicators (its cached answers)."
    ),
    "ghcnh": (
        "NOAA's GHCNh Parquet files of the forty stations of the regression run, 2000-2024, every "
        "report, as published (no quality code applied; the temperature range says how many "
        "flagged reports crc-sdk's quality rules accept). crc-sdk delivers annual temperature "
        "indicators; the neighbour check uses the annual maximum as crc-sdk computes it, "
        "recomputed by the reference reader (V9: identical). Units: NOAA, GHCNh documentation "
        "v1.1.0, section IV, Table 1 (docs/validation/references/ghcnh-documentation/)."
    ),
    "ibtracs": (
        "NOAA's ibtracs.ALL.list.v04r01.csv, the bytes crc-sdk read in the V9 re-run (same "
        "SHA-256), each agency's own position; crc-sdk 1.2 delivers each agency's points at that "
        "position, and V9 found every value identical. WMO is left out of the position checks: "
        "it has no position of its own in the file."
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=record.SOURCES, action="append")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--evidence-record", type=Path, default=EVIDENCE)
    parser.add_argument("--out", type=Path, default=record.RECORDS)
    parser.add_argument("--report-only", action="store_true",
                        help="rebuild the report from the records, offline")  # fmt: skip
    args = parser.parse_args()
    if not args.report_only:
        from . import sources  # reads the caches; imports the assessments

        for source in args.only or record.SOURCES:
            started = time.monotonic()
            run_at = compare.now()
            if source == "jrc-flood":
                run = sources.jrc(args.cache, args.evidence_record)
            elif source == "nex-gddp-cmip6":
                run = sources.nex(args.cache)
            elif source == "ghcnh":
                run = sources.ghcnh(args.cache)
            else:
                run = sources.ibtracs(args.cache)
            path = record.write(source, run, READ[source], run_at, args.out)
            print(f"{source}: {path} ({time.monotonic() - started:.0f} s)")
    print(record.write_report(args.out))


if __name__ == "__main__":
    main()
