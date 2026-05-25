"""Evaluate historical presets against the interval weight matrix.

Scores each preset by computing its alpha vector (via cent-value inversion)
and running it through the loss function.
"""

from __future__ import annotations

import numpy as np

from ..tuning.presets import PRESETS
from .constraints import alpha_from_cents
from .loss import LAMBDA_FIFTH_DEFAULT, color_penalty, data_loss, fifth_penalty, key_color_spread


def score_preset(
    preset_name: str,
    W: np.ndarray,
    lambda_fifth: float = LAMBDA_FIFTH_DEFAULT,
    targets: str = "just",
    lambda_color: float = 0.0,
    alpha_rpure: float = 0.0,
    beta_rpure: float = 2.0,
) -> dict:
    """Score a named preset against the W matrix.

    targets: "just" (five-limit) or "all" (ISMIR 2025 Table 1).
    lambda_color: weight for key-color spread penalty (0 = disabled).
    alpha_rpure: R_pure reward magnitude (0 = disabled).
    """
    if preset_name not in PRESETS:
        raise KeyError(f"Unknown preset {preset_name!r}. Available: {sorted(PRESETS)}")

    tuning = PRESETS[preset_name]()
    alpha = alpha_from_cents(tuning.cents)
    alpha_arr = np.array(alpha, dtype=np.float64)

    l_data = float(data_loss(alpha_arr, W, targets=targets,
                             alpha_rpure=alpha_rpure, beta_rpure=beta_rpure))
    l_fifth = float(fifth_penalty(alpha_arr))
    l_color = float(color_penalty(alpha_arr))

    return {
        "name": preset_name,
        "alpha": alpha,
        "cents": tuning.cents,
        "data_loss": l_data,
        "fifth_penalty": l_fifth,
        "color_spread": float(key_color_spread(alpha_arr)),
        "color_penalty": l_color,
        "total_loss": l_data + lambda_fifth * l_fifth + lambda_color * l_color,
    }


def score_all_presets(
    W: np.ndarray,
    lambda_fifth: float = LAMBDA_FIFTH_DEFAULT,
    targets: str = "just",
    lambda_color: float = 0.0,
    alpha_rpure: float = 0.0,
    beta_rpure: float = 2.0,
) -> list[dict]:
    """Score all built-in presets, sorted by total_loss ascending."""
    results = [score_preset(name, W, lambda_fifth, targets=targets,
                            lambda_color=lambda_color,
                            alpha_rpure=alpha_rpure, beta_rpure=beta_rpure)
               for name in PRESETS]
    results.sort(key=lambda r: r["total_loss"])
    return results
