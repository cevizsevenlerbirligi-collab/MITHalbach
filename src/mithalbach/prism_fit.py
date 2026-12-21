"""Linear weighted calibration of a uniformly magnetized rectangular prism."""
from __future__ import annotations

import numpy as np

from .dipole import MU0
from .linear_fit import covariance_from_whitened_design, whiten_linear_system
from .prism_analytic import geometry_tensor, _rotation_matrix


def design_matrix(points_global_m, center_global_m, dimensions_m,
                  rotation_global_from_local=None):
    """Return the (3N, 3) linear map from global M [A/m] to stacked B [T]."""
    points = np.asarray(points_global_m, dtype=float)
    center = np.asarray(center_global_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be finite with shape (N, 3)")
    if len(points) == 0:
        raise ValueError("At least one observation point is required")
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("center_global_m must be a finite 3-vector")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")
    rotation = _rotation_matrix(rotation_global_from_local)
    local_points = (points - center) @ rotation
    blocks = []
    for point in local_points:
        q = geometry_tensor(point, dimensions)
        blocks.append((MU0 / (4.0 * np.pi)) * rotation @ q @ rotation.T)
    return np.vstack(blocks)


def fit_magnetization(points_global_m, measured_B_T, center_global_m,
                      dimensions_m, sigma_B_T=None,
                      rotation_global_from_local=None,
                      measurement_covariance_T2=None):
    """Fit global uniform magnetization M [A/m] by linear least squares."""
    measured = np.asarray(measured_B_T, dtype=float)
    if measured.ndim != 2 or measured.shape[1] != 3 or len(measured) == 0:
        raise ValueError("measured_B_T must be a non-empty (N, 3) array")
    if not np.all(np.isfinite(measured)):
        raise ValueError("measured_B_T must be finite")
    matrix = design_matrix(points_global_m, center_global_m, dimensions_m,
                           rotation_global_from_local)
    if matrix.shape[0] != measured.size:
        raise ValueError("Point and measured-field row counts differ")
    y = measured.reshape(-1)
    covariance_condition_number = None
    if measurement_covariance_T2 is not None:
        sigma = None
        if sigma_B_T is not None:
            sigma = np.asarray(sigma_B_T, dtype=float)
            if sigma.shape != measured.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
                raise ValueError("sigma_B_T must be positive, finite and match measured_B_T")
            sigma = sigma.reshape(-1)
        weighted_matrix, weighted_y, covariance_condition_number = whiten_linear_system(
            matrix, y, measurement_covariance_T2, sigma=sigma,
        )
    elif sigma_B_T is None:
        weighted_matrix, weighted_y = matrix, y
    else:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != measured.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and match measured_B_T")
        weights = sigma.reshape(-1)
        weighted_matrix, weighted_y = matrix / weights[:, None], y / weights

    magnetization, _, rank, singular_values = np.linalg.lstsq(
        weighted_matrix, weighted_y, rcond=None
    )
    if rank < 3:
        raise ValueError(
            "Prism calibration geometry is rank-deficient; all three global "
            "magnetization components are not identifiable"
        )
    condition = float(singular_values[0] / singular_values[-1])
    predicted = (matrix @ magnetization).reshape(-1, 3)
    residual = predicted - measured
    result = {
        "magnetization_Am": magnetization.tolist(),
        "magnetization_magnitude_Am": float(np.linalg.norm(magnetization)),
        "rank": int(rank),
        "condition_number": condition,
        "singular_values": singular_values.tolist(),
        "predicted_B_T": predicted,
        "weighted": sigma_B_T is not None or measurement_covariance_T2 is not None,
        "residual_sum_squares_T2": float(np.sum(residual ** 2)),
    }
    if measurement_covariance_T2 is not None:
        residual_whitened = weighted_matrix @ magnetization - weighted_y
        degrees_of_freedom = max(measured.size - 3, 1)
        result["magnetization_covariance_A2m2"] = covariance_from_whitened_design(
            weighted_matrix
        ).tolist()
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
            "uniform-magnetization model, assuming the supplied positive-definite "
            "full field covariance is known and valid."
        )
    elif sigma_B_T is not None:
        result["magnetization_covariance_A2m2"] = covariance_from_whitened_design(
            weighted_matrix
        ).tolist()
        result["covariance_interpretation"] = (
            "Conditional linear covariance assuming supplied component standard "
            "uncertainties are known, valid and mutually independent."
        )
    else:
        result["magnetization_covariance_A2m2"] = None
        result["covariance_interpretation"] = (
            "Not estimated: no measurement standard uncertainties were supplied."
        )
    return result
