"""2D polar finite-volume solver for the axial magnetic vector potential.

The model solves a linear, isotropic, magnetostatic problem on a full disk:
    d/dr[(r/mu_r) dAz/dr] + d/dtheta[(1/(mu_r*r)) dAz/dtheta]
      = d/dr[-r*Brem_theta/mu_r] + d/dtheta[Brem_r/mu_r]

B = curl(Az e_z), with Br = (1/r) dAz/dtheta and Btheta = -dAz/dr.
The outer radial boundary is Az=0; the origin uses regularity (zero radial
flux because r=0). The outer boundary must lie in a remanence-free air buffer.

This is a 2D, linear, isotropic, quasi-static cross-sectional model. It does
not include axial end effects, nonlinear B-H curves, eddy-current dynamics,
or mechanical motion. It is not a 3D solver or a validated magnetic-gear
performance model.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np


MU0 = 4.0e-7 * math.pi
TAU = 2.0 * math.pi


def _finite_scalar(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def build_polar_material_map(
    r_max_m: float,
    radial_cells: int,
    angular_cells: int,
    sectors: Iterable[dict],
) -> dict:
    """Build cell-centred mu_r and remanence maps from non-overlapping sectors.

    Each sector has:
      r_inner_m, r_outer_m, theta_center_rad, angular_width_rad,
      mu_r, remanence_t, magnetization_angle_rad.

    Magnetization angle is measured in the global Cartesian x-y plane.
    Its local polar components are Brem_r=Br*cos(alpha-theta) and
    Brem_theta=Br*sin(alpha-theta). Set remanence_t=0 for iron/air sectors.
    Unspecified cells are air with zero remanence.
    """
    r_max = _finite_scalar("r_max_m", r_max_m)
    if r_max <= 0:
        raise ValueError("r_max_m must be positive")
    if isinstance(radial_cells, bool) or not isinstance(radial_cells, int) or radial_cells < 8:
        raise ValueError("radial_cells must be an integer >= 8")
    if isinstance(angular_cells, bool) or not isinstance(angular_cells, int) or angular_cells < 16:
        raise ValueError("angular_cells must be an integer >= 16")
    if angular_cells % 2:
        raise ValueError("angular_cells must be even")

    dr = r_max / radial_cells
    dtheta = TAU / angular_cells
    r = (np.arange(radial_cells, dtype=float) + 0.5) * dr
    theta = (np.arange(angular_cells, dtype=float) + 0.5) * dtheta
    rr = r[:, None]
    tt = theta[None, :]

    mu_r = np.ones((radial_cells, angular_cells), dtype=float)
    br = np.zeros_like(mu_r)
    btheta = np.zeros_like(mu_r)
    occupied = np.zeros_like(mu_r, dtype=bool)
    sector_masks = {}
    for index, sector in enumerate(sectors):
        if not isinstance(sector, dict):
            raise ValueError(f"sector {index} must be a dictionary")
        sector_id = str(sector.get("sector_id", f"sector_{index}")).strip()
        if not sector_id:
            raise ValueError(f"sector {index} requires a non-empty sector_id")
        if sector_id in sector_masks:
            raise ValueError(f"duplicate sector_id: {sector_id}")
        try:
            r_inner = _finite_scalar("r_inner_m", sector["r_inner_m"])
            r_outer = _finite_scalar("r_outer_m", sector["r_outer_m"])
            center = _finite_scalar("theta_center_rad", sector["theta_center_rad"])
            width = _finite_scalar("angular_width_rad", sector["angular_width_rad"])
            permeability = _finite_scalar("mu_r", sector["mu_r"])
            remanence = _finite_scalar("remanence_t", sector["remanence_t"])
            alpha = _finite_scalar("magnetization_angle_rad", sector["magnetization_angle_rad"])
        except KeyError as exc:
            raise ValueError(f"sector {index} is missing {exc.args[0]}") from exc

        if not (0 <= r_inner < r_outer <= r_max):
            raise ValueError(f"sector {index} radial bounds must satisfy 0 <= inner < outer <= r_max")
        if not (0 < width <= TAU):
            raise ValueError(f"sector {index} angular_width_rad must be in (0, 2*pi]")
        if permeability <= 0:
            raise ValueError(f"sector {index} mu_r must be positive")
        if remanence < 0:
            raise ValueError(f"sector {index} remanence_t cannot be negative")

        radial_mask = (rr >= r_inner) & (rr < r_outer)
        if width >= TAU - 1e-12:
            angular_mask = np.ones((1, angular_cells), dtype=bool)
        else:
            delta = (tt - center + math.pi) % TAU - math.pi
            angular_mask = np.abs(delta) <= width / 2.0
        mask = radial_mask & angular_mask
        if np.any(occupied & mask):
            raise ValueError(f"sector {index} overlaps an earlier sector on the cell grid")

        mu_r[mask] = permeability
        magnetization_frame = sector.get("magnetization_frame", "global_cartesian_fixed")
        if magnetization_frame == "global_cartesian_fixed":
            br[mask] = remanence * np.cos(alpha - np.broadcast_to(tt, mu_r.shape)[mask])
            btheta[mask] = remanence * np.sin(alpha - np.broadcast_to(tt, mu_r.shape)[mask])
        elif magnetization_frame == "local_polar_components_constant":
            br[mask] = remanence * math.cos(alpha)
            btheta[mask] = remanence * math.sin(alpha)
        else:
            raise ValueError(
                f"sector {index} has unsupported magnetization_frame: {magnetization_frame}"
            )
        occupied[mask] = True
        sector_masks[sector_id] = mask.copy()

    if np.any(np.abs(br[-1]) > 1e-14) or np.any(np.abs(btheta[-1]) > 1e-14):
        raise ValueError(
            "remanence must be zero in the outermost radial cell; add a remanence-free air buffer"
        )

    return {
        "r_centers_m": r,
        "theta_centers_rad": theta,
        "mu_r": mu_r,
        "remanence_radial_t": br,
        "remanence_tangential_t": btheta,
        "sector_masks": sector_masks,
        "sector_ids": list(sector_masks),
        "dr_m": dr,
        "dtheta_rad": dtheta,
        "r_max_m": r_max,
    }


def _harmonic_face_reluctivity(mu_left: np.ndarray, mu_right: np.ndarray) -> np.ndarray:
    """Harmonic mean of nu=1/mu_r across an equal-width material interface."""
    return 2.0 / (mu_left + mu_right)


def prepare_polar_operator(mu_r: np.ndarray, r_max_m: float) -> dict:
    """Precompute the fixed linear material operator for repeated remanence RHS solves."""
    mu = np.asarray(mu_r, dtype=float)
    if mu.ndim != 2 or min(mu.shape) < 1:
        raise ValueError("mu_r must be a non-empty 2D array")
    if not np.all(np.isfinite(mu)) or np.any(mu <= 0):
        raise ValueError("mu_r must contain positive finite values")
    nr, nt = mu.shape
    if nr < 8 or nt < 16 or nt % 2:
        raise ValueError("grid requires radial_cells >= 8 and even angular_cells >= 16")
    r_max = _finite_scalar("r_max_m", r_max_m)
    if r_max <= 0:
        raise ValueError("r_max_m must be positive")

    dr = r_max / nr
    dtheta = TAU / nt
    r_faces = np.arange(nr + 1, dtype=float) * dr
    r = (np.arange(nr, dtype=float) + 0.5) * dr
    theta = (np.arange(nt, dtype=float) + 0.5) * dtheta
    reluctivity_radial_faces = np.empty((nr + 1, nt), dtype=float)
    reluctivity_radial_faces[0] = 1.0 / mu[0]
    reluctivity_radial_faces[-1] = 1.0 / mu[-1]
    reluctivity_radial_faces[1:-1] = _harmonic_face_reluctivity(mu[:-1], mu[1:])
    a_radial = r_faces[:, None] * reluctivity_radial_faces
    reluctivity_angular_faces = _harmonic_face_reluctivity(
        mu, np.roll(mu, -1, axis=1)
    )
    a_angular = reluctivity_angular_faces / r[:, None]
    c_radial = a_radial[1:-1] / (dr * dr)
    c_outer = 2.0 * a_radial[-1] / (dr * dr)
    c_angular = a_angular / (dtheta * dtheta)
    diagonal = np.zeros((nr, nt), dtype=float)
    diagonal[:-1] += c_radial
    diagonal[1:] += c_radial
    diagonal[-1] += c_outer
    diagonal += c_angular + np.roll(c_angular, 1, axis=1)
    if not np.all(np.isfinite(diagonal)) or np.any(diagonal <= 0):
        raise ArithmeticError("invalid finite-volume diagonal; inspect grid/material inputs")

    result = {
        "mu_r": mu.copy(), "r_max_m": r_max, "dr_m": dr,
        "dtheta_rad": dtheta, "r_faces_m": r_faces,
        "r_centers_m": r, "theta_centers_rad": theta,
        "c_radial": c_radial, "c_outer": c_outer,
        "c_angular": c_angular, "diagonal": diagonal,
    }
    for value in result.values():
        if isinstance(value, np.ndarray):
            value.setflags(write=False)
    return result


def solve_polar_vector_potential(
    mu_r: np.ndarray,
    remanence_radial_t: np.ndarray,
    remanence_tangential_t: np.ndarray,
    r_max_m: float,
    *,
    relative_tolerance: float = 1e-9,
    max_iterations: int = 10000,
    prepared_operator: dict | None = None,
) -> dict:
    """Solve Az on a polar cell-centred grid using Jacobi-preconditioned CG.

    Arrays have shape (radial_cells, angular_cells). The outermost radial
    remanence row must be zero so the Az=0 outer boundary lies in air.
    The origin is handled by the regularity condition r*dAz/dr -> 0.
    """
    mu = np.asarray(mu_r, dtype=float)
    brm = np.asarray(remanence_radial_t, dtype=float)
    btm = np.asarray(remanence_tangential_t, dtype=float)
    if mu.ndim != 2 or min(mu.shape) < 1:
        raise ValueError("mu_r must be a non-empty 2D array")
    if brm.shape != mu.shape or btm.shape != mu.shape:
        raise ValueError("all material/remanence arrays must have identical shapes")
    if not np.all(np.isfinite(mu)) or np.any(mu <= 0):
        raise ValueError("mu_r must contain positive finite values")
    if not np.all(np.isfinite(brm)) or not np.all(np.isfinite(btm)):
        raise ValueError("remanence arrays must contain finite values")
    nr, nt = mu.shape
    if nr < 8 or nt < 16 or nt % 2:
        raise ValueError("grid requires radial_cells >= 8 and even angular_cells >= 16")
    r_max = _finite_scalar("r_max_m", r_max_m)
    if r_max <= 0:
        raise ValueError("r_max_m must be positive")
    tol = _finite_scalar("relative_tolerance", relative_tolerance)
    if tol <= 0 or tol >= 1:
        raise ValueError("relative_tolerance must be in (0, 1)")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be an integer >= 1")
    if np.any(np.abs(brm[-1]) > 1e-14) or np.any(np.abs(btm[-1]) > 1e-14):
        raise ValueError("outermost radial cell must be remanence-free")

    operator = prepare_polar_operator(mu, r_max) if prepared_operator is None else prepared_operator
    if (
        operator.get("r_max_m") != r_max
        or operator.get("mu_r") is None
        or not np.array_equal(operator["mu_r"], mu)
    ):
        raise ValueError("prepared_operator must match this permeability map and r_max_m")
    dr = float(operator["dr_m"])
    dtheta = float(operator["dtheta_rad"])
    r_faces = operator["r_faces_m"]
    r = operator["r_centers_m"]
    theta = operator["theta_centers_rad"]

    # q is the remanence source flux in the conservative PDE div(a grad A)=div(q).
    q_radial_faces = np.zeros((nr + 1, nt), dtype=float)
    q_radial_faces[1:-1] = (
        -r_faces[1:-1, None]
        * 0.5 * (btm[:-1] / mu[:-1] + btm[1:] / mu[1:])
    )
    q_angular_cell = brm / mu
    q_angular_faces = 0.5 * (q_angular_cell + np.roll(q_angular_cell, -1, axis=1))

    divergence_q = (
        (q_radial_faces[1:] - q_radial_faces[:-1]) / dr
        + (q_angular_faces - np.roll(q_angular_faces, 1, axis=1)) / dtheta
    )
    rhs = -divergence_q

    c_radial = operator["c_radial"]
    c_outer = operator["c_outer"]
    c_angular = operator["c_angular"]
    diagonal = operator["diagonal"]

    def apply_operator(value: np.ndarray) -> np.ndarray:
        result = np.zeros_like(value)
        delta_r = value[1:] - value[:-1]
        result[:-1] -= c_radial * delta_r
        result[1:] += c_radial * delta_r
        result[-1] += c_outer * value[-1]
        result += c_angular * (value - np.roll(value, -1, axis=1))
        result += np.roll(c_angular, 1, axis=1) * (value - np.roll(value, 1, axis=1))
        return result

    az = np.zeros((nr, nt), dtype=float)
    rhs_norm = float(np.linalg.norm(rhs.ravel()))
    if rhs_norm == 0.0:
        residual_norm = 0.0
        iterations = 0
        converged = True
    else:
        residual = rhs.copy()
        preconditioned = residual / diagonal
        direction = preconditioned.copy()
        rz_old = float(np.sum(residual * preconditioned))
        converged = False
        residual_norm = 1.0
        iterations = 0
        for iterations in range(1, max_iterations + 1):
            product = apply_operator(direction)
            denominator = float(np.sum(direction * product))
            if not math.isfinite(denominator) or denominator <= 0:
                raise ArithmeticError("conjugate-gradient operator is not positive definite")
            step = rz_old / denominator
            az += step * direction
            residual -= step * product
            residual_norm = float(np.linalg.norm(residual.ravel()) / rhs_norm)
            if residual_norm <= tol:
                converged = True
                break
            preconditioned = residual / diagonal
            rz_new = float(np.sum(residual * preconditioned))
            if not math.isfinite(rz_new) or rz_old <= 0:
                raise ArithmeticError("conjugate-gradient preconditioner breakdown")
            direction = preconditioned + (rz_new / rz_old) * direction
            rz_old = rz_new
        if not converged:
            raise RuntimeError(
                f"polar Az solver did not converge in {max_iterations} iterations; "
                f"relative residual={residual_norm:.3e}"
            )

    d_az_dtheta = (
        np.roll(az, -1, axis=1) - np.roll(az, 1, axis=1)
    ) / (2.0 * dtheta)
    d_az_dr = np.gradient(az, r, axis=0, edge_order=2)
    field_radial = d_az_dtheta / r[:, None]
    field_tangential = -d_az_dr
    h_radial = (field_radial - brm) / (MU0 * mu)
    h_tangential = (field_tangential - btm) / (MU0 * mu)

    return {
        "A_z_Wb_per_m": az,
        "B_r_T": field_radial,
        "B_theta_T": field_tangential,
        "B_magnitude_T": np.hypot(field_radial, field_tangential),
        "H_r_A_per_m": h_radial,
        "H_theta_A_per_m": h_tangential,
        "mu_r": mu.copy(),
        "remanence_radial_t": brm.copy(),
        "remanence_tangential_t": btm.copy(),
        "r_centers_m": r,
        "theta_centers_rad": theta,
        "r_max_m": r_max,
        "dr_m": dr,
        "dtheta_rad": dtheta,
        "solver": "polar_finite_volume_jacobi_pcg",
        "iterations": iterations,
        "relative_residual": residual_norm,
        "converged": converged,
        "boundary_conditions": {
            "origin": "regularity, r*dA_z/dr -> 0",
            "outer_radius": "A_z = 0; outermost radial cell must be remanence-free",
        },
        "model_limits": [
            "2D cross-section; axial end effects omitted",
            "linear isotropic permeability; nonlinear B-H saturation omitted",
            "magnetostatic; eddy-current dynamics omitted",
        ],
    }


def maxwell_stress_torque(
    solution: dict,
    airgap_radius_m: float,
    axial_length_m: float,
) -> dict:
    """Integrate T_rtheta=Br*Btheta/mu0 on a remanence-free air-gap circle.

    The requested radius must lie between radial cell centres. The two
    adjacent cells must be air (mu_r=1) and have zero remanence.
    """
    radius = _finite_scalar("airgap_radius_m", airgap_radius_m)
    length = _finite_scalar("axial_length_m", axial_length_m)
    if radius <= 0 or length <= 0:
        raise ValueError("airgap radius and axial length must be positive")
    r = np.asarray(solution["r_centers_m"], dtype=float)
    theta = np.asarray(solution["theta_centers_rad"], dtype=float)
    if radius < r[0] or radius > r[-1]:
        raise ValueError("airgap radius must lie between radial cell centres")
    mu = np.asarray(solution["mu_r"], dtype=float)
    brm = np.asarray(solution["remanence_radial_t"], dtype=float)
    btm = np.asarray(solution["remanence_tangential_t"], dtype=float)
    upper = int(np.searchsorted(r, radius, side="right"))
    lower = max(0, upper - 1)
    upper = min(upper, len(r) - 1)
    for index in {lower, upper}:
        if not np.allclose(mu[index], 1.0, rtol=0, atol=1e-10):
            raise ValueError("Maxwell-stress contour must be in air (mu_r=1)")
        if np.any(np.abs(brm[index]) > 1e-12) or np.any(np.abs(btm[index]) > 1e-12):
            raise ValueError("Maxwell-stress contour must be outside permanent magnets")

    br = np.array([
        np.interp(radius, r, solution["B_r_T"][:, j])
        for j in range(len(theta))
    ])
    btheta = np.array([
        np.interp(radius, r, solution["B_theta_T"][:, j])
        for j in range(len(theta))
    ])
    dtheta = TAU / len(theta)
    torque = length * radius * radius / MU0 * float(np.sum(br * btheta) * dtheta)
    return {
        "torque_z_Nm": torque,
        "airgap_radius_m": radius,
        "axial_length_m": length,
        "method": "Maxwell_stress_tensor",
        "contour_condition": "air, mu_r=1, zero remanence",
    }


def maxwell_stress_torque_angle_gradients(
    material_map: dict,
    solution: dict,
    airgap_radius_m: float,
    axial_length_m: float,
    *,
    relative_tolerance: float = 1e-9,
    max_iterations: int = 10000,
) -> dict:
    """Return exact dTz/d(alpha_sector) for each remanence sector.

    The permeability map is held fixed. Since the current 2D magnetostatic
    operator is linear in the prescribed remanence source, the derivative of
    each sector's remanence components is:
        d(Brem_r)/d(alpha) = -Brem_theta
        d(Brem_theta)/d(alpha) = Brem_r
    within that sector and zero elsewhere.

    A derivative field solve is performed per sector using the same prepared
    permeability operator. Maxwell-stress torque is then differentiated:
        dTz/d(alpha) = L*r^2/mu0 * integral(
            dBr/d(alpha)*Btheta + Br*dBtheta/d(alpha)
        ) dtheta.

    This is exact for the discretized linear solver and fixed cell-sector masks.
    It is not valid when permeability depends on field/angle (e.g. nonlinear
    steel saturation), and it excludes eddy currents and axial end effects.
    """
    radius = _finite_scalar("airgap_radius_m", airgap_radius_m)
    length = _finite_scalar("axial_length_m", axial_length_m)
    if radius <= 0.0 or length <= 0.0:
        raise ValueError("airgap radius and axial length must be positive")
    if not isinstance(material_map, dict) or not isinstance(solution, dict):
        raise ValueError("material_map and solution must be dictionaries")

    required_map = (
        "mu_r", "remanence_radial_t", "remanence_tangential_t",
        "sector_masks", "r_max_m",
    )
    if any(key not in material_map for key in required_map):
        raise ValueError("material_map is missing required sector or material data")
    mu = np.asarray(material_map["mu_r"], dtype=float)
    brm = np.asarray(material_map["remanence_radial_t"], dtype=float)
    btm = np.asarray(material_map["remanence_tangential_t"], dtype=float)
    if mu.ndim != 2 or brm.shape != mu.shape or btm.shape != mu.shape:
        raise ValueError("material_map arrays must have matching two-dimensional shapes")
    if not np.all(np.isfinite(mu)) or np.any(mu <= 0.0):
        raise ValueError("material_map permeability must be positive and finite")
    if not np.all(np.isfinite(brm)) or not np.all(np.isfinite(btm)):
        raise ValueError("material_map remanence arrays must be finite")
    if not np.array_equal(np.asarray(solution.get("mu_r")), mu):
        raise ValueError("solution permeability does not match material_map")
    if not np.array_equal(np.asarray(solution.get("remanence_radial_t")), brm):
        raise ValueError("solution radial remanence does not match material_map")
    if not np.array_equal(np.asarray(solution.get("remanence_tangential_t")), btm):
        raise ValueError("solution tangential remanence does not match material_map")

    r_max = _finite_scalar("material_map r_max_m", material_map["r_max_m"])
    if solution.get("r_max_m") != r_max:
        raise ValueError("solution radial domain does not match material_map")
    nr, nt = mu.shape
    expected_r = (np.arange(nr, dtype=float) + 0.5) * (r_max / nr)
    expected_theta = (np.arange(nt, dtype=float) + 0.5) * (TAU / nt)
    r = np.asarray(solution.get("r_centers_m"), dtype=float)
    theta = np.asarray(solution.get("theta_centers_rad"), dtype=float)
    if not np.array_equal(r, expected_r) or not np.array_equal(theta, expected_theta):
        raise ValueError("solution grid coordinates do not match material_map")
    field_r = np.asarray(solution.get("B_r_T"), dtype=float)
    field_theta = np.asarray(solution.get("B_theta_T"), dtype=float)
    if (
        field_r.shape != mu.shape or field_theta.shape != mu.shape
        or not np.all(np.isfinite(field_r)) or not np.all(np.isfinite(field_theta))
    ):
        raise ValueError("solution field arrays must be finite and match material_map grid")

    masks = material_map["sector_masks"]
    if not isinstance(masks, dict):
        raise ValueError("material_map sector_masks must be a dictionary")
    base_torque = maxwell_stress_torque(solution, radius, length)
    base_br = np.asarray([
        np.interp(radius, r, solution["B_r_T"][:, j])
        for j in range(len(theta))
    ])
    base_btheta = np.asarray([
        np.interp(radius, r, solution["B_theta_T"][:, j])
        for j in range(len(theta))
    ])
    dtheta = TAU / len(theta)
    operator = prepare_polar_operator(mu, r_max)
    gradients = {}

    occupied_sector_cells = np.zeros(mu.shape, dtype=bool)
    for sector_id, raw_mask in masks.items():
        mask = np.asarray(raw_mask)
        if mask.dtype.kind != "b" or mask.shape != mu.shape:
            raise ValueError(f"sector mask {sector_id} must be a boolean array matching material_map")
        if np.any(occupied_sector_cells & mask):
            raise ValueError("sector masks must not overlap")
        occupied_sector_cells |= mask
        derivative_brm = np.zeros_like(brm)
        derivative_btm = np.zeros_like(btm)
        derivative_brm[mask] = -btm[mask]
        derivative_btm[mask] = brm[mask]
        derivative_solution = solve_polar_vector_potential(
            mu,
            derivative_brm,
            derivative_btm,
            r_max,
            relative_tolerance=relative_tolerance,
            max_iterations=max_iterations,
            prepared_operator=operator,
        )
        # The derivative source must also be zero on the selected air-gap contour.
        maxwell_stress_torque(derivative_solution, radius, length)
        derivative_br = np.asarray([
            np.interp(radius, r, derivative_solution["B_r_T"][:, j])
            for j in range(len(theta))
        ])
        derivative_btheta = np.asarray([
            np.interp(radius, r, derivative_solution["B_theta_T"][:, j])
            for j in range(len(theta))
        ])
        gradients[str(sector_id)] = (
            length * radius * radius / MU0
            * float(np.sum(
                derivative_br * base_btheta + base_br * derivative_btheta
            ) * dtheta)
        )

    return {
        "base_torque_z_Nm": float(base_torque["torque_z_Nm"]),
        "torque_angle_gradients_Nm_per_rad": gradients,
        "airgap_radius_m": radius,
        "axial_length_m": length,
        "method": "linear_remanence_sensitivity_of_maxwell_stress_torque",
        "permeability_held_fixed": True,
        "derivative_solve_count": len(gradients),
        "evidence_status": "EXACT_FOR_DISCRETIZED_LINEAR_FIXED_PERMEABILITY_MODEL",
        "model_limits": [
            "linear isotropic permeability; nonlinear steel saturation omitted",
            "prescribed sector remanence; mutual magnet recoil/demagnetization omitted",
            "2D cross-section; axial end effects omitted",
            "magnetostatic; eddy-current and motion-induced effects omitted",
        ],
    }



def maxwell_stress_force(
    solution: dict,
    airgap_radius_m: float,
    axial_length_m: float,
) -> dict:
    """Integrate the radial Maxwell-stress resultant on an air-gap circle.

    Uses the cylindrical stress-tensor contour expressions for Fx and Fy.
    The requested contour must be in air with zero remanence on both adjacent
    radial cells. The result includes the finite active axial length.
    """
    radius = _finite_scalar("airgap_radius_m", airgap_radius_m)
    length = _finite_scalar("axial_length_m", axial_length_m)
    if radius <= 0 or length <= 0:
        raise ValueError("airgap radius and axial length must be positive")
    r = np.asarray(solution["r_centers_m"], dtype=float)
    theta = np.asarray(solution["theta_centers_rad"], dtype=float)
    if radius < r[0] or radius > r[-1]:
        raise ValueError("airgap radius must lie between radial cell centres")
    mu = np.asarray(solution["mu_r"], dtype=float)
    brm = np.asarray(solution["remanence_radial_t"], dtype=float)
    btm = np.asarray(solution["remanence_tangential_t"], dtype=float)
    upper = int(np.searchsorted(r, radius, side="right"))
    lower = max(0, upper - 1)
    upper = min(upper, len(r) - 1)
    for index in {lower, upper}:
        if not np.allclose(mu[index], 1.0, rtol=0, atol=1e-10):
            raise ValueError("Maxwell-stress contour must be in air (mu_r=1)")
        if np.any(np.abs(brm[index]) > 1e-12) or np.any(np.abs(btm[index]) > 1e-12):
            raise ValueError("Maxwell-stress contour must be outside permanent magnets")

    br = np.array([
        np.interp(radius, r, solution["B_r_T"][:, j])
        for j in range(len(theta))
    ])
    btheta = np.array([
        np.interp(radius, r, solution["B_theta_T"][:, j])
        for j in range(len(theta))
    ])
    dtheta = TAU / len(theta)
    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    radial_normal_stress = 0.5 * (br * br - btheta * btheta)
    shear_stress = br * btheta
    fx = length * radius / MU0 * float(
        np.sum(cos_theta * radial_normal_stress - sin_theta * shear_stress) * dtheta
    )
    fy = length * radius / MU0 * float(
        np.sum(sin_theta * radial_normal_stress + cos_theta * shear_stress) * dtheta
    )
    return {
        "force_x_N": fx,
        "force_y_N": fy,
        "force_magnitude_N": math.hypot(fx, fy),
        "force_angle_rad": math.atan2(fy, fx),
        "airgap_radius_m": radius,
        "axial_length_m": length,
        "method": "Maxwell_stress_tensor",
        "contour_condition": "air, mu_r=1, zero remanence",
    }
