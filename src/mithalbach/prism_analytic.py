"""Closed-form exterior field of a uniformly magnetized rectangular prism.

Implementation follows the vertex-sum Q-tensor formulation in:
D. J. Hemingway (2026), RAS Techniques and Instruments 5, rzag015,
https://doi.org/10.1093/rasti/rzag015.

The formula is evaluated in the prism-local frame, then rotated to global.
Only exterior points are supported. Singular edge/vertex alignments are rejected.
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


def geometry_tensor(point_local_m, dimensions_m):
    """Return dimensionless 3x3 prism geometry tensor Q at one exterior point."""
    point = np.asarray(point_local_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    if point.shape != (3,) or not np.all(np.isfinite(point)):
        raise ValueError("point_local_m must be a finite 3-vector")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")
    half = dimensions / 2.0
    # Scale-aware tolerance: an absolute 1e-12 m floor breaks geometric
    # similarity for micro/nano-scale prisms.
    tol = 64.0 * np.finfo(float).eps * float(np.max(dimensions))
    if np.all(np.abs(point) < half - tol):
        raise ValueError("Closed-form exterior solver does not accept interior points")

    # Reject only points lying on the finite face rectangle, including its edges.
    on_surface = False
    for axis in range(3):
        other_axes = [index for index in range(3) if index != axis]
        on_face_plane = abs(abs(point[axis]) - half[axis]) <= tol
        inside_face_bounds = all(abs(point[index]) <= half[index] + tol
                                 for index in other_axes)
        if on_face_plane and inside_face_bounds:
            on_surface = True
            break
    if on_surface:
        raise ValueError("Field on prism surface is unsupported")

    # r[axis, endpoint] = observation coordinate - corresponding prism face.
    r = np.column_stack((point + half, point - half))
    q = np.zeros((3, 3), dtype=float)
    cyclic = ((1, 2), (2, 0), (0, 1))

    for i in range(3):
        j, k = cyclic[i]
        total = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    sign = -1.0 if ((a + b + c) % 2 == 0) else 1.0
                    x, y, z = r[i, a], r[j, b], r[k, c]
                    radius = float(np.sqrt(x*x + y*y + z*z))
                    numerator = y * z
                    denominator = x * radius
                    if denominator == 0.0:
                        if numerator == 0.0:
                            raise ValueError("Singular edge-aligned evaluation; use a nearby exterior point")
                        angle = np.copysign(np.pi / 2.0, numerator)
                    else:
                        angle = np.arctan(numerator / denominator)
                    total += sign * angle
        q[i, i] = total

    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            k = 3 - i - j
            total = 0.0
            for a in range(2):
                for b in range(2):
                    for c in range(2):
                        sign = -1.0 if ((a + b + c) % 2 == 0) else 1.0
                        x, y, z = r[i, a], r[j, b], r[k, c]
                        radius = float(np.sqrt(x*x + y*y + z*z))
                        argument = z + radius
                        if argument <= 0.0 or not np.isfinite(argument):
                            raise ValueError("Singular logarithm in prism geometry tensor")
                        total += sign * np.log(argument)
            q[i, j] = -total
    return q


def _geometry_tensors(points_local_m, dimensions_m):
    """Evaluate the scalar vertex sum over points with array operations."""
    points = np.asarray(points_local_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    half = dimensions / 2.0
    tol = 64.0 * np.finfo(float).eps * float(np.max(dimensions))
    if np.any(np.all(np.abs(points) < half - tol, axis=1)):
        raise ValueError("Closed-form exterior solver does not accept interior points")

    for axis in range(3):
        other_axes = [index for index in range(3) if index != axis]
        on_face_plane = np.abs(np.abs(points[:, axis]) - half[axis]) <= tol
        inside_face_bounds = np.all(
            np.abs(points[:, other_axes]) <= half[other_axes] + tol, axis=1
        )
        if np.any(on_face_plane & inside_face_bounds):
            raise ValueError("Field on prism surface is unsupported")

    r = np.stack((points + half, points - half), axis=2)
    q = np.zeros((len(points), 3, 3), dtype=float)
    cyclic = ((1, 2), (2, 0), (0, 1))

    for i in range(3):
        j, k = cyclic[i]
        total = np.zeros(len(points), dtype=float)
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    sign = -1.0 if ((a + b + c) % 2 == 0) else 1.0
                    x, y, z = r[:, i, a], r[:, j, b], r[:, k, c]
                    radius = np.sqrt(x*x + y*y + z*z)
                    numerator = y * z
                    denominator = x * radius
                    singular = denominator == 0.0
                    if np.any(singular & (numerator == 0.0)):
                        raise ValueError(
                            "Singular edge-aligned evaluation; use a nearby exterior point"
                        )
                    angle = np.empty(len(points), dtype=float)
                    regular = ~singular
                    angle[regular] = np.arctan(
                        numerator[regular] / denominator[regular]
                    )
                    angle[singular] = np.copysign(
                        np.pi / 2.0, numerator[singular]
                    )
                    total += sign * angle
        q[:, i, i] = total

    for i in range(3):
        for j in range(3):
            if i == j:
                continue
            k = 3 - i - j
            total = np.zeros(len(points), dtype=float)
            for a in range(2):
                for b in range(2):
                    for c in range(2):
                        sign = -1.0 if ((a + b + c) % 2 == 0) else 1.0
                        x, y, z = r[:, i, a], r[:, j, b], r[:, k, c]
                        radius = np.sqrt(x*x + y*y + z*z)
                        argument = z + radius
                        if np.any(argument <= 0.0) or np.any(~np.isfinite(argument)):
                            raise ValueError("Singular logarithm in prism geometry tensor")
                        total += sign * np.log(argument)
            q[:, i, j] = -total
    return q


def field(points_global_m, center_global_m, dimensions_m, magnetization_global_Am,
          rotation_global_from_local=None):
    """Return exterior B [T] for a uniformly magnetized rectangular prism."""
    points = np.asarray(points_global_m, dtype=float)
    center = np.asarray(center_global_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    magnetization = np.asarray(magnetization_global_Am, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be finite with shape (N,3)")
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("center_global_m must be a finite 3-vector")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must be three positive finite lengths")
    if magnetization.shape != (3,) or not np.all(np.isfinite(magnetization)):
        raise ValueError("magnetization_global_Am must be a finite 3-vector")
    rotation = _rotation_matrix(rotation_global_from_local)
    local_points = (points - center) @ rotation
    local_magnetization = rotation.T @ magnetization
    tensors = _geometry_tensors(local_points, dimensions)
    return (MU0 / (4.0 * np.pi)) * np.matmul(
        np.matmul(rotation[None, :, :], tensors), local_magnetization
    )
