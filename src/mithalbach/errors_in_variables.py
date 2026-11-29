"""Latent-position generalized least squares for magnetic-field calibration."""
from __future__ import annotations

import numpy as np

from .linear_fit import covariance_from_whitened_design


def _whitener(covariance: np.ndarray) -> tuple[np.ndarray, float]:
    covariance = np.asarray(covariance, dtype=float)
    if covariance.ndim != 2 or covariance.shape[0] != covariance.shape[1]:
        raise ValueError("EIV covariance must be square")
    if not np.all(np.isfinite(covariance)):
        raise ValueError("EIV covariance must be finite")
    scale = np.maximum(np.maximum(np.abs(covariance), np.abs(covariance.T)),
                       np.finfo(float).tiny)
    if np.any(np.abs(covariance - covariance.T) > 1e-10 * scale):
        raise ValueError("EIV covariance must be symmetric")
    covariance = 0.5 * (covariance + covariance.T)
    diagonal = np.diag(covariance)
    if np.any(diagonal <= 0.0):
        raise ValueError("EIV covariance must have positive diagonal")
    standard = np.sqrt(diagonal)
    correlation = covariance / np.outer(standard, standard)
    try:
        factor = np.linalg.cholesky(correlation)
    except np.linalg.LinAlgError as exc:
        raise ValueError("EIV covariance must be positive definite") from exc
    scaled_factor = standard[:, None] * factor
    whitener = np.linalg.solve(scaled_factor, np.eye(len(diagonal)))
    return whitener, float(np.linalg.cond(correlation))


def fit_latent_positions(
    observed_points_m: np.ndarray,
    observed_B_T: np.ndarray,
    covariance: np.ndarray,
    initial_parameters: np.ndarray,
    forward_field,
    parameter_design,
    position_step_scale_m: float,
    max_iterations: int = 40,
    tolerance: float = 1e-9,
) -> dict:
    """Fit parameters and latent true positions under full joint observation covariance.

    The covariance is ordered per observation as XYZ position followed by Bx/By/Bz.
    """
    points = np.asarray(observed_points_m, dtype=float)
    measured = np.asarray(observed_B_T, dtype=float)
    parameters = np.asarray(initial_parameters, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError("observed_points_m must be a non-empty (N, 3) array")
    if measured.shape != points.shape:
        raise ValueError("observed_B_T must match observed_points_m shape")
    if not np.all(np.isfinite(points)) or not np.all(np.isfinite(measured)):
        raise ValueError("EIV observations must be finite")
    if parameters.shape != (3,) or not np.all(np.isfinite(parameters)):
        raise ValueError("initial_parameters must be a finite 3-vector")
    if not np.isfinite(position_step_scale_m) or position_step_scale_m <= 0:
        raise ValueError("position_step_scale_m must be positive and finite")
    if not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be a positive integer")
    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("tolerance must be positive and finite")

    count = len(points)
    observation_count = count * 6
    if np.asarray(covariance).shape != (observation_count, observation_count):
        raise ValueError("EIV covariance must match 6 values per calibration row")
    whitener, covariance_condition = _whitener(covariance)
    observations = np.concatenate((points, measured), axis=1).reshape(-1)
    parameter_scale = max(float(np.linalg.norm(parameters)), np.finfo(float).tiny)
    scales = np.concatenate((
        np.full(3, parameter_scale),
        np.full(3 * count, position_step_scale_m),
    ))
    state = np.concatenate((parameters, points.reshape(-1)))
    initial_objective = None

    def prediction(candidate_state):
        candidate_parameters = candidate_state[:3]
        candidate_points = candidate_state[3:].reshape(count, 3)
        field = np.asarray(
            forward_field(candidate_points, candidate_parameters), dtype=float,
        )
        if field.shape != (count, 3) or not np.all(np.isfinite(field)):
            raise ValueError("EIV field predictor must return finite (N, 3) values")
        return candidate_points, field

    def residual(candidate_state):
        candidate_points, field = prediction(candidate_state)
        modeled = np.concatenate((candidate_points, field), axis=1).reshape(-1)
        return observations - modeled

    def objective(candidate_state):
        whitened = whitener @ residual(candidate_state)
        return float(whitened @ whitened)

    initial_objective = objective(state)
    converged = False
    iteration = 0
    for iteration in range(1, max_iterations + 1):
        candidate_points, _ = prediction(state)
        residual_vector = residual(state)
        design = np.asarray(parameter_design(candidate_points), dtype=float)
        if design.shape != (3 * count, 3) or not np.all(np.isfinite(design)):
            raise ValueError("parameter_design must return a finite (3N, 3) matrix")
        field_position_jacobian = np.empty((count, 3, 3), dtype=float)
        for point_index, point in enumerate(candidate_points):
            for axis in range(3):
                step = 1e-5 * max(abs(float(point[axis])), position_step_scale_m)
                plus, minus = point.copy(), point.copy()
                plus[axis] += step
                minus[axis] -= step
                field_plus = np.asarray(
                    forward_field(plus.reshape(1, 3), state[:3]), dtype=float,
                )
                field_minus = np.asarray(
                    forward_field(minus.reshape(1, 3), state[:3]), dtype=float,
                )
                if (field_plus.shape != (1, 3) or field_minus.shape != (1, 3)
                        or not np.all(np.isfinite(field_plus))
                        or not np.all(np.isfinite(field_minus))):
                    raise ValueError("Position Jacobian evaluation returned invalid fields")
                field_position_jacobian[point_index, :, axis] = (
                    field_plus[0] - field_minus[0]
                ) / (2.0 * step)

        jacobian = np.zeros((observation_count, 3 + 3 * count), dtype=float)
        for point_index in range(count):
            row = 6 * point_index
            position_column = 3 + 3 * point_index
            field_rows = slice(row + 3, row + 6)
            jacobian[row:row + 3, position_column:position_column + 3] = np.eye(3)
            jacobian[field_rows, :3] = design[
                3 * point_index:3 * point_index + 3
            ]
            jacobian[field_rows, position_column:position_column + 3] = (
                field_position_jacobian[point_index]
            )

        whitened_jacobian = (whitener @ jacobian) * scales[None, :]
        whitened_residual = whitener @ residual_vector
        step_scaled, _, rank, singular_values = np.linalg.lstsq(
            whitened_jacobian, whitened_residual, rcond=None,
        )
        if rank < len(state):
            raise ValueError(
                "EIV calibration is locally unidentifiable: "
                f"Jacobian rank {rank} of {len(state)}"
            )
        step = scales * step_scaled
        if float(np.linalg.norm(step_scaled, ord=np.inf)) <= tolerance:
            converged = True
            break

        old_objective = float(whitened_residual @ whitened_residual)
        accepted = False
        alpha = 1.0
        for _ in range(16):
            trial = state + alpha * step
            try:
                trial_objective = objective(trial)
            except (ValueError, FloatingPointError, np.linalg.LinAlgError):
                trial_objective = np.inf
            if np.isfinite(trial_objective) and trial_objective < old_objective:
                state = trial
                accepted = True
                if (old_objective - trial_objective) <= tolerance * max(
                    old_objective, np.finfo(float).tiny,
                ):
                    converged = True
                break
            alpha *= 0.5
        if not accepted:
            if float(np.linalg.norm(step_scaled, ord=np.inf)) <= 10.0 * tolerance:
                converged = True
                break
            raise RuntimeError(
                "EIV Gauss-Newton line search failed to reduce the objective"
            )
        if converged:
            break

    if not converged:
        raise RuntimeError(
            f"EIV calibration did not converge within {max_iterations} iterations"
        )

    # Rebuild the local Jacobian at the accepted state for the reported covariance.
    final_points, final_field = prediction(state)
    final_design = np.asarray(parameter_design(final_points), dtype=float)
    final_jacobian = np.zeros((observation_count, 3 + 3 * count), dtype=float)
    for point_index, point in enumerate(final_points):
        row = 6 * point_index
        position_column = 3 + 3 * point_index
        final_jacobian[row:row + 3, position_column:position_column + 3] = np.eye(3)
        final_jacobian[row + 3:row + 6, :3] = final_design[
            3 * point_index:3 * point_index + 3
        ]
        for axis in range(3):
            step = 1e-5 * max(abs(float(point[axis])), position_step_scale_m)
            plus, minus = point.copy(), point.copy()
            plus[axis] += step
            minus[axis] -= step
            field_plus = np.asarray(
                forward_field(plus.reshape(1, 3), state[:3]), dtype=float,
            )
            field_minus = np.asarray(
                forward_field(minus.reshape(1, 3), state[:3]), dtype=float,
            )
            if (field_plus.shape != (1, 3) or field_minus.shape != (1, 3)
                    or not np.all(np.isfinite(field_plus))
                    or not np.all(np.isfinite(field_minus))):
                raise ValueError("Final EIV Jacobian evaluation returned invalid fields")
            final_jacobian[row + 3:row + 6, position_column + axis] = (
                field_plus[0] - field_minus[0]
            ) / (2.0 * step)

    final_whitened_jacobian = (whitener @ final_jacobian) * scales[None, :]
    _, _, rank, singular_values = np.linalg.lstsq(
        final_whitened_jacobian, np.zeros(observation_count), rcond=None,
    )
    if rank < len(state):
        raise ValueError(
            f"Final EIV Jacobian is rank deficient ({rank} of {len(state)})"
        )
    full_scaled_covariance = covariance_from_whitened_design(
        final_whitened_jacobian
    )
    parameter_covariance = (
        full_scaled_covariance[:3, :3]
        * np.outer(scales[:3], scales[:3])
    )
    final_residual = residual(state)
    whitened_final_residual = whitener @ final_residual
    degrees_of_freedom = max(observation_count - len(state), 1)
    return {
        "parameters": state[:3].tolist(),
        "predicted_B_T": final_field.tolist(),
        "latent_points_m": final_points.tolist(),
        "position_adjustments_m": (final_points - points).tolist(),
        "parameter_covariance": parameter_covariance.tolist(),
        "objective": float(whitened_final_residual @ whitened_final_residual),
        "initial_objective": initial_objective,
        "degrees_of_freedom": degrees_of_freedom,
        "reduced_chi_square": float(
            (whitened_final_residual @ whitened_final_residual) / degrees_of_freedom
        ),
        "iterations": iteration,
        "jacobian_rank": int(rank),
        "jacobian_condition_number": float(singular_values[0] / singular_values[-1]),
        "observation_covariance_condition_number": covariance_condition,
    }
