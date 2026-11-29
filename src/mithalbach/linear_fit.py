"""Numerically whiten linear systems using a full observation covariance."""
from __future__ import annotations

import numpy as np


def _matches_covariance_diagonal(actual: np.ndarray, expected: np.ndarray) -> bool:
    scale = np.maximum(np.maximum(np.abs(actual), np.abs(expected)), np.finfo(float).tiny)
    return bool(np.all(np.abs(actual - expected) <= 1e-10 * scale))


def whiten_linear_system(
    design_matrix: np.ndarray,
    observations: np.ndarray,
    covariance: np.ndarray,
    sigma: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Whiten ``A x = y`` with a known, positive-definite covariance ``C``."""
    matrix = np.asarray(design_matrix, dtype=float)
    values = np.asarray(observations, dtype=float)
    covariance = np.asarray(covariance, dtype=float)
    if matrix.ndim != 2 or values.ndim != 1 or matrix.shape[0] != len(values):
        raise ValueError("Design matrix and observation vector have incompatible shapes")
    if not np.all(np.isfinite(matrix)) or not np.all(np.isfinite(values)):
        raise ValueError("Design matrix and observations must be finite")
    if covariance.shape != (len(values), len(values)) or not np.all(np.isfinite(covariance)):
        raise ValueError("Measurement covariance must be finite and match observation count")

    scale = np.maximum(np.maximum(np.abs(covariance), np.abs(covariance.T)),
                       np.finfo(float).tiny)
    if np.any(np.abs(covariance - covariance.T) > 1e-10 * scale):
        raise ValueError("Measurement covariance must be symmetric")
    covariance = 0.5 * (covariance + covariance.T)
    if sigma is not None:
        sigma = np.asarray(sigma, dtype=float)
        if sigma.shape != values.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("Component standard uncertainties must be positive and match observations")
        if not _matches_covariance_diagonal(np.diag(covariance), np.square(sigma)):
            raise ValueError(
                "Measurement covariance diagonal must match supplied component standard uncertainties"
            )

    try:
        factor = np.linalg.cholesky(covariance)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Measurement covariance must be positive definite for GLS") from exc
    return np.linalg.solve(factor, matrix), np.linalg.solve(factor, values)
