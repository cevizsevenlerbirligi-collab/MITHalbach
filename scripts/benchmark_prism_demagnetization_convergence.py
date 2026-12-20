"""Bounded C20 mesh/quadrature benchmark for the finite-prism recoil solver.

Run from the repository root:
    python scripts/benchmark_prism_demagnetization_convergence.py

The benchmark deliberately respects the production 64-cell cap. It reports
mean, RMS spread, extrema and constitutive residual separately. It is a
numerical diagnostic, not experimental or FEM validation.
"""
from __future__ import annotations

import csv
import sys

import numpy as np

from mithalbach.material import PermanentMagnetMaterial
from mithalbach.prism_demagnetization import solve_prism_recoil_cells


MATERIAL = PermanentMagnetMaterial(
    grade="N50 candidate",
    supplier="Shin-Etsu",
    br_reference_T=1.415,
    br_min_T=1.39,
    br_max_T=1.44,
    mu_recoil=1.05,
    reference_temperature_K=293.15,
    alpha_br_per_K=-0.0012,
    valid_temperature_min_K=293.15,
    valid_temperature_max_K=413.15,
    hcB_min_A_per_m=939e3,
    hcJ_min_A_per_m=995e3,
    alpha_hcJ_per_K=-0.0064,
    source="Shin-Etsu N50 datasheet; candidate fixture, not specimen data",
)
TEMPERATURE_K = 293.15
GEOMETRIES = {
    "cube_1_1_1": ((0.010, 0.010, 0.010), (1, 1, 1)),
    "cube_2_2_2": ((0.010, 0.010, 0.010), (2, 2, 2)),
    "cube_3_3_3": ((0.010, 0.010, 0.010), (3, 3, 3)),
    "cube_4_4_4": ((0.010, 0.010, 0.010), (4, 4, 4)),
    "flat_4_4_2": ((0.020, 0.020, 0.004), (4, 4, 2)),
    "flat_4_4_4": ((0.020, 0.020, 0.004), (4, 4, 4)),
    "elongated_4_2_2": ((0.020, 0.010, 0.005), (4, 2, 2)),
    "elongated_4_4_4": ((0.020, 0.010, 0.005), (4, 4, 4)),
}


def main() -> int:
    writer = csv.writer(sys.stdout)
    writer.writerow([
        "geometry", "dimensions_m", "subdivisions", "cells",
        "quadrature_order", "mean_M_A_per_m", "rms_spread_A_per_m",
        "min_M_A_per_m", "max_M_A_per_m",
        "max_constitutive_residual_A_per_m", "iterations",
    ])
    for name, (dimensions, subdivisions) in GEOMETRIES.items():
        for order in (8, 12):
            result = solve_prism_recoil_cells(
                MATERIAL,
                (0.0, 0.0, 0.0),
                dimensions,
                temperature_K=TEMPERATURE_K,
                subdivisions=subdivisions,
                quadrature_order=order,
                tolerance=1e-7,
                max_iterations=100,
                relaxation=0.8,
            )
            values = np.asarray(
                result["cell_magnetization_parallel_A_per_m"], dtype=float
            )
            mean = float(np.mean(values))
            rms_spread = float(np.sqrt(np.mean((values - mean) ** 2)))
            writer.writerow([
                name,
                "x".join(f"{v:.6g}" for v in dimensions),
                "x".join(str(v) for v in subdivisions),
                result["cell_count"],
                order,
                f"{mean:.9f}",
                f"{rms_spread:.9f}",
                f"{float(np.min(values)):.9f}",
                f"{float(np.max(values)):.9f}",
                f"{result['max_constitutive_residual_A_per_m']:.9g}",
                result["iterations"],
            ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
