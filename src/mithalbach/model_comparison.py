"""Paired, uncertainty-aware comparison of frozen magnetic-field models."""
from __future__ import annotations

import numpy as np

from .metrics import calculate


def compare(measurement_ids, measured_B_T, predicted_a_B_T, predicted_b_B_T,
            model_a="model_a", model_b="model_b", split="test",
            sigma_B_T=None, parameter_count_a=3, parameter_count_b=3) -> dict:
    """Compare two frozen models on the exact same held-out measurement rows.

    AIC/AICc/BIC are computed only when component standard uncertainties are
    supplied, under an independent-Gaussian component likelihood assumption.
    """
    ids = [str(value).strip() for value in measurement_ids]
    if not ids or any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("measurement_ids must be non-empty and unique")
    if split not in {"validation", "test"}:
        raise ValueError("Model comparison is allowed only on validation or test splits")
    if not isinstance(parameter_count_a, int) or parameter_count_a < 0:
        raise ValueError("parameter_count_a must be a non-negative integer")
    if not isinstance(parameter_count_b, int) or parameter_count_b < 0:
        raise ValueError("parameter_count_b must be a non-negative integer")

    measured = np.asarray(measured_B_T, dtype=float)
    pred_a = np.asarray(predicted_a_B_T, dtype=float)
    pred_b = np.asarray(predicted_b_B_T, dtype=float)
    expected_shape = (len(ids), 3)
    if measured.shape != expected_shape or pred_a.shape != expected_shape or pred_b.shape != expected_shape:
        raise ValueError("Measured and both predicted fields must have identical shape (N, 3)")
    if not all(np.all(np.isfinite(value)) for value in (measured, pred_a, pred_b)):
        raise ValueError("Measured and predicted fields must be finite")

    sigma = None
    if sigma_B_T is not None:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != expected_shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and have shape (N, 3)")

    metrics_a = calculate(measured, pred_a, sigma)
    metrics_b = calculate(measured, pred_b, sigma)
    rmse_a = metrics_a["vector_rmse_T"]
    rmse_b = metrics_b["vector_rmse_T"]
    errors_a = np.linalg.norm(pred_a - measured, axis=1)
    errors_b = np.linalg.norm(pred_b - measured, axis=1)

    result = {
        "schema_version": 1,
        "evidence_status": "PAIRED_MODEL_COMPARISON",
        "split": split,
        "measurement_ids": ids,
        "n_measurements": len(ids),
        "n_scalar_observations": int(measured.size),
        "model_a": {"name": model_a, "parameter_count": parameter_count_a, "metrics": metrics_a},
        "model_b": {"name": model_b, "parameter_count": parameter_count_b, "metrics": metrics_b},
        "paired_difference": {
            "vector_rmse_b_minus_a_T": float(rmse_b - rmse_a),
            "relative_rmse_improvement_b_over_a": (
                float((rmse_a - rmse_b) / rmse_a) if rmse_a > 0 else None
            ),
            "mean_per_measurement_error_norm_b_minus_a_T": float(np.mean(errors_b - errors_a)),
            "n_measurements_where_b_error_is_lower": int(np.count_nonzero(errors_b < errors_a)),
            "n_measurements_where_a_error_is_lower": int(np.count_nonzero(errors_a < errors_b)),
            "n_tied_measurements": int(np.count_nonzero(errors_a == errors_b)),
        },
        "selection_status": "DESCRIPTIVE_ONLY",
        "information_criteria": {
            "status": "NOT_COMPUTED",
            "reason": "No component standard uncertainties were supplied.",
        },
        "interpretation_warning": (
            "This is a paired comparison on the supplied held-out rows. It does not prove "
            "either model is physically correct, and it cannot replace independent transfer "
            "or experimental validation."
        ),
    }

    if sigma is not None:
        def gaussian_information_criteria(prediction, parameter_count):
            residual = (measured - prediction) / sigma
            log_likelihood = -0.5 * float(np.sum(
                residual ** 2 + np.log(2.0 * np.pi * sigma ** 2)
            ))
            n_obs = int(measured.size)
            aic = 2.0 * parameter_count - 2.0 * log_likelihood
            bic = parameter_count * np.log(n_obs) - 2.0 * log_likelihood
            aicc = (
                aic + (2.0 * parameter_count * (parameter_count + 1))
                / (n_obs - parameter_count - 1)
                if n_obs > parameter_count + 1 else None
            )
            return {
                "log_likelihood": log_likelihood,
                "AIC": float(aic),
                "AICc": float(aicc) if aicc is not None else None,
                "BIC": float(bic),
            }

        info_a = gaussian_information_criteria(pred_a, parameter_count_a)
        info_b = gaussian_information_criteria(pred_b, parameter_count_b)
        delta_aic = info_b["AIC"] - info_a["AIC"]
        result["selection_status"] = (
            "SIMILAR_AIC_SUPPORT" if abs(delta_aic) < 2.0
            else "AIC_FAVORS_MODEL_A" if delta_aic > 0
            else "AIC_FAVORS_MODEL_B"
        )
        result["information_criteria"] = {
            "status": "COMPUTED_UNDER_INDEPENDENT_GAUSSIAN_COMPONENT_ASSUMPTION",
            "model_a": info_a,
            "model_b": info_b,
            "delta_AIC_b_minus_a": float(delta_aic),
            "delta_BIC_b_minus_a": float(info_b["BIC"] - info_a["BIC"]),
            "interpretation": (
                "Positive delta means the criterion favors model A; negative delta favors model B. "
                "AIC differences below 2 are treated as similar support, not a decisive winner."
            ),
        }
    return result
