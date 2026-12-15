"""Stamp each map source in site/layers.json with when its data was added and last changed.

``added``: the day the source's first data file was first committed (today when none is committed yet);
``updated``: the day any of them last changed.

For every source, the files of its layers (``file``, with ``{horizon}`` read as every horizon) are looked up
in git: the date is that of the last commit touching any of them, or today when one of them has changes not
yet committed. The map viewer shows it as "Data updated <date>" in the source list and under the source's
title. Sources whose files are not in git (built on deploy and ignored) keep no date.

Run after new data for a map is built, before committing (``just stamp-updated``); ``--check`` exits 1
when a stamp is out of date. Needs the full git history (not a shallow clone), so CI does not run it.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def paths_of(registry: dict, source_id: str) -> list[str]:
    out = []
    for layer in registry["layers"]:
        f = layer.get("file")
        if layer.get("source_id") != source_id or not f:
            continue
        p = f"site/{f}"
        out.append(p.split("{horizon}")[0] if "{horizon}" in p else p)
    return out


def changed_on(paths: list[str], today: str) -> str | None:
    if not paths:
        return None
    if git("status", "--porcelain", "--", *paths).strip():
        return today
    day = git("log", "-1", "--format=%cs", "--", *paths).strip()
    return day or None


def added_on(paths: list[str], today: str) -> str | None:
    if not paths:
        return None
    days = git("log", "--diff-filter=A", "--format=%cs", "--", *paths).split()
    if days:
        return min(days)
    return today if git("status", "--porcelain", "--", *paths).strip() else None


def stamp(registry: dict, today: str) -> list[tuple[str, str | None, str]]:
    changes = []
    for source in registry["sources"]:
        paths = paths_of(registry, source["id"])
        for key, day in (("added", added_on(paths, today)), ("updated", changed_on(paths, today))):
            if day and source.get(key) != day:
                changes.append((f"{source['id']}.{key}", source.get(key), day))
                source[key] = day
    return changes


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", type=Path, default=ROOT / "site/layers.json")
    p.add_argument(
        "--check", action="store_true", help="exit 1 when a stamp is out of date; write nothing"
    )
    args = p.parse_args(argv)
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        print(
            "stamp-updated: shallow clone, git dates are not reliable; nothing done",
            file=sys.stderr,
        )
        return 2
    registry = json.loads(args.registry.read_text())
    changes = stamp(registry, dt.date.today().isoformat())
    for sid, old, new in changes:
        print(f"{sid}: {old} -> {new}")
    if args.check:
        return 1 if changes else 0
    if changes:
        tmp = args.registry.with_suffix(".part.json")
        tmp.write_text(json.dumps(registry, indent=2, ensure_ascii=True, separators=(",", ": ")))
        tmp.replace(args.registry)
    print(f"stamp-updated: {len(changes)} source(s) changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
