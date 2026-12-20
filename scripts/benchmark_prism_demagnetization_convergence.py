"""Controlled C20 mesh/quadrature benchmark for the production prism recoil solver.

Run from the software repository root:
    python scripts/benchmark_prism_demagnetization_convergence.py

All cases stay within the production 64-cell cap. Mesh pairs are selected so
cell aspect ratios are preserved under a factor-two refinement:
cube 2^3 -> 4^3; thin 2x2x1 -> 4x4x2; elongated 2x1x1 -> 4x2x2.
This is numerical verification, not experimental or FEM validation.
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

# Paired entries are controlled refinements with preserved cell aspect ratio.
CASES = (
    ("cube_coarse", (0.010, 0.010, 0.010), (2, 2, 2)),
    ("cube_fine", (0.010, 0.010, 0.010), (4, 4, 4)),
    ("thin_coarse", (0.020, 0.020, 0.004), (2, 2, 1)),
    ("thin_fine", (0.020, 0.020, 0.004), (4, 4, 2)),
    ("elongated_coarse", (0.020, 0.010, 0.005), (2, 1, 1)),
    ("elongated_fine", (0.020, 0.010, 0.005), (4, 2, 2)),
)
ORDERS = (8, 12, 16, 24)


def main() -> int:
    writer = csv.writer(sys.stdout)
    writer.writerow([
        "geometry_case", "dimensions_m", "subdivisions", "cell_dimensions_m",
        "cells", "quadrature_order", "mean_M_A_per_m",
        "rms_spread_A_per_m", "min_M_A_per_m", "max_M_A_per_m",
        "max_constitutive_residual_A_per_m", "iterations",
    ])
    for name, dimensions, subdivisions in CASES:
        for order in ORDERS:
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
            values = np.asarray(result["cell_magnetization_parallel_A_per_m"], dtype=float)
            mean = float(np.mean(values))
            rms = float(np.sqrt(np.mean((values - mean) ** 2)))
            writer.writerow([
                name,
                "x".join(f"{v:.6g}" for v in dimensions),
                "x".join(str(v) for v in subdivisions),
                "x".join(f"{v:.6g}" for v in result["cell_dimensions_m"]),
                result["cell_count"],
                order,
                f"{mean:.9f}",
                f"{rms:.9f}",
                f"{float(np.min(values)):.9f}",
                f"{float(np.max(values)):.9f}",
                f"{result['max_constitutive_residual_A_per_m']:.9g}",
                result["iterations"],
            ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
