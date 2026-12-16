"""Which area Stage R covers: the pilot box, the northern-Texas study area or the whole state.

Set by the environment variable ``CRC_RADAR_AREA`` (``focus``, the default, ``north`` or ``texas``),
read once at import, so every radar module uses the same boxes. ``focus`` is the pilot box of
report 7 (decision R-c, 2026-12-13) and rebuilds it unchanged; ``north`` is the study area of
decision R-c revised (2026-12-13, ``crc_lab.study_area``); ``texas`` is the whole state (Stage S).

Two boxes per area. The loss area (``CORE``) holds the plants and sets the swath window. The
calibration area (``CAL_CORE``) is where the calibration pairs, the MESH-to-size conversion, the
lightning crop, the environmental filter and the domains D0-D2 (era map, weight reference) are
taken. They are the same box for ``focus`` and ``north``; ``texas`` keeps the north's
calibration (decisions S-a and S-d, 2026-12-16: one conversion statewide, no lightning pull for the
south), so its calibration reads the north's caches and gives the north's numbers.

Boxes are ``(lon_min, lat_min, lon_max, lat_max)``. Domains and the swath window are clipped to
``mrms.BOX``, the box every radar cache holds (107-93 W, 25.5-37 N): a domain reaching past it would
divide the swaths it holds by area that holds no data. The pilot box's domains lie inside it, so the
clip changes nothing there.
"""

from __future__ import annotations

import os

from crc_lab.radar import mrms
from crc_lab.wind.box import NORTH_TX, TEXAS

Bounds = tuple[float, float, float, float]

PILOT: Bounds = (-101.0, 32.0, -96.0, 34.5)  # decision R-c
NORTH: Bounds = (NORTH_TX.west, NORTH_TX.south, NORTH_TX.east, NORTH_TX.north)
STATE: Bounds = (TEXAS.west, TEXAS.south, TEXAS.east, TEXAS.north)
AREAS: dict[str, Bounds] = {"focus": PILOT, "north": NORTH, "texas": STATE}
LABELS = {
    "focus": "pilot box 32-34.5 N 96-101 W",
    "north": "northern Texas study area 31-36.5 N 93.5-103.1 W",
    "texas": "whole of Texas 25.8-36.5 N 93.5-106.65 W",
}
#: area whose calibration an area uses (decisions S-a, S-d: the statewide run keeps the north's)
CALIBRATION_OF = {"texas": "north"}

NAME = os.environ.get("CRC_RADAR_AREA", "focus")
if NAME not in AREAS:
    raise ValueError(f"CRC_RADAR_AREA must be one of {sorted(AREAS)}, not {NAME!r}")
CORE: Bounds = AREAS[NAME]
LABEL = LABELS[NAME]
CALIBRATION = CALIBRATION_OF.get(NAME, NAME)
CAL_CORE: Bounds = AREAS[CALIBRATION]
CAL_LABEL = LABELS[CALIBRATION]
DATA_BOX: Bounds = mrms.BOX
#: suffix of this area's output folders ("" for the pilot box, so its paths stay)
SUFFIX = "" if NAME == "focus" else f"_{NAME}"
#: suffix of the calibration caches (lightning), which follow the calibration area
CAL_SUFFIX = "" if CALIBRATION == "focus" else f"_{CALIBRATION}"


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
