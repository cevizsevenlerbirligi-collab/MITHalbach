#!/usr/bin/env python3
"""Run one 2D polar field solve for the 2024 published CMG benchmark scenario.

The radial-alternating PM pattern is a declared scenario assumption until the
case-specific magnetization pattern is reconstructed from the source figure.
The default 1 m active length is only a normalization for 2D torque/force; the
source benchmark does not state an active axial length in its parameter table.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.polar_field_2d import (
    build_polar_material_map,
    maxwell_stress_force,
    maxwell_stress_torque,
    solve_polar_vector_potential,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASE = ROOT / "data" / "javanmardi_2024_reference_case.json"


def run_case(args) -> dict:
    benchmark = json.loads(args.case.read_text(encoding="utf-8"))
    outer_radius_m = args.outer_radius_mm / 1000.0
    dr = outer_radius_m / args.radial_cells
    if dr > 0.0005:
        raise ValueError(
            "radial step must be <= 0.5 mm to resolve both 1 mm air gaps "
            "with at least two radial cell centres"
        )
    sectors, geometry_metadata = build_javanmardi_2024_sectors(
        benchmark,
        outer_radius_m,
        inner_rotor_angle_rad=args.inner_angle_deg * 3.141592653589793 / 180.0,
        outer_rotor_angle_rad=args.outer_angle_deg * 3.141592653589793 / 180.0,
        modulator_phase_rad=args.modulator_phase_deg * 3.141592653589793 / 180.0,
    )
    material = build_polar_material_map(
        outer_radius_m, args.radial_cells, args.angular_cells, sectors
    )
    solution = solve_polar_vector_potential(
        material["mu_r"],
        material["remanence_radial_t"],
        material["remanence_tangential_t"],
        outer_radius_m,
        relative_tolerance=args.relative_tolerance,
        max_iterations=args.max_iterations,
    )

    # Derive stress contours from the declared geometry, not duplicated constants.
    # Each contour is placed at the midpoint of its corresponding 1 mm air gap.
    geometry = benchmark["geometry_m"]
    inner_radius = 0.5 * (
        float(geometry["inner_pm_outer_radius"])
        + float(geometry["inner_airgap_outer_radius"])
    )
    outer_radius = 0.5 * (
        float(geometry["modulator_outer_radius"])
        + float(geometry["outer_airgap_outer_radius"])
    )
    inner_torque = maxwell_stress_torque(
        solution, inner_radius, args.axial_length_m
    )
    outer_torque = maxwell_stress_torque(
        solution, outer_radius, args.axial_length_m
    )
    inner_force = maxwell_stress_force(
        solution, inner_radius, args.axial_length_m
    )
    outer_force = maxwell_stress_force(
        solution, outer_radius, args.axial_length_m
    )

    result = {
        "benchmark_id": benchmark["benchmark_id"],
        "source_doi": benchmark["source"]["doi"],
        "geometry_scenario": geometry_metadata,
        "grid": {
            "radial_cells": args.radial_cells,
            "angular_cells": args.angular_cells,
            "outer_radius_m": outer_radius_m,
            "radial_step_m": dr,
        },
        "solver": {
            "name": solution["solver"],
            "iterations": solution["iterations"],
            "relative_residual": solution["relative_residual"],
            "converged": solution["converged"],
            "max_B_T": float(solution["B_magnitude_T"].max()),
            "max_H_A_per_m": float(
                (solution["H_r_A_per_m"]**2
                 + solution["H_theta_A_per_m"]**2).max()**0.5
            ),
        },
        "axial_length_m": args.axial_length_m,
        "torque": {
            "inner_airgap": inner_torque,
            "outer_airgap": outer_torque,
            "interpretation": (
                "Finite-length values for the user-supplied axial length. "
                "The published 2D benchmark does not provide an active length."
            ),
        },
        "radial_force": {
            "inner_airgap": inner_force,
            "outer_airgap": outer_force,
        },
        "validation_status": (
            "COMPUTED_SCENARIO_NOT_YET_BENCHMARK_VALIDATED"
        ),
        "limitations": [
            "radial-alternating PM magnetization is not yet confirmed as the exact paper case",
            "modulator and rotor phases are scenario inputs",
            "linear isotropic materials only",
            "2D axial end effects omitted",
            "outer-boundary and mesh convergence not yet demonstrated",
            "no independent gear FEM comparison yet",
        ],
    }

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "summary.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    with (args.output / "airgap_fields.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(["airgap", "theta_rad", "B_r_T", "B_theta_T"])
        for label, radius in (("inner", inner_radius), ("outer", outer_radius)):
            r = solution["r_centers_m"]
            for j, theta in enumerate(solution["theta_centers_rad"]):
                import numpy as np
                br = np.interp(radius, r, solution["B_r_T"][:, j])
                bt = np.interp(radius, r, solution["B_theta_T"][:, j])
                writer.writerow([label, float(theta), float(br), float(bt)])
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=DEFAULT_CASE)
    parser.add_argument("--output", type=Path, default=Path("artifacts/javanmardi-2024"))
    parser.add_argument("--outer-radius-mm", type=float, default=100.0)
    parser.add_argument("--radial-cells", type=int, default=200)
    parser.add_argument("--angular-cells", type=int, default=512)
    parser.add_argument("--inner-angle-deg", type=float, default=0.0)
    parser.add_argument("--outer-angle-deg", type=float, default=0.0)
    parser.add_argument("--modulator-phase-deg", type=float, default=0.0)
    parser.add_argument("--axial-length-m", type=float, default=1.0)
    parser.add_argument("--relative-tolerance", type=float, default=1e-8)
    parser.add_argument("--max-iterations", type=int, default=10000)
    args = parser.parse_args()
    result = run_case(args)
    print(json.dumps({
        "solver": result["solver"],
        "torque": result["torque"],
        "radial_force": result["radial_force"],
        "validation_status": result["validation_status"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
