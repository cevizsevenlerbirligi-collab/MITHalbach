"""Weighted target-field objective and exact magnetization-angle gradient."""
from __future__ import annotations

import math

import numpy as np

from .multimagnet import field, field_angle_gradients


def field_match_objective_and_gradient(
    points_global_m,
    magnets,
    target_field_T,
    *,
    weights=None,
    solver="analytic",
    order=16,
    angle_regularization_T2_per_rad2=0.0,
    reference_angles_rad=None,
) -> dict[str, object]:
    """Evaluate weighted vector-field mismatch and its exact angle gradient.

    Objective:
        J = sum_j w_j ||B_j - B_target,j||^2 / sum_j w_j
            + lambda [T^2/rad^2] * sum_i wrap(theta_i - theta_ref,i)^2

    Weights are nonnegative and may be volume quadrature weights. The angle
    derivative is exact under the prescribed-uniform-magnetization,
    vector-superposition model used by field_angle_gradients.
    """
    points = np.asarray(points_global_m, dtype=float)
    target = np.asarray(target_field_T, dtype=float)
    if (
        points.ndim != 2 or points.shape[1] != 3 or len(points) == 0
        or not np.all(np.isfinite(points))
    ):
        raise ValueError("points_global_m must be a non-empty finite (N, 3) array")
    if target.shape != points.shape or not np.all(np.isfinite(target)):
        raise ValueError("target_field_T must be a finite (N, 3) array matching points")
    if weights is None:
        normalized_weights = np.full(len(points), 1.0 / len(points), dtype=float)
    else:
        raw_input_weights = np.asarray(weights)
        if raw_input_weights.dtype.kind not in "iuf":
            raise ValueError("weights must be real numeric values, not booleans or objects")
        raw_weights = np.asarray(raw_input_weights, dtype=float)
        if (
            raw_weights.shape != (len(points),)
            or not np.all(np.isfinite(raw_weights))
            or np.any(raw_weights < 0.0)
        ):
            raise ValueError("weights must be finite nonnegative real values")
        maximum_weight = float(np.max(raw_weights))
        if maximum_weight <= 0.0:
            raise ValueError("weights must have a positive sum")
        # Scale before summing to avoid overflow for finite weights near float max.
        scaled_weights = raw_weights / maximum_weight
        scaled_sum = float(np.sum(scaled_weights))
        if not math.isfinite(scaled_sum) or scaled_sum <= 0.0:
            raise ValueError("weights must have a finite positive normalized sum")
        normalized_weights = scaled_weights / scaled_sum

    if isinstance(angle_regularization_T2_per_rad2, bool):
        raise ValueError("angle_regularization_T2_per_rad2 must be finite and nonnegative")
    regularization = float(angle_regularization_T2_per_rad2)
    if not math.isfinite(regularization) or regularization < 0.0:
        raise ValueError("angle_regularization_T2_per_rad2 must be finite and nonnegative")

    predicted = field(points, magnets, solver=solver, order=order)
    derivatives = field_angle_gradients(
        points, magnets, solver=solver, order=order
    )
    residual = predicted - target
    point_squared_error = np.sum(residual * residual, axis=1)
    objective = float(np.dot(normalized_weights, point_squared_error))
    gradient = {
        magnet_id: float(
            2.0 * np.sum(
                normalized_weights
                * np.sum(residual * derivative, axis=1)
            )
        )
        for magnet_id, derivative in derivatives["dB_dtheta_T_per_rad"].items()
    }

    regularization_terms = {}
    if regularization > 0.0:
        if not isinstance(reference_angles_rad, dict):
            raise ValueError(
                "reference_angles_rad mapping is required when regularization is positive"
            )
        if set(reference_angles_rad) != set(gradient):
            raise ValueError("reference_angles_rad must contain exactly the magnet IDs")
        for magnet_id, current_angle in derivatives["local_magnetization_angles_rad"].items():
            reference = reference_angles_rad[magnet_id]
            if isinstance(reference, bool):
                raise ValueError("reference angles must be finite numeric values")
            reference = float(reference)
            if not math.isfinite(reference):
                raise ValueError("reference angles must be finite numeric values")
            difference = math.atan2(
                math.sin(current_angle - reference),
                math.cos(current_angle - reference),
            )
            regularization_terms[magnet_id] = difference
            objective += regularization * difference * difference
            gradient[magnet_id] += 2.0 * regularization * difference

    weighted_rms = math.sqrt(max(
        float(np.dot(normalized_weights, point_squared_error)), 0.0
    ))
    return {
        "objective_T2": float(objective),
        "field_mismatch_objective_T2": float(
            np.dot(normalized_weights, point_squared_error)
        ),
        "angle_regularization_objective_T2": float(
            objective - np.dot(normalized_weights, point_squared_error)
        ),
        "gradient_T2_per_rad": gradient,
        "predicted_field_T": predicted,
        "residual_field_T": residual,
        "weighted_rms_vector_error_T": weighted_rms,
        "normalized_weights": normalized_weights,
        "reference_angle_differences_rad": regularization_terms,
        "solver": solver,
        "magnet_ids": derivatives["magnet_ids"],
        "evidence_status": "ANALYTIC_OBJECTIVE_GRADIENT_UNDER_UNIFORM_MAGNETIZATION",
    }
