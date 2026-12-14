"""Which area Stage R covers: the pilot box or the northern-Texas study area.

Set by the environment variable ``CRC_RADAR_AREA`` (``focus``, the default, or ``north``), read once
at import, so every radar module (pairs, mask, swath window, domains, lightning crop, plants) uses
the same core box. ``focus`` is the pilot box of report 7 (decision R-c, 2026-12-13) and rebuilds it
unchanged; ``north`` is the study area of decision R-c revised (2026-12-13, ``crc_lab.study_area``).

Boxes are ``(lon_min, lat_min, lon_max, lat_max)``. Domains and the swath window are clipped to
``mrms.BOX``, the box every radar cache holds (107-93 W, 25.5-37 N): a domain reaching past it would
divide the swaths it holds by area that holds no data. The pilot box's domains lie inside it, so the
clip changes nothing there.
"""

from __future__ import annotations

import os

from crc_lab.radar import mrms
from crc_lab.wind.box import NORTH_TX

Bounds = tuple[float, float, float, float]

PILOT: Bounds = (-101.0, 32.0, -96.0, 34.5)  # decision R-c
NORTH: Bounds = (NORTH_TX.west, NORTH_TX.south, NORTH_TX.east, NORTH_TX.north)
AREAS: dict[str, Bounds] = {"focus": PILOT, "north": NORTH}
LABELS = {
    "focus": "pilot box 32-34.5 N 96-101 W",
    "north": "northern Texas study area 31-36.5 N 93.5-103.1 W",
}

NAME = os.environ.get("CRC_RADAR_AREA", "focus")
if NAME not in AREAS:
    raise ValueError(f"CRC_RADAR_AREA must be one of {sorted(AREAS)}, not {NAME!r}")
CORE: Bounds = AREAS[NAME]
LABEL = LABELS[NAME]
DATA_BOX: Bounds = mrms.BOX
#: suffix of this area's output and cache folders ("" for the pilot box, so its paths stay)
SUFFIX = "" if NAME == "focus" else f"_{NAME}"


def clip(box: Bounds) -> Bounds:
    """``box`` cut to the radar caches' box."""
    return (
        max(box[0], DATA_BOX[0]),
        max(box[1], DATA_BOX[1]),
        min(box[2], DATA_BOX[2]),
        min(box[3], DATA_BOX[3]),
    )


def grown(box: Bounds, degrees: float) -> Bounds:
    """``box`` grown by ``degrees`` on every side, then clipped."""
    return clip((box[0] - degrees, box[1] - degrees, box[2] + degrees, box[3] + degrees))
