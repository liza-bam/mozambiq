"""The focus box of the v2 plan and distances to it (decision R-c, 2026-12-13)."""

from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_KM = 6371.0088


@dataclass(frozen=True)
class Box:
    south: float = 32.0
    north: float = 34.5
    west: float = -101.0
    east: float = -96.0

    def contains(self, lat: float, lon: float) -> bool:
        return self.south <= lat <= self.north and self.west <= lon <= self.east

    def distance_km(self, lat: float, lon: float) -> float:
        """Approximate distance from a point to the box (0 inside); local equirectangular."""
        dlat = max(self.south - lat, 0.0, lat - self.north)
        dlon = max(self.west - lon, 0.0, lon - self.east)
        ky = math.pi * EARTH_KM / 180.0
        return math.hypot(dlat * ky, dlon * ky * math.cos(math.radians(lat)))

    def area_km2(self) -> float:
        """Area on the sphere."""
        band = math.sin(math.radians(self.north)) - math.sin(math.radians(self.south))
        return EARTH_KM**2 * math.radians(self.east - self.west) * band

    def grown(self, degrees: float) -> Box:
        return Box(
            self.south - degrees, self.north + degrees, self.west - degrees, self.east + degrees
        )

    def centred(self, lat: float, lon: float) -> Box:
        """A box of this size centred on a point."""
        half_lat, half_lon = (self.north - self.south) / 2, (self.east - self.west) / 2
        return Box(lat - half_lat, lat + half_lat, lon - half_lon, lon + half_lon)


FOCUS = Box()
#: Northern Texas, the study area from 2026-12-13 (Panhandle, Odessa, Waco; decision R-c revised):
#: 31-36.5 N, 103.1-93.5 W. FOCUS stays as the pilot box the first results were built in.
NORTH_TX = Box(31.0, 36.5, -103.1, -93.5)
#: Texas bounding box (the statewide run): 25.8-36.5 N, 106.65-93.5 W
TEXAS = Box(25.8, 36.5, -106.65, -93.5)
EXTENTS = {"focus": FOCUS, "north": NORTH_TX, "texas": TEXAS}


def parse_extent(text: str) -> Box:
    """``focus``, ``north``, ``texas`` or ``south,north,west,east`` in degrees."""
    if text in EXTENTS:
        return EXTENTS[text]
    parts = [float(x) for x in text.split(",")]
    if len(parts) != 4 or parts[0] >= parts[1] or parts[2] >= parts[3]:
        raise ValueError(f"extent {text!r}: give focus, north, texas or south,north,west,east")
    return Box(*parts)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(a))


def versions() -> dict[str, str]:
    """Installed crc-sdk and crc-framework, recorded in every output."""
    from importlib.metadata import version

    return {name: version(name) for name in ("crc-sdk", "crc-framework")}
