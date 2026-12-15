"""HTTPS for the flood lab, verified against the certifi bundle, and cached downloads.

Python's own certificate store on the build Mac lacks GlobalSign Root R46, which the JRC servers
use, so urllib's default context fails there; crc-sdk's ``requests`` and ``data_source_check``
(``core/http.py``) use certifi, and so does this. Verification is never turned off.

``fetch`` keeps a downloaded file whole with a sidecar ``<name>.json`` (url, sha256, bytes,
retrieved_at, last_modified, etag), the layout the JRC check 0 cache already uses, so a copy made
there is reused here; a copy whose size no longer matches its sidecar is refused.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.request import Request
from urllib.request import urlopen as _urlopen

import certifi

CONTEXT = ssl.create_default_context(cafile=certifi.where())
USER_AGENT = "crc-lab-flood"


def urlopen(url: str, *, timeout: float = 60, method: str = "GET") -> Any:
    """``urllib.request.urlopen`` with the certifi context."""
    request = Request(url, method=method, headers={"User-Agent": USER_AGENT})
    return _urlopen(request, timeout=timeout, context=CONTEXT)  # noqa: S310


def reachable(url: str, *, timeout: float = 30) -> tuple[bool, str]:
    """A HEAD request: (answered, what happened)."""
    try:
        with urlopen(url, timeout=timeout, method="HEAD") as response:
            return True, f"HTTP {getattr(response, 'status', 200)}"
    except Exception as error:  # noqa: BLE001  the failure is the answer
        return False, f"{type(error).__name__}: {str(error)[:200]}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def sidecar(path: Path) -> Path:
    return path.with_name(path.name + ".json")


def held(path: Path) -> dict[str, Any] | None:
    """The sidecar of a whole copy, or None when there is no copy; a changed copy is refused."""
    note = sidecar(path)
    if not (path.exists() and note.exists()):
        return None
    record = json.loads(note.read_text(encoding="utf-8"))
    if path.stat().st_size != record["bytes"]:
        raise RuntimeError(f"{path}: size differs from its sidecar; the copy has changed")
    return record


def fetch(url: str, path: Path, *, live: bool, timeout: float = 120) -> dict[str, Any]:
    """The copy of ``url`` at ``path``: reused when held, else downloaded whole when ``live``."""
    record = held(path)
    if record is not None:
        return record
    if not live:
        raise FileNotFoundError(f"no copy of {url} at {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    with urlopen(url, timeout=timeout) as response, part.open("wb") as target:
        headers = {k.lower(): v for k, v in response.headers.items()}
        for chunk in iter(lambda: response.read(1 << 20), b""):
            target.write(chunk)
    stated = int(headers.get("content-length", -1))
    if stated >= 0 and part.stat().st_size != stated:
        part.unlink()
        raise RuntimeError(f"{path.name}: {part.stat().st_size} bytes, the server stated {stated}")
    os.replace(part, path)
    record = {
        "url": url,
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "last_modified": headers.get("last-modified", ""),
        "etag": headers.get("etag", ""),
    }
    write_json(sidecar(path), record)
    return record


def write_json(path: Path, payload: Any) -> None:
    """JSON written atomically (temporary file, then ``os.replace``)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


_ROW = re.compile(r'href="([^"?/][^"]*)"[^<]*</a></td><td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td>')


def parse_listing(html: str) -> list[dict[str, str]]:
    """Names, dates and sizes of an Apache directory page (the JRC FTP-over-HTTPS layout)."""
    return [{"name": n, "modified": m.strip(), "size": s.strip()} for n, m, s in _ROW.findall(html)]


def listing(url: str, *, timeout: float = 60) -> list[dict[str, str]]:
    with urlopen(url.rstrip("/") + "/", timeout=timeout) as response:
        return parse_listing(response.read().decode("utf-8", "replace"))
