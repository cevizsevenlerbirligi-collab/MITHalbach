"""Uniformly magnetized rectangular-prism field via magnetic surface charge.

Observation points are batched to bound temporary memory. Batching never
changes the physical model or quadrature order.
"""
from __future__ import annotations

import numpy as np
from .dipole import MU0


def _rotation_matrix(value):
    if value is None:
        return np.eye(3)
    rotation = np.asarray(value, dtype=float)
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        raise ValueError("rotation must be finite 3x3")
    if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
            or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)):
        raise ValueError("rotation must be proper orthonormal")
    return rotation


def _point_batch_size(n_points, order, max_working_memory_mb, point_batch_size):
    if point_batch_size is not None:
        if isinstance(point_batch_size, bool) or not isinstance(point_batch_size, int) or point_batch_size < 1:
            raise ValueError("point_batch_size must be a positive integer")
        return min(n_points, point_batch_size)
    budget = float(max_working_memory_mb)
    if not np.isfinite(budget) or budget <= 0:
        raise ValueError("max_working_memory_mb must be positive and finite")
    bytes_per_point = 96 * order * order
    budget_bytes = int(budget * 1024 * 1024)
    if budget_bytes < bytes_per_point:
        raise ValueError(
            "Memory budget is below the estimated minimum for one observation point; "
            "increase max_working_memory_mb or reduce quadrature order"
        )
    return max(1, min(n_points, budget_bytes // bytes_per_point))


def field(points_global_m, center_global_m, dimensions_m, magnetization_global_Am,
          rotation_global_from_local=None, order=24,
          max_working_memory_mb=128.0, point_batch_size=None):
    """Return B [T] using six-face magnetic surface-charge quadrature.

    Dimensions are full side lengths in local x,y,z axes. The memory budget
    controls temporary-array batching only, not physical or numerical resolution.
    An explicit point_batch_size overrides the memory-derived batch size.
    The budget is an estimate, not an operating-system hard cap.
    """
    points = np.asarray(points_global_m, dtype=float)
    center = np.asarray(center_global_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    magnetization = np.asarray(magnetization_global_Am, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points must be a non-empty finite (N, 3) array")
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("center must be finite (3,)")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions must be positive (3,)")
    if magnetization.shape != (3,) or not np.all(np.isfinite(magnetization)):
        raise ValueError("magnetization must be finite (3,)")
    if isinstance(order, bool) or not isinstance(order, int) or order < 4:
        raise ValueError("order must be integer >= 4")

    rotation = _rotation_matrix(rotation_global_from_local)
    local_points = (points - center) @ rotation
    local_magnetization = rotation.T @ magnetization
    half = dimensions / 2.0
    tolerance = 64.0 * np.finfo(float).eps * float(np.max(dimensions))
    within = np.all(np.abs(local_points) <= half[None, :] + tolerance, axis=1)
    on_face = within & np.any(
        np.isclose(np.abs(local_points), half[None, :], rtol=0, atol=tolerance),
        axis=1,
    )
    if np.any(on_face):
        raise ValueError("field evaluation on prism face is unsupported")

    batch_size = _point_batch_size(
        len(points), order, max_working_memory_mb, point_batch_size
    )
    nodes, weights = np.polynomial.legendre.leggauss(order)
    result_local = np.empty((len(points), 3), dtype=float)

    for start in range(0, len(points), batch_size):
        stop = min(start + batch_size, len(points))
        batch_points = local_points[start:stop]
        h = np.zeros((len(batch_points), 3), dtype=float)
        for axis in range(3):
            other = [index for index in range(3) if index != axis]
            u = nodes * half[other[0]]
            v = nodes * half[other[1]]
            wu = weights * half[other[0]]
            wv = weights * half[other[1]]
            uu, vv = np.meshgrid(u, v, indexing="ij")
            area_weights = np.outer(wu, wv).reshape(-1)
            for sign in (-1.0, 1.0):
                surface_charge = sign * local_magnetization[axis]
                if surface_charge == 0.0:
                    continue
                sources = np.zeros((len(area_weights), 3), dtype=float)
                sources[:, axis] = sign * half[axis]
                sources[:, other[0]] = uu.reshape(-1)
                sources[:, other[1]] = vv.reshape(-1)
                displacement = batch_points[:, None, :] - sources[None, :, :]
                radius_squared = np.sum(displacement * displacement, axis=2)
                kernel = displacement / (radius_squared[:, :, None] ** 1.5)
                h += (surface_charge / (4.0 * np.pi)) * np.einsum(
                    "q,nqk->nk", area_weights, kernel, optimize=True
                )
        inside = np.all(np.abs(batch_points) < half[None, :], axis=1)
        batch_field = MU0 * h
        batch_field[inside] += MU0 * local_magnetization[None, :]
        result_local[start:stop] = batch_field

    return result_local @ rotation.T


def convergence_report(points_global_m, center_global_m, dimensions_m,
                       magnetization_global_Am, orders=(8, 12, 16, 24, 32),
                       rotation_global_from_local=None,
                       max_working_memory_mb=128.0):
    if (len(orders) < 2 or any(not isinstance(value, int) or value < 4 for value in orders)
            or tuple(sorted(set(orders))) != tuple(orders)):
        raise ValueError("need >=2 increasing unique quadrature orders, each >= 4")
    values = [
        field(points_global_m, center_global_m, dimensions_m,
              magnetization_global_Am, rotation_global_from_local, order,
              max_working_memory_mb=max_working_memory_mb)
        for order in orders
    ]
    comparisons = []
    for index in range(1, len(values)):
        difference = values[index] - values[index - 1]
        comparisons.append({
            "from_order": orders[index - 1],
            "to_order": orders[index],
            "max_abs_component_change_T": float(np.max(np.abs(difference))),
            "rms_vector_change_T": float(np.sqrt(np.mean(np.sum(difference * difference, axis=1)))),
        })
    return {
        "orders": list(orders),
        "comparisons": comparisons,
        "note": "Convergence is geometry- and point-dependent; declare a tolerance.",
        "memory_batching": "enabled; estimated temporary-memory budget only",
    }
