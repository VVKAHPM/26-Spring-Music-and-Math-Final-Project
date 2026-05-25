"""Optimisation engine — search alpha space for the best-fitting temperament.

Uses scipy's differential_evolution, a gradient-free global optimiser suited
to the non-smooth min-over-targets loss landscape.
"""

from __future__ import annotations

import numpy as np

from ..tuning.tuning import alpha_to_cents
from .constraints import alpha_free_to_full, get_bounds
from .loss import LAMBDA_FIFTH_DEFAULT, color_penalty, data_loss, fifth_penalty, key_color_spread, total_loss


def optimize(
    W: np.ndarray,
    lambda_fifth: float = LAMBDA_FIFTH_DEFAULT,
    targets: str = "just",
    lambda_color: float = 0.0,
    alpha_rpure: float = 0.0,
    beta_rpure: float = 2.0,
    method: str = "differential_evolution",
    seed: int = 42,
    **kwargs,
) -> dict:
    """Search alpha space for the tuning that minimises total_loss given W.

    Args:
        W: 12x12 weight matrix from src.analysis.
        lambda_fifth: Regularisation weight for the fifth penalty term.
        targets: "just" (five-limit) or "all" (ISMIR 2025 Table 1).
        lambda_color: Weight for key-color spread penalty (0 = disabled).
        alpha_rpure: R_pure reward magnitude (0 = disabled). Paper default: 10.
        beta_rpure: R_pure decay rate. Paper default: 2.
        method: "differential_evolution" or "dual_annealing".
        seed: RNG seed for reproducibility.
        **kwargs: Passed through to the scipy optimiser (maxiter, tol, etc.).
    """
    bounds = get_bounds()

    def objective(alpha_free: np.ndarray) -> float:
        return total_loss(alpha_free, W, lambda_fifth, targets=targets,
                          lambda_color=lambda_color,
                          alpha_rpure=alpha_rpure, beta_rpure=beta_rpure)

    if method == "differential_evolution":
        from scipy.optimize import differential_evolution

        maxiter = kwargs.pop("maxiter", 1000)
        tol = kwargs.pop("tol", 1e-8)
        polish = kwargs.pop("polish", True)

        result = differential_evolution(
            objective,
            bounds,
            seed=seed,
            maxiter=maxiter,
            tol=tol,
            polish=polish,
            **kwargs,
        )

    elif method == "dual_annealing":
        from scipy.optimize import dual_annealing

        maxiter = kwargs.pop("maxiter", 1000)
        initial_temp = kwargs.pop("initial_temp", 5230.0)

        result = dual_annealing(
            objective,
            bounds,
            seed=seed,
            maxiter=maxiter,
            initial_temp=initial_temp,
            **kwargs,
        )
    else:
        raise ValueError(f"Unknown method: {method!r}")

    full_alpha = alpha_free_to_full(result.x)
    cents = alpha_to_cents(full_alpha.tolist())

    return {
        "alpha": full_alpha.tolist(),
        "cents": cents,
        "loss": float(result.fun),
        "data_loss": float(data_loss(full_alpha, W, targets=targets)),
        "fifth_penalty": float(fifth_penalty(full_alpha)),
        "color_spread": float(key_color_spread(full_alpha)),
        "color_penalty": float(color_penalty(full_alpha)),
        "success": bool(result.success),
        "n_iterations": getattr(result, "nit", -1),
        "message": str(result.message),
    }
