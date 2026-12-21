"""Joint, correlated uncertainty propagation for arbitrary magnetic-field state vectors.

The caller defines a complete state vector and predictor. This allows fit
parameters, magnet geometry, magnetization, sensor calibration and probe
coordinates to share one covariance matrix, including cross-covariances.
"""
from __future__ import annotations

import numpy as np


def validate_joint_spec(spec: dict) -> dict:
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        raise ValueError("joint uncertainty spec must use schema_version=1")
    variables = spec.get("variables")
    sources = spec.get("sources")
    provenance = spec.get("provenance")
    if not isinstance(variables, list) or not variables:
        raise ValueError("variables must be a non-empty ordered list")
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a non-empty list")
    if not isinstance(provenance, dict):
        raise ValueError("provenance must be an object")

    source_map = {}
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("each source must be an object")
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip() or source_id in source_map:
            raise ValueError("source ids must be non-empty and unique")
        for key in ("kind", "evidence_status", "record_ref"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                raise ValueError(f"source {source_id}: {key} is required")
        source_map[source_id] = source

    ids = []
    values = []
    scales = []
    for variable in variables:
        if not isinstance(variable, dict):
            raise ValueError("each variable must be an object")
        variable_id = variable.get("id")
        if not isinstance(variable_id, str) or not variable_id.strip() or variable_id in ids:
            raise ValueError("variable ids must be non-empty and unique")
        ids.append(variable_id)
        for key in ("role", "unit", "frame", "source_id"):
            if not isinstance(variable.get(key), str) or not variable[key].strip():
                raise ValueError(f"variable {variable_id}: {key} is required")
        if variable["source_id"] not in source_map:
            raise ValueError(f"variable {variable_id}: unknown source_id")
        try:
            value = float(variable.get("value"))
            scale = float(variable.get("characteristic_scale"))
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"variable {variable_id}: value and characteristic_scale must be numeric"
            ) from exc
        if not np.isfinite(value) or not np.isfinite(scale) or scale <= 0:
            raise ValueError(f"variable {variable_id}: value and positive characteristic_scale must be finite")
        values.append(value)
        scales.append(scale)

    try:
        covariance = np.asarray(spec.get("covariance"), dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("covariance must be a numeric matrix") from exc
    count = len(variables)
    if covariance.shape != (count, count) or not np.all(np.isfinite(covariance)):
        raise ValueError("covariance must be a finite NxN matrix in variables-list order")
    # Covariance entries have different physical units (unit_i * unit_j).
    # A single matrix-wide absolute tolerance can therefore hide material
    # asymmetry or invalid zero-variance cross-covariances in small-scale rows.
    symmetry_scale = np.maximum(np.abs(covariance), np.abs(covariance.T))
    symmetry_tolerance = 1e-10 * symmetry_scale + np.finfo(float).tiny
    if np.any(np.abs(covariance - covariance.T) > symmetry_tolerance):
        raise ValueError("joint covariance must be symmetric")
    covariance = 0.5 * (covariance + covariance.T)
    diagonal = np.diag(covariance)
    if np.any(diagonal < 0.0):
        raise ValueError("joint covariance diagonal cannot be negative")
    standard = np.sqrt(diagonal)
    active = standard > 0.0
    if np.any(~active):
        inactive_rows = covariance[~active, :]
        if np.any(inactive_rows != 0.0):
            raise ValueError("zero-variance variables must have zero covariance with every variable")
    if np.any(active):
        denom = np.outer(standard[active], standard[active])
        correlation = covariance[np.ix_(active, active)] / denom
        if float(np.min(np.linalg.eigvalsh(correlation))) < -1e-10:
            raise ValueError("joint covariance must be positive semidefinite")
    for key in ("record_id", "code_revision"):
        if not isinstance(provenance.get(key), str) or not provenance[key].strip():
            raise ValueError(f"provenance.{key} is required")

    return {
        "state": np.asarray(values, dtype=float),
        "scales": np.asarray(scales, dtype=float),
        "covariance": covariance,
        "variable_ids": ids,
        "variables": variables,
        "sources": sources,
        "provenance": provenance,
    }


def _evaluate(predictor, state):
    value = np.asarray(predictor(np.asarray(state, dtype=float)), dtype=float)
    if value.ndim != 2 or value.shape[1] != 3 or len(value) == 0 or not np.all(np.isfinite(value)):
        raise ValueError("predictor must return a finite non-empty (N, 3) B-field array")
    return value


def _marginal_blocks(full_covariance: np.ndarray, point_count: int) -> np.ndarray:
    reshaped = full_covariance.reshape(point_count, 3, point_count, 3)
    return np.stack([reshaped[index, :, index, :] for index in range(point_count)])


def propagate_joint(predictor, spec: dict, relative_step: float = 1e-5) -> dict:
    """First-order propagation using one complete correlated input covariance."""
    normalized = validate_joint_spec(spec)
    if not np.isfinite(relative_step) or relative_step <= 0:
        raise ValueError("relative_step must be positive and finite")
    state = normalized["state"]
    covariance = normalized["covariance"]
    baseline = _evaluate(predictor, state)
    point_count = len(baseline)
    jacobian = np.empty((point_count, 3, len(state)), dtype=float)
    for index in range(len(state)):
        step = relative_step * max(abs(float(state[index])), float(normalized["scales"][index]))
        plus, minus = state.copy(), state.copy()
        plus[index] += step
        minus[index] -= step
        jacobian[:, :, index] = (
            _evaluate(predictor, plus) - _evaluate(predictor, minus)
        ) / (2.0 * step)
    flattened = jacobian.reshape(point_count * 3, len(state))
    full_covariance = flattened @ covariance @ flattened.T
    full_covariance = 0.5 * (full_covariance + full_covariance.T)
    marginal = _marginal_blocks(full_covariance, point_count)
    diagonal = np.diagonal(marginal, axis1=1, axis2=2)
    scale = np.maximum(np.max(np.abs(marginal), axis=(1, 2)), np.finfo(float).tiny)
    if np.any(diagonal < -1e-10 * scale[:, None]):
        raise ArithmeticError("joint propagation produced a materially negative variance")
    sigma = np.sqrt(np.maximum(diagonal, 0.0))
    return {
        "schema_version": 1,
        "evidence_status": "JOINT_CORRELATED_LINEARIZED_UNCERTAINTY",
        "method": "central_finite_difference_full_joint_covariance",
        "variable_ids": normalized["variable_ids"],
        "source_ids": [source["id"] for source in normalized["sources"]],
        "provenance": normalized["provenance"],
        "field_mean_T": baseline.tolist(),
        "field_covariance_T2": marginal.tolist(),
        "full_output_covariance_T2": full_covariance.tolist(),
        "field_sigma_T": sigma.tolist(),
        "interval_1sigma_T": {
            "lower": (baseline - sigma).tolist(),
            "upper": (baseline + sigma).tolist(),
        },
        "interval_2sigma_T": {
            "lower": (baseline - 2.0 * sigma).tolist(),
            "upper": (baseline + 2.0 * sigma).tolist(),
        },
        "warning": "Local linearization; validity depends on the supplied joint covariance, finite-difference stability and predictor.",
    }


def propagate_joint_monte_carlo(
    predictor, spec: dict, sample_count: int = 2000, seed: int = 2026,
    minimum_valid_fraction: float = 0.95,
) -> dict:
    """Seeded multivariate Monte Carlo using the full correlated input state."""
    normalized = validate_joint_spec(spec)
    if not isinstance(sample_count, int) or sample_count < 2:
        raise ValueError("sample_count must be an integer >= 2")
    if not np.isfinite(minimum_valid_fraction) or not 0.0 < minimum_valid_fraction <= 1.0:
        raise ValueError("minimum_valid_fraction must be in (0, 1]")
    rng = np.random.default_rng(seed)
    samples = []
    invalid = 0
    for state in rng.multivariate_normal(
        normalized["state"], normalized["covariance"], size=sample_count,
        check_valid="raise",
    ):
        try:
            samples.append(_evaluate(predictor, state))
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            invalid += 1
    valid = len(samples)
    fraction = valid / sample_count
    result = {
        "schema_version": 1,
        "evidence_status": (
            "JOINT_CORRELATED_MONTE_CARLO_UNCERTAINTY"
            if fraction >= minimum_valid_fraction
            else "INSUFFICIENT_VALID_MONTE_CARLO_SAMPLES"
        ),
        "method": "seeded_multivariate_normal_full_joint_covariance",
        "seed": int(seed),
        "requested_samples": sample_count,
        "valid_samples": valid,
        "invalid_samples": invalid,
        "valid_fraction": float(fraction),
        "variable_ids": normalized["variable_ids"],
        "source_ids": [source["id"] for source in normalized["sources"]],
        "provenance": normalized["provenance"],
    }
    if valid:
        array = np.asarray(samples, dtype=float)
        flattened = array.reshape(valid, -1)
        mean = np.mean(array, axis=0)
        full_covariance = (
            np.cov(flattened, rowvar=False, ddof=1)
            if valid > 1 else np.zeros((flattened.shape[1], flattened.shape[1]))
        )
        full_covariance = np.atleast_2d(full_covariance)
        marginal = _marginal_blocks(full_covariance, array.shape[1])
        sigma = np.sqrt(np.maximum(np.diagonal(marginal, axis1=1, axis2=2), 0.0))
        lower, median, upper = np.percentile(array, [2.5, 50.0, 97.5], axis=0)
        result.update({
            "field_mean_T": mean.tolist(),
            "field_covariance_T2": marginal.tolist(),
            "full_output_covariance_T2": full_covariance.tolist(),
            "field_sigma_T": sigma.tolist(),
            "interval_95pct_T": {
                "lower": lower.tolist(),
                "median": median.tolist(),
                "upper": upper.tolist(),
            },
        })
    else:
        result.update({
            "field_mean_T": None,
            "field_covariance_T2": None,
            "full_output_covariance_T2": None,
            "field_sigma_T": None,
            "interval_95pct_T": None,
        })
    return result
