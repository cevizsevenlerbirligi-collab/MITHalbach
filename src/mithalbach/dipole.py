"""Point-dipole field model and linear moment calibration.

The dipole is a far-field baseline, not a finite-prism model.
"""
from __future__ import annotations

import numpy as np

from .linear_fit import covariance_from_whitened_design, whiten_linear_system

MU0 = 4.0e-7 * np.pi


def field(points_m: np.ndarray, center_m: np.ndarray, moment_Am2: np.ndarray) -> np.ndarray:
    """Return B [T] at N points for a point dipole.

    points_m: (N, 3), center_m: (3,), moment_Am2: (3,).
    Points coincident with the dipole center are physically singular and rejected.
    """
    points = np.asarray(points_m, dtype=float)
    center = np.asarray(center_m, dtype=float)
    moment = np.asarray(moment_Am2, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError("points_m must have shape (N, 3)")
    if center.shape != (3,) or moment.shape != (3,):
        raise ValueError("center_m and moment_Am2 must each have shape (3,)")
    r = points - center
    radius = np.linalg.norm(r, axis=1)
    if np.any(radius <= 0.0):
        raise ValueError("Dipole field is singular at the dipole center")
    rhat = r / radius[:, None]
    projection = np.sum(rhat * moment[None, :], axis=1)
    return (MU0 / (4.0 * np.pi * radius[:, None] ** 3) *
            (3.0 * projection[:, None] * rhat - moment[None, :]))


def design_matrix(points_m: np.ndarray, center_m: np.ndarray) -> np.ndarray:
    """Build the (3N, 3) linear map from moment vector to stacked B components."""
    points = np.asarray(points_m, dtype=float)
    center = np.asarray(center_m, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or center.shape != (3,):
        raise ValueError("Invalid point or center array shape")
    r = points - center
    radius = np.linalg.norm(r, axis=1)
    if np.any(radius <= 0.0):
        raise ValueError("Dipole field is singular at the dipole center")
    matrices = (MU0 / (4.0 * np.pi * radius[:, None, None] ** 3) *
                (3.0 * r[:, :, None] * r[:, None, :] /
                 radius[:, None, None] ** 2 - np.eye(3)[None, :, :]))
    return matrices.reshape(-1, 3)


def fit_moment(points_m: np.ndarray, measured_B_T: np.ndarray,
               center_m: np.ndarray, sigma_B_T: np.ndarray | None = None,
               measurement_covariance_T2: np.ndarray | None = None) -> dict:
    """Estimate dipole moment by weighted or unweighted linear least squares."""
    b = np.asarray(measured_B_T, dtype=float)
    if b.ndim != 2 or b.shape[1] != 3 or len(b) == 0 or not np.all(np.isfinite(b)):
        raise ValueError("measured_B_T must be finite, non-empty and have shape (N, 3)")
    a = design_matrix(points_m, center_m)
    y = b.reshape(-1)
    if len(y) != a.shape[0]:
        raise ValueError("Point and field row counts differ")
    sigma = None
    if sigma_B_T is not None:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != b.shape or np.any(~np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and have shape (N, 3)")
    covariance_condition_number = None
    if measurement_covariance_T2 is not None:
        aw, yw, covariance_condition_number = whiten_linear_system(
            a, y, measurement_covariance_T2,
            sigma=None if sigma is None else sigma.reshape(-1),
        )
    elif sigma is not None:
        aw = a / sigma.reshape(-1, 1)
        yw = y / sigma.reshape(-1)
    else:
        aw, yw = a, y
    moment, _, rank, singular_values = np.linalg.lstsq(aw, yw, rcond=None)
    if rank < 3:
        raise ValueError("Calibration geometry is rank-deficient; all moment components are not identifiable")
    condition = float(singular_values[0] / singular_values[-1])
    predicted = field(points_m, center_m, moment)
    result = {
        "moment_Am2": moment.tolist(),
        "rank": int(rank),
        "condition_number": condition,
        "singular_values": singular_values.tolist(),
        "predicted_B_T": predicted,
        "weighted": sigma is not None or measurement_covariance_T2 is not None,
    }
    if measurement_covariance_T2 is not None:
        residual_whitened = aw @ moment - yw
        degrees_of_freedom = max(len(y) - 3, 1)
        result["moment_covariance_Am4"] = covariance_from_whitened_design(aw).tolist()
        result["measurement_covariance_condition_number"] = covariance_condition_number
        result["measurement_covariance_chi_square"] = float(
            residual_whitened @ residual_whitened
        )
        result["measurement_covariance_degrees_of_freedom"] = degrees_of_freedom
        result["measurement_covariance_reduced_chi_square"] = float(
            result["measurement_covariance_chi_square"] / degrees_of_freedom
        )
        result["covariance_interpretation"] = (
            "Conditional generalized least-squares covariance for the linear "
            "moment model, assuming the supplied positive-definite full field "
            "covariance is known and valid."
        )
    elif sigma_B_T is not None:
        result["moment_covariance_Am4"] = covariance_from_whitened_design(aw).tolist()
        result["covariance_interpretation"] = (
            "Conditional linear covariance assuming supplied component standard "
            "uncertainties are known, valid and mutually independent."
        )
    else:
        result["moment_covariance_Am4"] = None
        result["covariance_interpretation"] = (
            "Not estimated: no measurement standard uncertainties were supplied."
        )
    return result
