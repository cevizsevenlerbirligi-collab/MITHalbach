"""Independent Maxwell-stress torque reconstruction cross-check.

Uses the same converged Az solution as the production solver, but reconstructs
Br with a Fourier spectral angular derivative and Btheta with a fourth-order
five-point radial derivative. Contour values are evaluated with a local
five-node Lagrange interpolant. This is an independent post-processing path,
not an independent PDE solver.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

from mithalbach.polar_field_2d import (
    MU0,
    build_polar_material_map,
    maxwell_stress_torque,
    solve_polar_vector_potential,
)

R_MAX_M = 0.08
AXIAL_LENGTH_M = 0.02
CONTOUR_RADII_M = (0.025, 0.030, 0.035)
MESHES = ((64, 128), (128, 256), (256, 512))
SECTORS = (
    {
        "sector_id": "inner_rotor_sector",
        "r_inner_m": 0.0125,
        "r_outer_m": 0.0225,
        "theta_center_rad": 0.0,
        "angular_width_rad": math.pi / 2.0,
        "mu_r": 1.05,
        "remanence_t": 0.8,
        "magnetization_angle_rad": 0.17,
    },
    {
        "sector_id": "outer_stator_sector",
        "r_inner_m": 0.040,
        "r_outer_m": 0.050,
        "theta_center_rad": math.pi / 2.0,
        "angular_width_rad": math.pi / 2.0,
        "mu_r": 1.05,
        "remanence_t": 0.8,
        "magnetization_angle_rad": 1.13,
    },
)
SOLVER_RELATIVE_TOLERANCE = 1e-9


def _spectral_d_dtheta(values: np.ndarray, dtheta: float) -> np.ndarray:
    """Periodic Fourier derivative on the uniformly spaced cell-centre grid."""
    count = values.shape[1]
    wave_numbers = 2.0 * math.pi * np.fft.fftfreq(count, d=dtheta)
    spectrum = np.fft.fft(values, axis=1)
    if count % 2 == 0:
        spectrum[:, count // 2] = 0.0  # real-valued Nyquist mode derivative
    return np.fft.ifft(
        spectrum * (1j * wave_numbers[None, :]), axis=1
    ).real


def _radial_derivative_fourth_order(values: np.ndarray, dr: float) -> np.ndarray:
    """Fourth-order centred five-point derivative on a uniform radial grid."""
    derivative = np.full_like(values, np.nan, dtype=float)
    derivative[2:-2] = (
        values[:-4] - 8.0 * values[1:-3]
        + 8.0 * values[3:-1] - values[4:]
    ) / (12.0 * dr)
    return derivative


def _lagrange_at(x_nodes: np.ndarray, values: np.ndarray, x_eval: float) -> np.ndarray:
    """Evaluate the degree-four interpolant along axis zero at x_eval."""
    weights = np.ones(len(x_nodes), dtype=float)
    for i in range(len(x_nodes)):
        for j in range(len(x_nodes)):
            if i != j:
                denominator = x_nodes[i] - x_nodes[j]
                if denominator == 0.0:
                    raise ValueError("interpolation nodes must be distinct")
                weights[i] *= (x_eval - x_nodes[j]) / denominator
    return np.tensordot(weights, values, axes=(0, 0))


def independent_torque(solution: dict, radius_m: float, length_m: float) -> float:
    """Reconstruct fields and integrate Maxwell stress without production helpers."""
    az = np.asarray(solution["A_z_Wb_per_m"], dtype=float)
    r = np.asarray(solution["r_centers_m"], dtype=float)
    theta = np.asarray(solution["theta_centers_rad"], dtype=float)
    if az.ndim != 2 or az.shape != (len(r), len(theta)):
        raise ValueError("A_z and coordinate arrays have inconsistent shapes")
    if not np.all(np.isfinite(az)):
        raise ValueError("A_z contains non-finite values")
    if not (r[2] < radius_m < r[-3]):
        raise ValueError("contour too close to radial boundary for five-point stencil")

    dr = float(r[1] - r[0])
    dtheta = 2.0 * math.pi / len(theta)
    if not np.allclose(np.diff(r), dr, rtol=1e-12, atol=1e-15):
        raise ValueError("radial grid must be uniform")
    if not np.allclose(np.diff(theta), dtheta, rtol=1e-12, atol=1e-15):
        raise ValueError("angular grid must be uniform")

    d_az_dtheta = _spectral_d_dtheta(az, dtheta)
    d_az_dr = _radial_derivative_fourth_order(az, dr)
    br_grid = d_az_dtheta / r[:, None]
    btheta_grid = -d_az_dr

    nearest = int(np.argmin(np.abs(r - radius_m)))
    start = max(0, min(nearest - 2, len(r) - 5))
    indices = np.arange(start, start + 5)
    x_nodes = (r[indices] - radius_m) / dr
    br = _lagrange_at(x_nodes, br_grid[indices], 0.0)
    btheta = _lagrange_at(x_nodes, btheta_grid[indices], 0.0)

    torque = (
        length_m * radius_m**2 / MU0
        * float(np.sum(br * btheta) * dtheta)
    )
    return torque


def _relative_difference(a: float, b: float) -> float:
    scale = max(abs(a), abs(b))
    return 0.0 if scale == 0.0 else abs(a - b) / scale


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    solver_path = root / "src" / "mithalbach" / "polar_field_2d.py"
    runner_path = Path(__file__).resolve()
    results = []

    for nr, nt in MESHES:
        material = build_polar_material_map(R_MAX_M, nr, nt, SECTORS)
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            R_MAX_M,
            relative_tolerance=SOLVER_RELATIVE_TOLERANCE,
        )
        contour_results = []
        for radius in CONTOUR_RADII_M:
            reference = maxwell_stress_torque(
                solution, radius, AXIAL_LENGTH_M
            )["torque_z_Nm"]
            independent = independent_torque(
                solution, radius, AXIAL_LENGTH_M
            )
            contour_results.append({
                "radius_m": radius,
                "production_torque_Nm": reference,
                "independent_torque_Nm": independent,
                "absolute_difference_Nm": abs(reference - independent),
                "relative_difference": _relative_difference(reference, independent),
                "production_method": "numpy.gradient + linear radial interpolation",
                "independent_method": (
                    "Fourier spectral angular derivative + fourth-order "
                    "five-point radial derivative + five-node Lagrange evaluation"
                ),
            })
        results.append({
            "mesh": f"{nr}x{nt}",
            "pcg_converged": bool(solution["converged"]),
            "pcg_relative_residual": float(solution["relative_residual"]),
            "pcg_iterations": int(solution["iterations"]),
            "contours": contour_results,
            "maximum_relative_difference": max(
                item["relative_difference"] for item in contour_results
            ),
        })

    report = {
        "schema_version": 1,
        "study": "Independent post-processing cross-check of 2D Maxwell-stress torque",
        "evidence_status": "NUMERICAL_CROSSCHECK_OUTPUT_NOT_YET_REVIEWED",
        "model_scope": (
            "Same 2D linear isotropic fixed-permeability synthetic Az solution; "
            "independent field-derivative, contour-interpolation and torque-integration "
            "post-processing only; not an independent PDE solver or experiment"
        ),
        "geometry": {
            "r_max_m": R_MAX_M,
            "axial_length_m": AXIAL_LENGTH_M,
            "contour_radii_m": CONTOUR_RADII_M,
            "meshes": MESHES,
            "sectors": SECTORS,
            "solver_relative_tolerance": SOLVER_RELATIVE_TOLERANCE,
        },
        "source_hashes": {
            "runner_sha256": _sha256(runner_path),
            "solver_sha256": _sha256(solver_path),
        },
        "results": results,
    }
    output = root / "artifacts" / "independent_torque_crosscheck.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output.relative_to(root)),
        "source_hashes": report["source_hashes"],
        "mesh_results": [
            {
                "mesh": item["mesh"],
                "maximum_relative_difference": item["maximum_relative_difference"],
                "pcg_relative_residual": item["pcg_relative_residual"],
            }
            for item in results
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
