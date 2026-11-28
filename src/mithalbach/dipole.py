"""Point-dipole field model and linear moment calibration.

The dipole is a far-field baseline, not a finite-prism model.
"""
from __future__ import annotations

import numpy as np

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
               center_m: np.ndarray, sigma_B_T: np.ndarray | None = None) -> dict:
    """Estimate dipole moment by weighted or unweighted linear least squares."""
    b = np.asarray(measured_B_T, dtype=float)
    if b.ndim != 2 or b.shape[1] != 3:
        raise ValueError("measured_B_T must have shape (N, 3)")
    a = design_matrix(points_m, center_m)
    y = b.reshape(-1)
    if len(y) != a.shape[0]:
        raise ValueError("Point and field row counts differ")
    if sigma_B_T is not None:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != b.shape or np.any(~np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and have shape (N, 3)")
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
        "weighted": sigma_B_T is not None,
    }
    if sigma_B_T is not None:
        result["moment_covariance_Am4"] = np.linalg.inv(aw.T @ aw).tolist()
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
