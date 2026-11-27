"""Vector superposition diagnostics for measured two-magnet experiments."""
from __future__ import annotations
import numpy as np


def compare_two_magnet_measurements(field_1_T: np.ndarray,
                                   field_2_T: np.ndarray,
                                   measured_combined_T: np.ndarray,
                                   sigma_combined_T: np.ndarray | None = None) -> dict:
    """Compare measured combined field with the vector sum of isolated fields.

    All arrays must be measured at identical points in the same coordinate frame.
    Delta is defined as B_measured,1+2 - (B_measured,1 + B_measured,2).
    """
    b1 = np.asarray(field_1_T, dtype=float)
    b2 = np.asarray(field_2_T, dtype=float)
    combined = np.asarray(measured_combined_T, dtype=float)
    if b1.shape != b2.shape or b1.shape != combined.shape or b1.ndim != 2 or b1.shape[1] != 3:
        raise ValueError("All field arrays must have the same shape (N, 3)")
    if len(b1) == 0 or not all(np.all(np.isfinite(x)) for x in (b1, b2, combined)):
        raise ValueError("Field arrays must be non-empty and finite")
    predicted_sum = b1 + b2
    delta = combined - predicted_sum
    result = {
        "n_points": int(len(b1)),
        "definition": "delta = measured_combined - (measured_1 + measured_2)",
        "vector_rmse_T": float(np.sqrt(np.mean(np.sum(delta ** 2, axis=1)))),
        "vector_mae_T": float(np.mean(np.linalg.norm(delta, axis=1))),
        "component_bias_T": dict(zip(("Bx", "By", "Bz"), np.mean(delta, axis=0).tolist())),
        "component_rmse_T": dict(zip(("Bx", "By", "Bz"), np.sqrt(np.mean(delta ** 2, axis=0)).tolist())),
        "max_abs_component_delta_T": float(np.max(np.abs(delta))),
        "delta_B_T": delta.tolist(),
    }
    if sigma_combined_T is not None:
        sigma = np.asarray(sigma_combined_T, dtype=float)
        if sigma.shape != delta.shape or np.any(~np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_combined_T must be positive, finite and shape (N, 3)")
        z = delta / sigma
        result["uncertainty_diagnostics"] = {
            "mean_absolute_standardized_delta": float(np.mean(np.abs(z))),
            "coverage_1sigma": float(np.mean(np.abs(z) <= 1)),
            "coverage_2sigma": float(np.mean(np.abs(z) <= 2)),
        }
    return result
