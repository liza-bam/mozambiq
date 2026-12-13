# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""T.1: rating-conditional Weibull widths and lengths, EF sub-swaths, crossing probability per plant.

Model (docs/algorithms.md, "Tornado crossing probability"):

- Tracks start uniformly over a region at a yearly rate density ``rate_c`` per km² for rating class
  ``c`` (EF0 with EFU, EF1, EF2 from the focus box; EF3+ from a wider region [P]).
- A track is a rectangle of length ``L`` and width ``W`` (SPC's maximum damage width) in any
  direction; a plant's footprint is a disc of the plant's area, radius ``r`` [P].
- A track of maximum rating ``m`` is split across its width into ``m + 1`` equal zones: the
  central ``(m - k + 1) / (m + 1)`` of the width is rated at least EF``k`` [P] (inner core at the
  maximum rating, outer zones lower; no North-Central Texas climatology exists, T2).
- The set of start points from which a band of width ``w`` and length ``L`` touches the disc has
  area ``pi r^2 + L w + 2 r (L + w)`` (the Minkowski sum of a disc and a rectangle, any
  orientation), so the yearly rate of a crossing at EF``k`` or more is
  ``sum_c rate_c E[pi r^2 + L w_k + 2 r (L + w_k)]`` with ``w_k = f(m, k) W``, and the yearly
  probability is ``1 - exp(-rate)`` (Poisson).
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

from crc_lab.tornado.spc import Track
from crc_lab.wind.box import FOCUS, Box

CLASSES = ("EF0", "EF1", "EF2", "EF3+")
#: [P] the wider North Texas region pooled for EF3+ (decision T-a): the focus box grown by 2 degrees
POOL_GROW_DEG = 2.0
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
    """[P] Share of the width rated at least EF``k`` in a track of maximum rating ``m``."""
    if k > m:
        return 0.0
    return (m - k + 1) / (m + 1)


def years_between(first: dt.date, last: dt.date) -> float:
    return ((last - first).days + 1) / 365.25


@dataclass(frozen=True)
class WeibullFit:
    scale: float
    shape: float
    n: int
    zeros_dropped: int
    ks_pvalue: float | None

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
        }


def fit_weibull(values: Sequence[float]) -> WeibullFit:
    """Two-parameter Weibull (location fixed at 0) by maximum likelihood in crc-framework."""
    positive = np.asarray([v for v in values if v > 0], dtype=np.float64)
    result = cf.fit_samples(
        positive,
        cf.SampleFit(
            family=cf.DistributionFamily.WEIBULL_MINIMUM,
            constraints=cf.FitConstraints(minimum_value=0.0),
        ),
    )
    data = result.distribution._data  # parametric: location, scale, shape
    attempt = result.record.attempts[result.record.selected_attempt]
    return WeibullFit(
        scale=float(data["scale"]),
        shape=float(data["shape"]),
        n=len(positive),
        zeros_dropped=len(values) - len(positive),
        ks_pvalue=getattr(attempt.diagnostic, "ks_pvalue", None),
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
        width = fit_weibull([t.width_m for t in chosen]) if len(chosen) >= 5 else None
        length = fit_weibull([t.length_km for t in chosen]) if len(chosen) >= 5 else None
        models[name] = ClassModel(
            name=name,
            region="box grown by 2 deg" if region is wide else "focus box",
            area_km2=region.area_km2(),
            years=years,
            tracks=chosen,
            width=width,
            length=length,
        )
    return models


def hit_area_km2(radius_km: float, length_km: float, width_km: float) -> float:
    """Area of start points from which a band (length, width) touches a disc of ``radius_km``."""
    if width_km <= 0:
        return 0.0
    return math.pi * radius_km**2 + length_km * width_km + 2 * radius_km * (length_km + width_km)


def crossing_rates(
    models: dict[str, ClassModel],
    radius_km: float,
    *,
    method: str = "weibull",
    full_width: bool = False,
) -> list[float]:
    """Yearly rate of a crossing at EF``k`` or more, k = 0..4 (``method`` weibull or empirical)."""
    rates = [0.0] * 5
    for model in models.values():
        if not model.tracks:
            continue
        for k in range(5):
            total = 0.0
            if method == "empirical":
                for t in model.tracks:
                    m = rating(t)
                    f = 1.0 if (full_width and k <= m) else zone_fraction(m, k)
                    total += hit_area_km2(radius_km, t.length_km, f * t.width_m / 1000.0)
                total /= len(model.tracks)
            else:
                if model.width is None or model.length is None:
                    raise ValueError(f"{model.name}: no Weibull fit")
                mean_l, mean_w = model.length.mean, model.width.mean / 1000.0
                for m, share in model.max_rating_shares().items():
                    f = 1.0 if (full_width and k <= m) else zone_fraction(m, k)
                    if f <= 0:
                        continue
                    area = (
                        math.pi * radius_km**2
                        + f * mean_l * mean_w
                        + 2 * radius_km * (mean_l + f * mean_w)
                    )
                    total += share * area
            rates[k] += model.rate_per_km2 * total
    return rates


def probabilities(rates: Sequence[float]) -> list[float]:
    return [1.0 - math.exp(-r) for r in rates]


def footprint_radius_km(area_m2: float) -> float:
    """[P] The plant footprint as a disc of the plant's area."""
    return math.sqrt(area_m2 / math.pi) / 1000.0
