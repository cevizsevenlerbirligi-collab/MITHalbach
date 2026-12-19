"""Deterministic angle search, Pareto filtering and tolerance robustness."""
from __future__ import annotations

import numpy as np

from .halbach import generate_ring, evaluate_regions
from .multimagnet import validate_system


def _build_system(ring_specs, angles):
    total = sum(int(spec["count"]) for spec in ring_specs)
    values = np.asarray(angles, dtype=float)
    if values.shape != (total,) or not np.all(np.isfinite(values)):
        raise ValueError(f"angles_rad must be a finite vector of length {total}")
    magnets = []
    offset = 0
    for spec in ring_specs:
        count = int(spec["count"])
        item = dict(spec)
        item["magnetization_angles_rad"] = values[offset:offset + count]
        item["pattern"] = "custom"
        # Initial angles already include the configured pattern phase. The optimizer
        # varies these absolute local angles, so do not apply the phase a second time.
        item["magnetization_pattern_phase_rad"] = 0.0
        magnets.extend(generate_ring(**item))
        offset += count
    return validate_system(magnets)


def _score(metrics, weights):
    eta = metrics["integrated_focus_ratio_eta"]
    if eta is None or eta <= 0:
        return None
    homogeneity = metrics["target_relative_magnitude_inhomogeneity_Hrel"]
    direction = metrics["target_mean_direction_deviation_deg"]
    direction_term = 0.0 if direction is None else direction / 180.0
    return float(
        weights["focus"] * np.log(eta)
        - weights["homogeneity"] * homogeneity
        - weights["direction"] * direction_term
    )


def _evaluate(ring_specs, angles, target_region, leakage_region,
              solver, order, target_resolution, leakage_resolution):
    magnets = _build_system(ring_specs, angles)
    result = evaluate_regions(
        magnets, target_region, leakage_region, solver=solver, order=order,
        target_resolution=target_resolution,
        leakage_resolution=leakage_resolution,
    )
    return result["metrics"]


def pareto_front(candidates, tolerance=1e-12):
    """Return indices not dominated when maximizing eta and minimizing Hrel/direction."""
    if not isinstance(candidates, (list, tuple)) or len(candidates) == 0:
        raise ValueError("candidates must be a non-empty list")
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and non-negative")
    values = []
    for item in candidates:
        eta = item.get("integrated_focus_ratio_eta")
        homogeneity = item.get("target_relative_magnitude_inhomogeneity_Hrel")
        direction = item.get("target_mean_direction_deviation_deg")
        if eta is None or homogeneity is None or direction is None:
            raise ValueError("Every candidate must contain eta, Hrel and direction deviation")
        vector = np.asarray([float(eta), -float(homogeneity), -float(direction)], dtype=float)
        if not np.all(np.isfinite(vector)):
            raise ValueError("Pareto metrics must be finite")
        values.append(vector)
    values = np.asarray(values)
    front = []
    for i, candidate in enumerate(values):
        dominated = False
        for j, other in enumerate(values):
            if i == j:
                continue
            no_worse = np.all(other >= candidate - tolerance)
            strictly_better = np.any(other > candidate + tolerance)
            if no_worse and strictly_better:
                dominated = True
                break
        if not dominated:
            front.append(i)
    return front


def optimize_angles(ring_specs, initial_angles_rad, target_region, leakage_region,
                    objective_weights, solver="analytic", order=16,
                    target_resolution=(4, 16, 4),
                    leakage_resolution=(4, 16, 4),
                    initial_step_rad=0.2, minimum_step_rad=0.0125,
                    max_sweeps=6):
    """Coordinate-search angle vectors using an explicitly weighted objective.

    This deterministic derivative-free search is a baseline optimizer, not a
    proof of global optimality.
    """
    weights = {
        "focus": float(objective_weights.get("focus", 0.0)),
        "homogeneity": float(objective_weights.get("homogeneity", 0.0)),
        "direction": float(objective_weights.get("direction", 0.0)),
    }
    if any(not np.isfinite(value) or value < 0 for value in weights.values()):
        raise ValueError("Objective weights must be finite and non-negative")
    if sum(weights.values()) <= 0:
        raise ValueError("At least one objective weight must be positive")
    if not isinstance(max_sweeps, int) or max_sweeps < 1:
        raise ValueError("max_sweeps must be an integer >= 1")
    step = float(initial_step_rad)
    minimum_step = float(minimum_step_rad)
    if not np.isfinite(step) or not np.isfinite(minimum_step) or step <= 0 or minimum_step <= 0 or minimum_step > step:
        raise ValueError("Require 0 < minimum_step_rad <= initial_step_rad")

    angles = np.asarray(initial_angles_rad, dtype=float).copy()
    if angles.ndim != 1 or len(angles) == 0 or not np.all(np.isfinite(angles)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")
    metrics = _evaluate(
        ring_specs, angles, target_region, leakage_region, solver, order,
        target_resolution, leakage_resolution,
    )
    score = _score(metrics, weights)
    if score is None:
        raise ValueError("Initial geometry has no finite focus-ratio objective")
    evaluations = 1
    rejected = 0
    trace = [{
        "sweep": 0, "step_rad": step, "score": score,
        "eta": metrics["integrated_focus_ratio_eta"],
        "Hrel": metrics["target_relative_magnitude_inhomogeneity_Hrel"],
        "direction_deviation_deg": metrics["target_mean_direction_deviation_deg"],
    }]

    sweep = 0
    while sweep < max_sweeps and step >= minimum_step:
        improved_in_sweep = False
        for index in range(len(angles)):
            best_local_score = score
            best_local_angles = angles
            best_local_metrics = metrics
            for direction in (-1.0, 1.0):
                candidate = angles.copy()
                candidate[index] += direction * step
                try:
                    candidate_metrics = _evaluate(
                        ring_specs, candidate, target_region, leakage_region,
                        solver, order, target_resolution, leakage_resolution,
                    )
                    candidate_score = _score(candidate_metrics, weights)
                    evaluations += 1
                except ValueError:
                    rejected += 1
                    continue
                if candidate_score is not None and candidate_score > best_local_score + 1e-14:
                    best_local_score = candidate_score
                    best_local_angles = candidate
                    best_local_metrics = candidate_metrics
            if best_local_score > score + 1e-14:
                angles = best_local_angles
                score = best_local_score
                metrics = best_local_metrics
                improved_in_sweep = True
        sweep += 1
        if not improved_in_sweep:
            step *= 0.5
        trace.append({
            "sweep": sweep, "step_rad": step, "score": score,
            "eta": metrics["integrated_focus_ratio_eta"],
            "Hrel": metrics["target_relative_magnitude_inhomogeneity_Hrel"],
            "direction_deviation_deg": metrics["target_mean_direction_deviation_deg"],
        })

    return {
        "evidence_status": "SIMULATED_ANGLE_OPTIMIZATION",
        "method": "deterministic_coordinate_search",
        "best_angles_rad": angles.tolist(),
        "best_magnetization_angles_from_radial_rad": angles.tolist(),
        "objective_weights": weights,
        "best_score": score,
        "best_metrics": metrics,
        "trace": trace,
        "evaluations": evaluations,
        "rejected_candidates": rejected,
        "warning": "Local derivative-free search; no global-optimum guarantee. Results depend on regions, weights, resolution and model assumptions.",
    }


def robustness_analysis(ring_specs, angles_rad, target_region, leakage_region,
                        sample_count=100, seed=2026, angle_sigma_rad=0.0,
                        position_sigma_m=0.0, position_covariance_m2=None,
                        dimension_relative_sigma=0.0,
                        magnetization_relative_sigma=0.0, orientation_sigma_rad=0.0,
                        joint_tolerance_covariance=None, solver="analytic",
                        order=16, target_resolution=(4, 16, 4),
                        leakage_resolution=(4, 16, 4)):
    """Monte Carlo tolerance study with deterministic seed and failure accounting."""
    if not isinstance(sample_count, int) or sample_count < 1:
        raise ValueError("sample_count must be an integer >= 1")
    sigmas = {
        "angle_sigma_rad": float(angle_sigma_rad),
        "position_sigma_m": float(position_sigma_m),
        "dimension_relative_sigma": float(dimension_relative_sigma),
        "magnetization_relative_sigma": float(magnetization_relative_sigma),
        "orientation_sigma_rad": float(orientation_sigma_rad),
    }
    if any(not np.isfinite(value) or value < 0 for value in sigmas.values()):
        raise ValueError("All tolerance standard deviations must be finite and non-negative")
    position_covariance = None
    if position_covariance_m2 is not None:
        position_covariance = np.asarray(position_covariance_m2, dtype=float)
        if position_covariance.shape != (3, 3) or not np.all(np.isfinite(position_covariance)):
            raise ValueError("position_covariance_m2 must be a finite 3x3 matrix")
        scale = max(float(np.linalg.norm(position_covariance, ord=2)), np.finfo(float).tiny)
        tolerance = 1e-10 * scale
        if not np.allclose(position_covariance, position_covariance.T, rtol=1e-10, atol=tolerance):
            raise ValueError("position_covariance_m2 must be symmetric")
        position_covariance = 0.5 * (position_covariance + position_covariance.T)
        if float(np.min(np.linalg.eigvalsh(position_covariance))) < -tolerance:
            raise ValueError("position_covariance_m2 must be positive semidefinite")
        if position_sigma_m != 0:
            raise ValueError("Use position_sigma_m or position_covariance_m2, not both")
    rng = np.random.default_rng(seed)
    base = _build_system(ring_specs, angles_rad)
    joint_covariance = None
    if joint_tolerance_covariance is not None:
        if any(value != 0.0 for value in sigmas.values()) or position_covariance is not None:
            raise ValueError("joint_tolerance_covariance cannot be combined with scalar or position covariance tolerances")
        dimension = 11 * len(base)
        joint_covariance = np.asarray(joint_tolerance_covariance, dtype=float)
        if joint_covariance.shape != (dimension, dimension) or not np.all(np.isfinite(joint_covariance)):
            raise ValueError(f"joint_tolerance_covariance must be a finite {dimension}x{dimension} matrix")
        covariance_scale = max(float(np.linalg.norm(joint_covariance, ord=2)), np.finfo(float).tiny)
        covariance_tolerance = 1e-10 * covariance_scale
        if not np.allclose(joint_covariance, joint_covariance.T, rtol=1e-10, atol=covariance_tolerance):
            raise ValueError("joint_tolerance_covariance must be symmetric")
        joint_covariance = 0.5 * (joint_covariance + joint_covariance.T)
        if float(np.min(np.linalg.eigvalsh(joint_covariance))) < -covariance_tolerance:
            raise ValueError("joint_tolerance_covariance must be positive semidefinite")
    values = {
        "integrated_focus_ratio_eta": [],
        "target_mean_magnitude_T": [],
        "leakage_mean_magnitude_T": [],
        "target_relative_magnitude_inhomogeneity_Hrel": [],
        "target_mean_direction_deviation_deg": [],
    }
    invalid = 0
    for _ in range(sample_count):
        joint_draw = None if joint_covariance is None else rng.multivariate_normal(
            np.zeros(joint_covariance.shape[0]), joint_covariance, check_valid="raise"
        )
        perturbed = []
        for magnet_index, magnet in enumerate(base):
            item = {
                key: (value.tolist() if isinstance(value, np.ndarray) else value)
                for key, value in magnet.items()
            }
            center = np.asarray(item["center_m"], dtype=float)
            dimensions = np.asarray(item["dimensions_m"], dtype=float)
            magnetization = np.asarray(item["magnetization_global_Am"], dtype=float)
            if joint_draw is not None:
                tolerance_vector = joint_draw[11 * magnet_index:11 * (magnet_index + 1)]
                center += tolerance_vector[0:3]
                dimensions *= 1.0 + tolerance_vector[3:6]
                orientation_vector = tolerance_vector[6:9]
                angle_error = float(tolerance_vector[9])
                magnitude_factor = 1.0 + float(tolerance_vector[10])
            else:
                if position_covariance is None:
                    center += rng.normal(0.0, sigmas["position_sigma_m"], size=3)
                else:
                    center += rng.multivariate_normal(
                        np.zeros(3), position_covariance, check_valid="raise"
                    )
                dimensions *= 1.0 + rng.normal(0.0, sigmas["dimension_relative_sigma"], size=3)
                orientation_vector = rng.normal(0.0, sigmas["orientation_sigma_rad"], size=3)
                angle_error = rng.normal(0.0, sigmas["angle_sigma_rad"])
                magnitude_factor = 1.0 + rng.normal(0.0, sigmas["magnetization_relative_sigma"])
            orientation_angle = float(np.linalg.norm(orientation_vector))
            if orientation_angle > 0.0:
                axis = orientation_vector / orientation_angle
                skew = np.array([
                    [0.0, -axis[2], axis[1]],
                    [axis[2], 0.0, -axis[0]],
                    [-axis[1], axis[0], 0.0],
                ])
                rotation_delta = (
                    np.eye(3) + np.sin(orientation_angle) * skew
                    + (1.0 - np.cos(orientation_angle)) * (skew @ skew)
                )
            else:
                rotation_delta = np.eye(3)
            item_rotation = rotation_delta @ np.asarray(
                item["rotation_global_from_local"], dtype=float
            )
            magnetization = rotation_delta @ magnetization
            c, s = np.cos(angle_error), np.sin(angle_error)
            rotation_z = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
            magnetization = rotation_z @ magnetization
            magnetization *= magnitude_factor
            if np.any(dimensions <= 0) or magnitude_factor <= 0:
                invalid += 1
                perturbed = []
                break
            item["center_m"] = center.tolist()
            item["dimensions_m"] = dimensions.tolist()
            item["magnetization_global_Am"] = magnetization.tolist()
            item["rotation_global_from_local"] = item_rotation.tolist()
            perturbed.append(item)
        if not perturbed:
            continue
        try:
            validate_system(perturbed)
            result = evaluate_regions(
                perturbed, target_region, leakage_region, solver=solver, order=order,
                target_resolution=target_resolution,
                leakage_resolution=leakage_resolution,
            )["metrics"]
        except ValueError:
            invalid += 1
            continue
        for key in values:
            value = result[key]
            if value is not None and np.isfinite(value):
                values[key].append(float(value))

    summaries = {}
    for key, samples in values.items():
        if samples:
            array = np.asarray(samples)
            summaries[key] = {
                "mean": float(np.mean(array)),
                "std": float(np.std(array, ddof=1)) if len(array) > 1 else 0.0,
                "p05": float(np.percentile(array, 5)),
                "p50": float(np.percentile(array, 50)),
                "p95": float(np.percentile(array, 95)),
                "n_valid": int(len(array)),
            }
        else:
            summaries[key] = None
    valid_count = sample_count - invalid
    return {
        "evidence_status": "MONTE_CARLO_TOLERANCE_SIMULATION",
        "seed": int(seed),
        "requested_samples": sample_count,
        "valid_samples": valid_count,
        "invalid_samples": invalid,
        "tolerance_standard_deviations": sigmas,
        "position_covariance_m2": None if position_covariance is None else position_covariance.tolist(),
        "joint_tolerance_covariance_dimension": None if joint_covariance is None else int(joint_covariance.shape[0]),
        "metric_distributions": summaries,
        "warning": (
            "Synthetic tolerance propagation only. The supplied covariance describes assumed Gaussian "
            "tolerances, not measured manufacturing distributions. Mutual demagnetization, nonlinear "
            "material response and unmodeled fixture effects are not included."
        ),
    }


def multi_start_optimize(ring_specs, initial_angles_rad, target_region, leakage_region,
                         objective_weights, n_starts=5, seed=2026,
                         initial_perturbation_sigma_rad=0.35, **optimizer_options):
    """Run deterministic coordinate search from multiple seeded initial angle vectors."""
    if not isinstance(n_starts, int) or n_starts < 1:
        raise ValueError("n_starts must be an integer >= 1")
    perturbation = float(initial_perturbation_sigma_rad)
    if not np.isfinite(perturbation) or perturbation < 0:
        raise ValueError("initial_perturbation_sigma_rad must be finite and non-negative")
    initial = np.asarray(initial_angles_rad, dtype=float)
    if initial.ndim != 1 or len(initial) == 0 or not np.all(np.isfinite(initial)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")
    rng = np.random.default_rng(seed)
    starts = [initial.copy()]
    for _ in range(n_starts - 1):
        candidate = initial + rng.normal(0.0, perturbation, size=len(initial))
        starts.append((candidate + np.pi) % (2.0 * np.pi) - np.pi)

    results = []
    failures = []
    for index, start in enumerate(starts):
        try:
            result = optimize_angles(
                ring_specs, start, target_region, leakage_region,
                objective_weights, **optimizer_options,
            )
            results.append((index, result))
        except ValueError as exc:
            failures.append({"start_index": index, "reason": str(exc)})
    if not results:
        raise ValueError("All multi-start optimization attempts failed")
    best_index, best = max(results, key=lambda item: item[1]["best_score"])
    return {
        **best,
        "method": "seeded_multi_start_coordinate_search",
        "seed": int(seed),
        "requested_starts": n_starts,
        "successful_starts": len(results),
        "failed_starts": failures,
        "best_start_index": best_index,
        "start_summaries": [
            {
                "start_index": index,
                "best_score": result["best_score"],
                "best_angles_rad": result["best_angles_rad"],
                "best_magnetization_angles_from_radial_rad": result["best_angles_rad"],
                "evaluations": result["evaluations"],
            }
            for index, result in results
        ],
        "warning": (
            "Seeded multi-start local search reduces dependence on one initial point but "
            "does not guarantee a global optimum. Search settings and objective weights remain decisive."
        ),
    }


def _robust_score(distributions, weights):
    """Score lower-tail focus and upper-tail penalties from tolerance samples."""
    eta = distributions.get("integrated_focus_ratio_eta")
    homogeneity = distributions.get("target_relative_magnitude_inhomogeneity_Hrel")
    direction = distributions.get("target_mean_direction_deviation_deg")
    if eta is None or homogeneity is None:
        return None
    eta_p05 = float(eta["p05"])
    hrel_p95 = float(homogeneity["p95"])
    direction_p95 = 0.0 if direction is None else float(direction["p95"])
    if not np.all(np.isfinite([eta_p05, hrel_p95, direction_p95])) or eta_p05 <= 0:
        return None
    return float(
        weights["focus"] * np.log(eta_p05)
        - weights["homogeneity"] * hrel_p95
        - weights["direction"] * direction_p95 / 180.0
    )


def optimize_robust_angles(ring_specs, initial_angles_rad, target_region,
                           leakage_region, objective_weights,
                           robustness_options, minimum_valid_fraction=0.95,
                           initial_step_rad=0.2, minimum_step_rad=0.0125,
                           max_sweeps=6, solver="analytic", order=16,
                           target_resolution=(4, 16, 4),
                           leakage_resolution=(4, 16, 4)):
    """Optimize a seeded Monte Carlo lower-tail objective, not nominal performance.

    The same seed and sample count are reused for every candidate (common random
    numbers), reducing comparison noise. This remains a finite-sample simulation,
    not a guarantee of global or physical optimality.
    """
    weights = {
        "focus": float(objective_weights.get("focus", 0.0)),
        "homogeneity": float(objective_weights.get("homogeneity", 0.0)),
        "direction": float(objective_weights.get("direction", 0.0)),
    }
    if any(not np.isfinite(value) or value < 0 for value in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("Objective weights must be finite, non-negative and not all zero")
    if not isinstance(robustness_options, dict):
        raise ValueError("robustness_options must be a dictionary")
    options = dict(robustness_options)
    sample_count = options.pop("sample_count", 100)
    seed = options.pop("seed", 2026)
    robust_target_resolution = tuple(options.pop("target_resolution", target_resolution))
    robust_leakage_resolution = tuple(options.pop("leakage_resolution", leakage_resolution))
    robust_solver = options.pop("solver", solver)
    robust_order = options.pop("order", order)
    if not isinstance(sample_count, int) or sample_count < 20:
        raise ValueError("Robust optimization requires sample_count >= 20")
    if not isinstance(seed, int):
        raise ValueError("Robustness seed must be an integer")
    if not np.isfinite(minimum_valid_fraction) or not 0 < minimum_valid_fraction <= 1:
        raise ValueError("minimum_valid_fraction must be in (0, 1]")
    step, minimum_step = float(initial_step_rad), float(minimum_step_rad)
    if not np.isfinite(step) or not np.isfinite(minimum_step) or step <= 0 or minimum_step <= 0 or minimum_step > step:
        raise ValueError("Require 0 < minimum_step_rad <= initial_step_rad")
    if not isinstance(max_sweeps, int) or max_sweeps < 1:
        raise ValueError("max_sweeps must be an integer >= 1")
    angles = np.asarray(initial_angles_rad, dtype=float).copy()
    if angles.ndim != 1 or len(angles) == 0 or not np.all(np.isfinite(angles)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")

    evaluations = 0
    rejected = 0

    def assess(candidate):
        nonlocal evaluations, rejected
        try:
            result = robustness_analysis(
                ring_specs, candidate, target_region, leakage_region,
                sample_count=sample_count, seed=seed, solver=robust_solver, order=robust_order,
                target_resolution=robust_target_resolution,
                leakage_resolution=robust_leakage_resolution, **options,
            )
            evaluations += 1
            valid_fraction = result["valid_samples"] / sample_count
            distributions = result["metric_distributions"]
            required_metrics = ["integrated_focus_ratio_eta", "target_relative_magnitude_inhomogeneity_Hrel"]
            if weights["direction"] > 0:
                required_metrics.append("target_mean_direction_deviation_deg")
            metric_coverage = [
                0.0 if distributions.get(key) is None
                else distributions[key]["n_valid"] / sample_count
                for key in required_metrics
            ]
            if valid_fraction < minimum_valid_fraction or any(
                coverage < minimum_valid_fraction for coverage in metric_coverage
            ):
                rejected += 1
                return None, None
            score = _robust_score(distributions, weights)
            if score is None:
                rejected += 1
                return None, None
            return score, result
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            rejected += 1
            return None, None

    score, robustness = assess(angles)
    if score is None:
        raise ValueError("Initial geometry failed robust objective or valid-sample threshold")
    trace = [{
        "sweep": 0, "step_rad": step, "robust_score": score,
        "eta_p05": robustness["metric_distributions"]["integrated_focus_ratio_eta"]["p05"],
        "Hrel_p95": robustness["metric_distributions"]["target_relative_magnitude_inhomogeneity_Hrel"]["p95"],
    }]
    sweep = 0
    while sweep < max_sweeps and step >= minimum_step:
        improved = False
        for index in range(len(angles)):
            local_score, local_angles, local_robustness = score, angles, robustness
            for direction in (-1.0, 1.0):
                candidate = angles.copy()
                candidate[index] += direction * step
                candidate_score, candidate_robustness = assess(candidate)
                if candidate_score is not None and candidate_score > local_score + 1e-12:
                    local_score, local_angles, local_robustness = candidate_score, candidate, candidate_robustness
            if local_score > score + 1e-12:
                angles, score, robustness = local_angles, local_score, local_robustness
                improved = True
        sweep += 1
        if not improved:
            step *= 0.5
        trace.append({
            "sweep": sweep, "step_rad": step, "robust_score": score,
            "eta_p05": robustness["metric_distributions"]["integrated_focus_ratio_eta"]["p05"],
            "Hrel_p95": robustness["metric_distributions"]["target_relative_magnitude_inhomogeneity_Hrel"]["p95"],
        })
    return {
        "evidence_status": "SIMULATED_ROBUST_ANGLE_OPTIMIZATION",
        "method": "seeded_monte_carlo_lower_tail_coordinate_search",
        "best_angles_rad": angles.tolist(),
        "best_score": score,
        "objective_weights": weights,
        "robustness_analysis": robustness,
        "robustness_settings": {"sample_count": sample_count, "seed": seed, **options},
        "minimum_valid_fraction": float(minimum_valid_fraction),
        "trace": trace,
        "evaluations": evaluations,
        "rejected_candidates": rejected,
        "warning": "Finite-sample Monte Carlo local search. Common random numbers improve paired comparisons but do not establish global optimality or validate assumed tolerance distributions.",
    }


def multi_start_robust_optimize(ring_specs, initial_angles_rad, target_region,
                                leakage_region, objective_weights,
                                robustness_options, n_starts=5, seed=2026,
                                initial_perturbation_sigma_rad=0.35,
                                **optimizer_options):
    """Seeded multi-start wrapper for lower-tail robust angle optimization."""
    if not isinstance(n_starts, int) or n_starts < 1:
        raise ValueError("n_starts must be an integer >= 1")
    perturbation = float(initial_perturbation_sigma_rad)
    if not np.isfinite(perturbation) or perturbation < 0:
        raise ValueError("initial_perturbation_sigma_rad must be finite and non-negative")
    initial = np.asarray(initial_angles_rad, dtype=float)
    if initial.ndim != 1 or len(initial) == 0 or not np.all(np.isfinite(initial)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")
    rng = np.random.default_rng(seed)
    starts = [initial.copy()]
    for _ in range(n_starts - 1):
        candidate = initial + rng.normal(0.0, perturbation, size=len(initial))
        starts.append((candidate + np.pi) % (2.0 * np.pi) - np.pi)
    results, failures = [], []
    for index, start in enumerate(starts):
        try:
            result = optimize_robust_angles(
                ring_specs, start, target_region, leakage_region,
                objective_weights, robustness_options, **optimizer_options,
            )
            results.append((index, result))
        except ValueError as exc:
            failures.append({"start_index": index, "reason": str(exc)})
    if not results:
        raise ValueError("All robust multi-start optimization attempts failed")
    best_index, best = max(results, key=lambda item: item[1]["best_score"])
    return {
        **best,
        "method": "seeded_multi_start_monte_carlo_robust_search",
        "seed": int(seed),
        "requested_starts": n_starts,
        "successful_starts": len(results),
        "failed_starts": failures,
        "best_start_index": best_index,
        "start_summaries": [
            {"start_index": index, "best_score": result["best_score"],
             "best_angles_rad": result["best_angles_rad"],
             "evaluations": result["evaluations"]}
            for index, result in results
        ],
    }


def differential_evolution_optimize(ring_specs, initial_angles_rad, target_region,
                                    leakage_region, objective_weights,
                                    population_size=None, generations=30, seed=2026,
                                    mutation_factor=0.7, crossover_probability=0.9,
                                    solver="analytic", order=16,
                                    target_resolution=(4, 16, 4),
                                    leakage_resolution=(4, 16, 4)):
    """Seeded differential-evolution search over periodic magnetization angles.

    This is a broad population-based heuristic, not a mathematical certificate
    of global optimality. Angles are wrapped to [-pi, pi).
    """
    weights = {
        "focus": float(objective_weights.get("focus", 0.0)),
        "homogeneity": float(objective_weights.get("homogeneity", 0.0)),
        "direction": float(objective_weights.get("direction", 0.0)),
    }
    if any(not np.isfinite(value) or value < 0 for value in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("Objective weights must be finite, non-negative and not all zero")
    initial = np.asarray(initial_angles_rad, dtype=float)
    if initial.ndim != 1 or len(initial) == 0 or not np.all(np.isfinite(initial)):
        raise ValueError("initial_angles_rad must be a non-empty finite vector")
    dimensions = len(initial)
    population_size = max(8, 5 * dimensions) if population_size is None else population_size
    if not isinstance(population_size, int) or population_size < 4:
        raise ValueError("population_size must be an integer >= 4")
    if not isinstance(generations, int) or generations < 1:
        raise ValueError("generations must be an integer >= 1")
    if not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if not np.isfinite(mutation_factor) or not 0 < mutation_factor <= 2:
        raise ValueError("mutation_factor must be in (0, 2]")
    if not np.isfinite(crossover_probability) or not 0 <= crossover_probability <= 1:
        raise ValueError("crossover_probability must be in [0, 1]")
    rng = np.random.default_rng(seed)

    def wrap(values):
        return (np.asarray(values) + np.pi) % (2.0 * np.pi) - np.pi

    population = rng.uniform(-np.pi, np.pi, size=(population_size, dimensions))
    population[0] = wrap(initial)
    scores = np.full(population_size, -np.inf, dtype=float)
    metrics_cache = [None] * population_size
    evaluations, rejected = 0, 0

    def assess(candidate):
        nonlocal evaluations, rejected
        try:
            metrics = _evaluate(
                ring_specs, wrap(candidate), target_region, leakage_region,
                solver, order, target_resolution, leakage_resolution,
            )
            score = _score(metrics, weights)
            evaluations += 1
            if score is None or not np.isfinite(score):
                rejected += 1
                return -np.inf, None
            return float(score), metrics
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            rejected += 1
            return -np.inf, None

    for index in range(population_size):
        scores[index], metrics_cache[index] = assess(population[index])
    if not np.any(np.isfinite(scores)):
        raise ValueError("All initial differential-evolution population candidates failed")
    best_index = int(np.argmax(scores))
    best_score = float(scores[best_index])
    best_metrics = metrics_cache[best_index]
    trace = [{
        "generation": 0, "best_score": best_score,
        "mean_finite_score": float(np.mean(scores[np.isfinite(scores)])),
        "finite_candidates": int(np.count_nonzero(np.isfinite(scores))),
    }]

    for generation in range(1, generations + 1):
        for index in range(population_size):
            choices = np.delete(np.arange(population_size), index)
            a, b, c = rng.choice(choices, size=3, replace=False)
            mutant = wrap(population[a] + mutation_factor * (population[b] - population[c]))
            mask = rng.random(dimensions) < crossover_probability
            mask[int(rng.integers(0, dimensions))] = True
            trial = np.where(mask, mutant, population[index])
            trial_score, trial_metrics = assess(trial)
            if trial_score >= scores[index]:
                population[index] = wrap(trial)
                scores[index] = trial_score
                metrics_cache[index] = trial_metrics
        generation_best = int(np.argmax(scores))
        if scores[generation_best] > best_score:
            best_index = generation_best
            best_score = float(scores[best_index])
            best_metrics = metrics_cache[best_index]
        finite = scores[np.isfinite(scores)]
        trace.append({
            "generation": generation, "best_score": best_score,
            "mean_finite_score": float(np.mean(finite)) if len(finite) else None,
            "finite_candidates": int(len(finite)),
        })

    return {
        "evidence_status": "SIMULATED_DIFFERENTIAL_EVOLUTION_OPTIMIZATION",
        "method": "seeded_differential_evolution_rand_1_bin",
        "best_angles_rad": wrap(population[best_index]).tolist(),
        "best_magnetization_angles_from_radial_rad": wrap(population[best_index]).tolist(),
        "best_score": best_score,
        "best_metrics": best_metrics,
        "objective_weights": weights,
        "seed": seed,
        "population_size": population_size,
        "generations": generations,
        "mutation_factor": float(mutation_factor),
        "crossover_probability": float(crossover_probability),
        "trace": trace,
        "evaluations": evaluations,
        "rejected_candidates": rejected,
        "warning": "Population-based global-search heuristic only. No finite run proves a global optimum; repeat with independent seeds and re-evaluate finalists at higher solver/quadrature resolution.",
    }


def compare_design_metrics(ring_specs, baseline_angles_rad, candidate_angles_rad,
                           target_region, leakage_region, solver="analytic",
                           order=16, target_resolution=(4, 16, 4),
                           leakage_resolution=(4, 16, 4)):
    """Compare two angle patterns on identical regions, solver and quadrature."""
    baseline_angles = np.asarray(baseline_angles_rad, dtype=float)
    candidate_angles = np.asarray(candidate_angles_rad, dtype=float)
    if (baseline_angles.ndim != 1 or candidate_angles.shape != baseline_angles.shape
            or len(baseline_angles) == 0
            or not np.all(np.isfinite(baseline_angles))
            or not np.all(np.isfinite(candidate_angles))):
        raise ValueError("Baseline and candidate angles must be finite vectors with identical non-zero shape")
    baseline = _evaluate(
        ring_specs, baseline_angles, target_region, leakage_region, solver, order,
        target_resolution, leakage_resolution,
    )
    candidate = _evaluate(
        ring_specs, candidate_angles, target_region, leakage_region, solver, order,
        target_resolution, leakage_resolution,
    )
    definitions = {
        "integrated_focus_ratio_eta": "higher",
        "target_mean_magnitude_T": "higher",
        "leakage_mean_magnitude_T": "lower",
        "target_relative_magnitude_inhomogeneity_Hrel": "lower",
        "target_mean_direction_deviation_deg": "lower",
    }
    comparisons = {}
    for metric, preferred in definitions.items():
        before, after = baseline.get(metric), candidate.get(metric)
        if before is None or after is None:
            comparisons[metric] = {
                "baseline": before, "candidate": after,
                "absolute_change": None, "relative_change_percent": None,
                "preferred_direction": preferred, "improved": None,
            }
            continue
        before, after = float(before), float(after)
        delta = after - before
        denominator = abs(before)
        relative = None if denominator <= np.finfo(float).eps else 100.0 * delta / denominator
        improved = after > before if preferred == "higher" else after < before
        comparisons[metric] = {
            "baseline": before, "candidate": after,
            "absolute_change": delta,
            "relative_change_percent": relative,
            "preferred_direction": preferred,
            "improved": bool(improved),
        }
    return {
        "evidence_status": "SIMULATED_DESIGN_COMPARISON",
        "comparison_basis": "same magnet geometry, target/leakage regions, field solver and quadrature resolutions",
        "solver": solver,
        "quadrature_order": int(order),
        "target_resolution": list(target_resolution),
        "leakage_resolution": list(leakage_resolution),
        "baseline_angles_rad": baseline_angles.tolist(),
        "candidate_angles_rad": candidate_angles.tolist(),
        "baseline_metrics": baseline,
        "candidate_metrics": candidate,
        "metric_comparisons": comparisons,
        "warning": "Descriptive deterministic simulation comparison only. It is not experimental evidence, uncertainty-adjusted inference or a proof of global optimality.",
    }


def verify_resolution_stability(ring_specs, baseline_angles_rad, candidate_angles_rad,
                                target_region, leakage_region, resolution_ladder,
                                solver="analytic", order=16, relative_tolerance=0.02):
    """Re-evaluate baseline/candidate over an increasing region-quadrature ladder.

    This diagnoses numerical integration sensitivity only; it is not a physical
    validation or an optimizer global-optimality certificate.
    """
    if not isinstance(resolution_ladder, (list, tuple)) or len(resolution_ladder) < 2:
        raise ValueError("resolution_ladder must contain at least two resolution triples")
    levels = []
    previous = None
    for raw in resolution_ladder:
        if not isinstance(raw, (list, tuple)) or len(raw) != 3:
            raise ValueError("Each resolution level must be an (n_r, n_phi, n_z) triple")
        level = tuple(raw)
        if any(not isinstance(value, int) or value < 2 for value in level):
            raise ValueError("Each resolution component must be an integer >= 2")
        if previous is not None and not all(current > old for current, old in zip(level, previous)):
            raise ValueError("Each resolution level must strictly increase all three components")
        levels.append(level)
        previous = level
    tolerance = float(relative_tolerance)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("relative_tolerance must be finite and non-negative")

    baseline_angles = np.asarray(baseline_angles_rad, dtype=float)
    candidate_angles = np.asarray(candidate_angles_rad, dtype=float)
    if (baseline_angles.ndim != 1 or candidate_angles.shape != baseline_angles.shape
            or len(baseline_angles) == 0 or not np.all(np.isfinite(baseline_angles))
            or not np.all(np.isfinite(candidate_angles))):
        raise ValueError("Baseline and candidate angles must be finite vectors with identical non-zero shape")

    metric_names = (
        "integrated_focus_ratio_eta",
        "target_mean_magnitude_T",
        "leakage_mean_magnitude_T",
        "target_relative_magnitude_inhomogeneity_Hrel",
        "target_mean_direction_deviation_deg",
    )
    results = []
    for level in levels:
        baseline = _evaluate(
            ring_specs, baseline_angles, target_region, leakage_region,
            solver, order, level, level,
        )
        candidate = _evaluate(
            ring_specs, candidate_angles, target_region, leakage_region,
            solver, order, level, level,
        )
        results.append({
            "resolution": list(level),
            "baseline_metrics": baseline,
            "candidate_metrics": candidate,
        })

    changes = []
    for previous_result, current_result in zip(results[:-1], results[1:]):
        row = {"from_resolution": previous_result["resolution"],
               "to_resolution": current_result["resolution"], "baseline": {}, "candidate": {}}
        for design in ("baseline", "candidate"):
            before_metrics = previous_result[f"{design}_metrics"]
            after_metrics = current_result[f"{design}_metrics"]
            for metric in metric_names:
                before, after = before_metrics.get(metric), after_metrics.get(metric)
                if before is None or after is None:
                    row[design][metric] = {
                        "absolute_change": None, "relative_change_percent": None,
                        "within_relative_tolerance": None,
                    }
                    continue
                before, after = float(before), float(after)
                delta = after - before
                relative = None if abs(before) <= np.finfo(float).eps else 100.0 * abs(delta) / abs(before)
                row[design][metric] = {
                    "absolute_change": delta,
                    "relative_change_percent": relative,
                    "within_relative_tolerance": None if relative is None else relative <= 100.0 * tolerance,
                }
        changes.append(row)
    return {
        "evidence_status": "SIMULATED_RESOLUTION_STABILITY_CHECK",
        "solver": solver,
        "quadrature_order": int(order),
        "relative_tolerance_fraction": tolerance,
        "resolution_ladder": [list(level) for level in levels],
        "results": results,
        "adjacent_resolution_changes": changes,
        "warning": "Resolution stability is a numerical quadrature diagnostic only. It does not establish physical model accuracy, measurement agreement or global optimality.",
    }
