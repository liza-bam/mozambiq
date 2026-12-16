# ruff: noqa: E501
"""Present value, break-even cost and the ratio across synthetic years (FM4), for Stage M.

Copied on 2026-12-16 from ``src/flood_lab/risk/benefit_cost.py`` (functions ``annuity_factor``, ``break_even``,
``life_draws``, ``ratio_distribution`` and the rates), per decision CA-f: ``crc_lab`` may not import ``flood_lab``;
move both copies to ``lab_common`` when a third user appears. The flood lab's project lives (FM1, FM2, FM8) and
substation rules are not copied; Stage M's lives are in ``measures.json``.

* Present value of a constant annual benefit ``B`` received at the end of each of ``L`` years at rate ``r``:
  ``B * (1 - (1 + r) ** -L) / r`` (at r = 0, ``B * L``). The break-even cost is that present value: the largest
  cost at which the benefit-cost ratio is still 1.
* Rates: 7% is FEMA's required rate since 2025-04-08 [S] (flood lab facts file ``fema-bca``); 3.1% is the
  revoked 2023 OMB A-94 rate, a sensitivity only, always labelled "not a FEMA rate".
* Ratio across synthetic years (FM4): a life of ``L`` years is drawn from the synthetic years with
  replacement, each year with its mass; the present value of the drawn years' avoided losses divided by
  the break-even cost is the ratio the measure would have returned at the break-even cost (mean 1).
"""

from __future__ import annotations

import numpy as np

#: FEMA's discount rate since 2025-04-08 [S] (flood lab facts file fema-bca, discount_rate)
FEMA_RATE = 0.07
#: the revoked 2023 OMB A-94 rate [S as a value], used here as a sensitivity only [P]
SENSITIVITY_RATE = 0.031
RATES = (FEMA_RATE, SENSITIVITY_RATE)
RATE_LABEL = {FEMA_RATE: "7% (FEMA)", SENSITIVITY_RATE: "3.1% (not a FEMA rate)"}


def annuity_factor(rate: float, years: float) -> float:
    """Present value of 1 a year, paid at the end of each of ``years`` years, at ``rate``."""
    if years < 0:
        raise ValueError("a life is not negative")
    if rate == 0:
        return float(years)
    return float((1 - (1 + rate) ** (-years)) / rate)


def break_even(avoided_eal: float, rate: float, years: float) -> float:
    """The largest cost at which BCR = 1: the present value of the avoided expected annual loss.
    Linear in ``avoided_eal`` and not clipped: a negative avoided loss gives a negative break-even."""
    return avoided_eal * annuity_factor(rate, years)


def life_draws(
    avoided_by_year: np.ndarray,
    mass: np.ndarray,
    rate: float,
    years: int,
    *,
    draws: int,
    seed: int,
) -> np.ndarray:
    """Present value of the avoided losses of ``draws`` project lives of ``years`` years, each year
    drawn with replacement from the synthetic years by their mass (summing to 1)."""
    p = np.asarray(mass, float)
    if abs(p.sum() - 1) > 1e-9:
        raise ValueError("year masses sum to 1")
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(p), size=(draws, years), replace=True, p=p / p.sum())
    discount = (1 + rate) ** -np.arange(1, years + 1)
    return np.asarray(avoided_by_year, float)[idx] @ discount


def ratio_distribution(pv_draws: np.ndarray, break_even_cost: float) -> dict[str, float] | None:
    """Figures of the ratio ``pv / break_even`` across drawn lives, from CRC. None when the
    break-even is not positive (the ratio has no meaning; the flood lab's copy returns share_zero 1)."""
    import crc_framework as cf

    if break_even_cost <= 0:
        return None
    ratio = np.asarray(pv_draws, float) / break_even_cost
    law = cf.Distribution.empirical(ratio)
    out = {f"q{int(q * 100):02d}": float(law.quantile(q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)}
    mean = law.statistics(metrics=[cf.Statistic.MEAN]).values[cf.Statistic.MEAN]
    out["mean"] = float(mean.value)
    out["share_zero"] = float(np.mean(ratio == 0))
    out["share_below_1"] = float(np.mean(ratio < 1))
    return out
