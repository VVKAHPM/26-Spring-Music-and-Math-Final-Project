"""Alpha parameterization constraints and conversions.

The 12-element alpha vector must satisfy sum(alpha) == PYTHAGOREAN_COMMA
and alpha[i] >= 0 (all fifths narrowed, not widened — optional historical prior).
To make this compatible with scipy's box-constrained optimizers, we treat the
first 11 elements as free parameters and derive the 12th from the constraint.
"""

from __future__ import annotations

import math

import numpy as np

from ..tuning.tuning import (
    FIFTH_CIRCLE,
    PITCH_NAMES,
    PURE_FIFTH_CENTS,
    PYTHAGOREAN_COMMA,
)


def alpha_free_to_full(alpha_free: np.ndarray) -> np.ndarray:
    """Convert 11-element free alpha to 12-element full alpha.

    alpha[11] = PYTHAGOREAN_COMMA - sum(alpha[0:11]).
    """
    if alpha_free.shape[-1] != 11:
        raise ValueError(f"alpha_free must have 11 elements, got {alpha_free.shape[-1]}")
    s = float(np.sum(alpha_free))
    alpha_11 = PYTHAGOREAN_COMMA - s
    return np.append(np.asarray(alpha_free, dtype=np.float64), alpha_11)


def get_bounds() -> list[tuple[float, float]]:
    """Return 11 box-constraint pairs for scipy optimizers.

    Each alpha[i] is bounded to [0, PYTHAGOREAN_COMMA].
    """
    return [(0.0, PYTHAGOREAN_COMMA)] * 11


def alpha_from_cents(cents: list[float]) -> list[float]:
    """Reverse-compute alpha from a Tuning's cent values.

    Walks FIFTH_CIRCLE and computes the tempering amount for each fifth
    as alpha[i] = PURE_FIFTH - actual_fifth_size.  This inverts
    alpha_to_cents() and is used to score existing presets without
    modifying the preset API.
    """
    pc_index = {name: i for i, name in enumerate(PITCH_NAMES)}

    alpha = []
    for i in range(12):
        lower_name = FIFTH_CIRCLE[i]
        upper_name = FIFTH_CIRCLE[(i + 1) % 12]
        lower_pc = pc_index[lower_name]
        upper_pc = pc_index[upper_name]

        actual_fifth = cents[upper_pc] - cents[lower_pc]
        if actual_fifth < 0:
            actual_fifth += 1200.0

        alpha.append(PURE_FIFTH_CENTS - actual_fifth)

    return alpha
