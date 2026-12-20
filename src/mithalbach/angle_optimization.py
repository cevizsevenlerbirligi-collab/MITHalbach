"""Deterministic periodic-angle optimization for target-field matching."""
from __future__ import annotations

import math

import numpy as np

from .angle_objective import field_match_objective_and_gradient
from .multimagnet import validate_system


def _finite_positive(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite and positive")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be finite and positive") from exc
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be finite and positive")
    return result


def _integer_positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def _wrap_angle(angle):
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def _magnets_with_angle_offsets(normalized_magnets, offsets):
    updated = []
    for magnet in normalized_magnets:
        magnet_id = magnet["magnet_id"]
        rotation = magnet["rotation_global_from_local"]
        local_m = rotation.T @ magnet["magnetization_global_Am"]
        transverse = float(np.linalg.norm(local_m[:2]))
        if transverse <= np.finfo(float).tiny:
            raise ValueError(
                f"Magnet {magnet_id} has no transverse magnetization; "
                "its in-plane angle cannot be optimized"
            )
        angle = math.atan2(float(local_m[1]), float(local_m[0]))
        angle = _wrap_angle(angle + float(offsets[magnet_id]))
        updated_local = np.asarray([
            transverse * math.cos(angle),
            transverse * math.sin(angle),
            local_m[2],
        ])
        updated_global = rotation @ updated_local
        updated.append({
            "magnet_id": magnet_id,
            "center_m": magnet["center_m"].tolist(),
            "dimensions_m": magnet["dimensions_m"].tolist(),
            "magnetization_global_Am": updated_global.tolist(),
            "rotation_global_from_local": rotation.tolist(),
        })
    return updated


def optimize_field_match_angles(
    points_global_m,
    magnets,
    target_field_T,
    *,
    weights=None,
    solver="analytic",
    order=16,
    angle_regularization_T2_per_rad2=0.0,
    reference_angles_rad=None,
    max_iterations=200,
    gradient_tolerance_T2_per_rad=1e-12,
    initial_step_rad=0.25,
    armijo_c1=1e-4,
    backtracking_factor=0.5,
    minimum_step_rad=1e-10,
    max_backtracking=40,
) -> dict[str, object]:
    """Minimize target-field mismatch with deterministic Armijo backtracking.

    This is a single-start, unconstrained periodic-angle optimizer. Each step
    uses a unit-length steepest-descent direction in angle space; the Armijo
    line search chooses the step length in radians. It preserves each magnet's
    transverse magnetization magnitude, local axial component, geometry and
    local coordinate frame.

    It is not a torque optimizer. Its guarantee is only monotone decrease of
    the supplied field-matching objective for accepted steps, up to floating
    point evaluation. It does not guarantee a global minimum.
    """
    iteration_limit = _integer_positive(max_iterations, "max_iterations")
    backtracking_limit = _integer_positive(max_backtracking, "max_backtracking")
    gradient_tolerance = _finite_positive(
        gradient_tolerance_T2_per_rad, "gradient_tolerance_T2_per_rad"
    )
    initial_step = _finite_positive(initial_step_rad, "initial_step_rad")
    minimum_step = _finite_positive(minimum_step_rad, "minimum_step_rad")
    if minimum_step > initial_step:
        raise ValueError("minimum_step_rad cannot exceed initial_step_rad")
    try:
        armijo = float(armijo_c1)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("armijo_c1 must lie strictly between zero and one") from exc
    if isinstance(armijo_c1, bool) or not math.isfinite(armijo) or not 0.0 < armijo < 1.0:
        raise ValueError("armijo_c1 must lie strictly between zero and one")
    try:
        shrink = float(backtracking_factor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("backtracking_factor must lie strictly between zero and one") from exc
    if (
        isinstance(backtracking_factor, bool)
        or not math.isfinite(shrink)
        or not 0.0 < shrink < 1.0
    ):
        raise ValueError("backtracking_factor must lie strictly between zero and one")

    normalized = validate_system(magnets)
    magnet_ids = [item["magnet_id"] for item in normalized]
    offsets = {magnet_id: 0.0 for magnet_id in magnet_ids}

    def evaluate(candidate_offsets):
        candidate_magnets = _magnets_with_angle_offsets(normalized, candidate_offsets)
        result = field_match_objective_and_gradient(
            points_global_m,
            candidate_magnets,
            target_field_T,
            weights=weights,
            solver=solver,
            order=order,
            angle_regularization_T2_per_rad2=angle_regularization_T2_per_rad2,
            reference_angles_rad=reference_angles_rad,
        )
        gradient = np.asarray(
            [result["gradient_T2_per_rad"][magnet_id] for magnet_id in magnet_ids],
            dtype=float,
        )
        return candidate_magnets, result, gradient

    current_magnets, current, gradient = evaluate(offsets)
    initial_objective = float(current["objective_T2"])
    accepted_steps = []
    objective_history = [initial_objective]
    stop_reason = "maximum_iterations"
    converged = False
    iterations = 0

    for iteration in range(iteration_limit):
        gradient_norm = float(np.linalg.norm(gradient))
        if not math.isfinite(gradient_norm):
            stop_reason = "nonfinite_gradient"
            break
        if gradient_norm <= gradient_tolerance:
            stop_reason = "gradient_tolerance"
            converged = True
            break

        direction = -gradient / gradient_norm
        step = initial_step
        accepted = False
        for _ in range(backtracking_limit):
            if step < minimum_step:
                break
            trial_offsets = {
                magnet_id: offsets[magnet_id] + step * float(direction[index])
                for index, magnet_id in enumerate(magnet_ids)
            }
            trial_magnets, trial, trial_gradient = evaluate(trial_offsets)
            required_decrease = armijo * step * gradient_norm
            if (
                math.isfinite(float(trial["objective_T2"]))
                and float(trial["objective_T2"])
                <= float(current["objective_T2"]) - required_decrease
            ):
                offsets = {
                    magnet_id: _wrap_angle(trial_offsets[magnet_id])
                    for magnet_id in magnet_ids
                }
                current_magnets = trial_magnets
                current = trial
                gradient = trial_gradient
                accepted_steps.append(step)
                objective_history.append(float(current["objective_T2"]))
                accepted = True
                iterations = iteration + 1
                break
            step *= shrink

        if not accepted:
            stop_reason = "line_search_failed"
            break

    final_gradient_norm = float(np.linalg.norm(gradient))
    if not converged and final_gradient_norm <= gradient_tolerance:
        converged = True
        stop_reason = "gradient_tolerance"

    return {
        "optimized_magnets": current_magnets,
        "angle_offsets_rad": dict(offsets),
        "initial_objective_T2": initial_objective,
        "final_objective_T2": float(current["objective_T2"]),
        "objective_reduction_fraction": (
            (initial_objective - float(current["objective_T2"])) / initial_objective
            if initial_objective > 0.0 else 0.0
        ),
        "final_gradient_norm_T2_per_rad": final_gradient_norm,
        "iterations": iterations,
        "accepted_step_lengths_rad": accepted_steps,
        "objective_history_T2": objective_history,
        "converged": converged,
        "stop_reason": stop_reason,
        "optimizer": "unit_steepest_descent_with_armijo_backtracking",
        "global_optimum_guaranteed": False,
        "objective_kind": "weighted_vector_field_mismatch_not_torque_or_efficiency",
    }
