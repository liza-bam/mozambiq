"""Scores of a modelled flood extent against one observed extent, with spatial-bootstrap intervals.

Built in Mozambique stage M3 for reuse in M9 (requirements section 8, rules 3 to 6). It lives at
the top of ``flood_lab`` rather than under ``flood_lab.mozambique`` because nothing in it is
about Mozambique: it takes boolean masks on one grid and returns numbers, so the New York
work of the same lab can use it too. It reads no file and imports nothing but numpy.

Inputs are three boolean arrays of one shape: ``model`` (flooded in the model), ``truth``
(flooded in one observed source) and ``valid`` (pixels that count: inside the mapped area, not
permanent water, not no-data). One truth source is scored at a time; sources are never merged
(rule 3), so nothing here accepts more than one truth array.

Scores (rule 5), from the contingency counts over valid pixels, hits H, misses M, false alarms F:

- hit rate H / (H + M); false alarm ratio F / (H + F); critical success index (CSI)
  H / (H + M + F); bias (H + F) / (H + M), the modelled flooded area over the observed one.
- Fractions skill score (FSS) at a window of n x n pixels: the share of flooded valid pixels in
  the window around each valid pixel is taken in the model (Pm) and the truth (Po), and
  FSS = 1 - sum (Pm - Po)^2 / (sum Pm^2 + sum Po^2), sums over valid pixels. Masked pixels are
  left out of both the window shares and the sums. A window is "skilful" when its FSS reaches
  0.5 + f0 / 2, f0 the observed flooded share of the valid pixels (Roberts and Lean 2008).

Intervals (rule 6). The grid is cut into square blocks of ``block`` pixels; the counts (and the
FSS sums) are added up per block, and a resample draws as many blocks as hold a valid pixel, with
replacement, and adds their counts. Every score is a ratio of sums, so a resample costs a sum over
blocks, not a pass over pixels. The interval is the 2.5th and 97.5th percentile of the resampled
scores (resamples where a score is undefined are left out and counted). Blocks keep the spatial
correlation of errors inside a block; the block size is a parameter of the caller. The paired
bootstrap applies the same drawn blocks to two models scored on the same truth and valid mask,
and reports the difference of their scores.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

#: contingency fields in the order the block tables hold them
FIELDS = ("hits", "misses", "false_alarms", "correct_negatives")
SCORES = ("hit_rate", "false_alarm_ratio", "csi", "bias")
LEVEL = 0.95


def _check(model: np.ndarray, truth: np.ndarray, valid: np.ndarray) -> None:
    for name, array in (("model", model), ("truth", truth), ("valid", valid)):
        if array.dtype != bool:
            raise TypeError(f"{name} must be boolean, got {array.dtype}")
    if not (model.shape == truth.shape == valid.shape):
        raise ValueError(f"shapes differ: {model.shape}, {truth.shape}, {valid.shape}")


@dataclass(frozen=True)
class Contingency:
    hits: int
    misses: int
    false_alarms: int
    correct_negatives: int

    @classmethod
    def of(cls, model: np.ndarray, truth: np.ndarray, valid: np.ndarray) -> Contingency:
        _check(model, truth, valid)
        m, t = model & valid, truth & valid
        return cls(
            hits=int(np.count_nonzero(m & t)),
            misses=int(np.count_nonzero(~m & t)),
            false_alarms=int(np.count_nonzero(m & ~t)),
            correct_negatives=int(np.count_nonzero(valid & ~model & ~truth)),
        )

    def scores(self) -> dict[str, float]:
        return scores_from(np.array([self.hits, self.misses, self.false_alarms], float))


def _ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(b > 0, a / np.where(b > 0, b, 1), np.nan)


def scores_from(counts: np.ndarray) -> dict[str, Any]:
    """The four scores from counts (..., 3 or 4) of hits, misses, false alarms[, negatives]."""
    h, m, f = counts[..., 0], counts[..., 1], counts[..., 2]
    out = {
        "hit_rate": _ratio(h, h + m),
        "false_alarm_ratio": _ratio(f, h + f),
        "csi": _ratio(h, h + m + f),
        "bias": _ratio(h + f, h + m),
    }
    if np.ndim(h) == 0:
        return {k: float(v) for k, v in out.items()}
    return out


# ---------------------------------------------------------------------------- blocks
def block_index(shape: tuple[int, int], block: int) -> np.ndarray:
    """Block number of every pixel: square blocks of ``block`` pixels from the top-left corner,
    numbered row by row (the last row and column of blocks may be smaller)."""
    if block < 1:
        raise ValueError("block must be at least one pixel")
    rows, cols = shape
    per_row = -(-cols // block)
    r = np.arange(rows) // block
    c = np.arange(cols) // block
    return r[:, None] * per_row + c[None, :]


def block_sums(values: np.ndarray, valid: np.ndarray, index: np.ndarray) -> np.ndarray:
    """Sums of ``values`` (k, rows, cols) over the valid pixels of each block that holds one:
    an array (blocks with a valid pixel, k), blocks in increasing number."""
    held = np.unique(index[valid])
    lookup = np.full(int(index.max()) + 1, -1)
    lookup[held] = np.arange(held.size)
    where = lookup[index[valid]]
    out = np.zeros((held.size, values.shape[0]))
    for k in range(values.shape[0]):
        out[:, k] = np.bincount(where, weights=values[k][valid], minlength=held.size)
    return out


def contingency_blocks(
    model: np.ndarray, truth: np.ndarray, valid: np.ndarray, block: int
) -> np.ndarray:
    """Per-block contingency counts (blocks with a valid pixel, 4), in ``FIELDS`` order."""
    _check(model, truth, valid)
    index = block_index(model.shape, block)
    stack = np.stack([model & truth, ~model & truth, model & ~truth, ~model & ~truth]).astype(float)
    return block_sums(stack, valid, index)


def draws(blocks: int, resamples: int, seed: int) -> np.ndarray:
    """Block numbers drawn with replacement: (resamples, blocks); seeded, so repeatable."""
    if blocks < 1:
        raise ValueError("no block holds a valid pixel")
    return np.random.default_rng(seed).integers(0, blocks, size=(resamples, blocks))


def resample(tables: np.ndarray, drawn: np.ndarray) -> np.ndarray:
    """Sums of the drawn blocks' rows: (resamples, k). Done by counting how often each block is
    drawn, so memory stays at resamples x blocks."""
    weights = np.zeros((drawn.shape[0], tables.shape[0]))
    rows = np.repeat(np.arange(drawn.shape[0]), drawn.shape[1])
    np.add.at(weights, (rows, drawn.ravel()), 1.0)
    return weights @ tables


def interval(samples: np.ndarray, level: float = LEVEL) -> dict[str, Any]:
    """Percentile interval of the defined samples, with how many were undefined."""
    finite = samples[np.isfinite(samples)]
    tail = (1.0 - level) / 2.0 * 100.0
    if finite.size == 0:
        return {"low": None, "high": None, "undefined": int(samples.size)}
    low, high = np.percentile(finite, [tail, 100.0 - tail])
    return {"low": float(low), "high": float(high), "undefined": int(samples.size - finite.size)}


# ---------------------------------------------------------------------------- fractions
def box_sum(values: np.ndarray, n: int) -> np.ndarray:
    """Sum over the n x n window of every pixel: rows and columns from i - n//2 to
    i + n - n//2 - 1 (centred for odd n; for even n one pixel more above and to the left), with
    zeros outside the grid."""
    if n == 1:
        return values.astype(float)
    a = n // 2
    b = n - a - 1
    padded = np.pad(values.astype(float), ((a + 1, b), (a + 1, b)))
    c = padded.cumsum(axis=0).cumsum(axis=1)
    rows, cols = values.shape
    return (
        c[n:, n:][:rows, :cols]
        - c[:-n, n:][:rows, :cols]
        - c[n:, :-n][:rows, :cols]
        + c[:-n, :-n][:rows, :cols]
    )


def fractions(flooded: np.ndarray, valid: np.ndarray, n: int) -> np.ndarray:
    """Share of the window's valid pixels that are flooded in ``flooded`` (NaN off ``valid``)."""
    count = box_sum(valid, n)
    wet = box_sum(flooded & valid, n)
    out = _ratio(wet, count)
    out[~valid] = np.nan
    return out


def fss_terms(model: np.ndarray, truth: np.ndarray, valid: np.ndarray, n: int) -> np.ndarray:
    """Per pixel (2, rows, cols): (Pm - Po)^2 and Pm^2 + Po^2, zero off ``valid``."""
    _check(model, truth, valid)
    pm = np.nan_to_num(fractions(model, valid, n))
    po = np.nan_to_num(fractions(truth, valid, n))
    return np.stack([(pm - po) ** 2, pm**2 + po**2])


def fss_from(sums: np.ndarray) -> Any:
    """FSS from summed terms (..., 2)."""
    value = 1.0 - _ratio(sums[..., 0], sums[..., 1])
    return float(value) if np.ndim(value) == 0 else value


def fss(model: np.ndarray, truth: np.ndarray, valid: np.ndarray, n: int) -> float:
    terms = fss_terms(model, truth, valid, n)
    return fss_from(terms.reshape(2, -1).sum(axis=1))


def skilful_threshold(base_rate: float) -> float:
    """0.5 + f0 / 2 (Roberts and Lean 2008), f0 the observed flooded share of valid pixels."""
    return 0.5 + base_rate / 2.0


def skilful_window(windows: Sequence[int], values: Sequence[float], base_rate: float) -> int | None:
    """The smallest window whose FSS reaches the skilful threshold, or None."""
    limit = skilful_threshold(base_rate)
    return next((w for w, v in zip(windows, values, strict=True) if v >= limit), None)


# ---------------------------------------------------------------------------- one score
@dataclass(frozen=True)
class Bootstrap:
    """The block layout and drawn resamples shared by every model scored on one truth source."""

    block: int
    resamples: int
    seed: int
    valid: np.ndarray
    blocks: int = field(init=False)
    drawn: np.ndarray = field(init=False, repr=False)

    def __post_init__(self) -> None:
        index = block_index(self.valid.shape, self.block)
        held = np.unique(index[self.valid])
        object.__setattr__(self, "blocks", int(held.size))
        object.__setattr__(self, "drawn", draws(held.size, self.resamples, self.seed))

    def tables(self, model: np.ndarray, truth: np.ndarray) -> np.ndarray:
        return contingency_blocks(model, truth, self.valid, self.block)

    def score(self, model: np.ndarray, truth: np.ndarray) -> dict[str, Any]:
        """Counts, scores and their intervals for one model on this truth source."""
        tables = self.tables(model, truth)
        total = tables.sum(axis=0)
        point = scores_from(total)
        samples = scores_from(resample(tables, self.drawn))
        return {
            "counts": dict(zip(FIELDS, (int(round(x)) for x in total), strict=True)),
            "scores": point,
            "intervals": {k: interval(samples[k]) for k in SCORES},
            "_csi_samples": samples["csi"],
        }

    def fss(self, model: np.ndarray, truth: np.ndarray, n: int) -> dict[str, Any]:
        """FSS at window ``n`` with its interval (block sums of the two FSS terms)."""
        index = block_index(self.valid.shape, self.block)
        sums = block_sums(fss_terms(model, truth, self.valid, n), self.valid, index)
        return {
            "fss": fss_from(sums.sum(axis=0)),
            "interval": interval(fss_from(resample(sums, self.drawn))),
        }

    def paired(self, a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
        """CSI of model a minus model b over the same drawn blocks (both from ``score``)."""
        diff = a["_csi_samples"] - b["_csi_samples"]
        finite = diff[np.isfinite(diff)]
        return {
            "csi_difference": a["scores"]["csi"] - b["scores"]["csi"],
            "interval": interval(diff),
            "share_a_better": float((finite > 0).mean()) if finite.size else None,
            "share_b_better": float((finite < 0).mean()) if finite.size else None,
        }


def public(result: dict[str, Any]) -> dict[str, Any]:
    """A score without its raw resamples, for a record."""
    return {k: v for k, v in result.items() if not k.startswith("_")}
