# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""T.1: rating-conditional Weibull widths and lengths, EF sub-swaths, crossing probability per plant.

Model (docs/algorithms.md, "Tornado crossing probability"):

- Tracks start uniformly over a region at a yearly rate density ``rate_c`` per km² for rating class
  ``c`` (EF0 with EFU, EF1, EF2 from the focus box; EF3+ from a wider region [P]).
- A track is a rectangle of length ``L`` and width ``W`` (SPC's maximum damage width) in any
  direction; a plant's footprint is a disc of the plant's area, radius ``r`` [P].
- Along the path (default since 2026-12-13): a track of maximum rating ``m`` has a share
  ``p(m, j)`` of its length at local rating ``j <= m`` (NIST TN 2242 Table 3-19, PLIV means over
  181 tornadoes) [S]. Sensitivity ``along="max"``: the whole length at ``m`` (the first model).
- Across the width: in a segment of local rating ``j`` the whole path width is rated at least EF0;
  the width at ``j`` itself is ``MDW/PW(m, j)`` of the path width (TN 2242 Table 3-22) [S], and the
  width at ``0 < k < j`` is interpolated linearly in ``k`` between 1 and that value [P]. Sensitivity
  ``width="equal"``: ``j + 1`` equal zones, the central ``(j - k + 1) / (j + 1)`` at least EF``k``
  [P]; ``width="full"``: the whole width at the local rating.
- The parts of a path at EF``k`` or more are treated as one band [P] (TN 2242 gives no order along
  the path; the peak is usually near the middle): length ``L_k = L sum_{j>=k} p(m, j)`` and the
  same area as the parts, ``A_k = L W sum_{j>=k} p(m, j) w(m, j, k)``.
- The set of start points from which a band of width ``w`` and length ``L`` touches the disc has
  area ``pi r^2 + L w + 2 r (L + w)`` (the Minkowski sum of a disc and a rectangle, any
  orientation), so the yearly rate of a crossing at EF``k`` or more is
  ``sum_c rate_c E[pi r^2 + A_k + 2 r (L_k + A_k / L_k)]`` and the yearly probability is
  ``1 - exp(-rate)`` (Poisson).
- ``E[L W]`` is taken as ``E[L] E[W]`` from the Weibull fits (independence [P]); the empirical
  version averages over the tracks themselves and keeps their correlation (reported beside it).
"""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import crc_framework as cf
import numpy as np
from scipy import stats

from crc_lab.tornado.spc import Track
from crc_lab.wind.box import FOCUS, Box

CLASSES = ("EF0", "EF1", "EF2", "EF3+")
#: [P] the wider North Texas region pooled for EF3+ (decision T-a): the focus box grown by 2 degrees
POOL_GROW_DEG = 2.0
#: fewest tracks for a width or length Weibull
MIN_TRACKS = 5
#: log-likelihood margin by which scipy's Weibull must beat crc-framework's to replace it
LOGLIK_TOL = 0.01
#: [P] EFU (-9, no damage indicator found) counted as EF0: a plant is itself a damage indicator
EFU_AS = 0
EF_FIRST = dt.date(2007, 2, 1)
EF_LAST = dt.date(2025, 12, 31)
F_FIRST = dt.date(1995, 1, 1)
F_LAST = dt.date(2007, 1, 31)


def rating(track: Track) -> int:
    return EFU_AS if track.rating < 0 else track.rating


def klass(m: int) -> str:
    return "EF3+" if m >= 3 else f"EF{m}"


def zone_fraction(m: int, k: int) -> float:
    """[P] Equal zones: share of the width rated at least EF``k`` where the local rating is ``m``."""
    if k > m:
        return 0.0
    return (m - k + 1) / (m + 1)


#: [S] TN 2242 Table 3-19 p.127 (PLIV): mean share of path length at local rating j (columns 0..m)
#: for a tornado of maximum rating m (rows 0..5); means over 181 tornadoes, mostly pre-1981 damage
#: maps, local rating = maximum across the width; the report calls them slightly conservative.
ALONG_PATH = (
    (1.000,),
    (0.380, 0.620),
    (0.199, 0.310, 0.491),
    (0.092, 0.260, 0.315, 0.333),
    (0.134, 0.166, 0.252, 0.213, 0.235),
    (0.056, 0.124, 0.248, 0.194, 0.188, 0.190),
)
#: [S] TN 2242 Table 3-22 p.135: mean maximum-damage width over local path width, for a tornado of
#: rating m (rows 1..5) and a segment of local rating j (columns 1..m); 243 tornadoes, 671 transects.
MAX_DAMAGE_WIDTH = {
    1: (0.513,),
    2: (0.571, 0.322),
    3: (0.551, 0.382, 0.282),
    4: (0.611, 0.451, 0.386, 0.231),
    5: (0.686, 0.490, 0.322, 0.197, 0.128),
}
ALONG = ("tn2242", "max")
WIDTH = ("tn2242", "equal", "full")


def along_shares(m: int, along: str = "tn2242") -> tuple[float, ...]:
    """Share of the length at each local rating 0..m."""
    if along == "max":
        return tuple(1.0 if j == m else 0.0 for j in range(m + 1))
    if along != "tn2242":
        raise ValueError(f"along: {along!r}")
    return ALONG_PATH[min(m, 5)]


def width_share(m: int, j: int, k: int, width: str = "tn2242") -> float:
    """Share of the path width rated at least EF``k`` in a segment of local rating ``j`` (track max ``m``)."""
    if k > j:
        return 0.0
    if k == 0 or width == "full":
        return 1.0
    if width == "equal":
        return zone_fraction(j, k)
    if width != "tn2242":
        raise ValueError(f"width: {width!r}")
    top = MAX_DAMAGE_WIDTH[min(m, 5)][j - 1]
    return 1.0 - (k / j) * (
        1.0 - top
    )  # [P] linear between the full width (k = 0) and Table 3-22 (k = j)


def band(m: int, k: int, along: str = "tn2242", width: str = "tn2242") -> tuple[float, float]:
    """(length share, area share) of a track of maximum rating ``m`` rated at least EF``k``."""
    shares = along_shares(m, along)
    length = sum(shares[j] for j in range(k, m + 1))
    area = sum(shares[j] * width_share(m, j, k, width) for j in range(k, m + 1))
    return length, area


def years_between(first: dt.date, last: dt.date) -> float:
    return ((last - first).days + 1) / 365.25


@dataclass(frozen=True)
class WeibullFit:
    scale: float
    shape: float
    n: int
    zeros_dropped: int
    ks_pvalue: float | None
    #: "crc-framework", or "scipy" where crc-framework 1.2.0 stopped at a lower likelihood
    fitted_by: str = "crc-framework"

    @property
    def mean(self) -> float:
        return self.scale * math.gamma(1.0 + 1.0 / self.shape)

    def as_dict(self) -> dict[str, Any]:
        return {
            "scale": self.scale,
            "shape": self.shape,
            "mean": self.mean,
            "n": self.n,
            "zeros_dropped": self.zeros_dropped,
            "ks_pvalue": self.ks_pvalue,
            "fitted_by": self.fitted_by,
        }


def fit_weibull(values: Sequence[float]) -> WeibullFit:
    """Two-parameter Weibull (location fixed at 0) by maximum likelihood in crc-framework.

    Checked against scipy's maximum-likelihood fit: crc-framework 1.2.0 can report convergence at a
    point of clearly lower likelihood (2026-12-13: shape 0.19 instead of 1.27 for 15 widths in
    whole yards; exact values given in metres trigger it, rounded ones do not). Where scipy's
    log-likelihood is higher by more than ``LOGLIK_TOL``, or crc-framework fails, scipy's
    parameters are used and ``fitted_by`` says so.
    """
    positive = np.asarray([v for v in values if v > 0], dtype=np.float64)
    ref_shape, _, ref_scale = stats.weibull_min.fit(positive, floc=0)
    ref_ll = float(stats.weibull_min.logpdf(positive, ref_shape, 0, ref_scale).sum())
    try:
        result = cf.fit_samples(
            positive,
            cf.SampleFit(
                family=cf.DistributionFamily.WEIBULL_MINIMUM,
                constraints=cf.FitConstraints(minimum_value=0.0),
            ),
        )
    except cf.FitError:
        result = None
    if result is not None:
        data = result.distribution._data  # parametric: location, scale, shape
        shape, scale = float(data["shape"]), float(data["scale"])
        ll = float(stats.weibull_min.logpdf(positive, shape, 0, scale).sum())
        if ll >= ref_ll - LOGLIK_TOL:
            attempt = result.record.attempts[result.record.selected_attempt]
            return WeibullFit(
                scale=scale,
                shape=shape,
                n=len(positive),
                zeros_dropped=len(values) - len(positive),
                ks_pvalue=getattr(attempt.diagnostic, "ks_pvalue", None),
            )
    ks = stats.kstest(positive, "weibull_min", args=(ref_shape, 0, ref_scale)).pvalue
    return WeibullFit(
        scale=float(ref_scale),
        shape=float(ref_shape),
        n=len(positive),
        zeros_dropped=len(values) - len(positive),
        ks_pvalue=float(ks),
        fitted_by="scipy",
    )


@dataclass
class ClassModel:
    name: str
    region: str
    area_km2: float
    years: float
    tracks: list[Track]
    width: WeibullFit | None
    length: WeibullFit | None
    #: where the width and length Weibulls come from, when not from ``region`` (too few tracks)
    shapes_from: str | None = None

    @property
    def rate_per_km2(self) -> float:
        return len(self.tracks) / (self.area_km2 * self.years)

    def max_rating_shares(self) -> dict[int, float]:
        counts: dict[int, int] = {}
        for t in self.tracks:
            counts[rating(t)] = counts.get(rating(t), 0) + 1
        total = sum(counts.values())
        return {m: c / total for m, c in sorted(counts.items())}

    def summary(self) -> dict[str, Any]:
        widths = [t.width_m for t in self.tracks]
        lengths = [t.length_km for t in self.tracks]
        return {
            "class": self.name,
            "region": self.region,
            "tracks": len(self.tracks),
            "years": round(self.years, 3),
            "rate_per_10000km2_year": self.rate_per_km2 * 1e4,
            "max_rating_shares": self.max_rating_shares(),
            "width_m_median": float(np.median(widths)) if widths else None,
            "length_km_median": float(np.median(lengths)) if lengths else None,
            "width_m_mean": float(np.mean(widths)) if widths else None,
            "length_km_mean": float(np.mean(lengths)) if lengths else None,
            "width_weibull": self.width.as_dict() if self.width else None,
            "length_weibull": self.length.as_dict() if self.length else None,
            "shapes_from": self.shapes_from,
        }


def build_models(
    tracks: list[Track],
    first: dt.date,
    last: dt.date,
    box: Box = FOCUS,
    pool_ef3: bool = True,
) -> dict[str, ClassModel]:
    """One model per rating class; EF3+ from the grown box when ``pool_ef3``."""
    years = years_between(first, last)
    wide = box.grown(POOL_GROW_DEG)
    models = {}
    for name in CLASSES:
        region = wide if (name == "EF3+" and pool_ef3) else box
        chosen = [
            t
            for t in tracks
            if first <= t.date <= last
            and region.contains(t.slat, t.slon)
            and klass(rating(t)) == name
        ]
        # [P] 2026-12-13: with fewer than MIN_TRACKS in the region, or a Weibull that does not
        # converge (statewide runs, sparse corners), the width and length Weibulls come from the same
        # class in a larger box (grown by 2, then 4 degrees); the rate and the max-rating shares
        # still come from the region's own tracks.
        width = length = None
        shapes_from = None
        for grow in (0.0, POOL_GROW_DEG, 2 * POOL_GROW_DEG):
            if grow == 0.0:
                shaped = chosen
            else:
                larger = box.grown(grow)
                shaped = [
                    t
                    for t in tracks
                    if first <= t.date <= last
                    and larger.contains(t.slat, t.slon)
                    and klass(rating(t)) == name
                ]
                shapes_from = f"box grown by {grow:g} deg ({len(shaped)} tracks)"
            if len(shaped) < MIN_TRACKS:
                continue
            try:
                width = fit_weibull([t.width_m for t in shaped])
                length = fit_weibull([t.length_km for t in shaped])
            except cf.FitError:
                width = length = None
                continue
            break
        if width is None:
            shapes_from = None
        models[name] = ClassModel(
            name=name,
            region="box grown by 2 deg" if region is wide else "focus box",
            area_km2=region.area_km2(),
            years=years,
            tracks=chosen,
            width=width,
            length=length,
            shapes_from=shapes_from,
        )
    return models


def hit_area_km2(radius_km: float, length_km: float, width_km: float) -> float:
    """Area of start points from which a band (length, width) touches a disc of ``radius_km``."""
    if width_km <= 0:
        return 0.0
    return math.pi * radius_km**2 + length_km * width_km + 2 * radius_km * (length_km + width_km)


def hit_area_band_km2(
    radius_km: float, length_km: float, width_km: float, length_share: float, area_share: float
) -> float:
    """Hit area of the part of a track at EF k or more, as one band of the same length and area [P]."""
    if length_share <= 0 or area_share <= 0:
        return 0.0
    band_length = length_share * length_km
    band_width = area_share * width_km / length_share
    return hit_area_km2(radius_km, band_length, band_width)


def crossing_rates(
    models: dict[str, ClassModel],
    radius_km: float,
    *,
    method: str = "weibull",
    full_width: bool = False,
    along: str = "tn2242",
    width: str = "tn2242",
) -> list[float]:
    """Yearly rate of a crossing at EF``k`` or more, k = 0..4 (``method`` weibull or empirical).

    ``along`` is ``tn2242`` (Table 3-19 shares of the length) or ``max`` (the whole length at the
    maximum rating); ``width`` is ``tn2242`` (Table 3-22), ``equal`` or ``full``. ``full_width``
    is the earlier upper bound: the whole length and width at the maximum rating.
    """
    if full_width:
        along, width = "max", "full"
    rates = [0.0] * 5
    for model in models.values():
        if not model.tracks:
            continue
        for k in range(5):
            total = 0.0
            if method == "empirical":
                for t in model.tracks:
                    ls, ws = band(rating(t), k, along, width)
                    total += hit_area_band_km2(radius_km, t.length_km, t.width_m / 1000.0, ls, ws)
                total /= len(model.tracks)
            else:
                if model.width is None or model.length is None:
                    raise ValueError(f"{model.name}: no Weibull fit")
                mean_l, mean_w = model.length.mean, model.width.mean / 1000.0
                for m, share in model.max_rating_shares().items():
                    # linear in L and W for a fixed m, so the expectation uses E[L] and E[W]
                    total += share * hit_area_band_km2(
                        radius_km, mean_l, mean_w, *band(m, k, along, width)
                    )
            rates[k] += model.rate_per_km2 * total
    return rates


def probabilities(rates: Sequence[float]) -> list[float]:
    return [1.0 - math.exp(-r) for r in rates]


def footprint_radius_km(area_m2: float) -> float:
    """[P] The plant footprint as a disc of the plant's area."""
    return math.sqrt(area_m2 / math.pi) / 1000.0
