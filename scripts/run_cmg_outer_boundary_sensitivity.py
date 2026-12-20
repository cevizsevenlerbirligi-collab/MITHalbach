"""Quantify the outer Az=0 boundary sensitivity for the CMG benchmark.

The study keeps radial cell size and angular mesh fixed within each comparison
family. It separates a fine-grid 100/120 mm comparison from a coarse-grid
100/150/200 mm comparison; coarse torque values are not used as final
performance estimates.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

from mithalbach.polar_field_2d import (
    build_polar_material_map,
    maxwell_stress_torque,
    solve_polar_vector_potential,
)

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "scripts" / "run_cmg_axis_separated_convergence.py"
SPEC = importlib.util.spec_from_file_location("cmg_axis_convergence_runner", RUNNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load shared CMG convergence helpers")
AXIS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AXIS)

CASE_PATH = ROOT / "data" / "javanmardi_2024_reference_case.json"
ANGULAR_CELLS = 1400
PHASES = AXIS.PHASE_SCENARIO_RAD
CONTOURS = AXIS.CONTOURS_M
AXIAL_LENGTH_M = 1.0
TOLERANCE = 1e-8
MAX_ITERATIONS = 15000

# Compare boundaries at identical dr and dtheta within each family.
STUDIES = (
    {"family": "fine_dr_0p25mm", "label": "fine_100mm", "r_max_m": 0.100, "nr": 400},
    {"family": "fine_dr_0p25mm", "label": "fine_120mm", "r_max_m": 0.120, "nr": 480},
    {"family": "coarse_dr_0p5mm", "label": "coarse_100mm", "r_max_m": 0.100, "nr": 200},
    {"family": "coarse_dr_0p5mm", "label": "coarse_150mm", "r_max_m": 0.150, "nr": 300},
    {"family": "coarse_dr_0p5mm", "label": "coarse_200mm", "r_max_m": 0.200, "nr": 400},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative_difference(a: float, b: float) -> float:
    scale = max(abs(a), abs(b), 1e-30)
    return abs(a - b) / scale


def main() -> None:
    case_bytes = CASE_PATH.read_bytes()
    case = json.loads(case_bytes)
    all_results = []
    for study in STUDIES:
        r_max = float(study["r_max_m"])
        nr = int(study["nr"])
        dr = r_max / nr
        require = AXIS.require
        require(abs(dr - (0.00025 if study["family"].startswith("fine") else 0.0005)) < 1e-12,
                f"unexpected radial spacing in {study['label']}")

        sectors, metadata = AXIS.build_javanmardi_2024_sectors(
            case,
            r_max,
            inner_rotor_angle_rad=PHASES["inner"],
            outer_rotor_angle_rad=PHASES["outer"],
            modulator_phase_rad=PHASES["modulator"],
        )
        angular_alignment = AXIS.angular_boundary_alignment_residuals(
            sectors, ANGULAR_CELLS
        )
        require(bool(angular_alignment), "angular alignment audit returned no boundaries")
        require(max(angular_alignment.values()) <= 1e-10,
                f"angular sector boundaries are not aligned for {study['label']}")

        radial_interfaces = sorted({
            value for sector in sectors
            for value in (sector["r_inner_m"], sector["r_outer_m"])
        })
        radial_alignment = {
            f"{radius:.9f}": abs(radius / dr - round(radius / dr))
            for radius in radial_interfaces
        }
        require(max(radial_alignment.values()) <= 1e-10,
                f"radial interfaces are not aligned for {study['label']}")

        material = build_polar_material_map(r_max, nr, ANGULAR_CELLS, sectors)
        stencil_audit = {
            gap: {
                f"{radius:.9f}": AXIS.air_gradient_stencil_indices(material, radius)
                for radius in radii
            }
            for gap, radii in CONTOURS.items()
        }
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            r_max,
            relative_tolerance=TOLERANCE,
            max_iterations=MAX_ITERATIONS,
        )
        require(solution["converged"], f"PCG did not converge for {study['label']}")
        require(math.isfinite(solution["relative_residual"]),
                f"non-finite PCG residual for {study['label']}")

        gaps = {}
        for gap, radii in CONTOURS.items():
            contour_values = []
            for radius in radii:
                torque = float(maxwell_stress_torque(
                    solution, radius, AXIAL_LENGTH_M
                )["torque_z_Nm"])
                require(math.isfinite(torque), f"non-finite torque for {study['label']} {gap}")
                shear_scale = AXIS.unsigned_shear_torque_scale(
                    solution, radius, AXIAL_LENGTH_M
                )
                contour_values.append({
                    "radius_m": radius,
                    "torque_Nm": torque,
                    "unsigned_shear_scale_Nm": shear_scale,
                    "cancellation_fraction": abs(torque) / shear_scale if shear_scale > 0 else None,
                })
            values = [item["torque_Nm"] for item in contour_values]
            gaps[gap] = {
                "contours": contour_values,
                "mean_signed_torque_Nm": float(np.mean(values)),
                "relative_contour_spread": AXIS.relative_spread(values),
            }

        az = solution["A_z_Wb_per_m"]
        all_results.append({
            "family": study["family"],
            "label": study["label"],
            "r_max_m": r_max,
            "air_buffer_beyond_yoke_m": r_max - 0.050,
            "radial_cells": nr,
            "angular_cells": ANGULAR_CELLS,
            "dr_m": dr,
            "pcg_iterations": solution["iterations"],
            "pcg_relative_residual": solution["relative_residual"],
            "converged": solution["converged"],
            "outermost_cell_Az_rms_Wb_per_m": float(np.sqrt(np.mean(az[-1] ** 2))),
            "outermost_cell_Az_max_abs_Wb_per_m": float(np.max(np.abs(az[-1]))),
            "max_abs_Az_Wb_per_m": float(np.max(np.abs(az))),
            "outermost_cell_Az_relative_rms": float(
                np.sqrt(np.mean(az[-1] ** 2)) / max(np.max(np.abs(az)), 1e-30)
            ),
            "gaps": gaps,
            "radial_interface_alignment_residuals": radial_alignment,
            "angular_boundary_alignment_max_cell_fraction": max(angular_alignment.values()),
            "air_only_gradient_stencil_preflight": stencil_audit,
            "magnetization_scenario": metadata["magnetization_scenario"],
        })

    family_baselines = {
        "fine_dr_0p25mm": next(x for x in all_results if x["label"] == "fine_100mm"),
        "coarse_dr_0p5mm": next(x for x in all_results if x["label"] == "coarse_100mm"),
    }
    comparisons = []
    for item in all_results:
        baseline = family_baselines[item["family"]]
        if item["label"] == baseline["label"]:
            continue
        entry = {
            "family": item["family"],
            "baseline_label": baseline["label"],
            "comparison_label": item["label"],
            "boundary_radius_change_m": item["r_max_m"] - baseline["r_max_m"],
            "gaps": {},
        }
        for gap in ("inner", "outer"):
            entry["gaps"][gap] = {}
            for index, contour in enumerate(CONTOURS[gap]):
                base_t = baseline["gaps"][gap]["contours"][index]["torque_Nm"]
                test_t = item["gaps"][gap]["contours"][index]["torque_Nm"]
                entry["gaps"][gap][f"{contour:.5f}"] = {
                    "baseline_torque_Nm": base_t,
                    "comparison_torque_Nm": test_t,
                    "relative_difference": relative_difference(base_t, test_t),
                }
        comparisons.append(entry)

    report = {
        "schema_version": 1,
        "study": "CMG outer Dirichlet boundary sensitivity",
        "evidence_status": "NUMERICAL_STUDY_OUTPUT_NOT_YET_REVIEWED",
        "case_sha256": hashlib.sha256(case_bytes).hexdigest(),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "solver_sha256": sha256(ROOT / "src" / "mithalbach" / "polar_field_2d.py"),
        "geometry_builder_sha256": sha256(ROOT / "src" / "mithalbach" / "gear_benchmarks.py"),
        "model_scope": [
            "2-D linear isotropic magnetostatic model",
            "radial-alternating PM magnetization is assumed, not source-confirmed",
            "inner rotor phase about 0.098736 rad is a diagnostic scenario, not source-confirmed",
            "outer rotor and modulator phase are zero scenario inputs",
            "axial length normalized to 1 m; source active length is unspecified",
            "no nonlinear B-H, recoil coupling, eddy currents, axial end effects or motion",
            "no experimental validation",
        ],
        "studies": all_results,
        "same_resolution_boundary_comparisons": comparisons,
        "interpretation_warning": (
            "Coarse-grid torque values are not performance estimates because their "
            "air-gap contour spreads may be large. Boundary sensitivity must be "
            "interpreted within each fixed-dr family, not by comparing fine and coarse families."
        ),
    }
    out = ROOT / "artifacts" / "cmg_outer_boundary_sensitivity.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(out.relative_to(ROOT)),
        "runner_sha256": report["runner_sha256"],
        "studies": [
            {
                "label": item["label"],
                "r_max_m": item["r_max_m"],
                "dr_m": item["dr_m"],
                "iterations": item["pcg_iterations"],
                "residual": item["pcg_relative_residual"],
                "inner_mean_torque_Nm": item["gaps"]["inner"]["mean_signed_torque_Nm"],
                "outer_mean_torque_Nm": item["gaps"]["outer"]["mean_signed_torque_Nm"],
                "inner_contour_spread": item["gaps"]["inner"]["relative_contour_spread"],
                "outer_contour_spread": item["gaps"]["outer"]["relative_contour_spread"],
                "outermost_cell_Az_relative_rms": item["outermost_cell_Az_relative_rms"],
            }
            for item in all_results
        ],
        "same_resolution_boundary_comparisons": comparisons,
    }, indent=2))


if __name__ == "__main__":
    main()
