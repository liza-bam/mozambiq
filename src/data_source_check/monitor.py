"""Monitoring run: is every assessment still current?

    python -m data_source_check.monitor              # ask the publishers (HEAD), compare, report
    python -m data_source_check.monitor --rerun      # also re-run stale sources (staged)
    python -m data_source_check.monitor --rerun --only ID [--only ID]   # these sources only
    python -m data_source_check.monitor --rerun --profile quick   # small areas; cannot be accepted
    python -m data_source_check.monitor --rerun --again           # ignore re-runs already staged
    python -m data_source_check.monitor --accept ID  # publish a staged re-run after review

A re-run is staged source by source and the report is written after each one, so a source that
fails (a publisher that does not answer, an upstream name that is gone) is reported as failed
and the others still run. A source already staged at the installed versions is not run again.

Writes ``docs/validation/monitoring.md`` and ``site/validation/data/monitor.json``. Exits 1
when something needs attention, so that a scheduled run is noticed. It never replaces the
published records: a re-run is staged, and a person accepts it.

A new copy of a file the source's TOML declares rewritten in place (``[monitoring]``) is
reported as ``current (new copy)`` and does not count as needing attention, nor does a re-run
that is due by the declared cadence. ``--rerun`` does not re-run a source for either alone;
``--only ID`` does.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request

from data_source_check.core.http import urlopen

from . import build
from .adapters.crc import enumerate as crc
from .core import compare, inventory, monitoring
from .core.io import write_json_atomic, write_text_atomic

STAGING = build.CACHE / "staging"
#: the framework releases a person listed for re-validation (see the file)
REVALIDATE = Path(__file__).with_name("revalidate.toml")


def load_revalidate(path: Path = REVALIDATE) -> dict[str, list[str]]:
    """Package name to the releases listed for re-validation; empty when the file is absent."""
    if not path.exists():
        return {}
    table = tomllib.loads(path.read_text(encoding="utf-8"))
    releases = table.get("releases", {})
    return {name: [str(v) for v in versions] for name, versions in releases.items()}


USER_AGENT = "data-source-check"
#: folders of a source's cache that hold material which does not pass through the framework
#: (outside evidence, administrative boundaries). A re-run reuses the copies held, each with
#: its own retrieval date, instead of asking those services again.
HELD = {"jrc-flood": ("evidence", "boundaries")}


#: what the framework itself wrote into a source's staging cache: its answers, its own download
#: cache, and files derived from them. A re-run at other versions must not find these, or it
#: would compare the old version's output under the new version's name. The publisher's files
#: fetched by the reference readers are kept: each is checked against its checksum when used.
FRAMEWORK_OUTPUT = {
    "ibtracs": ("crc-sdk", "availability.json"),
    "ghcnh": ("crc-sdk",),
    "nex-gddp-cmip6": ("framework", "versions-served.json"),
    "jrc-flood": ("framework",),
}


def fresh_for(source_id: str, staging_cache: Path, versions: dict[str, str]) -> list[str]:
    """Remove a source's framework output from the staging cache unless it was written at
    ``versions``; what was removed. The versions are noted before the re-run starts, so a
    run that stops part-way can be continued."""
    folder = staging_cache / source_id
    note = folder / "versions.json"
    if note.exists() and json.loads(note.read_text(encoding="utf-8")) == versions:
        return []
    removed = []
    for pattern in FRAMEWORK_OUTPUT.get(source_id, ()):
        for path in sorted(folder.glob(pattern)):
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            removed.append(path.name)
    write_json_atomic(note, versions)
    return removed


def seed(source_id: str, staging_cache: Path, cache: Path) -> int:
    """Copy held material into the staging cache where it is absent; the number of files."""
    copied = 0
    for folder in HELD.get(source_id, ()):
        origin = cache / source_id / folder
        for path in sorted(origin.rglob("*")) if origin.is_dir() else ():
            target = staging_cache / source_id / folder / path.relative_to(origin)
            if path.is_file() and not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
                copied += 1
    return copied


#: publisher files a reference reader keeps whole, each with a sidecar ``<name>.json`` (url,
#: sha256, bytes, etag, last_modified), in this folder of the source's cache
ORIGINALS = {"jrc-flood": "original"}
#: files fetched afresh on every re-run: small, and they name the release (README, tile index)
ALWAYS_FRESH = (".txt", ".geojson")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refresh_copies(source_id: str, staging_cache: Path, cache: Path, ask: Any,
                   checked_at: str, heads: dict[str, dict[str, Any]] | None = None,
                   ) -> dict[str, int]:  # fmt: skip
    """Keep or bring into the staging cache only the publisher's files that have not changed.

    A file held in the staging cache, or else in the published run's cache, is used again when
    the publisher's answer to a HEAD request names the same file (``monitoring.classify``: the
    ETag, else Last-Modified) at the same length, and its bytes still have the SHA-256 recorded
    when it was fetched. A held copy is linked, not copied. Any other copy is removed from the
    staging cache, so the re-run fetches it. Counts of ``kept``, ``linked`` and ``dropped``.
    """
    count = {"kept": 0, "linked": 0, "dropped": 0}
    folder = ORIGINALS.get(source_id)
    if not folder:
        return count
    heads = dict(heads or {})
    staged, held = staging_cache / source_id / folder, cache / source_id / folder

    def sidecars(root: Path) -> set[Path]:
        if not root.is_dir():
            return set()
        return {p.relative_to(root) for p in root.rglob("*.json")
                if p.with_suffix("").is_file() and p.with_suffix("").suffix != ".part"}  # fmt: skip

    def unchanged(copy: Path, sidecar: Path) -> dict[str, Any] | None:
        record = json.loads(sidecar.read_text(encoding="utf-8"))
        if copy.suffix in ALWAYS_FRESH or copy.stat().st_size != record.get("bytes"):
            return None
        url = record["url"]
        if url not in heads:
            heads[url] = ask(url)
        now = heads[url]
        if monitoring.classify(record, now) != "unchanged":
            return None
        if now.get("length") not in (None, record["bytes"]) or _sha256(copy) != record["sha256"]:
            return None
        return record

    for relative in sorted(sidecars(staged) | sidecars(held)):
        name = relative.with_suffix("")
        target, note = staged / name, staged / relative
        if target.exists() and note.exists():
            record = unchanged(target, note)
            if record is None:
                target.unlink()
                note.unlink()
                count["dropped"] += 1
            else:
                write_json_atomic(note, record | {"unchanged_per_head_at": checked_at})
                count["kept"] += 1
            continue
        if not ((held / name).exists() and (held / relative).exists()):
            continue
        record = unchanged(held / name, held / relative)
        if record is None:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.unlink(missing_ok=True)  # a copy without its sidecar
        try:
            os.link(held / name, target)
        except OSError:
            shutil.copy2(held / name, target)
        write_json_atomic(note, record | {"unchanged_per_head_at": checked_at})
        count["linked"] += 1
    return count


def head(url: str) -> dict[str, Any]:
    request = Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=60) as response:
            length = response.headers.get("Content-Length")
            return {"status": int(response.status), "etag": response.headers.get("ETag"),
                    "last_modified": response.headers.get("Last-Modified"),
                    "length": int(length) if length and length.isdigit() else None}  # fmt: skip
    except HTTPError as error:
        return {"status": int(error.code)}
    except (URLError, TimeoutError, ConnectionError) as error:
        return {"status": None, "error": str(error)}


def run(*, rerun: bool = False, page_data: Path = build.PAGE_DATA, docs: Path = build.DOCS,
        ask: Any = head, only: tuple[str, ...] = (), profile: str = "full",
        again: bool = False) -> dict[str, Any]:  # fmt: skip
    sources = inventory.load_sources("crc_sdk")
    offered = crc.offered()
    gaps = inventory.unassessed(sources, offered)
    records = {s.id: build.load_records(s.id, page_data) for s in sources}
    records = {name: value for name, value in records.items() if value}
    urls = sorted({item["url"] for value in records.values()
                   for item in monitoring.recorded_inputs(value)})  # fmt: skip
    print(f"asking the publishers about {len(urls)} files")
    with ThreadPoolExecutor(max_workers=16) as pool:
        heads = dict(zip(urls, pool.map(ask, urls), strict=True))
    run_at = compare.now()
    declared = {source.id: source.monitoring for source in sources}
    revalidate = load_revalidate()
    states = [monitoring.source_state(value, heads, offered["versions"],
                                      declared.get(name), today=run_at, revalidate=revalidate)
              for name, value in records.items()]  # fmt: skip
    report: dict[str, Any] = {
        "run_at": run_at,
        "installed": offered["versions"],
        "sources": states,
        "gaps": {key: gaps[key] for key in ("unclaimed_symbols", "new_options")},
        "needs_attention": monitoring.needs_attention(states, gaps),
        "reruns": [],
    }

    def write() -> None:
        write_json_atomic(page_data / "monitor.json", report)
        write_text_atomic(docs / "monitoring.md", monitoring.markdown(report))

    unknown = sorted(set(only) - records.keys())
    if unknown:
        raise SystemExit(f"no assessed source named {', '.join(unknown)}")
    if rerun:
        staged = STAGING / "page-data"
        for state in states:
            name = state["source"]
            if name not in only if only else not state["stale"]:
                continue
            where = str(staged / "records" / f"{name}.json")
            entry: dict[str, Any] = {"source": name, "profile": "full", "staged": where}
            try:
                held = None if again else build.load_records(name, staged)
                if (
                    held
                    and held.get("versions") == offered["versions"]
                    and held["run_at"] > records[name]["run_at"]
                    and build.PROFILES.index(held.get("profile", "full"))
                    >= build.PROFILES.index(profile)
                ):
                    print(f"{name}: already staged at the installed versions ({held['run_at']})")
                    fresh, entry["reused"] = held, True
                else:
                    print(f"re-running {name} into the staging folder")
                    removed = fresh_for(name, STAGING / "cache", offered["versions"])
                    if removed:
                        print(f"{name}: output of other versions removed ({', '.join(removed)})")
                    seed(name, STAGING / "cache", build.CACHE)
                    copies = refresh_copies(name, STAGING / "cache", build.CACHE, ask, run_at,
                                            heads)  # fmt: skip
                    if any(copies.values()):
                        print(f"{name}: publisher's files unchanged and used again: "
                              f"{copies['kept'] + copies['linked']}; changed or not "
                              f"confirmed, fetched again: {copies['dropped']}")  # fmt: skip
                    more = {} if profile == "full" else {"profile": profile}
                    fresh = build.assess_source(name, live=True, page_data=staged,
                                                cache=STAGING / "cache", **more)  # fmt: skip
                entry["profile"] = fresh.get("profile", "full")
                if fresh.get("profile_covers"):
                    entry["profile_covers"] = fresh["profile_covers"]
                entry |= monitoring.diff_records(records[name], fresh)
            except Exception as error:  # noqa: BLE001  one source failing must not lose the others
                print(f"{name}: the re-run failed: {type(error).__name__}: {error}")
                entry["failed"] = f"{type(error).__name__}: {error}"[:400]
            report["reruns"].append(entry)
            write()
    write()
    return report


def accept(source_id: str) -> None:
    """Publish a staged re-run: a person runs this after reading the monitoring report."""
    staged = STAGING / "page-data" / "records" / f"{source_id}.json"
    if not staged.exists():
        raise SystemExit(f"nothing is staged for {source_id!r}")
    profile = build.load_records(source_id, STAGING / "page-data").get("profile", "full")
    if profile not in monitoring.ACCEPTABLE_PROFILES:
        raise SystemExit(
            f"the staged re-run of {source_id!r} used the {profile} profile and covers less than "
            "the published records; run it in full before accepting"
        )
    shutil.copyfile(staged, build.PAGE_DATA / "records" / f"{source_id}.json")
    build.build_inventory()
    print(f"{source_id}: staged records published; the assessment is a draft until signed again")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rerun", action="store_true", help="re-run stale sources (staged)")
    parser.add_argument("--accept", metavar="ID", help="publish a staged re-run")
    parser.add_argument("--only", metavar="ID", action="append", default=[],
                        help="re-run this source, stale or not (repeatable)")  # fmt: skip
    parser.add_argument("--profile", choices=build.PROFILES, default="full",
                        help="quick: small areas only, cannot be accepted; "
                        "extended: adds JRC's Texas box (hours)")  # fmt: skip
    parser.add_argument("--again", action="store_true",
                        help="re-run even where one is already staged")  # fmt: skip
    args = parser.parse_args()
    if args.accept:
        accept(args.accept)
        return
    report = run(rerun=args.rerun or bool(args.only), only=tuple(args.only),
                 profile=args.profile, again=args.again)  # fmt: skip
    failed = [entry for entry in report["reruns"] if "failed" in entry]
    for entry in failed:
        print(f"{entry['source']}: re-run FAILED: {entry['failed']}")
    for state in report["sources"]:
        print(f"{state['source']}: {monitoring.state_text(state)}")
    raise SystemExit(1 if failed or report["needs_attention"] else 0)


if __name__ == "__main__":
    main()
