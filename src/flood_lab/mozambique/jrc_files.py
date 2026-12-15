"""The JRC publisher's files for Mozambique, held whole in the cache and fetched when live.

Kept apart from ``reference.jrc_maps``, which only reads files: the reader imports nothing from
the network side of the lab. Files live in ``data/cache/flood/mozambique/jrc/`` laid out as on the
server, each with a checksum sidecar (``flood_lab.net``).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from flood_lab import cache, net
from flood_lab.reference.jrc_maps import BASE, PERIODS, depth_name


def folder() -> Path:
    return cache.root() / "mozambique" / "jrc"


class Publisher:
    """The publisher's files held in ``root``, laid out as on the server, fetched when ``live``."""

    def __init__(self, root: Path, *, live: bool, base: str = BASE) -> None:
        self.root, self.live, self.base = root, live, base
        self.used: dict[str, dict[str, Any]] = {}

    def file(self, name: str) -> Path:
        path = self.root / name
        self.used[name] = net.fetch(f"{self.base}/{name}", path, live=self.live)
        return path

    def has(self, name: str) -> bool:
        return net.held(self.root / name) is not None

    def has_tile(self, tile: str) -> bool:
        return all(self.has(depth_name(tile, p)) for p in PERIODS)

    def folder(self, name: str) -> list[dict[str, str]]:
        """A folder's directory page: fetched when live, else the copy a live run stored."""
        path = self.root / f"listing_{name}.json"
        if self.live:
            rows = net.listing(f"{self.base}/{name}")
            when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            stored = {"url": f"{self.base}/{name}/", "rows": rows, "retrieved_at": when}
            net.write_json(path, stored)
            return rows
        if not path.exists():
            raise FileNotFoundError(f"no stored listing of {name}/")
        return json.loads(path.read_text(encoding="utf-8"))["rows"]
