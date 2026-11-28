"""Three-formulation numerical cross-check for a uniformly magnetized prism.

The closed-form solution is the reference for numerical comparison. Surface
and volume quadrature are independently implemented integration formulations,
but all three retain the same uniform-magnetization physical assumption.
"""
from __future__ import annotations

import numpy as np

from .prism_analytic import field as analytic_field
from .prism import field as surface_field
from .prism_volume import field as volume_field


def _error_metrics(reference, prediction):
    residual = prediction - reference
    reference_norm = np.linalg.norm(reference, axis=1)
    residual_norm = np.linalg.norm(residual, axis=1)
    denominator = np.maximum(reference_norm, np.finfo(float).tiny)
    return {
        "vector_rmse_T": float(np.sqrt(np.mean(np.sum(residual ** 2, axis=1)))),
        "max_vector_error_T": float(np.max(residual_norm)),
        "mean_vector_error_T": float(np.mean(residual_norm)),
        "max_relative_vector_error": float(np.max(residual_norm / denominator)),
        "per_point_vector_error_T": residual_norm.tolist(),
        "per_point_relative_vector_error": (residual_norm / denominator).tolist(),
    }


def crosscheck_prism_solvers(points_global_m, center_global_m, dimensions_m,
                             magnetization_global_Am,
                             rotation_global_from_local=None,
                             surface_orders=(8, 12, 16, 24),
                             volume_orders=(8, 12, 16, 20),
                             relative_tolerance=1e-6):
    """Compare surface/volume quadrature with closed form at identical points."""
    points = np.asarray(points_global_m, dtype=float)
    center = np.asarray(center_global_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    magnetization = np.asarray(magnetization_global_Am, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be a non-empty finite (N, 3) array")
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("center_global_m must be a finite 3-vector")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")
    if magnetization.shape != (3,) or not np.all(np.isfinite(magnetization)):
        raise ValueError("magnetization_global_Am must be a finite 3-vector")
    for name, orders in (("surface_orders", surface_orders), ("volume_orders", volume_orders)):
        if (not isinstance(orders, (list, tuple)) or len(orders) == 0
                or any(not isinstance(order, int) or order < 4 for order in orders)
                or tuple(sorted(set(orders))) != tuple(orders)):
            raise ValueError(f"{name} must be a non-empty strictly increasing sequence of integers >= 4")
    tolerance = float(relative_tolerance)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("relative_tolerance must be finite and non-negative")

    reference = analytic_field(
        points, center, dimensions, magnetization, rotation_global_from_local
    )
    surface = []
    for order in surface_orders:
        prediction = surface_field(
            points, center, dimensions, magnetization,
            rotation_global_from_local, order,
        )
        surface.append({
            "order": order,
            **_error_metrics(reference, prediction),
        })
    volume = []
    for order in volume_orders:
        prediction = volume_field(
            points, center, dimensions, magnetization,
            rotation_global_from_local, order,
        )
        volume.append({
            "order": order,
            **_error_metrics(reference, prediction),
        })

    def final_gate(rows):
        final = rows[-1]
        return {
            "relative_tolerance": tolerance,
            "max_relative_error": final["max_relative_vector_error"],
            "passed": bool(final["max_relative_vector_error"] <= tolerance),
            "basis": "maximum pointwise vector error normalized by local reference-field magnitude",
        }

    return {
        "evidence_status": "NUMERICAL_SOLVER_CROSSCHECK",
        "reference_solver": "closed_form_rectangular_prism",
        "physical_assumption_shared_by_all_solvers": "uniform magnetization in a rectangular prism",
        "surface_quadrature": surface,
        "volume_quadrature": volume,
        "surface_final_order_gate": final_gate(surface),
        "volume_final_order_gate": final_gate(volume),
        "interpretation": (
            "Numerical implementation agreement only. The solvers do not independently "
            "validate the uniform-magnetization physical assumption or real-magnet accuracy."
        ),
    }
