"""Tests for optimizer and preset evaluation."""

from __future__ import annotations

import numpy as np
import pytest

from src.optimize.evaluate import score_all_presets, score_preset
from src.optimize.optimizer import optimize
from src.tuning.tuning import PYTHAGOREAN_COMMA


def _uniform_W() -> np.ndarray:
    """Synthetic W with uniform weight across all (root, sd) cells (excluding sd=0)."""
    W = np.ones((12, 12), dtype=np.float64) / (12 * 11)
    W[:, 0] = 0.0
    return W


def test_score_preset_all_available():
    """All four presets can be scored without error."""
    W = _uniform_W()
    results = score_all_presets(W)
    assert len(results) == 5
    names = {r["name"] for r in results}
    assert names == {"equal", "werckmeister3", "kirnberger3", "vallotti", "lehman2"}


def test_score_preset_has_required_keys():
    """Each result has expected keys."""
    W = _uniform_W()
    r = score_preset("equal", W)
    for key in ("name", "alpha", "cents", "data_loss", "fifth_penalty", "total_loss"):
        assert key in r


def test_score_preset_total_equals_sum():
    """total_loss = data_loss + lambda_fifth * fifth_penalty."""
    W = _uniform_W()
    r = score_preset("werckmeister3", W, lambda_fifth=2.0)
    assert abs(r["total_loss"] - (r["data_loss"] + 2.0 * r["fifth_penalty"])) < 1e-9


def test_score_preset_unknown_raises():
    """Unknown preset name raises KeyError."""
    W = _uniform_W()
    with pytest.raises(KeyError, match="no_such_preset"):
        score_preset("no_such_preset", W)


def test_score_preset_alpha_sums_to_comma():
    """Alpha recovered from each preset should sum to PYTHAGOREAN_COMMA."""
    W = _uniform_W()
    for name in ("equal", "werckmeister3", "kirnberger3", "vallotti", "lehman2"):
        r = score_preset(name, W)
        assert abs(sum(r["alpha"]) - PYTHAGOREAN_COMMA) < 1e-3, (
            f"{name}: sum(alpha)={sum(r['alpha']):.4f}"
        )


def test_optimize_reproducibility():
    """Same seed + same W → identical result."""
    W = _uniform_W()
    r1 = optimize(W, lambda_fifth=1.0, seed=42, maxiter=200)
    r2 = optimize(W, lambda_fifth=1.0, seed=42, maxiter=200)
    assert abs(r1["loss"] - r2["loss"]) < 1e-9
    for a1, a2 in zip(r1["alpha"], r2["alpha"]):
        assert abs(a1 - a2) < 1e-6


def test_optimize_improves_over_equal():
    """Optimized loss should be ≤ equal temperament loss on any W."""
    W = _uniform_W()
    et_score = score_preset("equal", W)
    opt_result = optimize(W, lambda_fifth=1.0, seed=42, maxiter=200)
    assert opt_result["loss"] <= et_score["total_loss"] + 1e-6, (
        f"optimized={opt_result['loss']:.4f} > equal={et_score['total_loss']:.4f}"
    )


def test_optimize_returns_valid_alpha():
    """Optimized alpha must sum to PYTHAGOREAN_COMMA and be non-negative."""
    W = _uniform_W()
    result = optimize(W, seed=42, maxiter=200)
    assert len(result["alpha"]) == 12
    assert abs(sum(result["alpha"]) - PYTHAGOREAN_COMMA) < 1e-6
    for a in result["alpha"]:
        assert a >= -1e-9, f"Negative alpha: {a}"


def test_optimize_returns_valid_cents():
    """Optimized cents must be 12 values with cents[0]=0."""
    W = _uniform_W()
    result = optimize(W, seed=42, maxiter=200)
    assert len(result["cents"]) == 12
    assert abs(result["cents"][0]) < 1e-6


def test_optimize_dual_annealing():
    """Dual annealing also converges."""
    W = _uniform_W()
    result = optimize(W, method="dual_annealing", seed=42, maxiter=200)
    assert result["loss"] < np.inf
    assert len(result["alpha"]) == 12
