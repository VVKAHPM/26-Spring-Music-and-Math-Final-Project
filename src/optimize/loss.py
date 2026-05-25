"""Loss function for keyboard temperament optimisation.

Implements L(alpha) = L_data(alpha) + lambda_fifth * P_fifth(alpha)
per loss.md Section 4, using the ISMIR 2025 paper's multi-target min-distance
approach.
"""

from __future__ import annotations

import math

import numpy as np

from ..tuning.tuning import PURE_FIFTH_CENTS, PYTHAGOREAN_COMMA, alpha_to_cents
from .constraints import alpha_free_to_full

# ---- Target cent sets (ISMIR 2025 Table 1) ----
# T_just = five-limit just-intonation (bold ratios in the paper).
# T_all  = all acceptable ratios from Table 1.

_LOG2 = math.log(2.0)


def _c(num: int, den: int) -> float:
    return 1200.0 * math.log(num / den) / _LOG2


_TARGET_JUST: dict[int, set[float]] = {
    1:  {_c(16, 15)},
    2:  {_c(9, 8), _c(10, 9)},
    3:  {_c(6, 5)},
    4:  {_c(5, 4), _c(81, 64)},
    5:  {_c(4, 3)},
    6:  {_c(45, 32), _c(64, 45)},
    7:  {PURE_FIFTH_CENTS},
    8:  {_c(8, 5)},
    9:  {_c(5, 3), _c(27, 16)},
    10: {_c(16, 9), _c(9, 5)},
    11: {_c(15, 8)},
}

_TARGET_ALL: dict[int, set[float]] = {
    1:  {_c(16, 15), _c(17, 16), _c(27, 25), _c(135, 128), _c(256, 243), _c(25, 24)},
    2:  {_c(9, 8), _c(10, 9)},
    3:  {_c(6, 5), _c(19, 16), _c(32, 27)},
    4:  {_c(5, 4), _c(81, 64)},
    5:  {_c(4, 3)},
    6:  {_c(45, 32), _c(7, 5), _c(10, 7), _c(13, 9), _c(18, 13), _c(25, 18), _c(36, 25), _c(64, 45)},
    7:  {PURE_FIFTH_CENTS},
    8:  {_c(8, 5), _c(128, 81), _c(11, 7)},
    9:  {_c(5, 3), _c(27, 16)},
    10: {_c(16, 9), _c(9, 5)},
    11: {_c(15, 8), _c(50, 27), _c(243, 128)},
}

# Flattened for fast min-distance lookup.
_TARGET_LISTS: dict[str, dict[int, list[float]]] = {
    "just": {sd: sorted(ts) for sd, ts in _TARGET_JUST.items()},
    "all":  {sd: sorted(ts) for sd, ts in _TARGET_ALL.items()},
}

TARGET_SETS = _TARGET_JUST  # backward-compatible alias (T_just)

# Fifth penalty bounds (cents).
FIFTH_LOWER = 696.0
FIFTH_UPPER = 705.0

# Default regularization weight.
LAMBDA_FIFTH_DEFAULT = 1.0

# Constraint violation penalty factor.
_CONSTRAINT_PENALTY = 1e6


def precompute_cents_grid(full_alpha: np.ndarray) -> np.ndarray:
    """Build a 12x12 array of interval cent values for a given full alpha.

    Grid[root_pc, semitone_distance] = size in cents of interval from
    root_pc to (root_pc + semitone_distance) % 12.  Wraps octave so that
    a unison (0 cents) is reported as 1200.0.
    """
    cents = np.asarray(alpha_to_cents(full_alpha.tolist()), dtype=np.float64)
    grid = np.zeros((12, 12), dtype=np.float64)

    for root in range(12):
        for sd in range(12):
            upper = (root + sd) % 12
            c = cents[upper] - cents[root]
            if c < 0:
                c += 1200.0
            if c < 1e-9:
                c = 1200.0
            grid[root, sd] = c

    return grid


def data_loss(
    full_alpha: np.ndarray,
    W: np.ndarray,
    targets: str = "just",
    alpha_rpure: float = 0.0,
    beta_rpure: float = 2.0,
) -> float:
    """L_data = sum W[root,sd] * (min_dist^2 - R_pure).

    R_pure = alpha_rpure * exp(-beta_rpure * min_dist), only when the
    closest target belongs to T_just (ISMIR 2025 exponential reward).
    alpha_rpure=0 disables the reward term (pure L² loss).

    targets: "just" (five-limit) or "all" (ISMIR 2025 Table 1).
    """
    grid = precompute_cents_grid(full_alpha)
    tgt = _TARGET_LISTS[targets]
    just_tgt = _TARGET_LISTS["just"]  # for R_pure eligibility check
    total = 0.0

    for root in range(12):
        for sd in range(1, 12):
            w = W[root, sd]
            if w == 0.0:
                continue

            c = grid[root, sd]
            # Find closest target and distance
            best_t = tgt[sd][0]
            best_d = abs(c - best_t)
            for t in tgt[sd][1:]:
                d = abs(c - t)
                if d < best_d:
                    best_d = d
                    best_t = t

            term = best_d * best_d

            # R_pure: reward when closest target is a just ratio
            if alpha_rpure > 0:
                # Check eligibility: is best_t in the just-intonation set?
                if any(abs(best_t - jt) < 1e-3 for jt in just_tgt[sd]):
                    term -= alpha_rpure * math.exp(-beta_rpure * best_d)

            total += w * term

    return float(total)


def fifth_penalty(
    full_alpha: np.ndarray,
    lower: float = FIFTH_LOWER,
    upper: float = FIFTH_UPPER,
) -> float:
    """P_fifth = sum_j [max(0, lower - fj)^2 + max(0, fj - upper)^2].

    where fj = PURE_FIFTH_CENTS - alpha[j] is the actual fifth size.
    """
    fifths = PURE_FIFTH_CENTS - np.asarray(full_alpha, dtype=np.float64)

    below = np.maximum(0.0, lower - fifths)
    above = np.maximum(0.0, fifths - upper)

    return float(np.sum(below * below) + np.sum(above * above))


# ---- Key-color penalty (V2, from loss.md Section 8) ----

# Default spread bounds (variance of M3 sizes across 12 keys).
# Historical well temperaments fall in ~15-50; equal=0, wolf-ridden >80.
COLOR_SPREAD_MIN = 10.0
COLOR_SPREAD_MAX = 50.0


def key_color_spread(full_alpha: np.ndarray) -> float:
    """Variance of major-third sizes across all 12 roots.

    A pure equal temperament has spread = 0 (all M3 identical).
    Well temperaments have moderate spread (~20-50) — keys are
    distinguishable by their third quality without any becoming
    unbearably sharp.
    """
    cents = np.asarray(alpha_to_cents(full_alpha.tolist()), dtype=np.float64)
    m3_sizes = np.empty(12, dtype=np.float64)
    for root in range(12):
        upper = (root + 4) % 12
        m3 = cents[upper] - cents[root]
        if m3 < 0:
            m3 += 1200.0
        m3_sizes[root] = m3
    return float(np.var(m3_sizes))


def color_penalty(
    full_alpha: np.ndarray,
    spread_min: float = COLOR_SPREAD_MIN,
    spread_max: float = COLOR_SPREAD_MAX,
) -> float:
    """P_color: bilateral penalty on key-color spread.

    Penalises both:
      - spread too small (temperament collapses to near-equal, no key character)
      - spread too large (extreme key differentiation, wolf-like thirds)
    """
    spread = key_color_spread(full_alpha)
    below = max(0.0, spread_min - spread)
    above = max(0.0, spread - spread_max)
    return float(below * below + above * above)


def total_loss(
    alpha_free: np.ndarray,
    W: np.ndarray,
    lambda_fifth: float = LAMBDA_FIFTH_DEFAULT,
    targets: str = "just",
    lambda_color: float = 0.0,
    alpha_rpure: float = 0.0,
    beta_rpure: float = 2.0,
) -> float:
    """L = L_data + lambda_fifth * P_fifth + lambda_color * P_color + constraint_penalty.

    L_data includes R_pure reward when alpha_rpure > 0.
    """
    full = alpha_free_to_full(alpha_free)

    violation = 0.0
    for a in full:
        if a < -1e-12:
            violation += -a
    if violation > 0:
        return float(_CONSTRAINT_PENALTY * violation)

    l_data = data_loss(full, W, targets=targets, alpha_rpure=alpha_rpure, beta_rpure=beta_rpure)
    l_fifth = fifth_penalty(full, lower=FIFTH_LOWER, upper=FIFTH_UPPER)
    l_color = color_penalty(full) if lambda_color > 0 else 0.0

    return float(l_data + lambda_fifth * l_fifth + lambda_color * l_color)
