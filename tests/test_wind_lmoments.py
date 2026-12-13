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


def test_mostly_censored_stations_are_left_out_and_failed_fits_give_no_level() -> None:
    from crc_lab.wind.build import censored_exclusions
    from crc_lab.wind.site_layer import _lv, _station_curve

    summaries = [
        {"station": "A", "complete_years": 21, "T_censored_years": 21, "fits_T": {}},
        {"station": "B", "complete_years": 26, "T_censored_years": 1, "fits_T": {}},
        {"station": "C", "complete_years": 10, "T_censored_years": 10},  # too short to fit
    ]
    assert list(censored_exclusions(summaries)) == ["A"]
    failed = {"family": "gev", "n": 22, "failed": "did not converge"}
    gumbel = {"family": "gumbel", "n": 22, "levels": {"rp50": 31.24}}
    assert _lv(failed, "rp50") is None and _lv(gumbel, "rp50") == 31.2
    assert _station_curve({"gev": failed, "gumbel": gumbel})[0] == "gumbel"


def test_weibull_fit_recovers_from_a_low_likelihood_crc_optimum() -> None:
    from crc_lab.tornado.crossing import fit_weibull

    # 15 EF1 widths near Laredo, whole yards in metres: crc-framework 1.2.0 returns shape 0.19
    widths = [91.44, 64.008, 45.72, 402.336, 91.44, 182.88, 91.44, 457.2, 137.16]
    widths += [502.92, 594.36, 45.72, 91.44, 182.88, 365.76]
    fit = fit_weibull(widths)
    assert 1.2 < fit.shape < 1.35 and 200 < fit.mean < 260
