"""The river channel of Mozambique stage M5 (requirements FR-9, section 7 "Channel").

Statement. The centreline and widths are the SWOT River Database (SWORD) nodes of the Limpopo and
the Elefantes inside the domain, in network order from upstream to downstream (``network``). The
channel is rectangular. Its bankfull flow is the 2-year flow, the median of the annual maxima of
daily flow in a hydrological year that starts on 1 October (``annual_maxima``, ``median_flow``),
taken from a named, versioned flow source by the caller. The depth follows the reasoning of Neal
et al. 2021 (abstract read; the paper itself could not be fetched): the bankfull water surface is
the bank height, and the depth at each node is what carries the bankfull flow with that water
surface under gradually varied flow (friction against the fall of the energy line, velocity head
included, ``gvf_depths``), not under uniform flow at the surface slope.
The bank height is the low bank beside each node, smoothed and made non-increasing downstream
(``bank_profile``). The bed is the bank height minus the depth; it is burned into the terrain
over the width (``burn``), and the burned channel must connect the upstream and downstream ends
(``connects``).

numpy and scipy only; nothing is read here.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

import numpy as np
from scipy import ndimage

G = 9.81


# ---------------------------------------------------------------------------- flow
def annual_maxima(
    days: Sequence[date], flows: Sequence[float], *, start_month: int = 10, min_days: int = 365
) -> dict[int, float]:
    """Largest daily flow of each complete hydrological year, keyed by the calendar year in which
    the hydrological year starts. A year counts when it holds ``min_days`` finite values."""
    by_year: dict[int, list[float]] = {}
    for d, q in zip(days, flows, strict=True):
        if q is None or not math.isfinite(q):
            continue
        year = d.year if d.month >= start_month else d.year - 1
        by_year.setdefault(year, []).append(float(q))
    return {y: max(v) for y, v in sorted(by_year.items()) if len(v) >= min_days}


def median_flow(maxima: Iterable[float]) -> float:
    """The 2-year flow as the median of the annual maxima (exceeded in half the years)."""
    values = sorted(maxima)
    if not values:
        raise ValueError("no annual maximum")
    return float(np.median(values))


def gumbel_flow(maxima: Iterable[float], period: float) -> float:
    """Gumbel (EV1) flow of a return period, fitted by the method of moments."""
    x = np.asarray(list(maxima), dtype=np.float64)
    if x.size < 2:
        raise ValueError("two annual maxima at least")
    scale = math.sqrt(6.0) * float(x.std(ddof=1)) / math.pi
    loc = float(x.mean()) - 0.5772156649 * scale
    return loc - scale * math.log(-math.log(1.0 - 1.0 / period))


# ---------------------------------------------------------------------------- hydraulics
def area_radius(width: float, depth: float) -> tuple[float, float]:
    area = width * depth
    return area, area / (width + 2.0 * depth)


def friction_slope(q: float, width: float, depth: float, n: float) -> float:
    """Manning friction slope of a rectangular section."""
    area, radius = area_radius(width, depth)
    v = q / area
    return (n * v) ** 2 / radius ** (4.0 / 3.0)


def normal_depth(q: float, width: float, slope: float, n: float) -> float:
    """Depth at which a rectangular channel carries ``q`` in uniform flow (bisection)."""
    if q <= 0 or width <= 0 or slope <= 0 or n <= 0:
        raise ValueError("flow, width, slope and roughness must be positive")
    lo, hi = 1e-4, 1.0
    while friction_slope(q, width, hi, n) > slope:
        hi *= 2.0
        if hi > 1e4:
            raise ValueError("no normal depth below 10 km")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if friction_slope(q, width, mid, n) > slope:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def critical_depth(q: float, width: float) -> float:
    return ((q / width) ** 2 / G) ** (1.0 / 3.0)


@dataclass(frozen=True)
class GvfResult:
    depth: np.ndarray
    #: nodes where the solved flow is supercritical (Froude number 1 or more)
    critical: np.ndarray
    #: nodes where the depth reached ``max_depth`` (the energy line too flat to carry the flow)
    capped: np.ndarray
    iterations: int
    converged: bool


def gvf_depths(
    chainage_m: Sequence[float],
    surface: Sequence[float],
    width: Sequence[float],
    q: Sequence[float] | float,
    n: float,
    *,
    min_slope: float,
    max_depth: float,
    relax: float = 0.3,
    tol: float = 1e-4,
    max_iter: int = 1000,
) -> GvfResult:
    """Depths that carry ``q`` with the water surface ``surface`` under gradually varied flow.

    ``chainage_m`` increases downstream. Gradually varied flow balances friction against the
    fall of the energy line: ``Sf(h) = -d(surface + V²/2g)/dx`` with ``V = q / (width · h)``
    and Manning's ``Sf``. The depth enters both sides, so the balance is solved as a fixed point:
    start from the uniform-flow depth at the surface slope, then repeatedly set each node's depth
    to the normal depth at the current energy slope (central differences; at least
    ``min_slope``; at most ``max_depth``), mixing ``relax`` of the new depth into the old, until
    no depth moves by more than ``tol`` metres. Where the width narrows the velocity head rises
    downstream and the energy line falls faster than the surface, so the depth differs from the
    uniform-flow depth at the surface slope; that difference is the point of Neal et al. 2021.

    (A node-by-node march of the energy equation from the outlet was tried first: with the
    velocity head of the same order as the fall between nodes it alternates between critical
    depth and the cap from one node to the next.)
    """
    x = np.asarray(chainage_m, dtype=np.float64)
    zs = np.asarray(surface, dtype=np.float64)
    w = np.asarray(width, dtype=np.float64)
    flows = np.broadcast_to(np.asarray(q, dtype=np.float64), x.shape)
    if not (x.shape == zs.shape == w.shape) or x.size < 2:
        raise ValueError("chainage, surface and width must be equal and hold two nodes at least")
    if np.any(np.diff(x) <= 0):
        raise ValueError("chainage must increase downstream")

    def normal(slopes: np.ndarray) -> np.ndarray:
        out = np.empty_like(slopes)
        for i in range(slopes.size):
            # the depth at the cap carries more than the flow when the slope is at least the
            # cap's slope; otherwise the cap holds
            cap_slope = friction_slope(float(flows[i]), float(w[i]), max_depth, n)
            if slopes[i] <= cap_slope:
                out[i] = max_depth
            else:
                out[i] = normal_depth(float(flows[i]), float(w[i]), float(slopes[i]), n)
        return out

    h = normal(np.maximum(-np.gradient(zs, x), min_slope))
    converged, it = False, 0
    for it in range(1, max_iter + 1):  # noqa: B007 (read after the loop)
        v = flows / (w * h)
        energy = zs + v * v / (2.0 * G)
        target = normal(np.maximum(-np.gradient(energy, x), min_slope))
        step = float(np.abs(target - h).max())
        h = (1.0 - relax) * h + relax * target
        if step < tol:
            converged = True
            break
    froude = flows / (w * h) / np.sqrt(G * h)
    return GvfResult(
        depth=h,
        critical=froude >= 1.0,
        capped=h >= max_depth - 1e-9,
        iterations=it,
        converged=converged,
    )


# ---------------------------------------------------------------------------- profiles
def decreasing_fit(z: Sequence[float]) -> np.ndarray:
    """The non-increasing sequence nearest ``z`` in least squares (pool adjacent violators)."""
    values: list[float] = []
    weights: list[int] = []
    for v in np.asarray(z, dtype=np.float64):
        values.append(float(v))
        weights.append(1)
        while len(values) > 1 and values[-2] < values[-1]:
            w = weights[-2] + weights[-1]
            values[-2] = (values[-2] * weights[-2] + values[-1] * weights[-1]) / w
            weights[-2] = w
            values.pop()
            weights.pop()
    return np.repeat(values, weights)


def bank_profile(
    bank: Sequence[float], *, median_window: int, mean_window: int, min_drop: float = 0.0
) -> np.ndarray:
    """The bankfull water surface from bank heights in downstream order: a running median over
    ``median_window`` nodes (drops single pits and spikes), the nearest non-increasing sequence
    (``decreasing_fit``; one low pit does not pull everything below it down, as a running
    minimum would), a running mean over ``mean_window`` nodes (turns the fit's steps into
    slopes; the mean of a non-increasing sequence stays non-increasing), and at least
    ``min_drop`` per node."""
    z = np.asarray(bank, dtype=np.float64)
    if not np.all(np.isfinite(z)):
        raise ValueError("bank heights must be finite")
    smooth = ndimage.median_filter(z, size=max(1, median_window), mode="nearest")
    fit = decreasing_fit(smooth)
    fit = ndimage.uniform_filter1d(fit, size=max(1, mean_window), mode="nearest")
    out = np.empty_like(fit)
    out[0] = fit[0]
    for i in range(1, fit.size):
        out[i] = min(fit[i], out[i - 1] - min_drop)
    return out


def chainage(lon: Sequence[float], lat: Sequence[float], radius_km: float) -> np.ndarray:
    """Distance along a line of points in metres (great circle between neighbours)."""
    lo, la = np.radians(np.asarray(lon, float)), np.radians(np.asarray(lat, float))
    dlo, dla = np.diff(lo), np.diff(la)
    a = np.sin(dla / 2) ** 2 + np.cos(la[:-1]) * np.cos(la[1:]) * np.sin(dlo / 2) ** 2
    step = 2 * radius_km * 1000.0 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return np.concatenate([[0.0], np.cumsum(step)])


# ---------------------------------------------------------------------------- the raster
def burn(
    terrain: np.ndarray,
    rows: Sequence[float],
    cols: Sequence[float],
    half_width_px: Sequence[float],
    bed: Sequence[float],
) -> tuple[np.ndarray, np.ndarray]:
    """Terrain with the bed burned in, and the channel mask.

    The centreline is densified to steps of half a pixel between nodes (width and bed linear
    between them); a pixel lies in the channel when its centre is within the half width of a
    densified point (at least the pixel holding the point), and takes the lower of its terrain
    and the bed of the nearest point."""
    r, c = np.asarray(rows, float), np.asarray(cols, float)
    hw, zb = np.asarray(half_width_px, float), np.asarray(bed, float)
    pts_r, pts_c, pts_w, pts_z = [r[:1]], [c[:1]], [hw[:1]], [zb[:1]]
    for i in range(r.size - 1):
        steps = max(1, math.ceil(2 * math.hypot(r[i + 1] - r[i], c[i + 1] - c[i])))
        t = np.arange(1, steps + 1) / steps
        pts_r.append(r[i] + t * (r[i + 1] - r[i]))
        pts_c.append(c[i] + t * (c[i + 1] - c[i]))
        pts_w.append(hw[i] + t * (hw[i + 1] - hw[i]))
        pts_z.append(zb[i] + t * (zb[i + 1] - zb[i]))
    pr, pc = np.concatenate(pts_r), np.concatenate(pts_c)
    pw, pz = np.concatenate(pts_w), np.concatenate(pts_z)
    out = terrain.copy()
    mask = np.zeros(terrain.shape, dtype=bool)
    best = np.full(terrain.shape, np.inf)
    level = np.full(terrain.shape, np.nan)
    for rr, cc, ww, zz in zip(pr, pc, pw, pz, strict=True):
        rad = max(0.5, ww)
        r0, r1 = max(0, math.floor(rr - rad)), min(terrain.shape[0], math.ceil(rr + rad) + 1)
        c0, c1 = max(0, math.floor(cc - rad)), min(terrain.shape[1], math.ceil(cc + rad) + 1)
        if r0 >= r1 or c0 >= c1:
            continue
        yy, xx = np.mgrid[r0:r1, c0:c1]
        d = np.hypot(yy + 0.5 - rr, xx + 0.5 - cc)
        inside = d <= rad
        hold_r, hold_c = math.floor(rr), math.floor(cc)
        if r0 <= hold_r < r1 and c0 <= hold_c < c1:
            inside[hold_r - r0, hold_c - c0] = True
        sub_best = best[r0:r1, c0:c1]
        closer = inside & (d < sub_best)
        sub_best[closer] = d[closer]
        level[r0:r1, c0:c1][closer] = zz
        mask[r0:r1, c0:c1] |= inside
    burned = mask & np.isfinite(level)
    out[burned] = np.fmin(out[burned], level[burned])
    return out, mask


def connects(mask: np.ndarray, cells: Sequence[tuple[int, int]]) -> bool:
    """True when every (row, col) in ``cells`` lies in one 8-connected part of ``mask``."""
    labels, _ = ndimage.label(mask, structure=np.ones((3, 3), dtype=bool))
    found = {int(labels[r, c]) for r, c in cells}
    return len(found) == 1 and 0 not in found
