"""Satellite acquisitions over the Chókwè domain for the three floods (Mozambique stage M6, FR-11).

The three events, each with its inventory window and its reported peak at Chókwè:

- February 2000: the second flood wave after cyclone Eline. Sources disagree by a day: an OCHA
  situation report has the Limpopo peaking on 26 February, a USAID fact sheet has water levels
  peaking "late on Sunday, February 27" and Chókwè flooding on 27 February. Both are read
  second-hand (ReliefWeb refused automated reads); the peak window is 26 to 27 Feb, tag inferred.
- January 2013: Lusa (RTP, 24 Jan 2013) reports 9.8 m at Chókwè "on Wednesday", 23 Jan; AIM
  (24 Jan 2013) has the main flood wave reaching Chókwè at about 11:00 on Wednesday. Neither says
  "peak"; the peak window is 23 Jan, tag inferred.
- January 2026: Chókwè and Guijá submerged on 15 to 16 January (requirements section 14); AIM of
  21 Jan 2026 gives a peak of almost 10 m without a date. Peak window 15 to 16 Jan, tag inferred.

Days from the peak are counted from the middle of the peak window (``reference_peak``), so they
carry an uncertainty of about half the window plus the sources' disagreement.

Acquisitions come from catalogue answers (STAC item collections, NASA CMR granule lists) stored
with their checksums in the cache. One row is one catalogue item; ``passes`` groups the scenes of
one overpass. ``domain_share`` is the share of the domain's area inside the item's footprint, on
the WGS84 ellipsoid.
"""

from __future__ import annotations

import json
import time
import urllib.parse
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from flood_lab import net


@dataclass(frozen=True)
class Event:
    id: str
    window_start: date
    window_end: date
    peak_first: date
    peak_last: date
    peak_tag: str
    peak_source: str


EVENTS: dict[str, Event] = {
    "2000": Event(
        "2000",
        date(2000, 2, 1),
        date(2000, 3, 31),
        date(2000, 2, 26),
        date(2000, 2, 27),
        "I",
        "OCHA, Mozambique floods situation report (ReliefWeb, March 2000): the Limpopo "
        "'peaked on February 26'; USAID Southern Africa floods fact sheet (FY 2000): water "
        "levels 'peaked in most areas late on Sunday, February 27', Chókwè flooded on 27 Feb. "
        "Both read second-hand through search summaries (ReliefWeb refused automated reads).",
    ),
    "2013": Event(
        "2013",
        date(2013, 1, 10),
        date(2013, 2, 15),
        date(2013, 1, 23),
        date(2013, 1, 23),
        "I",
        "Lusa via RTP, 24 Jan 2013: the Limpopo at Chókwè reached 9.8 m 'on Wednesday' "
        "(23 Jan; the 2000 record is given as 10 m); AIM, 24 Jan 2013: 'the main flood wave "
        "hit Chokwe at about 11.00 on Wednesday morning'. Neither names the peak.",
    ),
    "2026": Event(
        "2026",
        date(2026, 1, 8),
        date(2026, 1, 25),
        date(2026, 1, 15),
        date(2026, 1, 16),
        "I",
        "Requirements section 14: Chókwè and Guijá submerged on 15 to 16 January 2026; AIM, "
        "21 Jan 2026: peak of 'quase 10 metros' at Chókwè, date not given.",
    ),
}


def reference_peak(event: Event) -> datetime:
    """The middle of the peak window (from the first day's start to the last day's end)."""
    start = datetime(
        event.peak_first.year, event.peak_first.month, event.peak_first.day, tzinfo=UTC
    )
    end = datetime(event.peak_last.year, event.peak_last.month, event.peak_last.day, tzinfo=UTC)
    end += timedelta(days=1)
    return start + (end - start) / 2


def days_from_peak(event: Event, when: datetime) -> float:
    return (when - reference_peak(event)).total_seconds() / 86400.0


def parse_time(text: str) -> datetime:
    t = text.strip().replace("Z", "+00:00")
    if "." in t:
        head, tail = t.split(".", 1)
        frac = "".join(ch for ch in tail if ch.isdigit())
        zone = tail[len(frac) :]
        t = f"{head}.{frac[:6]}{zone}"
    out = datetime.fromisoformat(t)
    return out if out.tzinfo else out.replace(tzinfo=UTC)


# ---------------------------------------------------------------------------- rows
@dataclass(frozen=True)
class Acquisition:
    event: str
    source: str
    sensor: str
    product: str
    time: datetime
    domain_share: float
    cloud: float | None
    access: str
    geometry: Any = None
    usability: str = ""
    note: str = ""

    def days_from_peak(self) -> float:
        return days_from_peak(EVENTS[self.event], self.time)

    def row(self) -> dict[str, Any]:
        return {
            "event": self.event,
            "source": self.source,
            "sensor": self.sensor,
            "product": self.product,
            "time_utc": self.time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "days_from_peak": round(self.days_from_peak(), 2),
            "domain_share": round(self.domain_share, 4),
            "cloud_percent": None if self.cloud is None else round(float(self.cloud), 1),
            "access": self.access,
            "usability": self.usability,
            "note": self.note,
        }


def geodesic_area(geometry: Any) -> float:
    from pyproj import Geod

    if geometry is None or geometry.is_empty:
        return 0.0
    area, _ = Geod(ellps="WGS84").geometry_area_perimeter(geometry)
    return abs(float(area))


def domain_share(geometry: Any, domain: Any) -> float:
    import shapely

    if geometry is None or geometry.is_empty:
        return 0.0
    inter = shapely.intersection(shapely.make_valid(geometry), domain)
    total = geodesic_area(domain)
    return geodesic_area(inter) / total if total else 0.0


def stac_rows(
    features: Iterable[dict[str, Any]],
    *,
    event: str,
    source: str,
    sensor: str,
    access: str,
    domain: Any,
) -> list[Acquisition]:
    """One row per STAC item whose footprint meets the domain, by time."""
    import shapely

    out = []
    for f in features:
        g = shapely.geometry.shape(f["geometry"]) if f.get("geometry") else None
        share = domain_share(g, domain)
        if share <= 0:
            continue
        props = f.get("properties", {})
        cloud = props.get("eo:cloud_cover")
        when = props.get("datetime")
        note = ""
        if when is None:
            # A composite: STAC gives a period, not an instant; the row is dated at its start
            when = props["start_datetime"]
            note = f"composite of {props['start_datetime'][:10]} to {props['end_datetime'][:10]}"
        out.append(
            Acquisition(
                event=event,
                source=source,
                sensor=sensor,
                product=str(f["id"]),
                time=parse_time(when),
                domain_share=share,
                cloud=None if cloud is None else float(cloud),
                access=access,
                geometry=g,
                note=note,
            )
        )
    return sorted(out, key=lambda r: (r.time, r.product))


def _cmr_geometry(entry: dict[str, Any]) -> Any:
    import shapely

    parts = []
    for poly in entry.get("polygons", []) or []:
        ring = [float(v) for v in poly[0].split()]
        pts = [(ring[i + 1], ring[i]) for i in range(0, len(ring) - 1, 2)]
        parts.append(shapely.Polygon(pts))
    for box in entry.get("boxes", []) or []:
        s, w, n, e = (float(v) for v in box.split())
        parts.append(shapely.box(w, s, e, n))
    return shapely.make_valid(shapely.union_all(parts)) if parts else None


def cmr_rows(
    entries: Iterable[dict[str, Any]],
    *,
    event: str,
    source: str,
    sensor: str,
    access: str,
    domain: Any,
) -> list[Acquisition]:
    out = []
    for e in entries:
        g = _cmr_geometry(e)
        share = domain_share(g, domain)
        if share <= 0:
            continue
        out.append(
            Acquisition(
                event=event,
                source=source,
                sensor=sensor,
                product=str(e["title"]),
                time=parse_time(e["time_start"]),
                domain_share=share,
                cloud=float(e["cloud_cover"]) if e.get("cloud_cover") not in (None, "") else None,
                access=access,
                geometry=g,
            )
        )
    return sorted(out, key=lambda r: (r.time, r.product))


def passes(rows: Sequence[Acquisition], *, minutes: float, domain: Any = None) -> list[Acquisition]:
    """Scenes of one overpass (same source and sensor, each within ``minutes`` of the previous)
    as one row: products joined, footprints united, cloud the mean of the scenes' values."""
    import shapely

    out: list[Acquisition] = []
    group: list[Acquisition] = []

    def close() -> None:
        if not group:
            return
        geom = shapely.union_all([g.geometry for g in group if g.geometry is not None])
        clouds = [g.cloud for g in group if g.cloud is not None]
        share = (
            domain_share(geom, domain)
            if domain is not None
            else min(1.0, sum(g.domain_share for g in group))
        )
        out.append(
            replace(
                group[0],
                product=" + ".join(g.product for g in group),
                geometry=geom,
                domain_share=share,
                cloud=sum(clouds) / len(clouds) if clouds else None,
            )
        )
        group.clear()

    for r in sorted(rows, key=lambda r: (r.source, r.sensor, r.time)):
        if group and (
            r.source != group[-1].source
            or r.sensor != group[-1].sensor
            or (r.time - group[-1].time) > timedelta(minutes=minutes)
        ):
            close()
        group.append(r)
    close()
    return sorted(out, key=lambda r: (r.time, r.source))


# ---------------------------------------------------------------------------- catalogue answers
def _store(path: Path, raw: bytes, meta: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(raw)
    part.replace(path)
    net.write_json(
        net.sidecar(path),
        {
            **meta,
            "sha256": net.sha256(path),
            "bytes": path.stat().st_size,
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "last_modified": "",
            "etag": "",
        },
    )


def stac_search(url: str, body: dict[str, Any], path: Path, *, live: bool) -> list[dict[str, Any]]:
    """Every item of a STAC search (POST, following ``next`` links), held at ``path``."""
    if net.held(path):
        return json.loads(path.read_text(encoding="utf-8"))["features"]
    if not live:
        raise FileNotFoundError(f"no STAC answer at {path}")
    from urllib.request import Request
    from urllib.request import urlopen as _urlopen

    feats: list[dict[str, Any]] = []
    request: Any = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "User-Agent": net.USER_AGENT},
    )
    for _ in range(50):
        with _urlopen(request, timeout=300, context=net.CONTEXT) as response:  # noqa: S310
            doc = json.loads(response.read())
        feats += doc.get("features", [])
        nxt = [link for link in doc.get("links", []) if link.get("rel") == "next"]
        if not nxt:
            break
        link = nxt[0]
        if link.get("method", "GET").upper() == "POST":
            request = Request(
                link["href"],
                data=json.dumps(link.get("body", body)).encode(),
                headers={"Content-Type": "application/json", "User-Agent": net.USER_AGENT},
            )
        else:
            request = Request(link["href"], headers={"User-Agent": net.USER_AGENT})
        time.sleep(0.5)
    raw = json.dumps({"type": "FeatureCollection", "features": feats}).encode()
    _store(path, raw, {"url": url, "query": body})
    return feats


def cmr_search(params: dict[str, str], path: Path, *, live: bool) -> list[dict[str, Any]]:
    """Every granule of a NASA CMR search (JSON, up to 2000), held at ``path``."""
    url = "https://cmr.earthdata.nasa.gov/search/granules.json?" + urllib.parse.urlencode(
        {**params, "page_size": "2000"}
    )
    net.fetch(url, path, live=live, timeout=300)
    return json.loads(path.read_text(encoding="utf-8"))["feed"]["entry"]
