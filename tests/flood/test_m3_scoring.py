"""M3: the scoring toolkit on synthetic fields with answers worked by hand (offline)."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab import scoring as sc


def case() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A 4 x 4 grid. Truth floods the left half (8 pixels); the model floods the left three
    columns (12 pixels); the bottom-right pixel is masked. Hits 8, misses 0, false alarms 4,
    correct negatives 3 (4 dry pixels, one masked)."""
    truth = np.zeros((4, 4), bool)
    truth[:, :2] = True
    model = np.zeros((4, 4), bool)
    model[:, :3] = True
    valid = np.ones((4, 4), bool)
    valid[3, 3] = False
    return model, truth, valid


def test_contingency_and_scores_by_hand() -> None:
    model, truth, valid = case()
    c = sc.Contingency.of(model, truth, valid)
    assert (c.hits, c.misses, c.false_alarms, c.correct_negatives) == (8, 0, 4, 3)
    s = c.scores()
    assert s["hit_rate"] == 1.0
    assert s["false_alarm_ratio"] == pytest.approx(4 / 12)
    assert s["csi"] == pytest.approx(8 / 12)
    assert s["bias"] == pytest.approx(12 / 8)


def test_masked_pixels_do_not_count() -> None:
    model, truth, valid = case()
    model[3, 3] = True  # a false alarm, but masked
    assert sc.Contingency.of(model, truth, valid).false_alarms == 4


def test_undefined_scores_are_nan() -> None:
    empty = np.zeros((3, 3), bool)
    s = sc.Contingency.of(empty, empty, np.ones((3, 3), bool)).scores()
    assert all(np.isnan(v) for v in s.values())


def test_inputs_must_be_boolean_and_one_shape() -> None:
    model, truth, valid = case()
    with pytest.raises(TypeError):
        sc.Contingency.of(model.astype(int), truth, valid)
    with pytest.raises(ValueError):
        sc.Contingency.of(model[:3], truth, valid)


def test_block_index_and_sums() -> None:
    index = sc.block_index((5, 5), 2)
    assert index[0, :].tolist() == [0, 0, 1, 1, 2]
    assert index[4, :].tolist() == [6, 6, 7, 7, 8]
    model, truth, valid = case()
    tables = sc.contingency_blocks(model, truth, valid, 2)
    assert tables.shape == (4, 4)
    assert tables.sum(axis=0).tolist() == [8, 0, 4, 3]
    # bottom-right block: one pixel masked, model wet in column 2 -> 2 false alarms, 1 negative
    assert tables[3].tolist() == [0, 0, 2, 1]


def test_blocks_without_a_valid_pixel_are_dropped() -> None:
    valid = np.zeros((4, 4), bool)
    valid[0, 0] = True
    tables = sc.contingency_blocks(np.ones((4, 4), bool), np.ones((4, 4), bool), valid, 2)
    assert tables.tolist() == [[1, 0, 0, 0]]


def test_resample_adds_the_drawn_blocks() -> None:
    tables = np.array([[1.0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]])
    drawn = np.array([[0, 0, 2], [1, 1, 1]])
    assert sc.resample(tables, drawn).tolist() == [[2, 0, 1, 0], [0, 3, 0, 0]]


def test_draws_are_seeded() -> None:
    assert (sc.draws(10, 5, 7) == sc.draws(10, 5, 7)).all()
    assert not (sc.draws(10, 5, 7) == sc.draws(10, 5, 8)).all()


def test_bootstrap_of_a_perfect_model_has_a_point_interval() -> None:
    truth = np.zeros((32, 32), bool)
    truth[::3, ::2] = True
    b = sc.Bootstrap(block=8, resamples=200, seed=1, valid=np.ones((32, 32), bool))
    out = b.score(truth, truth)
    assert out["scores"]["csi"] == 1.0
    assert out["intervals"]["csi"] == {"low": 1.0, "high": 1.0, "undefined": 0}
    assert b.blocks == 16


def test_bootstrap_interval_covers_a_uniform_error_rate() -> None:
    """Truth all wet; the model misses a random 30% of pixels: CSI = hit rate = 0.7 and the
    interval brackets it; independent pixels make it narrow."""
    rng = np.random.default_rng(0)
    truth = np.ones((128, 128), bool)
    model = rng.random((128, 128)) >= 0.3
    b = sc.Bootstrap(block=16, resamples=1000, seed=3, valid=np.ones((128, 128), bool))
    out = b.score(model, truth)
    ci = out["intervals"]["csi"]
    assert ci["low"] < out["scores"]["csi"] < ci["high"]
    assert ci["low"] > 0.68 and ci["high"] < 0.72
    assert out["scores"]["false_alarm_ratio"] == 0.0


def test_block_bootstrap_is_wider_for_correlated_errors() -> None:
    """Errors that come in whole blocks give a wider interval than the same share scattered."""
    rng = np.random.default_rng(1)
    truth = np.ones((128, 128), bool)
    coarse = np.kron(rng.random((8, 8)) >= 0.3, np.ones((16, 16), bool))
    fine = rng.permutation(coarse.ravel()).reshape(coarse.shape)
    b = sc.Bootstrap(block=16, resamples=1000, seed=2, valid=np.ones((128, 128), bool))

    def width(model: np.ndarray) -> float:
        ci = b.score(model, truth)["intervals"]["csi"]
        return ci["high"] - ci["low"]

    assert width(coarse) > 3 * width(fine)


def test_paired_bootstrap_prefers_the_better_model() -> None:
    rng = np.random.default_rng(4)
    truth = rng.random((96, 96)) < 0.4
    good = truth ^ (rng.random((96, 96)) < 0.05)
    poor = truth ^ (rng.random((96, 96)) < 0.25)
    b = sc.Bootstrap(block=12, resamples=500, seed=5, valid=np.ones((96, 96), bool))
    a, c = b.score(good, truth), b.score(poor, truth)
    p = b.paired(a, c)
    assert p["csi_difference"] == pytest.approx(a["scores"]["csi"] - c["scores"]["csi"])
    assert p["interval"]["low"] > 0
    assert p["share_a_better"] == 1.0
    same = b.paired(a, a)
    assert same["csi_difference"] == 0.0 and same["share_a_better"] == 0.0


def test_box_sum_matches_a_loop() -> None:
    rng = np.random.default_rng(6)
    x = rng.random((7, 9))
    for n in (1, 2, 3, 4):
        a, b = n // 2, n - n // 2 - 1
        expect = np.zeros_like(x)
        for i in range(7):
            for j in range(9):
                expect[i, j] = x[max(0, i - a) : i + b + 1, max(0, j - a) : j + b + 1].sum()
        assert np.allclose(sc.box_sum(x, n), expect)


def test_fss_by_hand() -> None:
    """One wet pixel in the truth and the model wet one pixel to the right, on a 1 x 4 row.
    At n = 1: FSS = 1 - 2 / 2 = 0. At n = 2 (window: the pixel and its left neighbour), the
    shares are Po = (0, 1/2, 1/2, 0) and Pm = (0, 0, 1/2, 1/2): FSS = 1 - (1/4 + 1/4) / (1/2 +
    1/2) = 0.5."""
    truth = np.array([[False, True, False, False]])
    model = np.array([[False, False, True, False]])
    valid = np.ones((1, 4), bool)
    assert sc.fss(model, truth, valid, 1) == 0.0
    assert sc.fss(model, truth, valid, 2) == pytest.approx(0.5)
    assert sc.fss(truth, truth, valid, 3) == 1.0


def test_fss_at_one_pixel_follows_the_counts() -> None:
    """At n = 1, FSS = 1 - (M + F) / (2H + M + F)."""
    model, truth, valid = case()
    h, m, f = 8, 0, 4
    assert sc.fss(model, truth, valid, 1) == pytest.approx(1 - (m + f) / (2 * h + m + f))


def test_fss_masked_pixels_are_left_out_of_the_shares() -> None:
    truth = np.array([[True, False, True]])
    model = np.array([[True, True, True]])
    valid = np.array([[True, False, True]])
    assert sc.fss(model, truth, valid, 3) == 1.0
    assert np.isnan(sc.fractions(model, valid, 3)[0, 1])


def test_fss_rises_with_window_for_a_displaced_field() -> None:
    truth = np.zeros((64, 64), bool)
    truth[20:40, 20:40] = True
    model = np.roll(truth, 4, axis=1)
    valid = np.ones((64, 64), bool)
    values = [sc.fss(model, truth, valid, n) for n in (1, 2, 4, 8, 16, 32)]
    assert all(b >= a for a, b in zip(values, values[1:], strict=False))
    f0 = truth.mean()
    assert sc.skilful_threshold(f0) == pytest.approx(0.5 + f0 / 2)
    w = sc.skilful_window((1, 2, 4, 8, 16, 32), values, f0)
    assert w is not None and values[(1, 2, 4, 8, 16, 32).index(w)] >= sc.skilful_threshold(f0)
    assert sc.skilful_window((1,), [0.0], f0) is None


def test_fss_bootstrap_brackets_the_value() -> None:
    rng = np.random.default_rng(7)
    truth = rng.random((64, 64)) < 0.3
    model = truth ^ (rng.random((64, 64)) < 0.1)
    b = sc.Bootstrap(block=8, resamples=300, seed=8, valid=np.ones((64, 64), bool))
    out = b.fss(model, truth, 4)
    assert out["interval"]["low"] <= out["fss"] <= out["interval"]["high"]
    assert out["fss"] == pytest.approx(sc.fss(model, truth, np.ones((64, 64), bool), 4))


def test_public_drops_the_resamples() -> None:
    model, truth, valid = case()
    b = sc.Bootstrap(block=2, resamples=10, seed=0, valid=valid)
    assert "_csi_samples" not in sc.public(b.score(model, truth))
