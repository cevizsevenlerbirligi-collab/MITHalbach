"""Uniform ellipsoid demagnetization reference and linear-recoil benchmark.

The ellipsoid is an exact uniform-demagnetization geometry. It is a
verification reference, not a rectangular-prism demagnetization model.
"""
from __future__ import annotations

import math
import numpy as np

from .material import MU0_H_PER_M, PermanentMagnetMaterial


def ellipsoid_demagnetizing_factors(
    semiaxes_m: tuple[float, float, float] | list[float],
    *,
    relative_tolerance: float = 1e-10,
) -> dict[str, object]:
    """Return SI principal demagnetizing factors (sum N_i = 1).

    Uses the exact Osborn integral evaluated by adaptive Gauss-Legendre
    quadrature after a rationalized infinite-interval transformation.
    """
    axes = np.asarray(semiaxes_m, dtype=float)
    if axes.shape != (3,) or not np.all(np.isfinite(axes)) or np.any(axes <= 0):
        raise ValueError("semiaxes_m must contain three positive finite lengths")
    if float(np.max(axes) / np.min(axes)) > 100.0:
        raise ValueError("ellipsoid axis ratio above 100 is outside the validated quadrature range")
    tolerance = float(relative_tolerance)
    if not math.isfinite(tolerance) or not 0 < tolerance < 1e-3:
        raise ValueError("relative_tolerance must be finite and between 0 and 1e-3")

    scale = float(np.max(axes))
    previous = None
    for order in (32, 64, 128, 256, 512):
        nodes, weights = np.polynomial.legendre.leggauss(order)
        u = 0.5 * (nodes + 1.0)
        w = 0.5 * weights
        # s = scale^2 * (u/(1-u))^2 maps [0,1] to [0,infinity).
        ratio = u / (1.0 - u)
        s = scale * scale * ratio * ratio
        ds_du = 2.0 * scale * scale * u / (1.0 - u) ** 3
        delta = np.sqrt(
            (s + axes[0] ** 2)
            * (s + axes[1] ** 2)
            * (s + axes[2] ** 2)
        )
        factors = np.asarray([
            0.5 * float(np.prod(axes)) * np.sum(
                w * ds_du / ((s + axis ** 2) * delta)
            )
            for axis in axes
        ], dtype=float)
        if previous is not None:
            error = float(np.max(np.abs(factors - previous)))
            if error <= tolerance * max(1.0, float(np.max(np.abs(factors)))):
                total_error = abs(float(np.sum(factors)) - 1.0)
                if total_error > max(1e-8, 20.0 * tolerance):
                    raise ArithmeticError(
                        f"demagnetizing factors violate sum(N)=1: sum={np.sum(factors):.16g}"
                    )
                if np.any(factors <= 0) or np.any(factors >= 1):
                    raise ArithmeticError("computed demagnetizing factors are outside (0,1)")
                return {
                    "N": factors.tolist(),
                    "sum_N": float(np.sum(factors)),
                    "quadrature_order": order,
                    "estimated_order_change": error,
                    "relative_tolerance": tolerance,
                    "method": "Osborn ellipsoid integral; adaptive Gauss-Legendre",
                    "evidence_status": "ANALYTIC_REFERENCE_NUMERICALLY_QUADRATURED",
                }
        previous = factors
    raise ArithmeticError("ellipsoid demagnetizing factors did not converge by order 512")


def solve_uniform_ellipsoid_recoil(
    material: PermanentMagnetMaterial,
    semiaxes_m: tuple[float, float, float] | list[float],
    *,
    principal_axis: int,
    external_field_parallel_A_per_m: float = 0.0,
    temperature_K: float,
) -> dict[str, object]:
    """Solve the uniform, reversible recoil state of an ellipsoid.

    H_int = H_ext - N M
    M = Br/mu0 + (mu_recoil - 1) H_int

    The closed-form solution is exact only for a uniformly magnetized
    ellipsoid with magnetization and applied field along one principal axis.
    It does not predict a rectangular prism's nonuniform self-demagnetizing
    field or irreversible demagnetization.
    """
    if isinstance(principal_axis, bool) or not isinstance(principal_axis, int) or principal_axis not in (0, 1, 2):
        raise ValueError("principal_axis must be 0, 1 or 2")
    h_external = float(external_field_parallel_A_per_m)
    if not math.isfinite(h_external):
        raise ValueError("external_field_parallel_A_per_m must be finite")
    factors = ellipsoid_demagnetizing_factors(semiaxes_m)
    n_axis = float(factors["N"][principal_axis])
    br = material.br_at_temperature(temperature_K)
    chi_recoil = material.mu_recoil - 1.0
    denominator = 1.0 + chi_recoil * n_axis
    magnetization = (br / MU0_H_PER_M + chi_recoil * h_external) / denominator
    h_internal = h_external - n_axis * magnetization
    b_internal = MU0_H_PER_M * (h_internal + magnetization)
    b_recoil = br + MU0_H_PER_M * material.mu_recoil * h_internal
    residual = b_internal - b_recoil

    hcj_min = None
    reverse_field_ratio = None
    if material.hcJ_min_A_per_m is not None:
        hcj_min = material.hcj_min_at_temperature(temperature_K)
        reverse_field_ratio = max(0.0, -h_internal) / hcj_min

    return {
        "principal_axis": principal_axis,
        "demagnetizing_factor": n_axis,
        "demagnetizing_factors": factors["N"],
        "Br_T": br,
        "M_parallel_A_per_m": magnetization,
        "H_external_parallel_A_per_m": h_external,
        "H_internal_parallel_A_per_m": h_internal,
        "B_internal_parallel_T": b_internal,
        "B_recoil_parallel_T": b_recoil,
        "constitutive_residual_T": residual,
        "HcJ_min_A_per_m": hcj_min,
        "reverse_internal_field_to_HcJ_min_ratio": reverse_field_ratio,
        "irreversible_demagnetization_assessment": (
            "NOT_PREDICTED; HcJ ratio is a screening indicator only"
            if hcj_min is not None else
            "NOT_PREDICTED; HcJ lower-bound data unavailable"
        ),
        "assumptions": [
            "homogeneous ellipsoid with uniform magnetization",
            "magnetization and applied field aligned to one principal axis",
            "linear reversible recoil law within the material temperature interval",
            "no hysteresis, irreversible knee, spatial variation or mutual magnet interaction",
        ],
        "evidence_status": "ANALYTIC_ELLIPSOID_RECOIL_REFERENCE",
    }
