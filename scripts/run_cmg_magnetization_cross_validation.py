#!/usr/bin/env python3
"""Reproduce CMG sector/Fourier magnetization and shared-solver cross-validation."""
from __future__ import annotations

import json
from pathlib import Path

from mithalbach.magnetization_cross_validation import (
    compare_sector_and_fourier_magnetization,
)

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads(
    (ROOT / "data" / "javanmardi_2024_reference_case.json").read_text(
        encoding="utf-8"
    )
)


def run() -> dict:
    report = {
        "benchmark_id": CASE["benchmark_id"],
        "source_doi": CASE["source"]["doi"],
        "representation_sweeps": {},
        "shared_solver_field_comparisons": {},
        "limitations": [
            "The 2024 source does not identify the exact magnetization pattern for this case.",
            "The global-fixed and local-radial patterns are alternative physical assumptions, not tuned variants.",
            "Fourier and sector fields use the same polar finite-volume solver and are not independent field-solver validation.",
            "No 3D electromagnetic or experimental validation is performed.",
        ],
    }
    for pattern in ("piecewise_global_vector", "radial_local_components"):
        sweep = []
        for angular_cells, order in (
            (128, 16), (128, 32), (256, 32), (256, 64), (512, 128), (512, 192)
        ):
            result = compare_sector_and_fourier_magnetization(
                CASE,
                outer_radius_m=0.1,
                radial_cells=200,
                angular_cells=angular_cells,
                maximum_harmonic_order=order,
                magnetization_pattern=pattern,
                solve_fields=False,
            )
            sweep.append({
                "angular_cells": angular_cells,
                "maximum_harmonic_order": order,
                "magnetization_error": result["magnetization_error"],
            })
        report["representation_sweeps"][pattern] = sweep
        field_grid_results = []
        for radial_cells, angular_cells, order in (
            (200, 128, 32),  # baseline
            (240, 128, 32),  # radial refinement only
            (200, 256, 32),  # angular refinement only
            (240, 256, 64),  # joint refinement and higher Fourier order
            (240, 512, 192),  # high-order spectral reconstruction
        ):
            field_result = compare_sector_and_fourier_magnetization(
                CASE,
                outer_radius_m=0.1,
                radial_cells=radial_cells,
                angular_cells=angular_cells,
                maximum_harmonic_order=order,
                magnetization_pattern=pattern,
                solve_fields=True,
                relative_tolerance=1e-7,
            )
            field_grid_results.append({
                "grid": field_result["grid"],
                "magnetization_error": field_result["magnetization_error"],
                "field_solver_comparison": field_result["field_solver_comparison"],
            })
        report["shared_solver_field_comparisons"][pattern] = field_grid_results
    return report


if __name__ == "__main__":
    result = run()
    output = ROOT / "artifacts" / "cmg_magnetization_cross_validation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
