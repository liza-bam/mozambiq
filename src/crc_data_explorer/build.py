"""``python -m crc_data_explorer.build``: rebuild every explorer data file (G5; ``just data``)."""

from __future__ import annotations

import argparse
import datetime as dt
import time
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

from crc_sdk import Cache, CRCOpen, Dataset, Runtime

from crc_data_explorer.catalog import catalog_payload, write_catalog
from crc_data_explorer.hazards import (
    HAZARDS,
    HORIZONS,
    PATHWAY,
    RETURN_PERIODS,
    build_hazard,
    verify_against_release,
)
from lab_common import PINNED
from lab_common.texas import (
    intersecting_cells,
    texas_boundary,
    write_geojson,
    write_json_atomic,
)


class TexasCells(dict[int, set[int]]):
    """Texas cells by H3 resolution, computed the first time a resolution is asked for."""

    def __init__(self, wkb: bytes) -> None:
        super().__init__()
        self.wkb = wkb

    def __missing__(self, resolution: int) -> set[int]:
        self[resolution] = intersecting_cells(self.wkb, resolution)
        print(f"texas: {len(self[resolution])} cells intersect at r{resolution}")
        return self[resolution]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("site/data"))
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    parser.add_argument("--hazards", nargs="+", default=list(HAZARDS))
    parser.add_argument("--horizons", nargs="+", type=int, default=list(HORIZONS))
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="read the current release again (moves the cache to it) and rewrite the local files",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="compare shipped values with crc-sdk evaluating the release at sampled cells",
    )
    parser.add_argument("--sample", type=int, default=5)
    args = parser.parse_args(argv)

    started = time.time()
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)

    cache = args.cache / "crc-open-2"
    runtime = Runtime(cache=(Cache.refresh if args.refresh else Cache.reuse)(cache / "release"))
    source = CRCOpen()
    inspection = source.inspect(runtime=runtime)  # once: every verification reads it again
    catalog = catalog_payload(inspection)
    print(f"catalog: {len(catalog['hazards'])} variables, release {catalog['release']}")

    boundary = texas_boundary(args.cache)
    write_geojson(boundary, out / "texas.geojson")
    cells = TexasCells(boundary.wkb)  # at each resolution a variable's file declares

    builds = []
    for hazard in args.hazards:
        build = build_hazard(
            source,
            hazard,
            boundary.bounds,
            cells,
            out / "hazards",
            cache / catalog["release"],
            runtime,
            release=catalog["release"],
            horizons=tuple(args.horizons),
            refresh=args.refresh,
        )
        builds.append(build)
        catalog["hazards"][hazard]["h3_resolution"] = build.h3_resolution
        print(
            f"{hazard}: r{build.h3_resolution}, rows/horizon {build.rows_per_horizon}, "
            f"kinds {build.kinds}, {build.seconds}s"
        )
    if builds:
        first = Dataset.open(cache / catalog["release"] / f"{args.hazards[0]}.parquet")
        resource = first.metadata.source.resources[0] if first.metadata.source else None
        if resource is not None and resource.attribution:
            catalog["attribution_index"] = catalog["attribution"]
            catalog["attribution"] = resource.attribution
    write_catalog(catalog, out / "catalog.json")

    checks = []
    if args.verify:
        for hazard in args.hazards:
            check = verify_against_release(
                source,
                hazard,
                out / "hazards",
                runtime,
                sample=args.sample,
                horizons=tuple(args.horizons),
                inspection=inspection,
            )
            checks.append(check)
            status = "ok" if not check["mismatches"] else f"{len(check['mismatches'])} MISMATCHES"
            print(
                f"verify {hazard}: {check['values_checked']} values "
                f"at {len(check['cells'])} cells: {status}"
            )

    manifest = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "versions": {name: version(name) for name in PINNED},
        "release": catalog["release"],
        "licence": catalog["licence"],
        "attribution": catalog["attribution"],
        "pathway": PATHWAY,
        "horizon_rule": "a horizon is the ten-year climatology around it (2050: 2046-2055); "
        "river flood keeps single years",
        "horizons": args.horizons,
        "return_periods": list(RETURN_PERIODS),
        "texas": {
            "boundary": boundary.source_url,
            "bounds": boundary.bounds,
            "rule": "cells intersecting the state polygon",
            "cells": {str(r): len(c) for r, c in cells.items()},
        },
        "hazards": [asdict(b) for b in builds],
        "verification": checks,
        "seconds": round(time.time() - started, 1),
    }
    write_json_atomic(out / "manifest.json", manifest, indent=1)
    print(f"manifest written; {manifest['seconds']}s total")
    failed = [c["hazard"] for c in checks if c["mismatches"]]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
