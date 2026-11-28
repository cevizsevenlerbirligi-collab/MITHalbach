"""Independent volume-integral quadrature for exterior prism fields.

This solver integrates the dipole kernel over a uniformly magnetized volume
using tensor-product Gauss-Legendre quadrature. It is numerically independent
of the face surface-charge solvers, while retaining the same uniform-M
physical assumption.
"""
from __future__ import annotations

import numpy as np

from .dipole import MU0


def _rotation_matrix(value):
    if value is None:
        return np.eye(3)
    rotation = np.asarray(value, dtype=float)
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        raise ValueError("rotation must be a finite 3x3 matrix")
    if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
            or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)):
        raise ValueError("rotation must be a proper orthonormal matrix")
    return rotation


def field(points_global_m, center_global_m, dimensions_m, magnetization_global_Am,
          rotation_global_from_local=None, order=16):
    """Return exterior B [T] using a volume integral and Gauss-Legendre nodes."""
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
    if not isinstance(order, int) or order < 4:
        raise ValueError("order must be an integer >= 4")

    rotation = _rotation_matrix(rotation_global_from_local)
    local_points = (points - center) @ rotation
    local_magnetization = rotation.T @ magnetization
    half = dimensions / 2.0
    tolerance = 64.0 * np.finfo(float).eps * float(np.max(dimensions))

    for point in local_points:
        inside = np.all(np.abs(point) < half - tolerance)
        on_surface = False
        for axis in range(3):
            other = [index for index in range(3) if index != axis]
            on_plane = abs(abs(point[axis]) - half[axis]) <= tolerance
            within_face = all(abs(point[index]) <= half[index] + tolerance for index in other)
            if on_plane and within_face:
                on_surface = True
                break
        if inside:
            raise ValueError("Volume-integral exterior solver does not accept interior points")
        if on_surface:
            raise ValueError("Volume-integral field on prism surface is unsupported")

    nodes, weights = np.polynomial.legendre.leggauss(order)
    axes = [nodes * half[index] for index in range(3)]
    axis_weights = [weights * half[index] for index in range(3)]
    xx, yy, zz = np.meshgrid(*axes, indexing="ij")
    sources = np.column_stack((xx.ravel(), yy.ravel(), zz.ravel()))
    volume_weights = np.einsum(
        "i,j,k->ijk", axis_weights[0], axis_weights[1], axis_weights[2]
    ).ravel()

    result_local = np.empty((len(points), 3), dtype=float)
    prefactor = MU0 / (4.0 * np.pi)
    for index, point in enumerate(local_points):
        displacement = point[None, :] - sources
        radius_squared = np.sum(displacement * displacement, axis=1)
        if np.any(radius_squared <= 0.0):
            raise ValueError("Singular source/observation coincidence in volume integral")
        projection = displacement @ local_magnetization
        inverse_r3 = radius_squared ** -1.5
        kernel = (
            3.0 * projection[:, None] * displacement * inverse_r3[:, None] / radius_squared[:, None]
            - local_magnetization[None, :] * inverse_r3[:, None]
        )
        result_local[index] = prefactor * np.sum(
            kernel * volume_weights[:, None], axis=0
        )
    return result_local @ rotation.T


def convergence_report(points_global_m, center_global_m, dimensions_m,
                       magnetization_global_Am, orders=(8, 12, 16, 24),
                       rotation_global_from_local=None):
    if len(orders) < 2 or any(not isinstance(n, int) or n < 4 for n in orders):
        raise ValueError("need at least two quadrature orders, each >= 4")
    if tuple(sorted(set(orders))) != tuple(orders):
        raise ValueError("orders must increase uniquely")
    values = [
        field(points_global_m, center_global_m, dimensions_m,
              magnetization_global_Am, rotation_global_from_local, order)
        for order in orders
    ]
    comparisons = []
    for index in range(1, len(values)):
        difference = values[index] - values[index - 1]
        comparisons.append({
            "from_order": orders[index - 1],
            "to_order": orders[index],
            "max_abs_component_change_T": float(np.max(np.abs(difference))),
            "rms_vector_change_T": float(np.sqrt(np.mean(np.sum(difference ** 2, axis=1)))),
        })
    return {
        "orders": list(orders),
        "comparisons": comparisons,
        "note": "Convergence is geometry- and point-dependent; compare against a declared tolerance.",
    }
