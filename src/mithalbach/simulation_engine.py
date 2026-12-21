"""Unified, reproducible interface for the existing magnetic-field solvers."""
from __future__ import annotations

import numpy as np

from .multimagnet import field as multi_magnet_field


def evaluate_field(points_global_m, magnets, solver="analytic", order=16):
    """Evaluate Bx, By, Bz and |B| for a finite-prism magnet assembly.

    This function does not implement field equations. It validates the common
    result contract and delegates every vector component to the existing
    multi-magnet scientific engine.
    """
    points = np.asarray(points_global_m, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError("points_global_m must be a non-empty finite (N,3) array")
    if not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be a non-empty finite (N,3) array")

    vector = np.asarray(
        multi_magnet_field(points, magnets, solver=solver, order=order),
        dtype=float,
    )
    if vector.shape != points.shape or not np.all(np.isfinite(vector)):
        raise ValueError("scientific engine returned an invalid B-vector result")

    magnitude = np.linalg.norm(vector, axis=1)
    return {
        "coordinate_frame": "global_cartesian",
        "units": {"position": "m", "field": "T"},
        "points_m": points.copy(),
        "Bx_T": vector[:, 0].copy(),
        "By_T": vector[:, 1].copy(),
        "Bz_T": vector[:, 2].copy(),
        "B_magnitude_T": magnitude,
        "solver": solver,
        "superposition": "vector_sum_of_single_magnet_fields",
    }
