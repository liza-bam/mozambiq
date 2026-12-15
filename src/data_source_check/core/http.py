"""HTTPS opener that verifies against the certifi bundle.

The macOS system bundle lacks GlobalSign Root R46, which the JRC servers have used since 2026, so
urllib's default context fails on them. crc-sdk's `requests` already uses certifi; so does this.
"""

from __future__ import annotations

import ssl
from typing import Any
from urllib.request import Request
from urllib.request import urlopen as _urlopen

import certifi

CONTEXT = ssl.create_default_context(cafile=certifi.where())


def urlopen(request: Request | str, *, timeout: float) -> Any:
    """`urllib.request.urlopen` with the certifi context."""
    return _urlopen(request, timeout=timeout, context=CONTEXT)  # noqa: S310
