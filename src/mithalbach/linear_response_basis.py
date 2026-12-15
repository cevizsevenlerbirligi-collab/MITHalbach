"""Unit-response basis generation for independent PM magnetization angles.

The method exploits linear magnetostatics with fixed geometry and fixed,
linear permeability. It is not valid across nonlinear B-H updates or
angle-dependent geometry/material changes.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from .polar_field_2d import (
    build_polar_material_map,
    prepare_polar_operator,
    solve_polar_vector_potential,
)
from .linear_response_quadratic import build_maxwell_stress_quadratic_forms


_LINEAR_FIELDS = (
    "A_z_Wb_per_m",
    "B_r_T",
    "B_theta_T",
    "H_r_A_per_m",
    "H_theta_A_per_m",
)


def _finite_positive(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return result


def _validate_magnets(magnets: Iterable[dict]) -> list[dict]:
    result = [dict(item) for item in magnets]
    if not result:
        raise ValueError("at least one PM sector is required")
    required = {
        "r_inner_m", "r_outer_m", "theta_center_rad", "angular_width_rad",
        "mu_r", "remanence_t", "magnetization_angle_rad",
    }
    for index, item in enumerate(result):
        missing = required.difference(item)
        if missing:
            raise ValueError(f"magnet {index} is missing {sorted(missing)}")
        if float(item["remanence_t"]) <= 0 or not math.isfinite(float(item["remanence_t"])):
            raise ValueError(f"magnet {index} remanence_t must be positive and finite")
    return result


def generate_magnet_response_basis(
    r_max_m: float,
    radial_cells: int,
    angular_cells: int,
    magnets: Iterable[dict],
    *,
    relative_tolerance: float = 1e-9,
    max_iterations: int = 10000,
) -> dict:
    """Solve two unit-remanence responses (global x and y) per PM sector.

    Each magnet dictionary uses the same sector schema as
    build_polar_material_map. All PM sectors retain their permeability
    in every solve, while only the selected sector carries unit remanence.
    The returned coefficient convention is:
        c_x[i] = Br[i] * cos(alpha[i])
        c_y[i] = Br[i] * sin(alpha[i])
    where alpha is the global Cartesian magnetization angle.
    """
    r_max = _finite_positive("r_max_m", r_max_m)
    sectors = _validate_magnets(magnets)
    basis: list[dict] = []
    base_sectors = []
    for sector in sectors:
        item = dict(sector)
        item["remanence_t"] = 0.0
        base_sectors.append(item)
    base_material = build_polar_material_map(
        r_max, radial_cells, angular_cells, base_sectors
    )
    prepared_operator = prepare_polar_operator(base_material["mu_r"], r_max)

    for magnet_index in range(len(sectors)):
        for axis, angle in (("x", 0.0), ("y", math.pi / 2.0)):
            response_sectors = []
            for index, sector in enumerate(sectors):
                item = dict(sector)
                item["remanence_t"] = 1.0 if index == magnet_index else 0.0
                item["magnetization_angle_rad"] = angle
                response_sectors.append(item)
            material = build_polar_material_map(
                r_max, radial_cells, angular_cells, response_sectors
            )
            solution = solve_polar_vector_potential(
                material["mu_r"],
                material["remanence_radial_t"],
                material["remanence_tangential_t"],
                r_max,
                relative_tolerance=relative_tolerance,
                max_iterations=max_iterations,
                prepared_operator=prepared_operator,
            )
            basis.append({
                "magnet_index": magnet_index,
                "axis": axis,
                "solution": solution,
            })

    return {
        "basis": basis,
        "magnet_count": len(sectors),
        "grid": {
            "r_max_m": r_max,
            "radial_cells": radial_cells,
            "angular_cells": angular_cells,
        },
        "coefficient_convention": "Br*cos(alpha) for x; Br*sin(alpha) for y",
        "assumptions": [
            "fixed geometry and fixed linear permeability",
            "linear magnetostatic superposition",
            "unit remanence response fields in tesla",
            "2D cross-section; axial end effects omitted",
        ],
        "operator_reuse": True,
    }


def compose_response_fields(
    response_basis: dict,
    remanence_t: Iterable[float],
    magnetization_angles_rad: Iterable[float],
) -> dict:
    """Compose A, B and H fields for arbitrary independent PM angles."""
    br = np.asarray(list(remanence_t), dtype=float)
    angles = np.asarray(list(magnetization_angles_rad), dtype=float)
    count = int(response_basis["magnet_count"])
    if br.shape != (count,) or angles.shape != (count,):
        raise ValueError("remanence and angle vectors must match the basis magnet count")
    if not np.all(np.isfinite(br)) or np.any(br < 0):
        raise ValueError("remanence values must be finite and non-negative")
    if not np.all(np.isfinite(angles)):
        raise ValueError("magnetization angles must be finite")

    basis = response_basis["basis"]
    if len(basis) != 2 * count:
        raise ValueError("response basis must contain x/y fields for every magnet")
    result: dict[str, np.ndarray] = {}
    for field in _LINEAR_FIELDS:
        first = np.asarray(basis[0]["solution"][field], dtype=float)
        result[field] = np.zeros_like(first)
    for item in basis:
        index = int(item["magnet_index"])
        axis = item["axis"]
        coefficient = br[index] * (
            math.cos(float(angles[index])) if axis == "x"
            else math.sin(float(angles[index]))
        )
        for field in _LINEAR_FIELDS:
            result[field] += coefficient * np.asarray(item["solution"][field], dtype=float)

    result["B_magnitude_T"] = np.hypot(result["B_r_T"], result["B_theta_T"])
    result["magnetization_angles_rad"] = angles.copy()
    result["remanence_t"] = br.copy()
    result["composition_method"] = "linear_unit_response_superposition"
    return result


def build_airgap_quadratic_forms(
    response_basis: dict,
    airgap_radius_m: float,
    axial_length_m: float,
) -> dict:
    """Extract unit-response fields on an air-gap circle and build stress forms."""
    radius = _finite_positive("airgap_radius_m", airgap_radius_m)
    length = _finite_positive("axial_length_m", axial_length_m)
    basis = response_basis["basis"]
    if not basis:
        raise ValueError("response basis cannot be empty")
    first = basis[0]["solution"]
    r = np.asarray(first["r_centers_m"], dtype=float)
    theta = np.asarray(first["theta_centers_rad"], dtype=float)
    if radius < r[0] or radius > r[-1]:
        raise ValueError("air-gap radius must lie between radial cell centres")
    br_rows = []
    bt_rows = []
    for item in basis:
        solution = item["solution"]
        mu = np.asarray(solution["mu_r"], dtype=float)
        brm = np.asarray(solution["remanence_radial_t"], dtype=float)
        btm = np.asarray(solution["remanence_tangential_t"], dtype=float)
        upper = min(int(np.searchsorted(r, radius, side="right")), len(r) - 1)
        lower = max(0, upper - 1)
        for index in {lower, upper}:
            if not np.allclose(mu[index], 1.0, rtol=0, atol=1e-10):
                raise ValueError("quadratic stress contour must lie in air")
            if np.any(np.abs(brm[index]) > 1e-12) or np.any(np.abs(btm[index]) > 1e-12):
                raise ValueError("quadratic stress contour must be outside PM remanence")
        br_rows.append([
            np.interp(radius, r, solution["B_r_T"][:, j])
            for j in range(len(theta))
        ])
        bt_rows.append([
            np.interp(radius, r, solution["B_theta_T"][:, j])
            for j in range(len(theta))
        ])
    forms = build_maxwell_stress_quadratic_forms(
        np.asarray(br_rows), np.asarray(bt_rows), theta, radius, length
    )
    forms["response_basis_count"] = len(basis)
    forms["magnet_count"] = int(response_basis["magnet_count"])
    forms["method"] = "physical_unit_response_airgap_quadratic_maxwell_stress"
    return forms


def verify_response_superposition(
    response_basis: dict,
    r_max_m: float,
    radial_cells: int,
    angular_cells: int,
    magnets: Iterable[dict],
    remanence_t: Iterable[float],
    magnetization_angles_rad: Iterable[float],
    *,
    relative_tolerance: float = 1e-9,
    max_iterations: int = 10000,
) -> dict:
    """Compare composed basis fields with an independently assembled direct solve."""
    sectors = _validate_magnets(magnets)
    br = np.asarray(list(remanence_t), dtype=float)
    angles = np.asarray(list(magnetization_angles_rad), dtype=float)
    if br.shape != (len(sectors),) or angles.shape != (len(sectors),):
        raise ValueError("remanence and angle vectors must match magnet count")
    if response_basis["magnet_count"] != len(sectors):
        raise ValueError("response basis and magnet geometry count differ")

    direct_sectors = []
    for index, sector in enumerate(sectors):
        item = dict(sector)
        item["remanence_t"] = float(br[index])
        item["magnetization_angle_rad"] = float(angles[index])
        direct_sectors.append(item)
    direct_material = build_polar_material_map(
        r_max_m, radial_cells, angular_cells, direct_sectors
    )
    direct = solve_polar_vector_potential(
        direct_material["mu_r"],
        direct_material["remanence_radial_t"],
        direct_material["remanence_tangential_t"],
        r_max_m,
        relative_tolerance=relative_tolerance,
        max_iterations=max_iterations,
    )
    composed = compose_response_fields(response_basis, br, angles)

    errors = {}
    for field in _LINEAR_FIELDS:
        reference = np.asarray(direct[field], dtype=float)
        candidate = np.asarray(composed[field], dtype=float)
        scale = max(float(np.linalg.norm(reference.ravel())), 1e-30)
        errors[field] = float(np.linalg.norm((candidate - reference).ravel()) / scale)
    max_error = max(errors.values())
    return {
        "relative_l2_errors": errors,
        "maximum_relative_l2_error": max_error,
        "direct_solver_residual": direct["relative_residual"],
        "basis_solver_residual_max": max(
            float(item["solution"]["relative_residual"])
            for item in response_basis["basis"]
        ),
        "passed": max_error <= 5e-7,
        "comparison": "independent direct PDE solve versus unit-response superposition",
        "note": "This verifies linear superposition for this geometry, grid and angle vector only.",
    }
