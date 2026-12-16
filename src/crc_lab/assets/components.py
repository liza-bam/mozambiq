# ruff: noqa: E501
"""Stage CA: a solar plant as components with value shares (plan CA.1, decision CA-a).

The table lives in ``components.json`` beside this module: each component's share of plant value, its
range (the sensitivity), the hazards that reach it, its tag and its evidence, all as the plan states
them (run 4 §4a: Sargent & Lundy Case 16 cost structure). The shares sum to 1, so component losses
sum to the plant loss. The same file holds the hazard-to-component rules and the downtime tiers of
CA.2 and CA.3, each with its tag.

``Component`` and ``check_shares`` are copied from ``flood_lab.risk.components`` (decision CA-f:
``crc_lab`` may not import ``flood_lab``, tests/test_projects.py), with the flood fields (height)
replaced by the range, hazards and evidence. Move them to ``lab_common`` when a third user appears.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PARAMETERS = Path(__file__).with_name("components.json")
SCHEMA = "plant-components/v0"
HAZARDS = ("hail", "wind", "tornado")


@dataclass(frozen=True)
class Component:
    name: str
    label: str
    share: float
    share_range: tuple[float, float] | None
    hazards: tuple[str, ...]
    tag: str
    evidence: str


def check_shares(components: Sequence[Component]) -> None:
    """Shares non-negative and summing to 1 (to 1e-12); copied from flood_lab.risk.components."""
    total = sum(c.share for c in components)
    if abs(total - 1.0) > 1e-12 or any(c.share < 0 for c in components):
        raise ValueError(f"component shares must be non-negative and sum to 1, got {total}")


def load(path: Path = PARAMETERS) -> dict[str, Any]:
    doc = json.loads(path.read_text())
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"expected schema {SCHEMA!r}, got {doc.get('schema')!r}")
    return doc


def components(path: Path = PARAMETERS) -> tuple[Component, ...]:
    """The component table, checked: shares sum to 1, hazards known, central share inside its range."""
    out = []
    for c in load(path)["components"]:
        rng = tuple(c["range"]) if c["range"] is not None else None
        bad = set(c["hazards"]) - set(HAZARDS)
        if bad:
            raise ValueError(f"{c['name']}: unknown hazards {sorted(bad)}")
        if rng is not None and not rng[0] <= c["share"] <= rng[1]:
            raise ValueError(f"{c['name']}: share {c['share']} outside its range {rng}")
        out.append(
            Component(c["name"], c["label"], float(c["share"]), rng, tuple(c["hazards"]), c["tag"], c["evidence"])
        )  # fmt: skip
    check_shares(out)
    return tuple(out)


def with_share(table: Sequence[Component], name: str, share: float) -> tuple[Component, ...]:
    """The table with one component's share set to ``share``; the remainder takes up the difference
    (the sensitivity over CA.1's ranges, one component at a time)."""
    from dataclasses import replace

    old = next(c.share for c in table if c.name == name)
    out = tuple(
        replace(c, share=share)
        if c.name == name
        else replace(c, share=c.share - (share - old))
        if c.name == "remainder"
        else c
        for c in table
    )
    check_shares(out)
    return out


COMPONENTS: tuple[Component, ...] = components()
NAMES = tuple(c.name for c in COMPONENTS)
