"""JRC river flood maps for Mozambique through crc-sdk, read in pieces (plan M1, FR-2).

    uv run --extra flood python -m flood_lab.sources.jrc_mozambique pieces [--area country|gaza]
        [--pieces N | --sample N --seed S] [--publisher DIR]

Each piece (a 0.5 degree box, ``flood_lab.mozambique.pieces``) is read by
``JRC(product=JRC.Product.GLOFAS).select(area=Bounds(...)).read()`` in a process of its own, so
its time and peak memory are its own (``ru_maxrss`` of that process) and a read too large for the
machine ends that process only. The child writes one JSON per piece: rows, crc-sdk's counts
(requested, produced, skipped, no data), its diagnostics, seconds, peak MB. The rows are counted
and discarded; nothing per pixel is kept.

The run stops, and says why, when a piece peaks above ``MAX_PEAK_MB`` or when the time of the
pieces read so far, extrapolated to every piece of the country, passes ``MAX_MINUTES`` (plan M1
step 2); the plan's fallback then applies.

``--publisher DIR`` makes crc-sdk read a local copy laid out as the publisher's directory instead
of the server, by swapping the entry of crc-sdk's private layout table
(``crc_sdk._providers.jrc.JRC_DATASETS``), as the source validation project's adapter does.
crc-sdk's decoding is then exercised and its downloads are not; every record says which was read.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import subprocess
import sys
import time
import warnings
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any

import certifi

from flood_lab import cache, net
from flood_lab.mozambique import pieces as grid

DATASET = "glofas"
MAX_PEAK_MB = 8 * 1024
MAX_MINUTES = 90.0
#: pieces timed before the total is extrapolated and the time limit applied
MIN_FOR_EXTRAPOLATION = 3
#: seconds before one piece's process is ended
PIECE_TIMEOUT_S = 1800
DIAGNOSTICS_KEPT = 20


def folder() -> Path:
    return cache.root() / "mozambique" / "crc-sdk"


def facts() -> dict[str, Any]:
    """What crc-sdk 1.2.0 states about the GloFAS maps in its layout table."""
    from crc_sdk._providers import jrc

    entry = jrc.JRC_DATASETS[DATASET]
    return {
        "base_url": entry.base_url,
        "tile_index_url": entry.tile_index_url,
        "filename_template": entry.filename_template,
        "return_periods": list(entry.available_return_periods),
        "version": entry.version,
    }


@contextmanager
def publisher_at(path: Path | None) -> Iterator[None]:
    from crc_sdk._providers import jrc

    if path is None:
        yield
        return
    original = jrc.JRC_DATASETS[DATASET]
    base = path.resolve().as_uri()
    index = f"{base}/tile_extents.geojson" if original.tile_index_url else None
    jrc.JRC_DATASETS[DATASET] = replace(original, base_url=base, tile_index_url=index)  # type: ignore[index]
    try:
        yield
    finally:
        jrc.JRC_DATASETS[DATASET] = original  # type: ignore[index]


def peak_mb(usage: Any) -> float:
    """``ru_maxrss`` in MB: bytes on macOS, kilobytes on Linux."""
    scale = 1 << 20 if sys.platform == "darwin" else 1 << 10
    return round(usage.ru_maxrss / scale, 1)


def read_piece(bounds: Sequence[float], *, publisher: Path | None = None) -> dict[str, Any]:
    """One crc-sdk read of a box, in this process; counts only."""
    from crc_sdk import JRC, Bounds

    west, south, east, north = (float(v) for v in bounds)
    run: dict[str, Any] = {
        "bounds": [west, south, east, north],
        "read_from": f"local copy {publisher}" if publisher else "the publisher's server",
        "error": "",
        "error_type": "",
        "rows": None,
    }
    started = time.perf_counter()
    try:
        with publisher_at(publisher), warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            plan = JRC(product=JRC.Product.GLOFAS).select(
                area=Bounds(west=west, south=south, east=east, north=north)
            )
            result = plan.read()
        table, report = result.table, result.report
        codes: dict[str, int] = {}
        for d in report.diagnostics:
            codes[d.code] = codes.get(d.code, 0) + 1
        run |= {
            "rows": table.num_rows,
            "counts": {
                name: int(getattr(report.counts, name))
                for name in ("requested", "produced", "skipped", "no_data")
            },
            "complete": bool(report.complete),
            "diagnostic_codes": codes,
            "diagnostics": [
                {"code": d.code, "severity": d.severity.value, "message": d.message[:300]}
                for d in list(report.diagnostics)[:DIAGNOSTICS_KEPT]
            ],
            "releases": sorted(
                {i.release.id for i in report.source_identities if i.release is not None}
            ),
            "warnings": sorted(
                {
                    f"{w.category.__name__}: {w.message}"[:300]
                    for w in caught
                    if w.category.__module__.startswith("crc_")
                }
            ),  # fmt: skip
        }
        del table, result
    except Exception as error:  # noqa: BLE001  what crc-sdk raises is the result
        run |= {"error": str(error)[:1500], "error_type": type(error).__name__}
    run |= {
        "seconds": round(time.perf_counter() - started, 2),
        "peak_mb": peak_mb(resource.getrusage(resource.RUSAGE_SELF)),
    }
    return run


def run_piece(
    bounds: Sequence[float], out: Path, *, publisher: Path | None = None, reuse: bool = True
) -> dict[str, Any]:
    """One piece in a child process; its JSON is kept at ``out`` and reused when held."""
    if reuse and out.exists():
        held = json.loads(out.read_text(encoding="utf-8"))
        if not held.get("error") and held.get("read_from_arg") == str(publisher or ""):
            return held | {"reused": True}
    command = [sys.executable, "-m", "flood_lab.sources.jrc_mozambique", "piece",
               "--bounds", *(repr(float(v)) for v in bounds), "--out", str(out)]  # fmt: skip
    if publisher:
        command += ["--publisher", str(publisher)]
    out.unlink(missing_ok=True)
    # crc-sdk opens some HTTPS with Python's default context; the build Mac's bundle lacks
    # GlobalSign Root R46 (JRC), so the child is pointed at certifi's bundle, as check 0 was.
    # Verification stays on.
    env = os.environ | {"SSL_CERT_FILE": os.environ.get("SSL_CERT_FILE") or certifi.where()}
    started = time.perf_counter()
    try:
        done = subprocess.run(  # noqa: S603
            command, capture_output=True, text=True, timeout=PIECE_TIMEOUT_S, check=False, env=env
        )
        failure = "" if done.returncode == 0 else f"exit {done.returncode}: {done.stderr[-800:]}"
    except subprocess.TimeoutExpired:
        failure = f"ended after {PIECE_TIMEOUT_S} s"
    wall = round(time.perf_counter() - started, 2)
    if out.exists():  # the child's own account, also of what crc-sdk raised
        run = json.loads(out.read_text(encoding="utf-8"))
    else:
        run = {"bounds": list(bounds), "error": failure or "no output", "rows": None,
               "error_type": "process", "seconds": None, "peak_mb": None}  # fmt: skip
    bundle = "certifi" if env["SSL_CERT_FILE"] == certifi.where() else env["SSL_CERT_FILE"]
    run |= {"wall_seconds": wall, "read_from_arg": str(publisher or ""), "reused": False,
            "ssl_cert_file": bundle}  # fmt: skip
    net.write_json(out, run)
    return run


def run_pieces(
    chosen: Sequence[Sequence[float]],
    out: Path,
    *,
    total_pieces: int,
    publisher: Path | None = None,
    max_peak_mb: float = MAX_PEAK_MB,
    max_minutes: float = MAX_MINUTES,
) -> dict[str, Any]:
    """Read ``chosen`` pieces in turn; stop at the first limit passed. Counts per piece."""
    runs: list[dict[str, Any]] = []
    stopped = ""
    for bounds in chosen:
        run = run_piece(bounds, out / f"piece_{grid.label(bounds)}.json", publisher=publisher)
        runs.append(run)
        if run.get("peak_mb") is not None and run["peak_mb"] > max_peak_mb:
            stopped = f"piece {grid.label(bounds)} peaked at {run['peak_mb']} MB > {max_peak_mb}"
            break
        timed = [r["seconds"] for r in runs if r.get("seconds") is not None and not r.get("error")]
        if len(timed) >= MIN_FOR_EXTRAPOLATION:
            minutes = sum(timed) / len(timed) * total_pieces / 60
            if minutes > max_minutes:
                stopped = (
                    f"extrapolated {minutes:.1f} min for {total_pieces} pieces > {max_minutes}"
                )
                break
    timed = [r["seconds"] for r in runs if r.get("seconds") is not None and not r.get("error")]
    peaks = [r["peak_mb"] for r in runs if r.get("peak_mb") is not None and not r.get("error")]
    return {
        "pieces": runs,
        "read": len(runs),
        "failed": sum(1 for r in runs if r.get("error")),
        "total_pieces": total_pieces,
        "seconds_read": round(sum(timed), 2),
        "peak_mb_max": max(peaks) if peaks else None,
        "extrapolated_minutes": round(sum(timed) / len(timed) * total_pieces / 60, 1)
        if timed
        else None,
        "stopped": stopped,
        "limits": {"max_peak_mb": max_peak_mb, "max_minutes": max_minutes},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("piece", help="read one box in this process (used by the parent)")
    one.add_argument("--bounds", nargs=4, type=float, required=True)
    one.add_argument("--out", type=Path, required=True)
    one.add_argument("--publisher", type=Path)
    many = sub.add_parser("pieces", help="read the grid of pieces, each in a child process")
    many.add_argument("--area", choices=("country", "gaza"), default="country")
    many.add_argument("--pieces", type=int, help="read only the first N pieces")
    many.add_argument("--sample", type=int, help="read N pieces drawn at random")
    many.add_argument("--seed", type=int, default=20261215)
    many.add_argument("--publisher", type=Path)
    many.add_argument("--live", action="store_true", help="fetch the boundary if not cached")
    args = parser.parse_args(argv)
    if args.command == "piece":
        run = read_piece(args.bounds, publisher=args.publisher)
        net.write_json(args.out, run)
        return 0 if not run["error"] else 1
    from flood_lab.mozambique import boundary

    found = boundary.load(live=args.live)
    country = grid.grid(found.adm0)
    area = found.adm0 if args.area == "country" else found.adm1["Gaza"]
    chosen = grid.grid(area)
    if args.sample:
        chosen = grid.sample(chosen, args.sample, args.seed)
    if args.pieces:
        chosen = chosen[: args.pieces]
    summary = run_pieces(chosen, folder(), total_pieces=len(country), publisher=args.publisher)
    print(json.dumps({k: v for k, v in summary.items() if k != "pieces"}, indent=1))
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    raise SystemExit(main())
