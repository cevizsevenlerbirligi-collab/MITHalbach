"""Experimental low-order volume-averaging prototype; not a production solver.

The returned block N[i,j] approximates the receiving-cell average using
receiver-volume quadrature around the surface-charge point-field kernel. The
near-surface integration converges slowly and can violate the exact trace-one
self-tensor invariant at practical quadrature orders. The production recoil
solver uses newell_demagnetization.py instead. This module is retained only as
a historical numerical diagnostic and must not drive constitutive updates.
"""
from __future__ import annotations

import math
import numpy as np

from .dipole import MU0
from .prism import field as prism_field


def build_volume_averaged_prism_tensor(
    dimensions_m,
    subdivisions,
    *,
    rotation_global_from_local=None,
    receiver_quadrature_order: int = 2,
    source_surface_quadrature_order: int = 12,
) -> dict[str, object]:
    """Build N[i,j,:,:] by averaging H over each receiving prism cell.

    N has shape (n_cells, n_cells, 3, 3), is dimensionless, and uses global
    Cartesian components. The source magnetization is uniform within each
    source cell. Receiver-volume Gauss-Legendre quadrature and source-face
    quadrature are independently configurable.
    """
    dimensions = np.asarray(dimensions_m, dtype=float)
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must be three positive finite lengths")
    if (
        not isinstance(subdivisions, (tuple, list))
        or len(subdivisions) != 3
        or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in subdivisions)
    ):
        raise ValueError("subdivisions must contain three positive integers")
    counts = np.asarray(subdivisions, dtype=int)
    n_cells = int(np.prod(counts))
    if n_cells > 64:
        raise ValueError("volume-averaged tensor is limited to 64 cells")
    if isinstance(receiver_quadrature_order, bool) or not isinstance(receiver_quadrature_order, int) or receiver_quadrature_order < 2:
        raise ValueError("receiver_quadrature_order must be an integer >= 2")
    if isinstance(source_surface_quadrature_order, bool) or not isinstance(source_surface_quadrature_order, int) or source_surface_quadrature_order < 4:
        raise ValueError("source_surface_quadrature_order must be an integer >= 4")

    rotation = np.eye(3) if rotation_global_from_local is None else np.asarray(
        rotation_global_from_local, dtype=float
    )
    if (
        rotation.shape != (3, 3)
        or not np.all(np.isfinite(rotation))
        or not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
        or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)
    ):
        raise ValueError("rotation_global_from_local must be a proper rotation")

    cell_dimensions = dimensions / counts
    axes = [(np.arange(n, dtype=float) + 0.5) / n - 0.5 for n in counts]
    gx, gy, gz = np.meshgrid(*axes, indexing="ij")
    local_centres = np.column_stack((gx.ravel(), gy.ravel(), gz.ravel())) * dimensions
    centres = local_centres @ rotation.T

    nodes, weights = np.polynomial.legendre.leggauss(receiver_quadrature_order)
    qx, qy, qz = np.meshgrid(nodes, nodes, nodes, indexing="ij")
    wx, wy, wz = np.meshgrid(weights, weights, weights, indexing="ij")
    local_offsets = np.column_stack((qx.ravel(), qy.ravel(), qz.ravel()))
    local_offsets *= cell_dimensions[None, :] / 2.0
    normalized_weights = (wx * wy * wz).ravel() / 8.0
    normalized_weights /= np.sum(normalized_weights)
    q_per_cell = len(normalized_weights)

    receiver_points = (
        centres[:, None, :]
        + (local_offsets @ rotation.T)[None, :, :]
    )
    receiver_points_flat = receiver_points.reshape(-1, 3)
    tensor = np.zeros((n_cells, n_cells, 3, 3), dtype=float)

    for source_index, source_centre in enumerate(centres):
        for component in range(3):
            unit_m = np.zeros(3, dtype=float)
            unit_m[component] = 1.0
            source_b = prism_field(
                receiver_points_flat,
                source_centre,
                cell_dimensions,
                unit_m,
                rotation_global_from_local=rotation,
                order=source_surface_quadrature_order,
            )
            source_h = source_b / MU0
            # prism_field returns B=mu0(H+M) inside a source cell.
            source_h[
                source_index * q_per_cell:(source_index + 1) * q_per_cell
            ] -= unit_m[None, :]
            cell_average_h = np.einsum(
                "q,iqk->ik",
                normalized_weights,
                source_h.reshape(n_cells, q_per_cell, 3),
                optimize=True,
            )
            tensor[:, source_index, :, component] = -cell_average_h

    reciprocity = tensor - np.transpose(tensor, (1, 0, 3, 2))
    diagonal = np.asarray([tensor[i, i] for i in range(n_cells)])
    diagonal_trace = np.trace(diagonal, axis1=1, axis2=2)
    diagonal_symmetry = diagonal - np.transpose(diagonal, (0, 2, 1))
    symmetric_operator = 0.5 * (
        tensor + np.transpose(tensor, (1, 0, 3, 2))
    )
    return {
        "interaction_tensor": tensor,
        "cell_centres_global_m": centres,
        "cell_dimensions_m": cell_dimensions,
        "receiver_quadrature_order": receiver_quadrature_order,
        "source_surface_quadrature_order": source_surface_quadrature_order,
        "receiver_quadrature_point_count_per_cell": q_per_cell,
        "max_abs_reciprocity_defect": float(np.max(np.abs(reciprocity))),
        "max_abs_self_tensor_symmetry_defect": float(
            np.max(np.abs(diagonal_symmetry))
        ),
        "self_tensor_trace_min": float(np.min(diagonal_trace)),
        "self_tensor_trace_max": float(np.max(diagonal_trace)),
        "symmetric_operator_min_eigenvalue": float(
            np.min(np.linalg.eigvalsh(
                symmetric_operator.transpose(0, 2, 1, 3).reshape(3*n_cells, 3*n_cells)
            ))
        ),
        "evidence_status": "EXPERIMENTAL_QUADRATURE_PROTOTYPE_NOT_FOR_CONSTITUTIVE_SOLVES",
        "scope": (
            "LOW_ORDER_NUMERICAL_RECEIVER_VOLUME_AVERAGE; near-surface "
            "quadrature has a measurable trace deficit; not a production "
            "operator and not the exact Newell closed-form tensor"
        ),
    }
