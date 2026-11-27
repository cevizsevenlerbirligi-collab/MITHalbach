"""Vector-field prediction and uncertainty diagnostic metrics."""
from __future__ import annotations

import numpy as np


def calculate(measured_B_T: np.ndarray, predicted_B_T: np.ndarray,
              sigma_B_T: np.ndarray | None = None, angle_floor_T: float = 0.0,
              fitted_parameters: int = 0) -> dict:
    measured = np.asarray(measured_B_T, dtype=float)
    predicted = np.asarray(predicted_B_T, dtype=float)
    if measured.shape != predicted.shape or measured.ndim != 2 or measured.shape[1] != 3:
        raise ValueError("Measured and predicted fields must both have shape (N, 3)")
    if len(measured) == 0 or not np.all(np.isfinite(measured)) or not np.all(np.isfinite(predicted)):
        raise ValueError("Fields must be non-empty and finite")
    error = predicted - measured
    component_rmse = np.sqrt(np.mean(error ** 2, axis=0))
    component_mae = np.mean(np.abs(error), axis=0)
    component_bias = np.mean(error, axis=0)
    vector_error = np.linalg.norm(error, axis=1)
    measured_mag = np.linalg.norm(measured, axis=1)
    predicted_mag = np.linalg.norm(predicted, axis=1)
    magnitude_range = float(np.max(measured_mag) - np.min(measured_mag))
    nrmse = float(np.sqrt(np.mean(vector_error ** 2)) / magnitude_range) if magnitude_range > 0 else None

    angle_mask = (measured_mag > angle_floor_T) & (predicted_mag > angle_floor_T)
    if np.any(angle_mask):
        cosine = np.sum(measured[angle_mask] * predicted[angle_mask], axis=1) / (
            measured_mag[angle_mask] * predicted_mag[angle_mask])
        angles = np.arccos(np.clip(cosine, -1.0, 1.0))
        mean_angle_deg = float(np.degrees(np.mean(angles)))
        max_angle_deg = float(np.degrees(np.max(angles)))
    else:
        mean_angle_deg = None
        max_angle_deg = None

    result = {
        "n_points": int(len(measured)),
        "vector_rmse_T": float(np.sqrt(np.mean(vector_error ** 2))),
        "vector_mae_T": float(np.mean(vector_error)),
        "magnitude_rmse_T": float(np.sqrt(np.mean((predicted_mag - measured_mag) ** 2))),
        "component_rmse_T": dict(zip(("Bx", "By", "Bz"), component_rmse.tolist())),
        "component_mae_T": dict(zip(("Bx", "By", "Bz"), component_mae.tolist())),
        "component_bias_T": dict(zip(("Bx", "By", "Bz"), component_bias.tolist())),
        "max_abs_component_error_T": float(np.max(np.abs(error))),
        "nrmse_by_measured_magnitude_range": nrmse,
        "mean_angular_error_deg": mean_angle_deg,
        "max_angular_error_deg": max_angle_deg,
        "n_points_excluded_from_angle": int(len(measured) - np.count_nonzero(angle_mask)),
    }
    if sigma_B_T is not None:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != measured.shape or np.any(~np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and match field shape")
        z = error / sigma
        dof = max(int(error.size - fitted_parameters), 1)
        result.update({
            "uncertainty_diagnostics": {
                "reduced_chi_square": float(np.sum(z ** 2) / dof),
                "degrees_of_freedom": dof,
                "coverage_1sigma": float(np.mean(np.abs(z) <= 1.0)),
                "coverage_2sigma": float(np.mean(np.abs(z) <= 2.0)),
                "mean_absolute_standardized_residual": float(np.mean(np.abs(z))),
                "note": "Interpret only if supplied standard uncertainties and dependence assumptions are justified."
            }
        })
    else:
        result["uncertainty_diagnostics"] = {
            "status": "NOT_COMPUTED",
            "reason": "No component standard uncertainties were supplied."
        }
    return result
