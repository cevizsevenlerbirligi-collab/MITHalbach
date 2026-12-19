"""Calibration, frozen evaluation and no-refit transfer workflows."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .data import load_measurements, load_points_csv, select
from .dipole import field as dipole_field, fit_moment
from .prism_analytic import field as prism_field, _rotation_matrix
from .prism_fit import fit_magnetization
from .metrics import calculate
from .residuals import analyze as analyze_residuals
from .uncertainty import (propagate as propagate_uncertainty,
                          propagate_monte_carlo)
from .model_comparison import compare as compare_prediction_arrays
from .multimagnet import field_contributions
from .halbach import generate_ring, generate_system, evaluate_regions, validate_halbach_config
from .design_constraints import validate_halbach_design
from .optimization import (optimize_angles, multi_start_optimize, robustness_analysis,
                           optimize_robust_angles, multi_start_robust_optimize,
                           differential_evolution_optimize, compare_design_metrics, verify_resolution_stability)


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_magnet_config(path: str | Path) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if "magnets" not in config or not isinstance(config["magnets"], dict):
        raise ValueError("Magnet config must contain a 'magnets' object")
    return config["magnets"]


def _magnet(magnets: dict, magnet_id: str) -> dict:
    if magnet_id not in magnets:
        raise ValueError(f"Magnet {magnet_id!r} not found in magnet config")
    item = magnets[magnet_id]
    center = np.asarray(item["center_m"], dtype=float)
    direction = np.asarray(item["moment_direction_global"], dtype=float)
    volume = float(item["volume_m3"])
    raw_dimensions = item.get("dimensions_m")
    dimensions = None if raw_dimensions is None else np.asarray(raw_dimensions, dtype=float)
    rotation = _rotation_matrix(item.get("rotation_global_from_local"))
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError(f"Invalid center for magnet {magnet_id}")
    if direction.shape != (3,) or not np.all(np.isfinite(direction)) or np.linalg.norm(direction) == 0:
        raise ValueError(f"Moment direction for magnet {magnet_id} must be finite and nonzero")
    if not np.isfinite(volume) or volume <= 0:
        raise ValueError(f"Volume for magnet {magnet_id} must be positive and finite")
    if dimensions is not None:
        if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
            raise ValueError(f"Dimensions for magnet {magnet_id} must be positive and finite")
        if not np.isclose(float(np.prod(dimensions)), volume, rtol=1e-5, atol=0.0):
            raise ValueError(
                f"volume_m3 and product(dimensions_m) disagree for magnet {magnet_id}"
            )
    return {
        "center_m": center,
        "direction": direction / np.linalg.norm(direction),
        "volume_m3": volume,
        "dimensions_m": dimensions,
        "rotation_global_from_local": rotation,
    }


def _require_prism_geometry(spec: dict, magnet_id: str) -> None:
    if spec["dimensions_m"] is None:
        raise ValueError(
            f"Finite-prism model requires dimensions_m for magnet {magnet_id}"
        )


def _predict(model: str, points: np.ndarray, spec: dict, params: dict) -> np.ndarray:
    if model == "point_dipole":
        return dipole_field(points, spec["center_m"], np.asarray(params["moment_Am2"]))
    if model == "uniform_prism_exterior":
        if spec["dimensions_m"] is None:
            raise ValueError("Finite-prism prediction requires magnet dimensions")
        return prism_field(
            points, spec["center_m"], spec["dimensions_m"],
            np.asarray(params["magnetization_Am"]),
            spec["rotation_global_from_local"],
        )
    raise ValueError(f"Unsupported model: {model}")



def _prediction_uncertainty(model: str, points: np.ndarray, spec: dict,
                            model_parameters: dict, parameter_covariance,
                            sigma_position_m, method="linearized",
                            monte_carlo_samples=1000, monte_carlo_seed=2026) -> dict:
    """Propagate available fitted-parameter and probe-position covariance."""
    if method not in {"linearized", "monte_carlo"}:
        raise ValueError("uncertainty method must be linearized or monte_carlo")
    if parameter_covariance is None and sigma_position_m is None:
        return {
            "evidence_status": "NOT_COMPUTED",
            "reason": "No fitted-parameter covariance or probe-position uncertainty was supplied.",
        }
    parameter_key = "moment_Am2" if model == "point_dipole" else "magnetization_Am"
    parameter_vector = np.asarray(model_parameters[parameter_key], dtype=float)

    def predictor(candidate_points, candidate_parameters):
        return _predict(model, candidate_points, spec,
                        {parameter_key: candidate_parameters})

    position_covariance = None
    position_step_scale = None
    if sigma_position_m is not None:
        sigma_position = np.asarray(sigma_position_m, dtype=float)
        if sigma_position.shape != points.shape or not np.all(np.isfinite(sigma_position)) or np.any(sigma_position <= 0):
            raise ValueError("sigma_position_m must be positive, finite and match points")
        position_covariance = np.asarray(
            [np.diag(row ** 2) for row in sigma_position], dtype=float
        )
        if model == "uniform_prism_exterior":
            position_step_scale = float(np.max(spec["dimensions_m"]))
        else:
            position_step_scale = float(np.median(
                np.linalg.norm(points - spec["center_m"][None, :], axis=1)
            ))
        if position_step_scale <= 0 or not np.isfinite(position_step_scale):
            raise ValueError("Could not establish a positive position finite-difference scale")

    if method == "monte_carlo":
        return propagate_monte_carlo(
            predictor, parameter_vector, points,
            parameter_covariance=parameter_covariance,
            position_covariance_m2=position_covariance,
            sample_count=monte_carlo_samples, seed=monte_carlo_seed,
        )
    return propagate_uncertainty(
        predictor, parameter_vector, points,
        parameter_covariance=parameter_covariance,
        position_covariance_m2=position_covariance,
        position_step_scale_m=position_step_scale,
    )


def _transfer_parameter_covariance(params: dict, model: str, mode: str,
                                   target: dict):
    """Map source-vector covariance through the declared strict/shared transfer rule."""
    source_covariance = params.get("identifiability", {}).get("parameter_covariance")
    if source_covariance is None:
        return None
    source_key = "moment_Am2" if model == "point_dipole" else "magnetization_Am"
    source_vector = np.asarray(params[source_key], dtype=float)
    source_norm = float(np.linalg.norm(source_vector))
    if source_norm <= 0 or not np.isfinite(source_norm):
        return None
    if model == "point_dipole":
        factor = 1.0 if mode == "strict" else target["volume_m3"] / float(params["volume_m3"])
    else:
        factor = float(params["volume_m3"]) / target["volume_m3"] if mode == "strict" else 1.0
    jacobian = factor * np.outer(target["direction"], source_vector / source_norm)
    covariance = np.asarray(source_covariance, dtype=float)
    if covariance.shape != (3, 3):
        raise ValueError("Stored source parameter covariance must have shape (3, 3)")
    return jacobian @ covariance @ jacobian.T

def calibrate(data_path: str | Path, magnet_config_path: str | Path,
              magnet_id: str, model: str = "point_dipole") -> dict:
    if model not in {"point_dipole", "uniform_prism_exterior"}:
        raise ValueError("model must be 'point_dipole' or 'uniform_prism_exterior'")
    data = load_measurements(data_path)
    subset = select(data, magnet_id, "calibration")
    spec = _magnet(read_magnet_config(magnet_config_path), magnet_id)

    if model == "point_dipole":
        fit = fit_moment(subset["points_m"], subset["measured_B_T"],
                         spec["center_m"], subset["sigma_B_T"])
        predicted = fit["predicted_B_T"]
        moment = np.asarray(fit["moment_Am2"])
        fitted_parameters = 3
        model_parameters = {
            "moment_Am2": moment.tolist(),
            "moment_magnitude_Am2": float(np.linalg.norm(moment)),
        }
    else:
        _require_prism_geometry(spec, magnet_id)
        fit = fit_magnetization(
            subset["points_m"], subset["measured_B_T"], spec["center_m"],
            spec["dimensions_m"], subset["sigma_B_T"],
            spec["rotation_global_from_local"],
        )
        predicted = fit["predicted_B_T"]
        magnetization = np.asarray(fit["magnetization_Am"])
        fitted_parameters = 3
        model_parameters = {
            "magnetization_Am": magnetization.tolist(),
            "magnetization_magnitude_Am": float(np.linalg.norm(magnetization)),
            "moment_Am2": (magnetization * spec["volume_m3"]).tolist(),
            "moment_magnitude_Am2": float(np.linalg.norm(magnetization) * spec["volume_m3"]),
            "dimensions_m": spec["dimensions_m"].tolist(),
            "rotation_global_from_local": spec["rotation_global_from_local"].tolist(),
        }

    fit_metrics = calculate(subset["measured_B_T"], predicted,
                            subset["sigma_B_T"], fitted_parameters=fitted_parameters)
    return {
        "schema_version": 2,
        "evidence_status": "FITTED",
        "model": model,
        "model_scope": (
            "Far-field point-dipole baseline."
            if model == "point_dipole"
            else "Exterior field of a uniformly magnetized rectangular prism; assumes uniform M."
        ),
        "calibrated_magnet_id": magnet_id,
        "calibration_split": "calibration",
        "fit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_data_sha256": _sha256(data_path),
        "source_config_sha256": _sha256(magnet_config_path),
        "fit_measurement_ids": subset["measurement_id"],
        "center_m": spec["center_m"].tolist(),
        "volume_m3": spec["volume_m3"],
        "magnet_dimensions_m": (
            spec["dimensions_m"].tolist() if spec["dimensions_m"] is not None else None
        ),
        "rotation_global_from_local": spec["rotation_global_from_local"].tolist(),
        **model_parameters,
        "identifiability": {
            "design_matrix_rank": fit["rank"],
            "condition_number": fit["condition_number"],
            "singular_values": fit["singular_values"],
            "parameter_covariance": fit.get(
                "magnetization_covariance_A2m2", fit.get("moment_covariance_Am4")
            ),
            "covariance_interpretation": fit.get("covariance_interpretation"),
        },
        "calibration_fit_metrics": fit_metrics,
        "parameter_state": "FROZEN_AFTER_CALIBRATION",
        "warning": "Calibration fit metrics are not independent validation evidence."
    }


def evaluate(data_path: str | Path, params_path: str | Path,
             magnet_id: str, split: str,
             distance_bin_edges_m: list[float] | None = None,
             spatial_bin_edges_m=None, uncertainty_method="linearized",
             uncertainty_samples=1000, uncertainty_seed=2026) -> dict:
    params = json.loads(Path(params_path).read_text(encoding="utf-8"))
    model = params.get("model")
    if model not in {"point_dipole", "uniform_prism_exterior"}:
        raise ValueError("Unsupported model in parameter file")
    if split == "calibration":
        raise ValueError("Evaluation command refuses calibration split; use validation or test")
    calibrated_magnet_id = params.get("calibrated_magnet_id")
    if calibrated_magnet_id != magnet_id:
        raise ValueError(
            "Evaluation magnet_id must match the parameter artifact's calibrated_magnet_id; "
            "use the no-refit transfer workflow for another specimen"
        )
    fit_ids = params.get("fit_measurement_ids")
    if not isinstance(fit_ids, list) or not fit_ids or any(
        not isinstance(value, str) or not value for value in fit_ids
    ):
        raise ValueError("Parameter artifact must contain non-empty fit_measurement_ids")
    if len(set(fit_ids)) != len(fit_ids):
        raise ValueError("Parameter artifact fit_measurement_ids must be unique")
    data = load_measurements(data_path)
    subset = select(data, magnet_id, split)
    overlap = set(fit_ids).intersection(subset["measurement_id"])
    if overlap:
        raise ValueError(
            "Evaluation split overlaps calibration fit_measurement_ids; "
            "held-out evaluation is not independent"
        )
    raw_dimensions = params.get("magnet_dimensions_m", params.get("dimensions_m"))
    spec = {
        "center_m": np.asarray(params["center_m"], dtype=float),
        "dimensions_m": None if raw_dimensions is None else np.asarray(raw_dimensions, dtype=float),
        "rotation_global_from_local": _rotation_matrix(params.get("rotation_global_from_local")),
    }
    predicted = _predict(model, subset["points_m"], spec, params)
    result_metrics = calculate(subset["measured_B_T"], predicted, subset["sigma_B_T"])
    residual_analysis = analyze_residuals(
        subset["measurement_id"], subset["points_m"], subset["measured_B_T"],
        predicted, center_m=spec["center_m"], sigma_B_T=subset["sigma_B_T"],
        distance_bin_edges_m=distance_bin_edges_m,
        spatial_bin_edges_m=spatial_bin_edges_m,
    )
    return {
        "evidence_status": "VALIDATION_METRICS" if split == "validation" else "TEST_METRICS",
        "model": model,
        "parameter_source_magnet": params["calibrated_magnet_id"],
        "evaluated_magnet_id": magnet_id,
        "split": split,
        "parameter_file_sha256": _sha256(params_path),
        "data_file_sha256": _sha256(data_path),
        "refitting_performed": False,
        "measurement_ids": subset["measurement_id"],
        "metrics": result_metrics,
        "residual_analysis": residual_analysis,
        "prediction_uncertainty": _prediction_uncertainty(
            model, subset["points_m"], spec, params,
            params.get("identifiability", {}).get("parameter_covariance"),
            subset.get("sigma_position_m"), uncertainty_method,
            uncertainty_samples, uncertainty_seed,
        ),
    }


def transfer(data_path: str | Path, params_path: str | Path,
             magnet_config_path: str | Path, target_magnet_id: str,
             mode: str, split: str = "test",
             distance_bin_edges_m: list[float] | None = None,
             spatial_bin_edges_m=None, uncertainty_method="linearized",
             uncertainty_samples=1000, uncertainty_seed=2026) -> dict:
    params = json.loads(Path(params_path).read_text(encoding="utf-8"))
    model = params.get("model")
    if model not in {"point_dipole", "uniform_prism_exterior"}:
        raise ValueError("Unsupported model in parameter file")
    if mode not in {"strict", "shared"}:
        raise ValueError("mode must be 'strict' or 'shared'")
    if split == "calibration":
        raise ValueError("Transfer evaluation cannot use calibration split")
    target = _magnet(read_magnet_config(magnet_config_path), target_magnet_id)

    if model == "point_dipole":
        source_magnitude = float(params["moment_magnitude_Am2"])
        if mode == "strict":
            target_magnitude = source_magnitude
            definition = "A moment magnitude unchanged; B center and direction are independent geometric inputs."
        else:
            source_volume = float(params["volume_m3"])
            target_magnitude = (source_magnitude / source_volume) * target["volume_m3"]
            definition = "A effective magnetization held fixed; B measured volume, center and direction are inputs."
        target_moment = target["direction"] * target_magnitude
        predicted_params = {"moment_Am2": target_moment}
    else:
        _require_prism_geometry(target, target_magnet_id)
        source_magnetization = np.asarray(params["magnetization_Am"], dtype=float)
        source_magnitude = float(np.linalg.norm(source_magnetization))
        source_moment_magnitude = source_magnitude * float(params["volume_m3"])
        if mode == "strict":
            target_magnetization_magnitude = source_moment_magnitude / target["volume_m3"]
            definition = "A magnetic moment magnitude held fixed; B measured volume, center, dimensions, rotation and direction are inputs."
        else:
            target_magnetization_magnitude = source_magnitude
            definition = "A magnetization magnitude held fixed; B measured center, dimensions, rotation and direction are inputs."
        target_magnetization = target["direction"] * target_magnetization_magnitude
        predicted_params = {"magnetization_Am": target_magnetization}
    data = load_measurements(data_path)
    subset = select(data, target_magnet_id, split)
    predicted = _predict(model, subset["points_m"], target, predicted_params)
    metrics = calculate(subset["measured_B_T"], predicted, subset["sigma_B_T"])
    residual_analysis = analyze_residuals(
        subset["measurement_id"], subset["points_m"], subset["measured_B_T"],
        predicted, center_m=target["center_m"], sigma_B_T=subset["sigma_B_T"],
        distance_bin_edges_m=distance_bin_edges_m,
        spatial_bin_edges_m=spatial_bin_edges_m,
    )
    return {
        "evidence_status": "TRANSFER_TEST_METRICS",
        "model": model,
        "source_magnet_id": params["calibrated_magnet_id"],
        "target_magnet_id": target_magnet_id,
        "transfer_mode": mode,
        "transfer_definition": definition,
        "split": split,
        "refitting_performed": False,
        "source_parameter_file_sha256": _sha256(params_path),
        "target_config_sha256": _sha256(magnet_config_path),
        "data_file_sha256": _sha256(data_path),
        "predicted_parameters": {
            key: value.tolist() if isinstance(value, np.ndarray) else value
            for key, value in predicted_params.items()
        },
        "metrics": metrics,
        "residual_analysis": residual_analysis,
        "prediction_uncertainty": _prediction_uncertainty(
            model, subset["points_m"], target, predicted_params,
            _transfer_parameter_covariance(params, model, mode, target),
            subset.get("sigma_position_m"), uncertainty_method,
            uncertainty_samples, uncertainty_seed,
        ),
        "uncertainty_warning": (
            "Transfer covariance maps only source fitted-vector uncertainty through the selected strict/shared rule. "
            "Uncertainty in B geometry, direction, volume, dimensions and coordinate registration is not yet included."
        ),
        "warning": "A transfer metric is interpretable only when B geometry, dimensions, orientation and measurement coordinates were independently established."
    }



def compare_models(data_path: str | Path, params_a_path: str | Path,
                   params_b_path: str | Path, magnet_id: str,
                   split: str) -> dict:
    """Compare two frozen model artifacts on identical held-out rows."""
    if split not in {"validation", "test"}:
        raise ValueError("Model comparison requires validation or test split")
    params_a = json.loads(Path(params_a_path).read_text(encoding="utf-8"))
    params_b = json.loads(Path(params_b_path).read_text(encoding="utf-8"))
    model_a, model_b = params_a.get("model"), params_b.get("model")
    allowed = {"point_dipole", "uniform_prism_exterior"}
    if model_a not in allowed or model_b not in allowed:
        raise ValueError("Both parameter files must contain supported field models")
    if params_a.get("calibrated_magnet_id") != magnet_id or params_b.get("calibrated_magnet_id") != magnet_id:
        raise ValueError("Both models must be calibrated on the same requested magnet")
    if params_a.get("source_data_sha256") != params_b.get("source_data_sha256"):
        raise ValueError("Model artifacts must originate from the same calibration data file")

    data = load_measurements(data_path)
    subset = select(data, magnet_id, split)
    held_out_ids = set(subset["measurement_id"])
    for label, artifact in (("A", params_a), ("B", params_b)):
        overlap = held_out_ids.intersection(artifact.get("fit_measurement_ids", []))
        if overlap:
            raise ValueError(
                f"Model {label} calibration IDs overlap the held-out comparison split"
            )

    def make_spec(artifact):
        raw_dimensions = artifact.get("magnet_dimensions_m", artifact.get("dimensions_m"))
        return {
            "center_m": np.asarray(artifact["center_m"], dtype=float),
            "dimensions_m": None if raw_dimensions is None else np.asarray(raw_dimensions, dtype=float),
            "rotation_global_from_local": _rotation_matrix(
                artifact.get("rotation_global_from_local")
            ),
        }

    spec_a, spec_b = make_spec(params_a), make_spec(params_b)
    predicted_a = _predict(model_a, subset["points_m"], spec_a, params_a)
    predicted_b = _predict(model_b, subset["points_m"], spec_b, params_b)
    result = compare_prediction_arrays(
        subset["measurement_id"], subset["measured_B_T"],
        predicted_a, predicted_b, model_a=model_a, model_b=model_b,
        split=split, sigma_B_T=subset["sigma_B_T"],
        parameter_count_a=3, parameter_count_b=3,
    )
    result.update({
        "magnet_id": magnet_id,
        "refitting_performed": False,
        "data_file_sha256": _sha256(data_path),
        "model_a_parameter_file_sha256": _sha256(params_a_path),
        "model_b_parameter_file_sha256": _sha256(params_b_path),
        "calibration_source_data_sha256": params_a["source_data_sha256"],
        "comparison_warning": (
            "AIC/AICc/BIC assume independent Gaussian component errors and justified supplied "
            "standard uncertainties. Model comparison does not establish physical correctness."
        ),
    })
    return result


def evaluate_array_config(config_path: str | Path, points_path: str | Path,
                          solver="analytic", order=16) -> dict:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if not isinstance(config, dict) or "magnets" not in config:
        raise ValueError("Array configuration must contain a magnets list")
    points = load_points_csv(points_path)
    result = field_contributions(points, config["magnets"], solver=solver, order=order)
    return {
        "evidence_status": "SIMULATED_MULTI_MAGNET_FIELD",
        "solver": solver,
        "quadrature_order": order,
        "points_m": points.tolist(),
        "total_B_T": result["total_B_T"].tolist(),
        "contributions_B_T": {
            key: value.tolist() for key, value in result["contributions_B_T"].items()
        },
        "magnet_ids": result["magnet_ids"],
        "config_sha256": _sha256(config_path),
        "points_file_sha256": _sha256(points_path),
        "physical_assumption": result["physical_assumption"],
    }


def _load_halbach_regions(regions_path):
    regions = json.loads(Path(regions_path).read_text(encoding="utf-8"))
    if not isinstance(regions, dict) or "target_region" not in regions or "leakage_region" not in regions:
        raise ValueError("Region configuration must contain target_region and leakage_region")
    return regions


def evaluate_halbach_config(config_path: str | Path, regions_path: str | Path,
                             solver="analytic", order=16,
                             target_resolution=(8, 32, 8),
                             leakage_resolution=(8, 32, 8),
                             gradient_step_m=None) -> dict:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    validate_halbach_config(config)
    regions = _load_halbach_regions(regions_path)
    design_preflight = validate_halbach_design(
        config["rings"], regions["target_region"], regions["leakage_region"],
        target_resolution=target_resolution, leakage_resolution=leakage_resolution,
    )
    magnets = generate_system(config["rings"])
    result = evaluate_regions(
        magnets, regions["target_region"], regions["leakage_region"],
        solver=solver, order=order, target_resolution=target_resolution,
        leakage_resolution=leakage_resolution, gradient_step_m=gradient_step_m,
    )
    result.update({
        "design_preflight": design_preflight,
        "config_sha256": _sha256(config_path),
        "regions_sha256": _sha256(regions_path),
        "configuration_evidence_status": config.get("evidence_status", "UNSPECIFIED"),
        "quadrature_order": order,
        "target_resolution": list(target_resolution),
        "leakage_resolution": list(leakage_resolution),
        "gradient_step_m": gradient_step_m,
    })
    return result


def optimize_halbach_config(config_path: str | Path, regions_path: str | Path,
                            solver="analytic", order=16) -> dict:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    validate_halbach_config(config)
    if "objective_weights" not in config:
        raise ValueError("Optimization configuration requires objective_weights")
    regions = _load_halbach_regions(regions_path)
    ring_specs = config["rings"]
    initial_angles = []
    for specification in ring_specs:
        generated = generate_ring(**specification)
        initial_angles.extend(
            item["magnetization_angle_from_radial_rad"] for item in generated
        )
    settings = config.get("optimizer", {})
    design_preflight = validate_halbach_design(
        ring_specs, regions["target_region"], regions["leakage_region"],
        target_resolution=tuple(settings.get("target_resolution", (4, 16, 4))),
        leakage_resolution=tuple(settings.get("leakage_resolution", (4, 16, 4))),
    )
    robust_mode = bool(settings.get("robust_objective", False))
    robustness_settings = config.get("robustness")
    if robust_mode and robustness_settings is None:
        raise ValueError("robust_objective requires a robustness configuration")
    n_starts = settings.get("n_starts", 1)
    optimizer_method = settings.get("method", "coordinate")
    if optimizer_method not in {"coordinate", "differential_evolution"}:
        raise ValueError("optimizer.method must be coordinate or differential_evolution")
    if optimizer_method == "differential_evolution" and robust_mode:
        raise ValueError("Differential evolution currently supports nominal objectives only; use coordinate search for robust-objective mode")
    if optimizer_method == "differential_evolution":
        optimizer = differential_evolution_optimize
    elif robust_mode:
        optimizer = multi_start_robust_optimize if n_starts > 1 else optimize_robust_angles
    else:
        optimizer = multi_start_optimize if n_starts > 1 else optimize_angles
    common_options = {
        "solver": solver, "order": order,
        "target_resolution": tuple(settings.get("target_resolution", (4, 16, 4))),
        "leakage_resolution": tuple(settings.get("leakage_resolution", (4, 16, 4))),
        "initial_step_rad": settings.get("initial_step_rad", 0.2),
        "minimum_step_rad": settings.get("minimum_step_rad", 0.0125),
        "max_sweeps": settings.get("max_sweeps", 6),
    }
    start_options = {}
    if n_starts > 1 and optimizer_method == "coordinate":
        start_options = {
            "n_starts": n_starts,
            "seed": settings.get("seed", 2026),
            "initial_perturbation_sigma_rad": settings.get("initial_perturbation_sigma_rad", 0.35),
        }
    if optimizer_method == "differential_evolution":
        optimized = optimizer(
            ring_specs, initial_angles, regions["target_region"], regions["leakage_region"],
            objective_weights=config["objective_weights"],
            population_size=settings.get("population_size"),
            generations=settings.get("generations", 30),
            seed=settings.get("seed", 2026),
            mutation_factor=settings.get("mutation_factor", 0.7),
            crossover_probability=settings.get("crossover_probability", 0.9),
            solver=solver, order=order,
            target_resolution=tuple(settings.get("target_resolution", (4, 16, 4))),
            leakage_resolution=tuple(settings.get("leakage_resolution", (4, 16, 4))),
        )
    elif robust_mode:
        optimized = optimizer(
            ring_specs, initial_angles, regions["target_region"], regions["leakage_region"],
            objective_weights=config["objective_weights"],
            robustness_options=robustness_settings,
            minimum_valid_fraction=settings.get("minimum_valid_fraction", 0.95),
            **common_options, **start_options,
        )
    else:
        optimized = optimizer(
            ring_specs, initial_angles, regions["target_region"], regions["leakage_region"],
            objective_weights=config["objective_weights"], **common_options, **start_options,
        )
    robustness = optimized.get("robustness_analysis")
    if robustness is None and robustness_settings is not None:
        robustness = robustness_analysis(
            ring_specs, optimized["best_angles_rad"],
            regions["target_region"], regions["leakage_region"],
            solver=solver, order=order, **robustness_settings,
        )
    angle_map = {}
    offset = 0
    for specification in ring_specs:
        count = int(specification["count"])
        ring_angles = optimized["best_angles_rad"][offset:offset + count]
        ring_id = specification["ring_id"]
        angle_map[ring_id] = {
            f"{ring_id}_{index:02d}": angle
            for index, angle in enumerate(ring_angles)
        }
        offset += count
    design_comparison = compare_design_metrics(
        ring_specs, initial_angles, optimized["best_angles_rad"],
        regions["target_region"], regions["leakage_region"],
        solver=solver, order=order,
        target_resolution=tuple(settings.get("target_resolution", (4, 16, 4))),
        leakage_resolution=tuple(settings.get("leakage_resolution", (4, 16, 4))),
    )
    verification_settings = config.get("verification")
    resolution_verification = None
    if verification_settings is not None:
        if not isinstance(verification_settings, dict) or "resolution_ladder" not in verification_settings:
            raise ValueError("verification must be a mapping containing resolution_ladder")
        resolution_verification = verify_resolution_stability(
            ring_specs, initial_angles, optimized["best_angles_rad"],
            regions["target_region"], regions["leakage_region"],
            verification_settings["resolution_ladder"],
            solver=solver, order=verification_settings.get("order", order),
            relative_tolerance=verification_settings.get("relative_tolerance", 0.02),
        )
    return {
        **optimized,
        "design_preflight": design_preflight,
        "baseline_design_comparison": design_comparison,
        "resolution_verification": resolution_verification,
        "optimized_angles_by_ring": angle_map,
        "optimized_magnetization_angles_from_radial_rad_by_ring": angle_map,
        "optimized_angle_coordinate_definition": "Each value is the magnetization angle in the magnet local frame, measured from +e_r toward +e_phi; rotor mechanical phase is separate.",
        "robustness_analysis": robustness,
        "solver": solver,
        "quadrature_order": order,
        "target_region": regions["target_region"],
        "leakage_region": regions["leakage_region"],
        "optimizer_settings": settings,
        "robustness_settings": robustness_settings,
        "config_sha256": _sha256(config_path),
        "regions_sha256": _sha256(regions_path),
        "configuration_evidence_status": config.get("evidence_status", "UNSPECIFIED"),
    }


def write_json(payload: dict, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                      encoding="utf-8")
