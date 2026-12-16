"""Dikes, canals, road embankments and the Macarretane barrage (Mozambique stage M5, FR-9, FR-10).

Statement.

1. Traced structures come from OpenStreetMap through the Overpass API (``QUERY``): dikes and
   embankments, dams and weirs, canals and drains, trunk to tertiary roads and railways, inside
   the domain's box. Each way keeps its OSM id, tags and geometry (``parse``), and gets a kind
   (``kind_of``).
2. The DEM embankment detector (``ridges``) works on the corrected terrain: relative elevation
   is the white top-hat (the terrain minus its grey opening by a square of ``window_px``
   pixels, so anything narrower than the window stands out by its height above the ground
   beside it), and curvature is the Laplacian of the terrain smoothed over 3 x 3 pixels (negative
   on a crest, where the slope falls away to both sides). A pixel is a ridge pixel when its
   relative elevation is at least ``rel_min`` and its Laplacian is negative; connected parts
   longer than ``min_length_m`` (extent along their main axis) and elongated
   (``min_elongation``, the ratio of the spreads along and across that axis) are candidates.
3. Reconciliation (``reconcile``): a traced structure is "found by both" when at least
   ``match_share`` of its sample points lie within ``tol_px`` of a candidate; a candidate is
   "DEM only" when no traced structure lies within ``tol_px`` of ``match_share`` of its pixels.
4. Crest levels (``crest``): profiles across each structure every ``step_m``; on each profile
   the crest is the highest terrain within ``crest_half_m`` of the line and each side's floodplain
   level is the median of the terrain from ``plain_from_m`` to ``plain_to_m`` away; the height is
   the crest above the lower side. A structure's crest level and height are the medians over its
   profiles. Every crest level is a placeholder: it is read from a 30 m surface model, not
   surveyed.
5. A decision for each structure (``decide``) from its kind and its height.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy import ndimage

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
QUERY = """[out:json][timeout:300];
(
  way["man_made"~"^(dyke|embankment|dam|weir)$"]({b});
  way["embankment"~"^(yes|dyke|levee)$"]({b});
  way["dyke"]({b});
  way["waterway"~"^(canal|ditch|drain|dam|weir)$"]({b});
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"]({b});
  way["railway"~"^(rail|abandoned|disused)$"]({b});
  way["waterway"="river"]({b});
);
out tags geom;"""

KINDS = ("dike", "dam_or_weir", "canal", "road", "railway", "river")


def query(bounds: Sequence[float]) -> str:
    """The Overpass query for a box (west, south, east, north)."""
    w, s, e, n = bounds
    return QUERY.replace("{b}", f"{s:.4f},{w:.4f},{n:.4f},{e:.4f}")


def kind_of(tags: dict[str, str]) -> str | None:
    mm, ww = tags.get("man_made", ""), tags.get("waterway", "")
    if (
        mm in ("dyke", "embankment")
        or tags.get("embankment") in ("yes", "dyke", "levee")
        or ("dyke" in tags)
    ):
        if "highway" in tags:
            return "road"
        if "railway" in tags:
            return "railway"
        return "dike"
    if mm in ("dam", "weir") or ww in ("dam", "weir"):
        return "dam_or_weir"
    if ww in ("canal", "ditch", "drain"):
        return "canal"
    if "highway" in tags:
        return "road"
    if "railway" in tags:
        return "railway"
    if ww == "river":
        return "river"
    return None


@dataclass
class Structure:
    id: str
    kind: str
    name: str
    lon: np.ndarray
    lat: np.ndarray
    tags: dict[str, str] = field(default_factory=dict)
    source: str = "OpenStreetMap"

    def length_m(self, radius_km: float) -> float:
        from flood_lab.mozambique.channel import chainage

        return float(chainage(self.lon, self.lat, radius_km)[-1])


def parse(doc: dict[str, Any]) -> list[Structure]:
    """Ways of an Overpass JSON answer (``out geom``) as structures; ways of no kind dropped."""
    out = []
    for e in doc.get("elements", []):
        if e.get("type") != "way" or "geometry" not in e:
            continue
        tags = e.get("tags", {})
        kind = kind_of(tags)
        if kind is None or len(e["geometry"]) < 2:
            continue
        lon = np.array([g["lon"] for g in e["geometry"]], dtype=np.float64)
        lat = np.array([g["lat"] for g in e["geometry"]], dtype=np.float64)
        name = tags.get("name") or tags.get("ref") or ""
        out.append(Structure(f"osm-way-{e['id']}", kind, name, lon, lat, dict(tags)))
    return out


# ---------------------------------------------------------------------------- geometry on a grid
def resample_line(rows: np.ndarray, cols: np.ndarray, step_px: float) -> np.ndarray:
    """Points every ``step_px`` pixels along a line given in (fractional) rows and columns;
    returns an (n, 2) array of (row, col)."""
    pts = np.column_stack([rows, cols]).astype(np.float64)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] == 0:
        return pts[:1]
    t = np.arange(0.0, s[-1] + 1e-9, step_px)
    return np.column_stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])])


def sample(z: np.ndarray, rows: np.ndarray, cols: np.ndarray) -> np.ndarray:
    """Nearest-pixel values at fractional (row, col); NaN off the grid."""
    r, c = np.floor(rows).astype(int), np.floor(cols).astype(int)
    ok = (r >= 0) & (r < z.shape[0]) & (c >= 0) & (c < z.shape[1])
    out = np.full(r.shape, np.nan)
    out[ok] = z[r[ok], c[ok]]
    return out


# ---------------------------------------------------------------------------- detector
@dataclass(frozen=True)
class Ridges:
    labels: np.ndarray
    relative: np.ndarray
    candidates: list[dict[str, Any]]


def ridges(
    z: np.ndarray,
    valid: np.ndarray,
    *,
    pixel_m: float,
    window_px: int,
    rel_min: float,
    min_length_m: float,
    min_elongation: float,
) -> Ridges:
    """Elongated raised lines in the terrain (statement step 2)."""
    filled = np.where(valid, z, np.nanmedian(z[valid]) if valid.any() else 0.0)
    base = ndimage.grey_opening(filled, size=(window_px, window_px), mode="nearest")
    rel = np.where(valid, filled - base, np.nan)
    lap = ndimage.laplace(ndimage.uniform_filter(filled, 3, mode="nearest"))
    pix = valid & (np.nan_to_num(rel) >= rel_min) & (lap < 0)
    labels, n = ndimage.label(pix, structure=np.ones((3, 3), dtype=bool))
    keep = np.zeros(n + 1, dtype=bool)
    cands = []
    counts = np.bincount(labels.ravel(), minlength=n + 1)
    # a part shorter than min_length_m cannot hold enough pixels to be long enough
    big = counts >= max(3, int(min_length_m / pixel_m))
    objects = ndimage.find_objects(labels)
    for i, sl in enumerate(objects, start=1):
        if sl is None or not big[i]:
            continue
        rr, cc = np.nonzero(labels[sl] == i)
        if rr.size < 3:
            continue
        rr = rr + sl[0].start
        cc = cc + sl[1].start
        pts = np.column_stack([rr, cc]).astype(np.float64)
        centred = pts - pts.mean(axis=0)
        cov = np.cov(centred.T)
        vals, vecs = np.linalg.eigh(cov)
        major = vecs[:, -1]
        proj = centred @ major
        length = float((proj.max() - proj.min() + 1) * pixel_m)
        minor_sd = math.sqrt(max(vals[0], 1e-12))
        major_sd = math.sqrt(max(vals[-1], 1e-12))
        elong = major_sd / max(minor_sd, 0.5)
        if length < min_length_m or elong < min_elongation:
            continue
        keep[i] = True
        cands.append(
            {
                "label": i,
                "pixels": int(rr.size),
                "length_m": round(length, 0),
                "elongation": round(elong, 1),
                "median_relative_m": round(float(np.median(rel[rr, cc])), 2),
                "centre_rc": [float(rr.mean()), float(cc.mean())],
            }
        )
    kept = np.where(keep[labels], labels, 0)
    return Ridges(labels=kept, relative=rel, candidates=cands)


def reconcile(
    lines_rc: Sequence[np.ndarray], labels: np.ndarray, *, tol_px: float, match_share: float
) -> tuple[list[dict[str, Any]], dict[int, list[int]]]:
    """Which traced lines the detector found, and which candidates no line explains.

    Returns, per line, the share of its points within ``tol_px`` of a candidate pixel and the
    candidate labels touched; and, per candidate label, the indices of the lines that explain it
    (empty for a candidate found by the DEM only)."""
    near_cand = ndimage.distance_transform_edt(labels == 0) <= tol_px
    owner_rows, owner_cols = ndimage.distance_transform_edt(
        labels == 0, return_distances=False, return_indices=True
    )
    lines_mask = np.zeros(labels.shape, dtype=bool)
    per_line = []
    for pts in lines_rc:
        r = np.floor(pts[:, 0]).astype(int)
        c = np.floor(pts[:, 1]).astype(int)
        ok = (r >= 0) & (r < labels.shape[0]) & (c >= 0) & (c < labels.shape[1])
        if not ok.any():
            per_line.append({"share": 0.0, "labels": [], "on_grid": 0})
            continue
        r, c = r[ok], c[ok]
        hit = near_cand[r, c]
        lab = labels[owner_rows[r[hit], c[hit]], owner_cols[r[hit], c[hit]]]
        lines_mask[r, c] = True
        per_line.append(
            {
                "share": round(float(hit.mean()), 3),
                "labels": sorted({int(x) for x in lab if x}),
                "on_grid": int(ok.sum()),
            }
        )
    near_line = ndimage.distance_transform_edt(~lines_mask) <= tol_px
    explained: dict[int, list[int]] = {}
    for lab in np.unique(labels[labels > 0]):
        pix = labels == lab
        share = float(near_line[pix].mean())
        explained[int(lab)] = (
            [
                i
                for i, p in enumerate(per_line)
                if int(lab) in p["labels"] and p["share"] >= match_share
            ]
            if share >= match_share
            else []
        )
    return per_line, explained


# ---------------------------------------------------------------------------- crest levels
def profile_across(
    z: np.ndarray, r: float, c: float, dr: float, dc: float, half_px: float, step_px: float
) -> tuple[np.ndarray, np.ndarray]:
    """Terrain on a line through (r, c) at right angles to the unit direction (dr, dc); offsets
    in pixels, negative to the left."""
    nr, nc = -dc, dr
    t = np.arange(-half_px, half_px + 1e-9, step_px)
    return t, sample(z, r + t * nr, c + t * nc)


def crest(
    offsets_m: np.ndarray,
    z: np.ndarray,
    *,
    crest_half_m: float,
    plain_from_m: float,
    plain_to_m: float,
) -> dict[str, float] | None:
    """Crest, the two floodplain levels and the height of one profile (statement step 4)."""
    a = np.abs(offsets_m)
    top = z[(a <= crest_half_m) & np.isfinite(z)]
    left = z[(offsets_m <= -plain_from_m) & (offsets_m >= -plain_to_m) & np.isfinite(z)]
    right = z[(offsets_m >= plain_from_m) & (offsets_m <= plain_to_m) & np.isfinite(z)]
    if top.size == 0 or left.size == 0 or right.size == 0:
        return None
    level = float(top.max())
    lo, hi = float(np.median(left)), float(np.median(right))
    return {
        "crest_m": level,
        "plain_left_m": lo,
        "plain_right_m": hi,
        "height_m": level - max(lo, hi),
        "height_low_side_m": level - min(lo, hi),
    }


def crest_along(
    z: np.ndarray,
    pts_rc: np.ndarray,
    *,
    pixel_m: float,
    step_m: float,
    crest_half_m: float,
    plain_from_m: float,
    plain_to_m: float,
) -> list[dict[str, Any]]:
    """Profiles every ``step_m`` along a line given as dense (row, col) points."""
    if len(pts_rc) < 2:
        return []
    every = max(1, int(round(step_m / pixel_m)))
    out = []
    for k in range(0, len(pts_rc), every):
        a, b = pts_rc[max(0, k - 1)], pts_rc[min(len(pts_rc) - 1, k + 1)]
        d = b - a
        norm = math.hypot(*d)
        if norm == 0:
            continue
        t, prof = profile_across(z, *pts_rc[k], d[0] / norm, d[1] / norm, plain_to_m / pixel_m, 0.5)
        got = crest(
            t * pixel_m,
            prof,
            crest_half_m=crest_half_m,
            plain_from_m=plain_from_m,
            plain_to_m=plain_to_m,
        )
        if got is not None:
            got["at_rc"] = [float(pts_rc[k][0]), float(pts_rc[k][1])]
            out.append(got)
    return out


def summary(profiles: list[dict[str, Any]]) -> dict[str, Any]:
    if not profiles:
        return {"profiles": 0}
    h = np.array([p["height_m"] for p in profiles])
    low = np.array([p["height_low_side_m"] for p in profiles])
    c = np.array([p["crest_m"] for p in profiles])
    return {
        "profiles": len(profiles),
        "crest_m": round(float(np.median(c)), 2),
        "height_m": round(float(np.median(h)), 2),
        "height_low_side_m": round(float(np.median(low)), 2),
        "height_p25_m": round(float(np.percentile(h, 25)), 2),
        "height_p75_m": round(float(np.percentile(h, 75)), 2),
        "raised_share": round(float((h > 0).mean()), 3),
    }


def decide(
    kind: str, height_m: float | None, *, dike_min: float, road_min: float, found_by_dem: bool
) -> str:
    """The decision for a structure (statement step 5)."""
    if kind == "river":
        return "not a structure: river centreline, used for checking only"
    if height_m is None:
        return "excluded: no profile on the terrain"
    if kind == "dike":
        if height_m >= dike_min:
            return "line weir at the DEM crest (placeholder)"
        return "fallback: two variants, without and with a uniform 2 m dike"
    if kind == "dam_or_weir":
        if height_m > 0:
            return "line weir at the DEM crest (placeholder); gates not modelled"
        return "excluded: no crest above the ground on both sides in the DEM"
    if kind in ("road", "railway"):
        if height_m >= road_min and found_by_dem:
            return "line weir at the DEM crest (placeholder)"
        return "excluded: not raised enough in the DEM to act as an embankment"
    if kind == "canal":
        if height_m >= dike_min and found_by_dem:
            return "line weir at the DEM crest of the canal bank (placeholder)"
        return "excluded: canal banks not raised in the DEM; conveyance not modelled"
    raise ValueError(f"unknown kind {kind!r}")
