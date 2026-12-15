"""Constrained multi-position PM-angle optimization from quadratic stress forms.

This optimizer consumes already verified position-specific response matrices.
It does not create magnetic fields and must not be treated as a gear result
until those matrices come from a validated gear model.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from .linear_response_quadratic import angle_objective_and_gradient


def _validate_forms(forms_by_position: Iterable[dict], magnet_count: int) -> list[dict]:
    forms = list(forms_by_position)
    if not forms:
        raise ValueError("at least one rotor-position form set is required")
    dimension = 2 * magnet_count
    required = ("torque_matrix", "force_x_matrix", "force_y_matrix")
    for position, item in enumerate(forms):
        if not isinstance(item, dict):
            raise ValueError(f"position {position} forms must be a dictionary")
        for key in required:
            matrix = np.asarray(item.get(key), dtype=float)
            if matrix.shape != (dimension, dimension):
                raise ValueError(f"position {position} {key} has invalid shape")
            if not np.all(np.isfinite(matrix)) or not np.allclose(
                matrix, matrix.T, rtol=1e-9, atol=1e-10
            ):
                raise ValueError(f"position {position} {key} must be finite and symmetric")
    return forms


def _evaluate(
    angles: np.ndarray,
    remanence: np.ndarray,
    forms: list[dict],
    ripple_limit: float,
    force_limit: float,
    torque_scale: float,
    ripple_penalty: float,
    force_penalty: float,
) -> dict:
    torque_values = []
    torque_gradients = []
    force_x_values = []
    force_y_values = []
    force_x_gradients = []
    force_y_gradients = []
    for item in forms:
        torque, torque_gradient = angle_objective_and_gradient(
            angles, item["torque_matrix"], remanence
        )
        fx, gfx = angle_objective_and_gradient(
            angles, item["force_x_matrix"], remanence
        )
        fy, gfy = angle_objective_and_gradient(
            angles, item["force_y_matrix"], remanence
        )
        torque_values.append(torque)
        torque_gradients.append(torque_gradient)
        force_x_values.append(fx)
        force_y_values.append(fy)
        force_x_gradients.append(gfx)
        force_y_gradients.append(gfy)

    torque_values = np.asarray(torque_values)
    torque_gradients = np.asarray(torque_gradients)
    fx_values = np.asarray(force_x_values)
    fy_values = np.asarray(force_y_values)
    fx_gradients = np.asarray(force_x_gradients)
    fy_gradients = np.asarray(force_y_gradients)

    mean_torque = float(np.mean(torque_values))
    mean_gradient = np.mean(torque_gradients, axis=0)
    if abs(mean_torque) <= 1e-12:
        ripple = math.inf
        ripple_gradient = np.zeros_like(angles)
    else:
        imax = int(np.argmax(torque_values))
        imin = int(np.argmin(torque_values))
        numerator = float(torque_values[imax] - torque_values[imin])
        denominator = 2.0 * abs(mean_torque)
        ripple = numerator / denominator
        numerator_gradient = torque_gradients[imax] - torque_gradients[imin]
        denominator_gradient = 2.0 * math.copysign(1.0, mean_torque) * mean_gradient
        ripple_gradient = (
            numerator_gradient * denominator - numerator * denominator_gradient
        ) / (denominator * denominator)

    force_magnitudes = np.hypot(fx_values, fy_values)
    force_index = int(np.argmax(force_magnitudes))
    maximum_force = float(force_magnitudes[force_index])
    if maximum_force > 1e-14:
        force_gradient = (
            fx_values[force_index] * fx_gradients[force_index]
            + fy_values[force_index] * fy_gradients[force_index]
        ) / maximum_force
    else:
        force_gradient = np.zeros_like(angles)

    ripple_violation = max(0.0, ripple - ripple_limit) if math.isfinite(ripple) else 1e6
    force_violation = max(0.0, maximum_force / force_limit - 1.0)
    objective = (
        mean_torque / torque_scale
        - ripple_penalty * ripple_violation**2
        - force_penalty * force_violation**2
    )
    gradient = mean_gradient / torque_scale
    if ripple_violation > 0 and math.isfinite(ripple):
        gradient -= 2.0 * ripple_penalty * ripple_violation * ripple_gradient
    if force_violation > 0:
        gradient -= (
            2.0 * force_penalty * force_violation / force_limit
        ) * force_gradient

    return {
        "objective": float(objective),
        "gradient": gradient,
        "mean_torque_Nm": mean_torque,
        "torque_by_position_Nm": torque_values,
        "torque_ripple_coefficient": float(ripple),
        "force_by_position_N": force_magnitudes,
        "maximum_radial_force_N": maximum_force,
        "feasible": bool(ripple <= ripple_limit and maximum_force <= force_limit),
    }


def optimize_magnetization_angles(
    forms_by_position: Iterable[dict],
    initial_angles_rad: Iterable[float],
    remanence_t: Iterable[float],
    angle_bounds_rad: np.ndarray,
    *,
    maximum_torque_ripple: float,
    maximum_radial_force_n: float,
    max_iterations: int = 500,
    initial_step_rad: float = 0.15,
    gradient_tolerance: float = 1e-7,
    ripple_penalty: float = 100.0,
    force_penalty: float = 100.0,
) -> dict:
    """Maximize mean torque with ripple, radial-force and angle-bound constraints.

    Uses analytic angle gradients, projected ascent and monotone backtracking.
    The returned point is a local candidate, never a global-optimality claim.
    """
    angles = np.asarray(list(initial_angles_rad), dtype=float)
    remanence = np.asarray(list(remanence_t), dtype=float)
    if angles.ndim != 1 or angles.size == 0 or not np.all(np.isfinite(angles)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")
    count = angles.size
    if remanence.shape != (count,) or not np.all(np.isfinite(remanence)) or np.any(remanence < 0):
        raise ValueError("remanence_t must be finite, non-negative and match angle count")
    bounds = np.asarray(angle_bounds_rad, dtype=float)
    if bounds.shape != (count, 2) or not np.all(np.isfinite(bounds)):
        raise ValueError("angle_bounds_rad must have shape (magnet_count, 2) and be finite")
    if np.any(bounds[:, 0] > bounds[:, 1]):
        raise ValueError("each angle lower bound must be <= upper bound")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be a positive integer")
    scalars = {
        "maximum_torque_ripple": maximum_torque_ripple,
        "maximum_radial_force_n": maximum_radial_force_n,
        "initial_step_rad": initial_step_rad,
        "gradient_tolerance": gradient_tolerance,
        "ripple_penalty": ripple_penalty,
        "force_penalty": force_penalty,
    }
    values = {key: float(value) for key, value in scalars.items()}
    if any(not math.isfinite(value) for value in values.values()):
        raise ValueError("optimizer scalar parameters must be finite")
    if values["maximum_torque_ripple"] < 0 or values["maximum_radial_force_n"] <= 0:
        raise ValueError("ripple limit must be non-negative and force limit positive")
    if any(values[key] <= 0 for key in (
        "initial_step_rad", "gradient_tolerance", "ripple_penalty", "force_penalty"
    )):
        raise ValueError("step, tolerance and penalty parameters must be positive")

    forms = _validate_forms(forms_by_position, count)
    angles = np.clip(angles, bounds[:, 0], bounds[:, 1])
    initial = _evaluate(
        angles, remanence, forms, values["maximum_torque_ripple"],
        values["maximum_radial_force_n"], 1.0, values["ripple_penalty"],
        values["force_penalty"],
    )
    torque_scale = max(abs(initial["mean_torque_Nm"]), 1e-9)
    current = _evaluate(
        angles, remanence, forms, values["maximum_torque_ripple"],
        values["maximum_radial_force_n"], torque_scale, values["ripple_penalty"],
        values["force_penalty"],
    )
    step = values["initial_step_rad"]
    converged = False
    iterations = 0

    for iterations in range(1, max_iterations + 1):
        gradient = current["gradient"]
        projected_gradient = (
            np.clip(angles + gradient, bounds[:, 0], bounds[:, 1]) - angles
        )
        norm = float(np.linalg.norm(projected_gradient))
        if norm <= values["gradient_tolerance"]:
            converged = True
            break
        direction = projected_gradient / norm
        accepted = False
        trial_step = step
        for _ in range(30):
            candidate_angles = np.clip(
                angles + trial_step * direction, bounds[:, 0], bounds[:, 1]
            )
            delta = candidate_angles - angles
            if float(np.linalg.norm(delta)) <= 1e-14:
                trial_step *= 0.5
                continue
            candidate = _evaluate(
                candidate_angles, remanence, forms,
                values["maximum_torque_ripple"],
                values["maximum_radial_force_n"], torque_scale,
                values["ripple_penalty"], values["force_penalty"],
            )
            armijo_target = current["objective"] + 1e-4 * float(
                np.dot(gradient, delta)
            )
            if candidate["objective"] >= armijo_target:
                angles = candidate_angles
                current = candidate
                step = min(trial_step * 1.25, values["initial_step_rad"])
                accepted = True
                break
            trial_step *= 0.5
        if not accepted:
            converged = norm <= 10.0 * values["gradient_tolerance"]
            break

    final = _evaluate(
        angles, remanence, forms, values["maximum_torque_ripple"],
        values["maximum_radial_force_n"], torque_scale, values["ripple_penalty"],
        values["force_penalty"],
    )
    return {
        "angles_rad": angles,
        "angles_deg": np.degrees(angles),
        "mean_torque_Nm": final["mean_torque_Nm"],
        "torque_by_position_Nm": final["torque_by_position_Nm"],
        "torque_ripple_coefficient": final["torque_ripple_coefficient"],
        "force_by_position_N": final["force_by_position_N"],
        "maximum_radial_force_N": final["maximum_radial_force_N"],
        "feasible": final["feasible"],
        "converged": converged,
        "iterations": iterations,
        "penalized_objective": final["objective"],
        "algorithm": "projected_analytic_gradient_ascent_with_backtracking",
        "global_optimality_claim": False,
        "model_scope": "fixed-linear-permeability-quadratic-response-forms",
    }
