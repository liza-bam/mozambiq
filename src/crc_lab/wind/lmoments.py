# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""Sample L-moments, the kappa distribution, and the Hosking–Wallis heterogeneity and discordancy measures.

Hosking & Wallis (1997), *Regional Frequency Analysis*, §2–4: sample L-moment ratios from unbiased
probability-weighted moments; the heterogeneity measure ``H1`` compares the spread of the at-site
L-CV with that of simulated homogeneous regions drawn from a four-parameter kappa distribution
fitted to the regional average L-moment ratios (500 simulations, record lengths as observed);
``H < 1`` "acceptably homogeneous", ``1 <= H < 2`` "possibly heterogeneous", ``H >= 2``
"definitely heterogeneous". Discordancy ``D_i > 3`` marks a station whose (L-CV, L-skew, L-kurtosis)
stands apart (the critical value for 15 or more stations).

The kappa L-moments are computed by Gauss–Legendre quadrature of the quantile function, and the
shape parameters are solved numerically; where no kappa matches, the generalized logistic (h = -1)
is used, as Hosking and Wallis do.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from scipy import optimize

NSIM = 500
_NODES, _WEIGHTS = np.polynomial.legendre.leggauss(400)
_F = (_NODES + 1.0) / 2.0
_WF = _WEIGHTS / 2.0


def ratios(values: Sequence[float]) -> tuple[float, float, float, float]:
    """(mean, L-CV, L-skewness, L-kurtosis) of a sample of 4 or more values."""
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)
    if n < 4:
        raise ValueError("L-moment ratios need 4 or more values")
    i = np.arange(1, n + 1)
    b0 = x.mean()
    b1 = np.sum((i - 1) / (n - 1) * x) / n
    b2 = np.sum((i - 1) * (i - 2) / ((n - 1) * (n - 2)) * x) / n
    b3 = np.sum((i - 1) * (i - 2) * (i - 3) / ((n - 1) * (n - 2) * (n - 3)) * x) / n
    l2 = 2 * b1 - b0
    l3 = 6 * b2 - 6 * b1 + b0
    l4 = 20 * b3 - 30 * b2 + 12 * b1 - b0
    return float(b0), float(l2 / b0), float(l3 / l2), float(l4 / l2)


def kappa_quantile(f: np.ndarray, xi: float, alpha: float, k: float, h: float) -> np.ndarray:
    with np.errstate(all="ignore"):
        u = (1.0 - f**h) / h if abs(h) > 1e-9 else -np.log(f)
        if abs(k) > 1e-9:
            return xi + alpha / k * (1.0 - u**k)
        return xi - alpha * np.log(u)


def kappa_lmoments(k: float, h: float) -> tuple[float, float, float, float]:
    """(lambda1, lambda2, tau3, tau4) of the kappa with xi = 0, alpha = 1."""
    x = kappa_quantile(_F, 0.0, 1.0, k, h)
    b = [float(np.sum(_WF * x * _F**r)) for r in range(4)]
    l2 = 2 * b[1] - b[0]
    l3 = 6 * b[2] - 6 * b[1] + b[0]
    l4 = 20 * b[3] - 30 * b[2] + 12 * b[1] - b[0]
    if not (np.isfinite(l2) and l2 > 0):  # shapes with no spread on the quadrature grid
        return b[0], l2, float("nan"), float("nan")
    return b[0], l2, l3 / l2, l4 / l2


def fit_kappa(t3: float, t4: float) -> tuple[float, float]:
    """Shape parameters (k, h) matching L-skewness and L-kurtosis; generalized logistic if none."""

    def residual(p: np.ndarray) -> list[float]:
        _, _, a, b = kappa_lmoments(float(p[0]), float(p[1]))
        if not (np.isfinite(a) and np.isfinite(b)):
            return [1e3, 1e3]  # outside the valid shapes: steer the solver back
        return [a - t3, b - t4]

    for start in ((0.1, -0.5), (0.1, 0.1), (-0.1, 0.5), (0.2, -0.9), (0.3, 0.5)):
        sol = optimize.root(residual, start)
        if sol.success and np.all(np.isfinite(sol.x)) and max(map(abs, residual(sol.x))) < 1e-6:
            return float(sol.x[0]), float(sol.x[1])
    return -t3, -1.0


def heterogeneity(
    samples: Sequence[Sequence[float]], nsim: int = NSIM, seed: int = 20261213
) -> dict[str, float | int | str]:
    """Hosking–Wallis H1 (based on L-CV) for a group of at-site samples."""
    n = np.array([len(s) for s in samples], dtype=float)
    lm = np.array([ratios(s) for s in samples])
    t_r, t3_r, t4_r = (float(np.sum(n * lm[:, j]) / n.sum()) for j in (1, 2, 3))
    v = float(np.sqrt(np.sum(n * (lm[:, 1] - t_r) ** 2) / n.sum()))
    k, h = fit_kappa(t3_r, t4_r)
    l1, l2, _, _ = kappa_lmoments(k, h)
    alpha = t_r / l2
    xi = 1.0 - alpha * l1
    rng = np.random.default_rng(seed)
    sims = np.empty(nsim)
    for j in range(nsim):
        sim = np.array(
            [ratios(kappa_quantile(rng.uniform(size=int(m)), xi, alpha, k, h)) for m in n]
        )
        t = np.sum(n * sim[:, 1]) / n.sum()
        sims[j] = np.sqrt(np.sum(n * (sim[:, 1] - t) ** 2) / n.sum())
    h1 = float((v - sims.mean()) / sims.std(ddof=1)) if len(samples) > 1 else float("nan")
    verdict = (
        "acceptably homogeneous"
        if h1 < 1
        else "possibly heterogeneous"
        if h1 < 2
        else "definitely heterogeneous"
    )
    return {
        "H1": h1,
        "verdict": verdict if len(samples) > 1 else "one station",
        "V": v,
        "t_R": t_r,
        "t3_R": t3_r,
        "t4_R": t4_r,
        "kappa_k": k,
        "kappa_h": h,
        "stations": len(samples),
        "station_years": int(n.sum()),
        "nsim": nsim,
    }


def discordancy(samples: Sequence[Sequence[float]]) -> list[float]:
    """Hosking–Wallis D_i for each sample (needs 4 or more samples to mean much)."""
    u = np.array([ratios(s)[1:] for s in samples])
    d = u - u.mean(axis=0)
    a_inv = np.linalg.pinv(d.T @ d)
    return [float(len(u) / 3.0 * (row @ a_inv @ row)) for row in d]
