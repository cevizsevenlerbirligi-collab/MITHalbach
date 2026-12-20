"""Separate radial-only and angular-only convergence on the CMG reference.

This is a 2-D linear magnetostatic scenario study. The PM magnetization
pattern remains radial-alternating and is not confirmed as the exact paper case.
The maximum grid contains 1.12 million cells. Angular resolutions are chosen to align
all sector edges exactly with cell faces. Monitor memory and runtime on constrained machines.
The inner-rotor phase is 22 angular cells on the 1400-cell grid (about 0.098736 rad):
a diagnostic off-equilibrium scenario, not a source-confirmed operating phase.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.polar_field_2d import (
    MU0,
    build_polar_material_map,
    maxwell_stress_torque,
    solve_polar_vector_potential,
)

ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "data" / "javanmardi_2024_reference_case.json"
R_MAX_M = 0.100
AXIAL_LENGTH_M = 1.0  # unit-length normalization; source active length is unknown
SOLVER_TOLERANCE = 1e-8
MAX_ITERATIONS = 15000
PHASE_SCENARIO_RAD = {"inner": 22.0 * 2.0 * math.pi / 1400.0, "outer": 0.0, "modulator": 0.0}

# One baseline plus independent radial-only and angular-only refinements.
STUDIES = (
    {"label": "baseline", "nr": 400, "nt": 1400},
    {"label": "radial_only", "nr": 800, "nt": 1400},
    {"label": "angular_only", "nr": 400, "nt": 2800},
)

# Three stress contours per physical air gap. All are strictly inside the
# published 1 mm air gaps and outside PM / modulator material.
CONTOURS_M = {
    "inner": (0.029400, 0.029500, 0.029600),
    "outer": (0.035400, 0.035500, 0.035600),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative_spread(values: list[float]) -> float | None:
    scale = max(abs(v) for v in values)
    return None if scale == 0.0 else (max(values) - min(values)) / scale


def relative_change(current: float, previous: float) -> float | None:
    scale = max(abs(current), abs(previous))
    return 0.0 if scale == 0.0 else abs(current - previous) / scale


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def air_gradient_stencil_indices(material: dict, radius_m: float) -> list[int]:
    """Return every radial cell used by contour interpolation and dAz/dr.

    B_theta is formed with numpy.gradient(edge_order=2). For an interior
    sample, each interpolated B_theta value depends on its own radial cell
    and the immediately adjacent cells on both sides. Every such cell must
    remain in homogeneous, remanence-free air.
    """
    r = np.asarray(material["r_centers_m"], dtype=float)
    if radius_m < r[0] or radius_m > r[-1]:
        raise AssertionError("stress contour lies outside radial cell centres")
    upper = int(np.searchsorted(r, radius_m, side="right"))
    lower = max(0, upper - 1)
    upper = min(upper, len(r) - 1)
    indices: set[int] = set()
    for index in {lower, upper}:
        indices.update(range(max(0, index - 1), min(len(r), index + 2)))

    mu = np.asarray(material["mu_r"], dtype=float)
    brm = np.asarray(material["remanence_radial_t"], dtype=float)
    btm = np.asarray(material["remanence_tangential_t"], dtype=float)
    for index in sorted(indices):
        require(
            np.allclose(mu[index], 1.0, rtol=0.0, atol=1e-10),
            f"radial derivative stencil cell {index} is not air at r={radius_m}",
        )
        require(
            np.all(np.abs(brm[index]) <= 1e-12)
            and np.all(np.abs(btm[index]) <= 1e-12),
            f"radial derivative stencil cell {index} contains remanence at r={radius_m}",
        )
    return sorted(indices)


def angular_boundary_alignment_residuals(
    sectors: list[dict],
    angular_cells: int,
) -> dict[str, float]:
    """Measure each non-full-circle sector edge's distance to an angular cell face."""
    dtheta = 2.0 * math.pi / angular_cells
    residuals = {}
    for sector in sectors:
        width = float(sector["angular_width_rad"])
        if width >= 2.0 * math.pi - 1e-12:
            continue
        center = float(sector["theta_center_rad"])
        for side, edge in (
            ("lower", center - width / 2.0),
            ("upper", center + width / 2.0),
        ):
            q = (edge % (2.0 * math.pi)) / dtheta
            residuals[f"{sector['sector_id']}:{side}"] = abs(q - round(q))
    return residuals


def unsigned_shear_torque_scale(
    solution: dict,
    radius_m: float,
    axial_length_m: float,
) -> float:
    """Return the unsigned integral of local Maxwell shear contributions.

    Unlike net torque, this scale does not vanish through angular cancellation.
    It is used to expose whether a small net torque is cancellation-dominated.
    """
    r = np.asarray(solution["r_centers_m"], dtype=float)
    theta = np.asarray(solution["theta_centers_rad"], dtype=float)
    br = np.asarray([
        np.interp(radius_m, r, solution["B_r_T"][:, j])
        for j in range(len(theta))
    ])
    btheta = np.asarray([
        np.interp(radius_m, r, solution["B_theta_T"][:, j])
        for j in range(len(theta))
    ])
    dtheta = 2.0 * math.pi / len(theta)
    return (
        axial_length_m * radius_m * radius_m / MU0
        * float(np.sum(np.abs(br * btheta)) * dtheta)
    )


def main() -> None:
    case_bytes = CASE_PATH.read_bytes()
    case = json.loads(case_bytes)
    sectors, metadata = build_javanmardi_2024_sectors(
        case, R_MAX_M,
        inner_rotor_angle_rad=PHASE_SCENARIO_RAD["inner"],
        outer_rotor_angle_rad=PHASE_SCENARIO_RAD["outer"],
        modulator_phase_rad=PHASE_SCENARIO_RAD["modulator"],
    )

    # Both radial interfaces and all finite sector edges must coincide with
    # cell faces. This prevents geometry rasterization from masquerading as
    # angular field-discretization error.
    radial_interfaces = sorted({
        value
        for sector in sectors
        for value in (sector["r_inner_m"], sector["r_outer_m"])
    })
    alignment = {}
    for study in STUDIES:
        dr = R_MAX_M / study["nr"]
        residuals = {}
        for radius in radial_interfaces:
            q = radius / dr
            residual = abs(q - round(q))
            residuals[f"{radius:.9f}"] = residual
            require(residual <= 1e-10,
                    f"radial interface {radius} m not aligned for {study['label']}")
        alignment[study["label"]] = residuals

    angular_alignment = {}
    for study in STUDIES:
        residuals = angular_boundary_alignment_residuals(sectors, study["nt"])
        require(
            all(value <= 1e-10 for value in residuals.values()),
            f"one or more angular sector boundaries are not cell-face aligned for {study['label']}",
        )
        angular_alignment[study["label"]] = residuals

    input_payload = {
        "benchmark_id": case["benchmark_id"],
        "case_sha256": hashlib.sha256(case_bytes).hexdigest(),
        "r_max_m": R_MAX_M,
        "axial_length_m": AXIAL_LENGTH_M,
        "axial_length_interpretation": "unit length normalization, not source-specified",
        "solver_relative_tolerance": SOLVER_TOLERANCE,
        "max_iterations": MAX_ITERATIONS,
        "studies": STUDIES,
        "stress_contours_m": CONTOURS_M,
        "rotor_and_modulator_phases_rad": PHASE_SCENARIO_RAD,
        "phase_scenario_note": (
            "Inner-rotor phase is 22 angular cells on the 1400-cell grid "
            "(about 0.098736 rad) so sector boundaries align exactly; this is a "
            "diagnostic off-equilibrium scenario, not source-confirmed."
        ),
        "magnetization_scenario": metadata["magnetization_scenario"],
        "radial_interface_alignment": alignment,
        "angular_boundary_alignment": angular_alignment,
    }
    input_hash = hashlib.sha256(
        json.dumps(input_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()

    results = []
    by_label = {}
    stencil_preflight = {}
    for study in STUDIES:
        nr, nt = study["nr"], study["nt"]
        material = build_polar_material_map(R_MAX_M, nr, nt, sectors)
        stencil_preflight[study["label"]] = {
            gap: {
                f"{radius:.9f}": air_gradient_stencil_indices(material, radius)
                for radius in radii
            }
            for gap, radii in CONTOURS_M.items()
        }
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            R_MAX_M,
            relative_tolerance=SOLVER_TOLERANCE,
            max_iterations=MAX_ITERATIONS,
        )
        require(solution["converged"], f"{study['label']} solver did not converge")
        require(math.isfinite(solution["relative_residual"]),
                f"{study['label']} residual is non-finite")

        gap_results = {}
        for gap, radii in CONTOURS_M.items():
            torques = []
            contour_results = []
            for radius in radii:
                value = float(maxwell_stress_torque(
                    solution, radius, AXIAL_LENGTH_M
                )["torque_z_Nm"])
                require(math.isfinite(value), f"{study['label']} {gap} torque is non-finite")
                shear_scale = unsigned_shear_torque_scale(
                    solution, radius, AXIAL_LENGTH_M
                )
                cancellation_fraction = (
                    abs(value) / shear_scale if shear_scale > 0.0 else None
                )
                torques.append(value)
                contour_results.append({
                    "radius_m": radius,
                    "torque_Nm": value,
                    "unsigned_shear_torque_scale_Nm": shear_scale,
                    "torque_cancellation_fraction": cancellation_fraction,
                })
            mean_torque = sum(torques) / len(torques)
            mean_shear_scale = sum(
                item["unsigned_shear_torque_scale_Nm"]
                for item in contour_results
            ) / len(contour_results)
            gap_results[gap] = {
                "contours": contour_results,
                "mean_signed_torque_Nm": mean_torque,
                "mean_abs_torque_Nm": abs(mean_torque),
                "mean_unsigned_shear_torque_scale_Nm": mean_shear_scale,
                "mean_torque_cancellation_fraction": (
                    abs(mean_torque) / mean_shear_scale
                    if mean_shear_scale > 0.0 else None
                ),
                "relative_contour_spread": relative_spread(torques),
            }

        inner_abs = gap_results["inner"]["mean_abs_torque_Nm"]
        outer_abs = gap_results["outer"]["mean_abs_torque_Nm"]
        ratio = None if outer_abs == 0.0 else inner_abs / outer_abs

        result = {
            "label": study["label"],
            "radial_cells": nr,
            "angular_cells": nt,
            "dr_m": material["dr_m"],
            "dtheta_rad": material["dtheta_rad"],
            "pcg_iterations": solution["iterations"],
            "pcg_relative_residual": solution["relative_residual"],
            "converged": solution["converged"],
            "gap_torque": gap_results,
            "inner_to_outer_absolute_torque_ratio": ratio,
            "ratio_reference_0p4_relative_difference": (
                None if ratio is None else abs(ratio - 0.4) / 0.4
            ),
        }
        results.append(result)
        by_label[study["label"]] = result

    baseline = by_label["baseline"]
    comparisons = {}
    for label in ("radial_only", "angular_only"):
        current = by_label[label]
        comparisons[label] = {}
        for gap in ("inner", "outer"):
            comparisons[label][gap] = {}
            for index, radius in enumerate(CONTOURS_M[gap]):
                old = baseline["gap_torque"][gap]["contours"][index]["torque_Nm"]
                new = current["gap_torque"][gap]["contours"][index]["torque_Nm"]
                comparisons[label][gap][f"{radius:.5f}"] = {
                    "baseline_torque_Nm": old,
                    "refined_torque_Nm": new,
                    "relative_change_from_baseline": relative_change(new, old),
                }

    report = {
        "schema_version": 1,
        "study": "CMG reference radial-only and angular-only convergence",
        "evidence_status": "NUMERICAL_STUDY_OUTPUT_NOT_YET_REVIEWED",
        "input_sha256": input_hash,
        "source_hashes": {
            "runner_sha256": sha256(Path(__file__).resolve()),
            "geometry_builder_sha256": sha256(ROOT / "src" / "mithalbach" / "gear_benchmarks.py"),
            "solver_sha256": sha256(ROOT / "src" / "mithalbach" / "polar_field_2d.py"),
            "case_sha256": hashlib.sha256(case_bytes).hexdigest(),
        },
        "model_scope": [
            "2-D linear isotropic magnetostatic model",
            "radial-alternating PM magnetization is assumed, not source-confirmed",
            "inner rotor phase about 0.098736 rad, outer rotor and modulator phase zero are diagnostic scenario inputs, not source-confirmed",
            "outer Az=0 boundary at 100 mm requires a separate sensitivity study",
            "axial length is normalized to 1 m; source active length is unspecified",
            "no nonlinear B-H, recoil coupling, eddy currents, axial end effects or motion",
            "no experimental validation",
        ],
        "grid_alignment": {
            "radial_interface_cell_faces": alignment,
            "angular_sector_cell_faces": angular_alignment,
        },
        "air_only_radial_derivative_stencil_preflight": stencil_preflight,
        "results": results,
        "relative_changes_from_baseline": comparisons,
        "interpretation_warning": (
            "Torque ratio near 0.4 is only a diagnostic at this assumed static "
            "phase. It is not a pass criterion until the exact magnetization "
            "pattern, phase/load-angle convention and synchronous operating "
            "trajectory are reconstructed."
        ),
    }
    output = ROOT / "artifacts" / "cmg_axis_separated_convergence.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "input_sha256": input_hash,
        "source_hashes": report["source_hashes"],
        "results": [
            {
                "label": item["label"],
                "mesh": f"{item['radial_cells']}x{item['angular_cells']}",
                "iterations": item["pcg_iterations"],
                "residual": item["pcg_relative_residual"],
                "inner_mean_torque_Nm": item["gap_torque"]["inner"]["mean_signed_torque_Nm"],
                "outer_mean_torque_Nm": item["gap_torque"]["outer"]["mean_signed_torque_Nm"],
                "inner_contour_spread": item["gap_torque"]["inner"]["relative_contour_spread"],
                "outer_contour_spread": item["gap_torque"]["outer"]["relative_contour_spread"],
                "inner_torque_cancellation_fraction": item["gap_torque"]["inner"]["mean_torque_cancellation_fraction"],
                "outer_torque_cancellation_fraction": item["gap_torque"]["outer"]["mean_torque_cancellation_fraction"],
                "absolute_torque_ratio": item["inner_to_outer_absolute_torque_ratio"],
            }
            for item in results
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
