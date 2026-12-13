"""Kappa fitting in the Hosking-Wallis heterogeneity test survives shapes with no spread."""

import math

from crc_lab.wind import lmoments as lm


def test_kappa_lmoments_with_no_spread_give_nan_ratios() -> None:
    _, _, t3, t4 = lm.kappa_lmoments(50.0, 50.0)  # raised ZeroDivisionError before 2026-12-13
    assert math.isnan(t3) and math.isnan(t4)


def test_fit_kappa_still_matches_ordinary_ratios() -> None:
    k, h = lm.fit_kappa(0.15, 0.15)
    _, _, t3, t4 = lm.kappa_lmoments(k, h)
    assert abs(t3 - 0.15) < 1e-5 and abs(t4 - 0.15) < 1e-5
