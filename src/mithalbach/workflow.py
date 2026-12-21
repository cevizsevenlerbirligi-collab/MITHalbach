"""Calibration, frozen evaluation and no-refit transfer workflows."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .data import load_measurements, load_points_csv, select
from .dipole import (field as dipole_field, fit_moment,
                     design_matrix as dipole_design_matrix)
from .prism_analytic import field as prism_field, _rotation_matrix
from .prism_fit import (fit_magnetization,
                        design_matrix as prism_design_matrix)
from .errors_in_variables import fit_latent_positions
from .metrics import calculate
from .residuals import analyze as analyze_residuals
from .uncertainty import (propagate as propagate_uncertainty,
                          propagate_monte_carlo)
from .joint_uncertainty import (propagate_joint,
                                propagate_joint_monte_carlo,
                                validate_joint_spec)
from .model_comparison import compare as compare_prediction_arrays
from .multimagnet import field_contributions
from .halbach import generate_ring, generate_system, evaluate_regions, validate_halbach_config
from .design_constraints import validate_halbach_design
from .optimization import (optimize_angles, multi_start_optimize, robustness_analysis,
                           optimize_robust_angles, multi_start_robust_optimize,
                           differential_evolution_optimize, compare_design_metrics, verify_resolution_stability)

MAX_JOINT_UNCERTAINTY_POINTS = 64
MAX_CALIBRATION_COVARIANCE_MEASUREMENTS = 64
MAX_COVARIANCE_SPEC_BYTES = 4 * 1024 * 1024
MAX_JOINT_UNCERTAINTY_SAMPLES = 10_000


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


def _reject_duplicate_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key in JSON input: {key!r}")
        result[key] = value
    return result


def _reject_nonfinite_json_constant(value):
    raise ValueError(f"Non-finite JSON constant is not allowed: {value}")


def _load_bounded_json_object(path: str | Path, description: str) -> tuple[dict, str]:
    with Path(path).open("rb") as source:
        raw = source.read(MAX_COVARIANCE_SPEC_BYTES + 1)
    if len(raw) > MAX_COVARIANCE_SPEC_BYTES:
        raise ValueError(f"{description} exceeds the 4 MiB input limit")
    value = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_reject_duplicate_json_keys,
        parse_constant=_reject_nonfinite_json_constant,
    )
    if not isinstance(value, dict):
        raise ValueError(f"{description} must be a JSON object")
    return value, hashlib.sha256(raw).hexdigest()


def _covariance_matches(actual: np.ndarray, expected: np.ndarray) -> bool:
    if actual.shape != expected.shape:
        return False
    scale = np.maximum(np.maximum(np.abs(actual), np.abs(expected)), np.finfo(float).tiny)
    return bool(np.all(np.abs(actual - expected) <= 1e-10 * scale))


def _load_calibration_measurement_covariance(
    path: str | Path,
    subset: dict,
    data_sha256: str,
) -> tuple[np.ndarray, dict]:
    measurement_count = len(subset["measurement_id"])
    if measurement_count > MAX_CALIBRATION_COVARIANCE_MEASUREMENTS:
        raise ValueError(
            "Full calibration covariance supports at most "
            f"{MAX_CALIBRATION_COVARIANCE_MEASUREMENTS} measurements"
        )
    specification, specification_sha256 = _load_bounded_json_object(
        path, "Measurement covariance specification"
    )
    if specification.get("schema_version") != 1:
        raise ValueError("Measurement covariance specification must use schema_version=1")
    if specification.get("source_data_sha256") != data_sha256:
        raise ValueError("Measurement covariance source_data_sha256 does not match the CSV")
    if specification.get("measurement_ids") != subset["measurement_id"]:
        raise ValueError(
            "Measurement covariance measurement_ids must exactly match calibration row order"
        )
    if specification.get("component_order") != ["bx_T", "by_T", "bz_T"]:
        raise ValueError(
            "Measurement covariance component_order must be bx_T, by_T, bz_T"
        )
    try:
        measured_values = np.asarray(specification.get("measured_B_T"), dtype=float)
        covariance = np.asarray(specification.get("covariance_T2"), dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Measurement covariance values must be numeric arrays") from exc
    expected_values = np.asarray(subset["measured_B_T"], dtype=float)
    expected_shape = (3 * measurement_count, 3 * measurement_count)
    if measured_values.shape != expected_values.shape or not np.all(np.isfinite(measured_values)):
        raise ValueError("Measurement covariance measured_B_T must match calibration rows")
    if not np.array_equal(measured_values, expected_values):
        raise ValueError("Measurement covariance measured_B_T does not match calibration CSV values")
    if covariance.shape != expected_shape or not np.all(np.isfinite(covariance)):
        raise ValueError(
            f"covariance_T2 must be a finite {expected_shape[0]}-by-{expected_shape[1]} matrix"
        )
    if subset["sigma_B_T"] is not None and not _covariance_matches(
        np.diag(covariance), np.square(subset["sigma_B_T"].reshape(-1))
    ):
        raise ValueError(
            "Measurement covariance diagonal must match CSV component standard uncertainties"
        )

    source = specification.get("source")
    if not isinstance(source, dict) or source.get("id") != "field_measurements":
        raise ValueError("Measurement covariance must include its field_measurements source")
    for key in ("kind", "evidence_status", "record_ref"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError(f"Measurement covariance source {key} is required")
    provenance = specification.get("provenance")
    if not isinstance(provenance, dict):
        raise ValueError("Measurement covariance provenance must be an object")
    for key in ("record_id", "code_revision"):
        if not isinstance(provenance.get(key), str) or not provenance[key].strip():
            raise ValueError(f"Measurement covariance provenance.{key} is required")

    return covariance, {
        "method": "full_correlated_generalized_least_squares",
        "measurement_covariance_spec_sha256": specification_sha256,
        "source_data_sha256": data_sha256,
        "measurement_ids": list(subset["measurement_id"]),
        "component_order": ["bx_T", "by_T", "bz_T"],
        "source": source,
        "provenance": provenance,
    }


def _load_eiv_covariance(
    path: str | Path,
    subset: dict,
    data_sha256: str,
) -> tuple[np.ndarray, dict]:
    measurement_count = len(subset["measurement_id"])
    if measurement_count > MAX_CALIBRATION_COVARIANCE_MEASUREMENTS:
        raise ValueError(
            "Errors-in-variables calibration supports at most "
            f"{MAX_CALIBRATION_COVARIANCE_MEASUREMENTS} measurements"
        )
    specification, specification_sha256 = _load_bounded_json_object(
        path, "EIV covariance specification"
    )
    if specification.get("schema_version") != 1:
        raise ValueError("EIV covariance specification must use schema_version=1")
    if specification.get("source_data_sha256") != data_sha256:
        raise ValueError("EIV covariance source_data_sha256 does not match the CSV")
    if specification.get("measurement_ids") != subset["measurement_id"]:
        raise ValueError("EIV measurement_ids must exactly match calibration row order")
    expected_order = ["x_m", "y_m", "z_m", "bx_T", "by_T", "bz_T"]
    if specification.get("row_component_order") != expected_order:
        raise ValueError(f"EIV row_component_order must be {expected_order}")
    try:
        observed_positions = np.asarray(specification.get("observed_positions_m"), dtype=float)
        observed_fields = np.asarray(specification.get("observed_B_T"), dtype=float)
        covariance = np.asarray(specification.get("covariance"), dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("EIV observations and covariance must be numeric arrays") from exc
    expected_shape = (measurement_count, 3)
    if observed_positions.shape != expected_shape or not np.all(np.isfinite(observed_positions)):
        raise ValueError("EIV observed_positions_m must match calibration rows")
    if observed_fields.shape != expected_shape or not np.all(np.isfinite(observed_fields)):
        raise ValueError("EIV observed_B_T must match calibration rows")
    if not np.array_equal(observed_positions, subset["points_m"]):
        raise ValueError("EIV observed_positions_m do not match calibration CSV values")
    if not np.array_equal(observed_fields, subset["measured_B_T"]):
        raise ValueError("EIV observed_B_T does not match calibration CSV values")
    expected_covariance_shape = (6 * measurement_count, 6 * measurement_count)
    if covariance.shape != expected_covariance_shape or not np.all(np.isfinite(covariance)):
        raise ValueError(
            "EIV covariance must be a finite "
            f"{expected_covariance_shape[0]}-by-{expected_covariance_shape[1]} matrix"
        )

    diagonal = np.diag(covariance).reshape(measurement_count, 6)
    if subset["sigma_position_m"] is not None and not _covariance_matches(
        diagonal[:, :3], np.square(subset["sigma_position_m"])
    ):
        raise ValueError("EIV position covariance diagonal must match CSV position sigmas")
    if subset["sigma_B_T"] is not None and not _covariance_matches(
        diagonal[:, 3:], np.square(subset["sigma_B_T"])
    ):
        raise ValueError("EIV field covariance diagonal must match CSV field sigmas")

    source = specification.get("source")
    if not isinstance(source, dict) or source.get("id") != "joint_observations":
        raise ValueError("EIV covariance must include its joint_observations source")
    for key in ("kind", "evidence_status", "record_ref"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError(f"EIV covariance source {key} is required")
    provenance = specification.get("provenance")
    if not isinstance(provenance, dict):
        raise ValueError("EIV covariance provenance must be an object")
    for key in ("record_id", "code_revision"):
        if not isinstance(provenance.get(key), str) or not provenance[key].strip():
            raise ValueError(f"EIV covariance provenance.{key} is required")

    return covariance, {
        "method": "latent_position_generalized_least_squares",
        "covariance_spec_sha256": specification_sha256,
        "source_data_sha256": data_sha256,
        "measurement_ids": list(subset["measurement_id"]),
        "row_component_order": expected_order,
        "source": source,
        "provenance": provenance,
    }


def _joint_evaluation_uncertainty(
    joint_spec: dict,
    model: str,
    model_spec: dict,
    points_m: np.ndarray,
    measurement_ids: list[str],
    parameters: np.ndarray,
    parameter_covariance: np.ndarray | None,
    sigma_position_m: np.ndarray | None,
    method: str,
    sample_count: int,
    seed: int,
) -> dict:
    if len(points_m) > MAX_JOINT_UNCERTAINTY_POINTS:
        raise ValueError(
            f"Joint uncertainty supports at most {MAX_JOINT_UNCERTAINTY_POINTS} "
            "evaluation points per run"
        )
    if len(measurement_ids) != len(points_m):
        raise ValueError("Measurement IDs and evaluation points must have matching lengths")
    parameters = np.asarray(parameters, dtype=float)
    if parameters.shape != (3,) or not np.all(np.isfinite(parameters)):
        raise ValueError("Frozen model parameter vector must contain three finite values")
    if not isinstance(joint_spec, dict):
        raise ValueError("Joint uncertainty specification must be an object")
    expected_variable_count = 3 + 3 * len(points_m)
    if not isinstance(joint_spec.get("variables"), list) or len(
        joint_spec["variables"]
    ) != expected_variable_count:
        raise ValueError(
            "Joint uncertainty variables must contain exactly the fitted model "
            "parameters and selected observation coordinates"
        )
    if not isinstance(joint_spec.get("sources"), list) or len(joint_spec["sources"]) != 2:
        raise ValueError(
            "Joint evaluation requires exactly two source records"
        )

    normalized = validate_joint_spec(joint_spec)
    if {source["id"] for source in normalized["sources"]} != {
        "fitted_parameters", "observation_positions",
    }:
        raise ValueError(
            "Joint evaluation requires exactly the fitted_parameters and "
            "observation_positions source records"
        )
    parameter_key = "moment_Am2" if model == "point_dipole" else "magnetization_Am"
    parameter_names = (
        ("moment_x", "moment_y", "moment_z")
        if model == "point_dipole"
        else ("magnetization_x", "magnetization_y", "magnetization_z")
    )
    parameter_unit = "A m^2" if model == "point_dipole" else "A/m"
    expected_variables = []
    for index, name in enumerate(parameter_names):
        expected_variables.append({
            "id": f"parameter:{name}",
            "role": "model_parameter",
            "unit": parameter_unit,
            "frame": "global",
            "source_id": "fitted_parameters",
            "value": float(parameters[index]),
        })
    for point, measurement_id in zip(points_m, measurement_ids):
        for axis_index, axis in enumerate(("x", "y", "z")):
            expected_variables.append({
                "id": f"position:{measurement_id}:{axis}_m",
                "role": "observation_position",
                "unit": "m",
                "frame": "global",
                "source_id": "observation_positions",
                "value": float(point[axis_index]),
            })

    variable_specs = normalized["variables"]
    if len(variable_specs) != len(expected_variables):
        raise ValueError(
            "Joint uncertainty variables must contain exactly the fitted model "
            "parameters and selected observation coordinates"
        )
    for index, (actual, expected) in enumerate(zip(variable_specs, expected_variables)):
        for key in ("id", "role", "unit", "frame", "source_id"):
            if actual[key] != expected[key]:
                raise ValueError(
                    f"Joint uncertainty variable {index} has an unexpected {key}"
                )
        if actual["value"] != expected["value"]:
            raise ValueError(
                f"Joint uncertainty value does not exactly match the frozen "
                f"evaluation input: {expected['id']}"
            )

    covariance = normalized["covariance"]
    fitted_covariance = np.zeros((3, 3), dtype=float)
    if parameter_covariance is not None:
        fitted_covariance = np.asarray(parameter_covariance, dtype=float)
        if fitted_covariance.shape != (3, 3) or not np.all(np.isfinite(fitted_covariance)):
            raise ValueError("Fitted parameter covariance must be a finite 3-by-3 matrix")
    if not _covariance_matches(covariance[:3, :3], fitted_covariance):
        raise ValueError(
            "Joint covariance fitted-parameter marginal must match the frozen "
            "parameter artifact"
        )

    if sigma_position_m is not None:
        sigma_position_m = np.asarray(sigma_position_m, dtype=float)
        if sigma_position_m.shape != points_m.shape:
            raise ValueError("Position uncertainties must match selected evaluation points")
        for point_index, sigma in enumerate(sigma_position_m):
            start = 3 + point_index * 3
            position_block = covariance[start:start + 3, start:start + 3]
            if not _covariance_matches(np.diag(position_block), np.square(sigma)):
                raise ValueError(
                    "Joint covariance position marginal must match the selected "
                    f"measurement uncertainties: {measurement_ids[point_index]}"
                )

    def predictor(candidate_state):
        candidate_parameters = candidate_state[:3]
        candidate_points = candidate_state[3:].reshape((-1, 3))
        return _predict(
            model, candidate_points, model_spec,
            {parameter_key: candidate_parameters},
        )

    if method == "linearized":
        result = propagate_joint(predictor, joint_spec)
    elif method == "monte_carlo":
        if not isinstance(sample_count, int) or sample_count < 2:
            raise ValueError("Joint Monte Carlo requires at least two samples")
        if sample_count > MAX_JOINT_UNCERTAINTY_SAMPLES:
            raise ValueError(
                f"Joint Monte Carlo is limited to {MAX_JOINT_UNCERTAINTY_SAMPLES} samples"
            )
        result = propagate_joint_monte_carlo(
            predictor, joint_spec, sample_count=sample_count, seed=seed,
        )
    else:
        raise ValueError("Unsupported joint uncertainty method")
    result.update({
        "scope": "frozen_model_parameters_and_held_out_positions",
        "measurement_ids": list(measurement_ids),
        "parameter_covariance_source": "fitted_parameter_artifact",
    })
    return result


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
              magnet_id: str, model: str = "point_dipole",
              measurement_covariance_path: str | Path | None = None,
              eiv_covariance_path: str | Path | None = None) -> dict:
    if model not in {"point_dipole", "uniform_prism_exterior"}:
        raise ValueError("model must be 'point_dipole' or 'uniform_prism_exterior'")
    if measurement_covariance_path is not None and eiv_covariance_path is not None:
        raise ValueError(
            "Choose either --measurement-covariance or --eiv-covariance, not both"
        )
    data = load_measurements(data_path)
    subset = select(data, magnet_id, "calibration")
    spec = _magnet(read_magnet_config(magnet_config_path), magnet_id)
    data_sha256 = _sha256(data_path)
    measurement_covariance = None
    covariance_metadata = None
    eiv_covariance = None
    eiv_metadata = None
    if eiv_covariance_path is not None:
        eiv_covariance, eiv_metadata = _load_eiv_covariance(
            eiv_covariance_path, subset, data_sha256,
        )
    elif measurement_covariance_path is not None:
        measurement_covariance, covariance_metadata = (
            _load_calibration_measurement_covariance(
                measurement_covariance_path, subset, data_sha256,
            )
        )

    if model == "point_dipole":
        fit_covariance = measurement_covariance
        if eiv_covariance is not None:
            field_indices = np.asarray([
                6 * row + 3 + component
                for row in range(len(subset["measurement_id"]))
                for component in range(3)
            ])
            fit_covariance = eiv_covariance[np.ix_(field_indices, field_indices)]
        fit = fit_moment(subset["points_m"], subset["measured_B_T"],
                         spec["center_m"], subset["sigma_B_T"],
                         measurement_covariance_T2=fit_covariance)
        if eiv_covariance is not None:
            position_scale = float(np.median(np.linalg.norm(
                subset["points_m"] - spec["center_m"][None, :], axis=1,
            )))
            eiv_fit = fit_latent_positions(
                subset["points_m"], subset["measured_B_T"], eiv_covariance,
                np.asarray(fit["moment_Am2"]),
                lambda points, parameters: dipole_field(
                    points, spec["center_m"], parameters,
                ),
                lambda points: dipole_design_matrix(points, spec["center_m"]),
                position_scale,
            )
            fit.update({
                "moment_Am2": eiv_fit["parameters"],
                "predicted_B_T": eiv_fit["predicted_B_T"],
                "moment_covariance_Am4": eiv_fit["parameter_covariance"],
                "measurement_covariance_chi_square": eiv_fit["objective"],
                "measurement_covariance_degrees_of_freedom": eiv_fit["degrees_of_freedom"],
                "measurement_covariance_reduced_chi_square": eiv_fit["reduced_chi_square"],
                "covariance_interpretation": (
                    "Local latent-position GLS covariance conditional on fixed "
                    "magnet geometry and supplied full joint observation covariance."
                ),
            })
            eiv_metadata.update(eiv_fit)
        predicted = fit["predicted_B_T"]
        moment = np.asarray(fit["moment_Am2"])
        fitted_parameters = 3
        model_parameters = {
            "moment_Am2": moment.tolist(),
            "moment_magnitude_Am2": float(np.linalg.norm(moment)),
        }
    else:
        _require_prism_geometry(spec, magnet_id)
        fit_covariance = measurement_covariance
        if eiv_covariance is not None:
            field_indices = np.asarray([
                6 * row + 3 + component
                for row in range(len(subset["measurement_id"]))
                for component in range(3)
            ])
            fit_covariance = eiv_covariance[np.ix_(field_indices, field_indices)]
        fit = fit_magnetization(
            subset["points_m"], subset["measured_B_T"], spec["center_m"],
            spec["dimensions_m"], subset["sigma_B_T"],
            spec["rotation_global_from_local"],
            measurement_covariance_T2=fit_covariance,
        )
        if eiv_covariance is not None:
            position_scale = float(np.max(spec["dimensions_m"]))
            eiv_fit = fit_latent_positions(
                subset["points_m"], subset["measured_B_T"], eiv_covariance,
                np.asarray(fit["magnetization_Am"]),
                lambda points, parameters: prism_field(
                    points, spec["center_m"], spec["dimensions_m"],
                    parameters, spec["rotation_global_from_local"],
                ),
                lambda points: prism_design_matrix(
                    points, spec["center_m"], spec["dimensions_m"],
                    spec["rotation_global_from_local"],
                ),
                position_scale,
            )
            fit.update({
                "magnetization_Am": eiv_fit["parameters"],
                "predicted_B_T": eiv_fit["predicted_B_T"],
                "magnetization_covariance_A2m2": eiv_fit["parameter_covariance"],
                "measurement_covariance_chi_square": eiv_fit["objective"],
                "measurement_covariance_degrees_of_freedom": eiv_fit["degrees_of_freedom"],
                "measurement_covariance_reduced_chi_square": eiv_fit["reduced_chi_square"],
                "covariance_interpretation": (
                    "Local latent-position GLS covariance conditional on fixed "
                    "magnet geometry and supplied full joint observation covariance."
                ),
            })
            eiv_metadata.update(eiv_fit)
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

    fit_metrics = calculate(
        subset["measured_B_T"], predicted,
        None if eiv_covariance is not None else subset["sigma_B_T"],
        fitted_parameters=fitted_parameters,
    )
    result = {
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
        "source_data_sha256": data_sha256,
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
    if covariance_metadata is not None:
        covariance_metadata.update({
            "correlated_chi_square": fit["measurement_covariance_chi_square"],
            "degrees_of_freedom": fit["measurement_covariance_degrees_of_freedom"],
            "reduced_chi_square": fit["measurement_covariance_reduced_chi_square"],
            "calibration_fit_metrics_scope": (
                "Separate component-wise diagnostics only; correlated GLS fit "
                "diagnostics are reported in this covariance metadata."
            ),
        })
        result["measurement_covariance_input"] = covariance_metadata
    if eiv_metadata is not None:
        result["errors_in_variables"] = eiv_metadata
    return result


def evaluate(data_path: str | Path, params_path: str | Path,
             magnet_id: str, split: str,
             distance_bin_edges_m: list[float] | None = None,
             spatial_bin_edges_m=None, uncertainty_method="linearized",
             uncertainty_samples=1000, uncertainty_seed=2026,
             joint_uncertainty_path: str | Path | None = None) -> dict:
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
    parameter_key = "moment_Am2" if model == "point_dipole" else "magnetization_Am"
    parameter_covariance = params.get("identifiability", {}).get("parameter_covariance")
    if joint_uncertainty_path is None:
        prediction_uncertainty = _prediction_uncertainty(
            model, subset["points_m"], spec, params,
            parameter_covariance, subset.get("sigma_position_m"),
            uncertainty_method, uncertainty_samples, uncertainty_seed,
        )
    else:
        joint_spec, joint_spec_sha256 = _load_bounded_json_object(
            joint_uncertainty_path, "Joint uncertainty specification"
        )
        prediction_uncertainty = _joint_evaluation_uncertainty(
            joint_spec, model, spec, subset["points_m"],
            list(subset["measurement_id"]), np.asarray(params[parameter_key], dtype=float),
            parameter_covariance, subset.get("sigma_position_m"),
            uncertainty_method, uncertainty_samples, uncertainty_seed,
        )
        prediction_uncertainty["joint_spec_sha256"] = joint_spec_sha256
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
        "prediction_uncertainty": prediction_uncertainty,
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
