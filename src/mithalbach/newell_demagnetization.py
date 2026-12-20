"""Newell analytical volume-averaged demagnetization tensor for cuboid cells.

Convention: H_demag,avg(receiver) = -N @ M_source.
The exact near-field kernel is the 27-point second-difference form of
Newell, Williams & Dunlop (1993), JGR 98(B6), 9551-9555,
DOI 10.1029/93JB00694.

This implementation is written from the published auxiliary functions and
finite-difference identities. A far-field multipole expansion is used beyond
a geometry-dependent cancellation threshold. Its leading finite-size
correction and switch criterion follow the published implementation method
documented by magpylib-material-response (BSD-3-Clause; see
docs/THIRD_PARTY_NOTICES.md). Cells must be parallel and have identical
dimensions.
"""
from __future__ import annotations

import numpy as np

_WEIGHTS = (1.0, -2.0, 1.0)
_OFFSETS = (-1.0, 0.0, 1.0)
_FAR_FIELD_C = 5.0e15


def _safe(value):
    return np.where(np.isfinite(value), value, 0.0)


def _atan_newell(numerator, denominator):
    # Newell's auxiliary functions require arctan(numerator/denominator),
    # not atan2; the odd single-argument convention preserves their parity.
    with np.errstate(divide="ignore", invalid="ignore"):
        return _safe(np.arctan(numerator / denominator))


def newell_f(x, y, z):
    """Newell auxiliary function f, vectorized over broadcastable inputs."""
    x, y, z = np.broadcast_arrays(
        np.asarray(x, dtype=float),
        np.asarray(y, dtype=float),
        np.asarray(z, dtype=float),
    )
    x2, y2, z2 = x*x, y*y, z*z
    radius = np.sqrt(x2 + y2 + z2)
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = _safe(0.5*y*(z2-x2)*np.arcsinh(y/np.sqrt(x2+z2)))
        t2 = _safe(0.5*z*(y2-x2)*np.arcsinh(z/np.sqrt(x2+y2)))
    t3 = -x*y*z*_atan_newell(y*z, x*radius)
    t4 = (2*x2-y2-z2)*radius/6.0
    return t1+t2+t3+t4


def newell_g(x, y, z):
    """Newell auxiliary function g, vectorized over broadcastable inputs."""
    x, y, z = np.broadcast_arrays(
        np.asarray(x, dtype=float),
        np.asarray(y, dtype=float),
        np.asarray(z, dtype=float),
    )
    x2, y2, z2 = x*x, y*y, z*z
    radius = np.sqrt(x2+y2+z2)
    with np.errstate(divide="ignore", invalid="ignore"):
        t1 = _safe(x*y*z*np.arcsinh(z/np.sqrt(x2+y2)))
        t2 = _safe((y/6.0)*(3*z2-y2)*np.arcsinh(x/np.sqrt(y2+z2)))
        t3 = _safe((x/6.0)*(3*z2-x2)*np.arcsinh(y/np.sqrt(x2+z2)))
    t4 = -(z**3/6.0)*_atan_newell(x*y, z*radius)
    t5 = -(z*y2/2.0)*_atan_newell(x*z, y*radius)
    t6 = -(z*x2/2.0)*_atan_newell(y*z, x*radius)
    t7 = -x*y*radius/3.0
    return t1+t2+t3+t4+t5+t6+t7


def _second_difference(func, x, y, z, dimensions):
    a, b, c = (float(v) for v in dimensions)
    total = np.zeros(np.broadcast_shapes(np.shape(x), np.shape(y), np.shape(z)))
    for wx, ox in zip(_WEIGHTS, _OFFSETS):
        for wy, oy in zip(_WEIGHTS, _OFFSETS):
            for wz, oz in zip(_WEIGHTS, _OFFSETS):
                weight = wx*wy*wz
                if weight:
                    total += weight*func(x+ox*a, y+oy*b, z+oz*c)
    return -total/(4.0*np.pi*a*b*c)


def _newell_exact_block(displacement, dimensions):
    displacement = np.asarray(displacement, dtype=float)
    x, y, z = displacement[..., 0], displacement[..., 1], displacement[..., 2]
    a, b, c = (float(v) for v in dimensions)
    nxx = _second_difference(newell_f, x, y, z, (a,b,c))
    nyy = _second_difference(newell_f, y, x, z, (b,a,c))
    nzz = _second_difference(newell_f, z, y, x, (c,b,a))
    nxy = _second_difference(newell_g, x, y, z, (a,b,c))
    nxz = _second_difference(newell_g, x, z, y, (a,c,b))
    nyz = _second_difference(newell_g, y, z, x, (b,c,a))
    output = np.empty((*np.shape(nxx), 3, 3), dtype=float)
    output[...,0,0], output[...,1,1], output[...,2,2] = nxx, nyy, nzz
    output[...,0,1] = output[...,1,0] = nxy
    output[...,0,2] = output[...,2,0] = nxz
    output[...,1,2] = output[...,2,1] = nyz
    return output


def _far_field_block(displacement, dimensions):
    """Dipole plus leading finite-cell correction for very distant cells."""
    x = np.asarray(displacement, dtype=float).reshape(-1, 3)
    r2 = np.einsum("ni,ni->n", x, x)[:, None, None]
    xx = x[:, :, None]*x[:, None, :]
    eye = np.eye(3)
    w = np.asarray(dimensions, dtype=float)**2/12.0
    s1 = ((x*x) @ w)[:, None, None]
    w_total = float(np.sum(w))
    dipole = (3.0*xx-r2*eye)/r2**2.5
    size = (
        105.0*xx*s1/r2**4.5
        - 15.0*(eye*s1 + (2.0*(w[:,None]+w[None,:])+w_total)*xx)/r2**3.5
        + 3.0*(w_total*eye+2.0*np.diag(w))/r2**2.5
    )
    return (-np.prod(dimensions)/(4.0*np.pi)*(dipole+size)).reshape(
        *np.asarray(displacement).shape[:-1], 3, 3
    )


def _far_field_switch_distance(dimensions):
    """Balance double-difference cancellation against the O((h/r)^4) tail."""
    dimensions = np.asarray(dimensions, dtype=float)
    largest_side = float(np.max(dimensions))
    volume = float(np.prod(dimensions))
    return float(
        _FAR_FIELD_C * largest_side**4 * volume**2
    ) ** 0.1


def newell_prism_block(displacement_m, cell_dimensions_m):
    """Return Newell volume-averaged block N for parallel equal cuboids.

    The exact 27-point formula is used in the near field; a validated
    dipole-plus-finite-size asymptotic is used beyond the stability switch.
    displacement is observer-centre minus source-centre, in metres.
    """
    displacement = np.asarray(displacement_m, dtype=float)
    dimensions = np.asarray(cell_dimensions_m, dtype=float)
    if displacement.shape[-1:] != (3,) or not np.all(np.isfinite(displacement)):
        raise ValueError("displacement_m must be finite with final dimension 3")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("cell_dimensions_m must contain three positive finite lengths")
    flat = displacement.reshape(-1, 3)
    switch_distance = _far_field_switch_distance(dimensions)
    far = np.linalg.norm(flat, axis=1) > switch_distance
    result = np.empty((len(flat), 3, 3), dtype=float)
    if np.any(~far):
        result[~far] = _newell_exact_block(flat[~far], dimensions)
    if np.any(far):
        result[far] = _far_field_block(flat[far], dimensions)
    return result.reshape(*displacement.shape[:-1], 3, 3)


def build_newell_prism_mesh_tensor(
    dimensions_m,
    subdivisions,
    *,
    rotation_global_from_local=None,
    max_cells=64,
):
    """Build full 3N x 3N Newell interaction blocks for one uniformly meshed prism.

    Every cell has identical dimensions and a common orientation. The result
    uses global vector components. No surface or receiver-volume quadrature is
    used in the Newell interaction operator.
    """
    dimensions = np.asarray(dimensions_m, dtype=float)
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")
    if not isinstance(subdivisions, (tuple, list)) or len(subdivisions) != 3:
        raise ValueError("subdivisions must contain three positive integers")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in subdivisions):
        raise ValueError("subdivisions must contain three positive integers")
    counts = np.asarray(subdivisions, dtype=int)
    n_cells = int(np.prod(counts))
    if (
        isinstance(max_cells, bool)
        or not isinstance(max_cells, int)
        or max_cells < 1
        or max_cells > 64
    ):
        raise ValueError("max_cells must be an integer from 1 through the hard cap of 64")
    if n_cells > max_cells:
        raise ValueError(f"cell count {n_cells} exceeds max_cells={max_cells}")

    rotation = np.eye(3) if rotation_global_from_local is None else np.asarray(
        rotation_global_from_local, dtype=float
    )
    if (
        rotation.shape != (3,3) or not np.all(np.isfinite(rotation))
        or not np.allclose(rotation.T@rotation, np.eye(3), atol=1e-8)
        or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)
    ):
        raise ValueError("rotation_global_from_local must be a proper rotation")

    cell_dimensions = dimensions/counts
    axes = [(np.arange(n, dtype=float)+0.5)/n-0.5 for n in counts]
    gx, gy, gz = np.meshgrid(*axes, indexing="ij")
    centres_local = np.column_stack((gx.ravel(),gy.ravel(),gz.ravel()))*dimensions
    centres_global = centres_local @ rotation.T
    displacements_local = centres_local[:,None,:]-centres_local[None,:,:]
    blocks_local = newell_prism_block(displacements_local, cell_dimensions)
    blocks_global = np.einsum(
        "ab,ijbc,dc->ijad", rotation, blocks_local, rotation, optimize=True
    )
    reciprocity = blocks_global-np.transpose(blocks_global,(1,0,3,2))
    self_blocks = blocks_global[np.arange(n_cells),np.arange(n_cells)]
    self_trace = np.trace(self_blocks,axis1=1,axis2=2)
    self_symmetry = self_blocks-np.transpose(self_blocks,(0,2,1))
    full = blocks_global.transpose(0,2,1,3).reshape(3*n_cells,3*n_cells)
    full_symmetric = 0.5*(full+full.T)
    eigenvalues = np.linalg.eigvalsh(full_symmetric)
    return {
        "interaction_tensor": blocks_global,
        "cell_centres_global_m": centres_global,
        "cell_dimensions_m": cell_dimensions,
        "max_abs_reciprocity_defect": float(np.max(np.abs(reciprocity))),
        "max_abs_self_tensor_symmetry_defect": float(np.max(np.abs(self_symmetry))),
        "self_tensor_trace_min": float(np.min(self_trace)),
        "self_tensor_trace_max": float(np.max(self_trace)),
        "symmetric_operator_min_eigenvalue": float(eigenvalues[0]),
        "symmetric_operator_max_eigenvalue": float(eigenvalues[-1]),
        "symmetric_operator_eigenvalue_min_abs": float(np.min(np.abs(eigenvalues))),
        "method": "NEWELL_1993_ANALYTICAL_NEAR_FIELD_WITH_FAR_FIELD_ASYMPTOTIC",
        "far_field_switch_distance_m": _far_field_switch_distance(cell_dimensions),
        "far_field_switch_ratio_to_largest_cell_side": (
            _far_field_switch_distance(cell_dimensions)
            / float(np.max(cell_dimensions))
        ),
        "scope": (
            "parallel equal-size rectangular cells with a common orientation; "
            "Newell exact near-field formula plus dipole/finite-size far-field expansion"
        ),
    }
