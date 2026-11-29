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
) -> tuple[np.ndarray, np.ndarray, float]:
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

    diagonal = np.diag(covariance)
    if np.any(diagonal <= 0.0):
        raise ValueError("Measurement covariance must have positive diagonal for GLS")
    standard = np.sqrt(diagonal)
    correlation = covariance / np.outer(standard, standard)
    try:
        factor = np.linalg.cholesky(correlation)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Measurement covariance must be positive definite for GLS") from exc
    scaled_matrix = matrix / standard[:, None]
    scaled_values = values / standard
    return (
        np.linalg.solve(factor, scaled_matrix),
        np.linalg.solve(factor, scaled_values),
        float(np.linalg.cond(correlation)),
    )


def covariance_from_whitened_design(matrix: np.ndarray) -> np.ndarray:
    """Return ``(A.T @ A)^-1`` using a QR factorization, without normal equations."""
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] < matrix.shape[1]:
        raise ValueError("Whitened design must be a finite tall matrix")
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Whitened design must be finite")
    _, triangular = np.linalg.qr(matrix, mode="reduced")
    if triangular.shape[0] != triangular.shape[1]:
        raise ValueError("Whitened design must have at least as many rows as columns")
    try:
        inverse_triangular = np.linalg.solve(
            triangular, np.eye(triangular.shape[0]),
        )
    except np.linalg.LinAlgError as exc:
        raise ValueError("Whitened design is rank-deficient") from exc
    result = inverse_triangular @ inverse_triangular.T
    return 0.5 * (result + result.T)
