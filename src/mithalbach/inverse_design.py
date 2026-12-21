"""Target-field inverse design for the existing fixed-magnetization Halbach model."""
from __future__ import annotations

import json
import hashlib

import numpy as np

from .halbach import generate_ring
from .multimagnet import field as multi_magnet_field


def _canonical_sha256(value):
    encoded = json.dumps(
        value, ensure_ascii=True, allow_nan=False,
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_target_field_payload(payload):
    """Validate a bounded target-vector field inverse-design request."""
    if not isinstance(payload, dict):
        raise ValueError("Target-field payload must be a JSON object")
    required = {
        "ring_specs",
        "points_m",
        "target_B_T",
        "initial_angles_rad",
        "method",
        "seed",
    }
    if set(payload) != required:
        raise ValueError(
            "Target-field payload requires ring_specs, points_m, target_B_T, "
            "initial_angles_rad, method and seed"
        )
    ring_specs = payload["ring_specs"]
    if not isinstance(ring_specs, list) or not ring_specs:
        raise ValueError("ring_specs must be a non-empty list")

    points = np.asarray(payload["points_m"], dtype=float)
    target = np.asarray(payload["target_B_T"], dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError("points_m must be a non-empty finite (N,3) array")
    if target.shape != (len(points), 3):
        raise ValueError("target_B_T must have shape (N,3)")
    if not np.all(np.isfinite(points)) or not np.all(np.isfinite(target)):
        raise ValueError("points_m and target_B_T must contain finite numbers")
    if len(points) > 256:
        raise ValueError("Inverse design supports at most 256 target points")

    angles = np.asarray(payload["initial_angles_rad"], dtype=float)
    if angles.ndim != 1 or len(angles) == 0 or not np.all(np.isfinite(angles)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")

    method = payload["method"]
    if method not in {"coordinate_search", "differential_evolution"}:
        raise ValueError("method must be coordinate_search or differential_evolution")
    if isinstance(payload["seed"], bool) or not isinstance(payload["seed"], int):
        raise ValueError("seed must be an integer")

    return {
        "ring_specs": ring_specs,
        "points_m": points,
        "target_B_T": target,
        "initial_angles_rad": angles,
        "method": method,
        "seed": payload["seed"],
    }


def generate_magnets(ring_specs, angles):
    """Generate 16 or general ring magnets while preserving ring-local angle signs."""
    magnets = []
    offset = 0
    for specification in ring_specs:
        count = specification["count"]
        angles_slice = angles[offset:offset + count]
        if len(angles_slice) != count:
            raise ValueError("Initial angle count does not match ring magnet counts")
        rings = generate_ring(
            magnetization_angles_rad=angles_slice,
            **specification,
        )
        magnets.extend(rings)
        offset += count
    if offset != len(angles):
        raise ValueError("Initial angle vector contains extra values")
    return magnets


def target_field_objective(ring_specs, angles, points, target_B_T,
                           solver="analytic", order=16):
    """Return reproducible vector-target metrics for one angle candidate."""
    angles = np.asarray(angles, dtype=float)
    points = np.asarray(points, dtype=float)
    target = np.asarray(target_B_T, dtype=float)
    magnets = generate_magnets(ring_specs, angles)
    predicted = multi_magnet_field(points, magnets, solver=solver)
    residual = predicted - target
    vector_rmse = float(np.sqrt(np.mean(np.sum(residual * residual, axis=1))))
    per_point = np.linalg.norm(residual, axis=1)
    target_magnitude = np.linalg.norm(target, axis=1)
    relative_mask = target_magnitude > 1e-12
    relative_errors = (
        per_point[relative_mask] / target_magnitude[relative_mask]
        if np.any(relative_mask)
        else None
    )
    return {
        "vector_rmse_T": vector_rmse,
        "mean_relative_vector_error": (
            float(np.mean(relative_errors))
            if relative_errors is not None
            else None
        ),
        "max_relative_vector_error": (
            float(np.max(relative_errors))
            if relative_errors is not None
            else None
        ),
        "mean_magnitude_error_T": float(np.mean(np.abs(
            np.linalg.norm(predicted, axis=1) - target_magnitude
        ))),
        "n_points": int(len(points)),
        "predicted_B_T": predicted.tolist(),
        "residual_B_T": residual.tolist(),
    }


def solve_target_field(payload):
    """Solve a bounded vector target field with coordinate or differential evolution."""
    request = validate_target_field_payload(payload)
    ring_specs = request["ring_specs"]
    initial = request["initial_angles_rad"]
    points = request["points_m"]
    target = request["target_B_T"]

    dimensions = len(initial)
    if request["method"] == "coordinate_search":
        angles = initial.copy()
        wrap = lambda value: (np.asarray(value) + np.pi) % (2.0 * np.pi) - np.pi
        step = 0.2
        minimum = 0.2
        evaluations = 0
        trace = []
        while step >= minimum:
            before = target_field_objective(
                ring_specs, angles, points, target,
            )
            improved = False
            for index in range(dimensions):
                best_angles = angles
                best_rmse = before["vector_rmse_T"]
                for direction in (-1.0, 1.0):
                    candidate = angles.copy()
                    candidate[index] = wrap(candidate[index] + direction * step)
                    candidate_result = target_field_objective(
                        ring_specs, candidate, points, target,
                    )
                    evaluations += 1
                    if candidate_result["vector_rmse_T"] < best_rmse - 1e-12:
                        best_rmse = candidate_result["vector_rmse_T"]
                        best_angles = candidate
                if best_angles is not angles:
                    angles = best_angles
                    improved = True
            after = target_field_objective(
                ring_specs, angles, points, target,
            )
            trace.append({
                "step_rad": float(step),
                "vector_rmse_T": after["vector_rmse_T"],
                "improved": improved,
            })
            if not improved:
                step *= 0.5
        angles = wrap(angles)
        result_metrics = target_field_objective(
            ring_specs, angles, points, target,
        )
        method = "deterministic_coordinate_search"
    else:
        rng = np.random.default_rng(request["seed"])
        population_size = min(32, max(8, 3 * dimensions))
        generations = 6
        wrap = lambda value: (np.asarray(value) + np.pi) % (2 * np.pi) - np.pi
        population = rng.uniform(-np.pi, np.pi, size=(population_size, dimensions))
        population[0] = wrap(initial)
        scores = np.array([
            target_field_objective(ring_specs, candidate, points, target)["vector_rmse_T"]
            for candidate in population
        ])
        evaluations = population_size
        trace = []
        for generation in range(generations):
            for index in range(population_size):
                choices = np.delete(np.arange(population_size), index)
                a, b, c = rng.choice(choices, size=3, replace=False)
                mutant = wrap(
                    population[a]
                    + 0.8 * (population[b] - population[c])
                )
                trial = population[index].copy()
                mask = rng.random(dimensions) < 0.9
                mask[int(rng.integers(0, dimensions))] = True
                trial[mask] = mutant[mask]
                trial = wrap(trial)
                trial_rmse = target_field_objective(
                    ring_specs, trial, points, target,
                )["vector_rmse_T"]
                evaluations += 1
                if trial_rmse < scores[index]:
                    population[index] = trial
                    scores[index] = trial_rmse
            trace.append({
                "generation": generation,
                "best_vector_rmse_T": float(np.min(scores)),
            })
        best = population[int(np.argmin(scores))]
        angles = wrap(best)
        result_metrics = target_field_objective(
            ring_specs, angles, points, target,
        )
        method = "seeded_differential_evolution_rand_1_bin"

    normalized_payload = {
        "ring_specs": ring_specs,
        "points_m": points.tolist(),
        "target_B_T": target.tolist(),
        "initial_angles_rad": initial.tolist(),
        "method": request["method"],
        "seed": request["seed"],
    }
    return {
        "evidence_status": "SIMULATED_TARGET_FIELD_INVERSE_DESIGN",
        "method": method,
        "seed": request["seed"],
        "coordinate_frame": "global_cartesian",
        "angle_reference": "magnetization_angle_from_radial_toward_tangential",
        "angle_units": "rad",
        "solver": "analytic",
        "objective": "minimum mean squared vector residual",
        "objective_metrics": result_metrics,
        "best_angles_rad": angles.tolist(),
        "evaluations": evaluations,
        "trace": trace,
        "input_sha256": _canonical_sha256(normalized_payload),
        "warning": (
            "Numerical simulation only. Existing fixed-magnetization, uniform-M "
            "prism model; no calibration, measurement, mutual demagnetization or "
            "experimental validation is implied."
        ),
    }
