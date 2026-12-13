# ruff: noqa: E501
"""R.3: MESH -> observed hail size as a conditional distribution (quantiles), and its skill.

MESH is Witt et al.'s (1998) upper-quantile index of hail size (R1): built so that about 75% of
observed sizes fall below it. The conversion therefore gives quantiles of the observed size given
MESH (R4), not a mean fit:

    log D_q = a_q + b_q log MESH          for q in ``LEVELS``

fitted by linear quantile regression (check-loss minimisation as a linear programme) on the
radar-report pairs of populated units where both are present (MESH >= 19 mm and a report) [P: the
form]. Quantiles are re-sorted at each MESH so they never cross. Binned empirical quantiles are
written beside the fit as its check. Conditioning on a report means the conversion describes the
size of hail that was reported given MESH; how often MESH has no report at all is a separate row
of the table (``p_report``), and the hazard's frequency stays with MRMS (R5).

Skill (R4; Kopp et al. §2.6): for each size class T, a unit-day is a radar "yes" when the converted
median size reaches T (and, as the baseline, when raw MESH reaches T), an observed "yes" when a
report reaches T. CSI, HSS, FAR and POD are computed with leave-one-year-out fits (each year scored
with a conversion fitted on the other years), and for the MESH threshold that maximises CSI in the
training years (Kopp's way of choosing a threshold).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

LEVELS = (0.1, 0.25, 0.5, 0.75, 0.9)
BINS_MM = (19.0, 25.0, 32.0, 38.0, 45.0, 51.0, 64.0, 76.0, 127.0)


def quantile_line(x: np.ndarray, y: np.ndarray, q: float) -> tuple[float, float]:
    """(a, b) minimising the check loss of y - a - b x at level q (linear programme)."""
    from scipy.optimize import linprog

    n = len(x)
    # variables: a, b, u+ (n), u- (n); y - a - b x = u+ - u-
    c = np.concatenate([[0.0, 0.0], np.full(n, q), np.full(n, 1 - q)])
    a_eq = np.hstack([np.ones((n, 1)), x[:, None], np.eye(n), -np.eye(n)])
    bounds = [(None, None), (None, None)] + [(0, None)] * (2 * n)
    res = linprog(c, A_eq=a_eq, b_eq=y, bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"quantile regression failed at q={q}: {res.message}")
    return float(res.x[0]), float(res.x[1])


class Conversion:
    """Quantiles of observed size (mm) given MESH (mm), on the log scale."""

    def __init__(self, coef: dict[float, tuple[float, float]], n: int):
        self.coef = dict(sorted(coef.items()))
        self.n = n

    @classmethod
    def fit(cls, mesh: np.ndarray, report: np.ndarray) -> Conversion:
        x, y = np.log(np.asarray(mesh, float)), np.log(np.asarray(report, float))
        return cls({q: quantile_line(x, y, q) for q in LEVELS}, len(x))

    def quantiles(self, mesh: np.ndarray) -> np.ndarray:
        """Array (len(mesh), len(LEVELS)) of sizes, sorted along the levels (no crossing)."""
        x = np.log(np.maximum(np.asarray(mesh, float), 1e-6))
        out = np.stack([np.exp(a + b * x) for a, b in self.coef.values()], axis=-1)
        return np.sort(out, axis=-1)

    def size(self, mesh: np.ndarray, u: np.ndarray | float = 0.5) -> np.ndarray:
        """Size at probability level ``u`` (interpolated between levels, flat outside 0.1-0.9)."""
        qs = self.quantiles(mesh)
        levels = np.array(list(self.coef))
        u = np.broadcast_to(np.asarray(u, float), np.shape(mesh))
        lo = np.clip(np.searchsorted(levels, u) - 1, 0, len(levels) - 2)
        w = np.clip((u - levels[lo]) / (levels[lo + 1] - levels[lo]), 0.0, 1.0)
        a = np.take_along_axis(qs, lo[..., None], axis=-1)[..., 0]
        b = np.take_along_axis(qs, (lo + 1)[..., None], axis=-1)[..., 0]
        return a + w * (b - a)

    def mesh_for_median(self, size_mm: float) -> float:
        """MESH at which the converted median reaches ``size_mm`` (inf if never within 19-127 mm)."""
        grid = np.linspace(19.0, 127.0, 1081)
        med = self.size(grid, 0.5)
        hit = np.flatnonzero(med >= size_mm)
        return float(grid[hit[0]]) if len(hit) else math.inf

    def to_dict(self) -> dict[str, object]:
        return {
            "form": "log D_q = a_q + b_q log MESH (linear quantile regression)",
            "levels": list(self.coef),
            "a": [a for a, _ in self.coef.values()],
            "b": [b for _, b in self.coef.values()],
            "pairs": self.n,
        }


def binned_table(pairs: pd.DataFrame, conv: Conversion) -> list[dict[str, object]]:
    """Per MESH bin: pairs, share with a report, empirical report quantiles, fitted quantiles at the bin's median MESH."""
    rows = []
    for lo, hi in zip(BINS_MM[:-1], BINS_MM[1:], strict=True):
        inbin = pairs[
            (pairs["mesh_mm"] >= lo)
            & (pairs["mesh_mm"] < hi if hi < BINS_MM[-1] else pairs["mesh_mm"] <= hi)
        ]
        hits = inbin[inbin["report_mm"] > 0]
        mid = float(inbin["mesh_mm"].median()) if len(inbin) else (lo + hi) / 2
        fitted = conv.quantiles(np.array([mid]))[0]
        row = {
            "mesh_lo": lo,
            "mesh_hi": hi,
            "unit_days": int(len(inbin)),
            "with_report": int(len(hits)),
            "p_report": round(len(hits) / len(inbin), 4) if len(inbin) else None,
            "mesh_median": round(mid, 1),
        }
        for q, f in zip(LEVELS, fitted, strict=True):
            row[f"obs_q{int(q * 100)}"] = (
                round(float(np.quantile(hits["report_mm"], q)), 1) if len(hits) >= 5 else None
            )
            row[f"fit_q{int(q * 100)}"] = round(float(f), 1)
        rows.append(row)
    return rows


def scores(pred: np.ndarray, obs: np.ndarray) -> dict[str, float | int | None]:
    h = int((pred & obs).sum())
    m = int((~pred & obs).sum())
    f = int((pred & ~obs).sum())
    c = int((~pred & ~obs).sum())
    den = (h + m) * (m + c) + (h + f) * (f + c)
    return {
        "hits": h,
        "misses": m,
        "false_alarms": f,
        "correct_negatives": c,
        "CSI": round(h / (h + m + f), 3) if h + m + f else None,
        "HSS": round(2 * (h * c - m * f) / den, 3) if den else None,
        "FAR": round(f / (h + f), 3) if h + f else None,
        "POD": round(h / (h + m), 3) if h + m else None,
    }


def best_threshold(mesh: np.ndarray, obs: np.ndarray) -> float:
    """MESH threshold (19-127 mm, 1 mm steps) with the highest CSI."""
    best, arg = -1.0, math.inf
    for t in np.arange(19.0, 128.0, 1.0):
        s = scores(mesh >= t, obs)["CSI"] or 0.0
        if s > best:
            best, arg = s, float(t)
    return arg


def skill(pairs: pd.DataFrame, classes: tuple[float, ...]) -> list[dict[str, object]]:
    """Leave-one-year-out skill by class: converted median, raw MESH, CSI-best MESH threshold."""
    years = sorted(pairs["year"].unique())
    rows = []
    for t in classes:
        acc = {"converted": [], "raw": [], "best": []}
        thresholds = []
        for y in years:
            train, test = pairs[pairs["year"] != y], pairs[pairs["year"] == y]
            hits = train[(train["mesh_mm"] >= 19) & (train["report_mm"] > 0)]
            if len(hits) < 20:
                continue
            conv = Conversion.fit(hits["mesh_mm"].to_numpy(), hits["report_mm"].to_numpy())
            obs = test["report_mm"].to_numpy() >= t
            mesh = test["mesh_mm"].to_numpy()
            conv_t = conv.mesh_for_median(t)
            best_t = best_threshold(train["mesh_mm"].to_numpy(), train["report_mm"].to_numpy() >= t)
            thresholds.append(best_t)
            acc["converted"].append(((mesh >= conv_t) & (mesh > 0), obs))
            acc["raw"].append((mesh >= t, obs))
            acc["best"].append((mesh >= best_t, obs))
        for name, parts in acc.items():
            if not parts:
                continue
            pred = np.concatenate([p for p, _ in parts])
            obs = np.concatenate([o for _, o in parts])
            rows.append(
                {"class_mm": t, "rule": name, **scores(pred, obs)}
                | ({"mesh_threshold_mm_by_year": thresholds} if name == "best" else {})
            )
    return rows
