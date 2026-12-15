"""Periodic Sturm-Liouville eigenmodes for a piecewise-permeability modulator."""
from __future__ import annotations

import math
import numpy as np

TAU = 2.0 * math.pi


def solve_periodic_sturm_liouville_modes(
    mu_r_theta: np.ndarray, *, number_of_modes: int | None = None
) -> dict:
    """Solve -(d/dtheta)[mu_r^-1 dTheta/dtheta] = lambda^2 mu_r^-1 Theta.

    The input is cell-centred relative permeability over one full revolution.
    Eigenfunctions are normalized under the weight w(theta)=1/mu_r(theta).
    """
    mu = np.asarray(mu_r_theta, dtype=float)
    if mu.ndim != 1 or mu.size < 8:
        raise ValueError("mu_r_theta must be a 1D array with at least 8 cells")
    if not np.all(np.isfinite(mu)) or np.any(mu <= 0):
        raise ValueError("mu_r_theta must contain positive finite values")
    n = mu.size
    if number_of_modes is not None:
        if isinstance(number_of_modes, bool) or not isinstance(number_of_modes, int):
            raise ValueError("number_of_modes must be an integer")
        if not 1 <= number_of_modes <= n:
            raise ValueError("number_of_modes must be between 1 and angular cell count")

    dtheta = TAU / n
    weight = 1.0 / mu
    weight_right = 2.0 * weight * np.roll(weight, -1) / (
        weight + np.roll(weight, -1)
    )

    stiffness = np.zeros((n, n), dtype=float)
    inv_dtheta2 = 1.0 / (dtheta * dtheta)
    for i in range(n):
        right = (i + 1) % n
        left = (i - 1) % n
        w_right = weight_right[i] * inv_dtheta2
        w_left = weight_right[left] * inv_dtheta2
        stiffness[i, i] += w_right + w_left
        stiffness[i, right] -= w_right
        stiffness[i, left] -= w_left

    inv_sqrt_weight = 1.0 / np.sqrt(weight)
    symmetric_operator = (
        inv_sqrt_weight[:, None] * stiffness * inv_sqrt_weight[None, :]
    )
    eigenvalues_squared, orthonormal_vectors = np.linalg.eigh(symmetric_operator)
    scale = max(1.0, float(np.max(np.abs(eigenvalues_squared))))
    if float(np.min(eigenvalues_squared)) < -1e-10 * scale:
        raise ArithmeticError("periodic Sturm-Liouville operator has negative eigenvalues")
    eigenvalues_squared = np.maximum(eigenvalues_squared, 0.0)
    eigenvalues_squared[eigenvalues_squared < 1e-12 * scale] = 0.0
    eigenfunctions = inv_sqrt_weight[:, None] * orthonormal_vectors

    if number_of_modes is not None:
        eigenvalues_squared = eigenvalues_squared[:number_of_modes]
        eigenfunctions = eigenfunctions[:, :number_of_modes]

    weighted_gram = eigenfunctions.T @ (weight[:, None] * eigenfunctions)
    orthogonality_error = float(
        np.max(np.abs(weighted_gram - np.eye(eigenfunctions.shape[1])))
    )
    residuals = (
        stiffness @ eigenfunctions
        - (weight[:, None] * eigenfunctions) * eigenvalues_squared[None, :]
    )
    residual_scale = max(
        1.0, float(np.linalg.norm(stiffness @ eigenfunctions, ord="fro"))
    )
    eigen_residual = float(np.linalg.norm(residuals, ord="fro") / residual_scale)

    return {
        "lambda": np.sqrt(eigenvalues_squared),
        "lambda_squared": eigenvalues_squared,
        "eigenfunctions": eigenfunctions,
        "weight_inverse_permeability": weight,
        "theta_centers_rad": (np.arange(n, dtype=float) + 0.5) * dtheta,
        "angular_cells": n,
        "dtheta_rad": dtheta,
        "orthogonality_error": orthogonality_error,
        "relative_eigen_residual": eigen_residual,
        "method": "periodic_finite_volume_generalized_symmetric_eigenproblem",
        "model_limits": [
            "angular eigenbasis only; radial subdomain matching not implemented",
            "piecewise cell-centred linear permeability",
            "periodic polar cross-section; no axial end effects",
        ],
    }
