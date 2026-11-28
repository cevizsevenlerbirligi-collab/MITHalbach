"""First-order covariance propagation for magnetic-field predictions.

The engine propagates parameter, position and optional measurement covariance
through a caller-supplied deterministic field predictor using central
finite-difference Jacobians. It is a local linear approximation, not a
Monte Carlo result or experimental uncertainty validation.
"""
from __future__ import annotations

import numpy as np


def _covariance(value, shape, name):
    if value is None:
        return None
    cov = np.asarray(value, dtype=float)
    if cov.shape != shape or not np.all(np.isfinite(cov)):
        raise ValueError(f"{name} must be finite with shape {shape}")
    scale = max(float(np.linalg.norm(cov, ord=2)), np.finfo(float).tiny)
    tolerance = 1e-10 * scale
    if not np.allclose(cov, cov.T, rtol=1e-10, atol=tolerance):
        raise ValueError(f"{name} must be symmetric")
    cov = 0.5 * (cov + cov.T)
    if float(np.min(np.linalg.eigvalsh(cov))) < -tolerance:
        raise ValueError(f"{name} must be positive semidefinite")
    return cov


def _broadcast_covariance(value, n, name):
    if value is None:
        return None
    cov = np.asarray(value, dtype=float)
    if cov.shape == (3, 3):
        cov = np.broadcast_to(cov, (n, 3, 3)).copy()
    if cov.shape != (n, 3, 3):
        raise ValueError(f"{name} must have shape (3, 3) or (N, 3, 3)")
    return np.stack([_covariance(item, (3, 3), name) for item in cov])


def propagate(predictor, parameters, points_m, parameter_covariance=None,
              position_covariance_m2=None, measurement_covariance_T2=None,
              relative_step=1e-5, position_step_scale_m=None) -> dict:
    """Propagate covariance to B at each point.

    predictor(points_m, parameters) must return a finite (N, 3) array.
    At least one covariance source must be supplied. Covariance sources are
    assumed mutually independent; cross-covariance terms are not represented.
    """
    params = np.asarray(parameters, dtype=float)
    points = np.asarray(points_m, dtype=float)
    if params.ndim != 1 or len(params) == 0 or not np.all(np.isfinite(params)):
        raise ValueError("parameters must be a non-empty finite 1D vector")
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_m must be a non-empty finite (N, 3) array")
    if not np.isfinite(relative_step) or relative_step <= 0:
        raise ValueError("relative_step must be positive and finite")

    cp = _covariance(parameter_covariance, (len(params), len(params)),
                     "parameter_covariance")
    cx = _broadcast_covariance(position_covariance_m2, len(points),
                               "position_covariance_m2")
    cm = _broadcast_covariance(measurement_covariance_T2, len(points),
                               "measurement_covariance_T2")
    if cp is None and cx is None and cm is None:
        raise ValueError("At least one covariance source must be supplied")

    def evaluate(x, p):
        value = np.asarray(predictor(x, p), dtype=float)
        if value.shape != (len(points), 3) or not np.all(np.isfinite(value)):
            raise ValueError("predictor must return a finite array with shape (N, 3)")
        return value

    baseline = evaluate(points, params)
    n, p_count = len(points), len(params)
    if position_step_scale_m is None:
        position_scale = max(float(np.max(np.ptp(points, axis=0))), 1e-6)
    else:
        position_scale = float(position_step_scale_m)
        if not np.isfinite(position_scale) or position_scale <= 0:
            raise ValueError("position_step_scale_m must be positive and finite")
    point_reference = np.mean(points, axis=0)
    jp = np.zeros((n, 3, p_count), dtype=float)
    jx = np.zeros((n, 3, 3), dtype=float)

    if cp is not None:
        for j in range(p_count):
            step = relative_step * max(abs(float(params[j])), 1e-8)
            plus, minus = params.copy(), params.copy()
            plus[j] += step
            minus[j] -= step
            jp[:, :, j] = (evaluate(points, plus) - evaluate(points, minus)) / (2.0 * step)

    if cx is not None:
        for i in range(n):
            for j in range(3):
                local_scale = max(abs(float(points[i, j] - point_reference[j])), position_scale)
                step = relative_step * local_scale
                plus, minus = points.copy(), points.copy()
                plus[i, j] += step
                minus[i, j] -= step
                bp, bm = evaluate(plus, params), evaluate(minus, params)
                jx[i, :, j] = (bp[i] - bm[i]) / (2.0 * step)

    total = np.zeros((n, 3, 3), dtype=float)
    if cp is not None:
        total += np.einsum("nip,pq,njq->nij", jp, cp, jp)
    if cx is not None:
        total += np.einsum("nij,njk,nlk->nil", jx, cx, jx)
    if cm is not None:
        total += cm
    total = 0.5 * (total + np.swapaxes(total, 1, 2))

    diagonal = np.diagonal(total, axis1=1, axis2=2)
    # Permit only round-off-sized negative diagonal entries after PSD sums.
    scale = np.maximum(np.max(np.abs(total), axis=(1, 2)), np.finfo(float).tiny)
    if np.any(diagonal < -1e-10 * scale[:, None]):
        raise ArithmeticError("Propagated covariance has a materially negative variance")
    sigma = np.sqrt(np.maximum(diagonal, 0.0))
    return {
        "schema_version": 1,
        "evidence_status": "LINEARIZED_PREDICTION_UNCERTAINTY",
        "method": "central_finite_difference_jacobians",
        "assumed_independent_sources": [
            name for name, value in (
                ("parameter_covariance", cp),
                ("position_covariance_m2", cx),
                ("measurement_covariance_T2", cm),
            ) if value is not None
        ],
        "field_covariance_T2": total.tolist(),
        "field_sigma_T": sigma.tolist(),
        "interval_1sigma_T": {
            "lower": (baseline - sigma).tolist(),
            "upper": (baseline + sigma).tolist(),
        },
        "interval_2sigma_T": {
            "lower": (baseline - 2.0 * sigma).tolist(),
            "upper": (baseline + 2.0 * sigma).tolist(),
        },
        "warning": (
            "First-order local propagation. Assumes supplied covariance sources "
            "are valid and mutually independent; nonlinear effects and cross-covariances "
            "may require Monte Carlo or a joint covariance model."
        ),
    }


def propagate_monte_carlo(predictor, parameters, points_m, parameter_covariance=None,
                          position_covariance_m2=None, measurement_covariance_T2=None,
                          sample_count=1000, seed=2026,
                          minimum_valid_fraction=0.95) -> dict:
    """Propagate nonlinear prediction uncertainty by seeded Monte Carlo sampling.

    Parameter, per-point position and optional measurement covariance sources
    are sampled independently. Invalid geometry/solver samples are counted.
    """
    params = np.asarray(parameters, dtype=float)
    points = np.asarray(points_m, dtype=float)
    if params.ndim != 1 or len(params) == 0 or not np.all(np.isfinite(params)):
        raise ValueError("parameters must be a non-empty finite 1D vector")
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_m must be a non-empty finite (N, 3) array")
    if not isinstance(sample_count, int) or sample_count < 2:
        raise ValueError("sample_count must be an integer >= 2")
    if (not np.isfinite(minimum_valid_fraction) or
            not 0.0 < minimum_valid_fraction <= 1.0):
        raise ValueError("minimum_valid_fraction must be in (0, 1]")

    cp = _covariance(parameter_covariance, (len(params), len(params)),
                     "parameter_covariance")
    cx = _broadcast_covariance(position_covariance_m2, len(points),
                               "position_covariance_m2")
    cm = _broadcast_covariance(measurement_covariance_T2, len(points),
                               "measurement_covariance_T2")
    if cp is None and cx is None and cm is None:
        raise ValueError("At least one covariance source must be supplied")

    rng = np.random.default_rng(seed)
    samples = []
    invalid = 0
    for _ in range(sample_count):
        sampled_parameters = (
            params.copy() if cp is None
            else rng.multivariate_normal(params, cp, check_valid="raise")
        )
        sampled_points = points.copy()
        if cx is not None:
            for index in range(len(points)):
                sampled_points[index] = rng.multivariate_normal(
                    points[index], cx[index], check_valid="raise"
                )
        try:
            prediction = np.asarray(predictor(sampled_points, sampled_parameters), dtype=float)
            if prediction.shape != (len(points), 3) or not np.all(np.isfinite(prediction)):
                raise ValueError("predictor returned invalid shape or non-finite values")
            if cm is not None:
                for index in range(len(points)):
                    prediction[index] += rng.multivariate_normal(
                        np.zeros(3), cm[index], check_valid="raise"
                    )
            samples.append(prediction)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            invalid += 1

    valid = len(samples)
    result = {
        "schema_version": 1,
        "evidence_status": (
            "MONTE_CARLO_PREDICTION_UNCERTAINTY"
            if valid / sample_count >= minimum_valid_fraction
            else "INSUFFICIENT_VALID_MONTE_CARLO_SAMPLES"
        ),
        "method": "seeded_monte_carlo",
        "seed": int(seed),
        "requested_samples": sample_count,
        "valid_samples": valid,
        "invalid_samples": invalid,
        "valid_fraction": float(valid / sample_count),
        "assumed_independent_sources": [
            name for name, value in (
                ("parameter_covariance", cp),
                ("position_covariance_m2", cx),
                ("measurement_covariance_T2", cm),
            ) if value is not None
        ],
        "warning": (
            "Monte Carlo uses Gaussian input sampling and assumes covariance sources are independent. "
            "Invalid samples are counted. Input distributions, correlations and physical model assumptions "
            "must be justified independently."
        ),
    }
    if valid:
        array = np.asarray(samples, dtype=float)
        mean = np.mean(array, axis=0)
        covariance = np.zeros((len(points), 3, 3), dtype=float)
        if valid > 1:
            for index in range(len(points)):
                covariance[index] = np.cov(array[:, index, :], rowvar=False, ddof=1)
        sigma = np.sqrt(np.maximum(np.diagonal(covariance, axis1=1, axis2=2), 0.0))
        lower, median, upper = np.percentile(array, [2.5, 50.0, 97.5], axis=0)
        result.update({
            "field_mean_T": mean.tolist(),
            "field_covariance_T2": covariance.tolist(),
            "field_sigma_T": sigma.tolist(),
            "interval_95pct_T": {
                "lower": lower.tolist(),
                "median": median.tolist(),
                "upper": upper.tolist(),
            },
        })
    else:
        result["field_mean_T"] = None
        result["field_covariance_T2"] = None
        result["field_sigma_T"] = None
        result["interval_95pct_T"] = None
    return result
