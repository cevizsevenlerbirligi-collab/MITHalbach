"""Mesh-refinement and analytic-benchmark gates for external FEM samples.

Evaluates already parsed GetDP samples. Does not run FEM or claim physical evidence.
"""
from __future__ import annotations
import math
import numpy as np


def _finite_array(value, shape_tail, label):
    array = np.asarray(value, dtype=float)
    if array.ndim != len(shape_tail) + 1 or array.shape[1:] != shape_tail:
        raise ValueError(f"{label} must have shape (n, {', '.join(map(str, shape_tail))})")
    if array.shape[0] < 1 or not np.all(np.isfinite(array)):
        raise ValueError(f"{label} must contain finite, non-empty values")
    return array


def _positive_finite(value, label, allow_zero=False):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be numeric, not boolean")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} must be numeric") from exc
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{label} must be {qualifier} and finite")
    return number


def _error_summary(reference, estimate, denominator_floor=0.0):
    difference = estimate - reference
    vector_norm = np.linalg.norm(difference, axis=1)
    reference_norm = np.linalg.norm(reference, axis=1)
    return {
        "vector_rmse_T": float(np.sqrt(np.mean(vector_norm ** 2))),
        "vector_mae_T": float(np.mean(vector_norm)),
        "max_vector_error_T": float(np.max(vector_norm)),
        "component_rmse_T": np.sqrt(np.mean(difference ** 2, axis=0)).tolist(),
        "component_max_abs_error_T": np.max(np.abs(difference), axis=0).tolist(),
        "max_relative_vector_error": float(np.max(
            vector_norm / np.maximum(reference_norm, denominator_floor)
        )),
    }


def evaluate_mesh_refinement(
    mesh_levels, analytic_B_T, *, analytic_points_m, relative_permeability,
    max_mesh_change_relative, max_analytic_relative_error, absolute_tolerance_T,
    coordinate_tolerance_m=1e-10,
):
    """Evaluate >=3 coarse-to-fine FEM levels at identical global sample points.

    Each level mapping contains name, characteristic_size_m, points_m and
    predicted_B_T. Thresholds are mandatory and must be preregistered.
    """
    if not isinstance(mesh_levels, (list, tuple)) or len(mesh_levels) < 3:
        raise ValueError("mesh_levels must contain at least three coarse-to-fine levels")
    mesh_limit = _positive_finite(max_mesh_change_relative, "max_mesh_change_relative", True)
    analytic_limit = _positive_finite(max_analytic_relative_error, "max_analytic_relative_error", True)
    abs_tol = _positive_finite(absolute_tolerance_T, "absolute_tolerance_T")
    coord_tol = _positive_finite(coordinate_tolerance_m, "coordinate_tolerance_m")
    analytic = _finite_array(analytic_B_T, (3,), "analytic_B_T")
    analytic_points = _finite_array(analytic_points_m, (3,), "analytic_points_m")
    if analytic_points.shape != analytic.shape:
        raise ValueError("analytic_points_m count must match analytic_B_T")
    mu_r = _positive_finite(relative_permeability, "relative_permeability")
    if not math.isclose(mu_r, 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError(
            "analytic uniform-prism benchmark currently requires relative_permeability=1.0; "
            "a non-unit recoil permeability needs a matching analytic material model"
        )

    names, sizes, point_sets, fields = [], [], [], []
    for level in mesh_levels:
        if not isinstance(level, dict):
            raise ValueError("each mesh level must be a mapping")
        name = level.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("mesh level names must be non-empty and unique")
        size = _positive_finite(level.get("characteristic_size_m"), f"{name} characteristic_size_m")
        points = _finite_array(level.get("points_m"), (3,), f"{name} points_m")
        field = _finite_array(level.get("predicted_B_T"), (3,), f"{name} predicted_B_T")
        if points.shape != analytic.shape or field.shape != analytic.shape:
            raise ValueError(f"{name} point and field counts must match analytic_B_T")
        if point_sets and np.max(np.abs(points - point_sets[0])) > coord_tol:
            raise ValueError("all mesh levels must use identical global sample coordinates")
        names.append(name)
        sizes.append(size)
        point_sets.append(points)
        fields.append(field)

    if np.max(np.abs(point_sets[0] - analytic_points)) > coord_tol:
        raise ValueError("analytic_B_T must correspond to the same global sample coordinates as FEM levels")

    if any(sizes[i + 1] >= sizes[i] for i in range(len(sizes) - 1)):
        raise ValueError("characteristic_size_m must strictly decrease from coarse to fine")

    adjacent = []
    for i in range(len(fields) - 1):
        item = _error_summary(fields[i], fields[i + 1], abs_tol)
        item.update({"coarse_level": names[i], "fine_level": names[i + 1],
                     "coarse_size_m": sizes[i], "fine_size_m": sizes[i + 1]})
        adjacent.append(item)

    change = fields[-1] - fields[-2]
    change_norm = np.linalg.norm(change, axis=1)
    finest_norm = np.linalg.norm(fields[-1], axis=1)
    mesh_pass = bool(np.all(change_norm <= abs_tol + mesh_limit * finest_norm))

    analytic_error = fields[-1] - analytic
    analytic_norm = np.linalg.norm(analytic_error, axis=1)
    reference_norm = np.linalg.norm(analytic, axis=1)
    analytic_pass = bool(np.all(analytic_norm <= abs_tol + analytic_limit * reference_norm))

    return {
        "schema_version": 1,
        "evidence_status": "FEM_MESH_REFINEMENT_EVALUATED",
        "overall_gate": "PASS" if mesh_pass and analytic_pass else "FAIL",
        "mesh_convergence_gate": {
            "status": "PASS" if mesh_pass else "FAIL",
            "criterion": "per-point ||B_fine-B_previous|| <= abs_tol + relative_limit * ||B_fine||",
            "max_mesh_change_relative": mesh_limit,
            "absolute_tolerance_T": abs_tol,
            "max_finest_adjacent_vector_change_T": float(np.max(change_norm)),
            "max_finest_adjacent_relative_vector_change": float(np.max(
                change_norm / np.maximum(finest_norm, np.finfo(float).tiny)
            )),
        },
        "analytic_benchmark_gate": {
            "status": "PASS" if analytic_pass else "FAIL",
            "criterion": "per-point ||B_FEM_finest-B_analytic|| <= abs_tol + relative_limit * ||B_analytic||",
            "max_analytic_relative_error": analytic_limit,
            "absolute_tolerance_T": abs_tol,
            **_error_summary(analytic, fields[-1], abs_tol),
        },
        "mesh_levels": [{"name": n, "characteristic_size_m": s} for n, s in zip(names, sizes)],
        "adjacent_refinement_changes": adjacent,
        "sample_count": int(analytic.shape[0]),
        "sample_points_m": point_sets[-1].tolist(),
        "analytic_points_m": analytic_points.tolist(),
        "relative_permeability": mu_r,
        "limitations": [
            "Evaluates parsed FEM samples; does not execute Gmsh/GetDP.",
            "Numerical convergence and analytic agreement are not real-magnet experimental validation.",
            "This analytic uniform-prism gate is restricted to relative_permeability=1.0; non-unit recoil permeability requires a matching analytic material model.",
            "Finite air-domain and outer-boundary sensitivity require a separate study.",
            "Thresholds must be preregistered; they are not inferred from results.",
        ],
    }
