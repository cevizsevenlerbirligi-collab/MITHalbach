"""Radial Cauchy-Euler basis functions for composite-domain magnetic models."""
from __future__ import annotations

import math
import numpy as np


def evaluate_radial_mode_basis(
    eigenvalue: float,
    source_coefficient_t: float,
    radii_m: np.ndarray,
    *,
    reference_radius_m: float = 1.0,
) -> dict:
    """Evaluate homogeneous and particular radial solutions.

    Solves the separated radial equation
        R'' + R'/r - lambda^2 R/r^2 = S_n/r.

    Homogeneous basis functions are normalized at reference_radius_m.
    For lambda=0 the basis is {1, ln(r/r_ref)}. For lambda>0 it is
    {(r/r_ref)^lambda, (r/r_ref)^(-lambda)}. The resonant lambda=1
    particular solution is (S_n/2) r ln(r/r_ref).
    """
    lam = float(eigenvalue)
    source = float(source_coefficient_t)
    r = np.asarray(radii_m, dtype=float)
    r_ref = float(reference_radius_m)
    if not math.isfinite(lam) or lam < 0:
        raise ValueError("eigenvalue must be finite and nonnegative")
    if not math.isfinite(source):
        raise ValueError("source_coefficient_t must be finite")
    if r.ndim != 1 or r.size == 0 or not np.all(np.isfinite(r)) or np.any(r <= 0):
        raise ValueError("radii_m must be a non-empty 1D array of positive finite radii")
    if not math.isfinite(r_ref) or r_ref <= 0:
        raise ValueError("reference_radius_m must be positive and finite")

    log_ratio = np.log(r / r_ref)
    if lam <= 1e-12:
        homogeneous_regular = np.ones_like(r)
        homogeneous_singular = log_ratio
        d_regular = np.zeros_like(r)
        d_singular = 1.0 / r
    else:
        homogeneous_regular = np.exp(lam * log_ratio)
        homogeneous_singular = np.exp(-lam * log_ratio)
        d_regular = lam * homogeneous_regular / r
        d_singular = -lam * homogeneous_singular / r

    if abs(lam - 1.0) <= 1e-8:
        particular = 0.5 * source * r * log_ratio
        d_particular = 0.5 * source * (log_ratio + 1.0)
        d2_particular = 0.5 * source / r
    else:
        denominator = 1.0 - lam * lam
        particular = source * r / denominator
        d_particular = np.full_like(r, source / denominator)
        d2_particular = np.zeros_like(r)

    # Analytic residual for the particular solution.
    residual = (
        d2_particular
        + d_particular / r
        - lam * lam * particular / (r * r)
        - source / r
    )
    residual_scale = np.maximum(1.0, np.abs(source / r))
    relative_residual = float(np.max(np.abs(residual) / residual_scale))

    return {
        "eigenvalue": lam,
        "source_coefficient_t": source,
        "radii_m": r,
        "reference_radius_m": r_ref,
        "homogeneous_regular": homogeneous_regular,
        "homogeneous_singular": homogeneous_singular,
        "d_homogeneous_regular_dr": d_regular,
        "d_homogeneous_singular_dr": d_singular,
        "particular": particular,
        "d_particular_dr": d_particular,
        "particular_ode_relative_residual": relative_residual,
        "method": "analytic_cauchy_euler_radial_basis",
    }
