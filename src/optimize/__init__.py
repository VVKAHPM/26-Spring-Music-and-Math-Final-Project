"""Tuning optimisation (task 5).

Given the W[root_pc, semitone_distance] matrix from src.analysis, search
alpha-space (12 fifth-temperings) for the temperament that minimises the
loss function defined in loss.py.
"""

from __future__ import annotations

from .constraints import alpha_free_to_full, alpha_from_cents, get_bounds
from .evaluate import score_all_presets, score_preset
from .loss import (
    LAMBDA_FIFTH_DEFAULT,
    TARGET_SETS,
    data_loss,
    fifth_penalty,
    precompute_cents_grid,
    total_loss,
)
from .optimizer import optimize

__all__ = [
    "alpha_free_to_full",
    "alpha_from_cents",
    "data_loss",
    "fifth_penalty",
    "get_bounds",
    "LAMBDA_FIFTH_DEFAULT",
    "optimize",
    "precompute_cents_grid",
    "score_all_presets",
    "score_preset",
    "TARGET_SETS",
    "total_loss",
]
