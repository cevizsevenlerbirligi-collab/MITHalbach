"""Execute a preregistered independent volume-integral verification study.

The volume solver integrates the dipole kernel through the magnet volume and
does not use the face surface-charge quadrature implementation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

from mithalbach.prism_analytic import field as analytic_field
from mithalbach.prism_volume import field as volume_field

ORDERS = (12, 20, 32, 48)
MAX_ANALYTIC_RELATIVE_ERROR = 1.0e-4
MAX_FINAL_ORDER_CHANGE_RELATIVE = 2.0e-5
CASES = (
    {
        "name": "generic_cuboid",
        "center_m": [0.003, -0.002, 0.004],
        "dimensions_m": [0.010, 0.012, 0.008],
        "magnetization_Am": [1.1e5, -2.2e5, 7.5e5],
        "rotation": None,
        "local_points_m": [[0.021, 0.031, 0.043], [0.0, 0.0, 0.020], [0.031, -0.022, 0.014]],
    },
    {
        "name": "high_aspect_ratio",
        "center_m": [0.0, 0.0, 0.0],
        "dimensions_m": [0.020, 0.002, 0.001],
        "magnetization_Am": [2.0e5, -1.0e5, 8.0e5],
        "rotation": None,
        "local_points_m": [[0.0, 0.0, 0.010], [0.025, 0.003, 0.004], [-0.018, 0.004, 0.006]],
    },
    {
        "name": "rotated_cuboid",
        "center_m": [0.003, -0.002, 0.004],
        "dimensions_m": [0.010, 0.012, 0.008],
        "magnetization_Am": [1.1e5, -2.2e5, 7.5e5],
        "rotation": [[0.9323273456060345, -0.361615431964962, 0.0],
                     [0.361615431964962, 0.9323273456060345, 0.0],
                     [0.0, 0.0, 1.0]],
        "local_points_m": [[0.018, 0.021, 0.033], [-0.024, 0.019, 0.027], [0.026, -0.018, 0.031]],
    },
    {
        "name": "geometrically_scaled_micro_cuboid",
        "center_m": [3.0e-6, -2.0e-6, 4.0e-6],
        "dimensions_m": [10.0e-6, 12.0e-6, 8.0e-6],
        "magnetization_Am": [1.1e5, -2.2e5, 7.5e5],
        "rotation": None,
        "local_points_m": [[21.0e-6, 31.0e-6, 43.0e-6], [0.0, 0.0, 20.0e-6], [31.0e-6, -22.0e-6, 14.0e-6]],
    },
)


def evaluate_case(case: dict) -> dict:
    center = np.asarray(case["center_m"], dtype=float)
    dimensions = np.asarray(case["dimensions_m"], dtype=float)
    magnetization = np.asarray(case["magnetization_Am"], dtype=float)
    rotation = None if case["rotation"] is None else np.asarray(case["rotation"], dtype=float)
    local_points = np.asarray(case["local_points_m"], dtype=float)
    points = center + (local_points if rotation is None else local_points @ rotation.T)

    reference = analytic_field(points, center, dimensions, magnetization, rotation)
    order_results = []
    predictions = []
    for order in ORDERS:
        prediction = volume_field(points, center, dimensions, magnetization, rotation, order)
        predictions.append(prediction)
        residual = prediction - reference
        reference_norm = np.linalg.norm(reference, axis=1)
        relative = np.linalg.norm(residual, axis=1) / np.maximum(reference_norm, 1e-15)
        order_results.append({
            "order": order,
            "max_relative_vector_error": float(np.max(relative)),
            "max_absolute_vector_error_T": float(np.max(np.linalg.norm(residual, axis=1))),
            "vector_rmse_T": float(np.sqrt(np.mean(np.sum(residual**2, axis=1)))),
            "predicted_B_T": prediction.tolist(),
        })

    final_delta = np.linalg.norm(predictions[-1] - predictions[-2], axis=1)
    final_scale = np.maximum(np.linalg.norm(predictions[-1], axis=1), 1e-15)
    final_change = final_delta / final_scale
    return {
        "name": case["name"],
        "center_m": center.tolist(),
        "dimensions_m": dimensions.tolist(),
        "magnetization_Am": magnetization.tolist(),
        "rotation_global_from_local": None if rotation is None else rotation.tolist(),
        "sample_points_global_m": points.tolist(),
        "analytic_B_T": reference.tolist(),
        "orders": order_results,
        "max_final_order_change_relative": float(np.max(final_change)),
        "analytic_gate": "PASS" if order_results[-1]["max_relative_vector_error"] <= MAX_ANALYTIC_RELATIVE_ERROR else "FAIL",
        "quadrature_convergence_gate": "PASS" if np.max(final_change) <= MAX_FINAL_ORDER_CHANGE_RELATIVE else "FAIL",
    }


def main() -> int:
    reports = [evaluate_case(case) for case in CASES]
    all_pass = all(
        row["analytic_gate"] == "PASS" and row["quadrature_convergence_gate"] == "PASS"
        for row in reports
    )
    report = {
        "schema_version": 1,
        "evidence_status": "INDEPENDENT_VOLUME_INTEGRAL_VERIFICATION",
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip(),
        "method": "3D tensor-product Gauss-Legendre volume integral of the dipole kernel",
        "independence_statement": "The volume integral is formulated over the magnet volume and is independent of the six-face surface-charge quadrature implementation.",
        "shared_physical_assumption": "Uniform magnetization within a rectangular prism",
        "quadrature_orders": list(ORDERS),
        "preregistered_criteria": {
            "max_analytic_relative_vector_error": MAX_ANALYTIC_RELATIVE_ERROR,
            "max_final_order_change_relative": MAX_FINAL_ORDER_CHANGE_RELATIVE,
        },
        "cases": reports,
        "overall_gate": "PASS" if all_pass else "FAIL",
        "limitations": [
            "Numerical verification does not validate the uniform-magnetization assumption for real magnets.",
            "The closed-form reference and volume integral share the same idealized magnetization and geometry.",
            "No measured magnet data are used.",
        ],
    }
    output = Path("artifacts/independent-volume-verification")
    output.mkdir(parents=True, exist_ok=True)
    path = output / "independent_volume_verification.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"INDEPENDENT_VOLUME_EVIDENCE: {path}")
    for row in reports:
        print(
            f"{row['name']}: analytic={row['analytic_gate']} "
            f"(max error={row['orders'][-1]['max_relative_vector_error']:.8g}), "
            f"quadrature={row['quadrature_convergence_gate']} "
            f"(last-order change={row['max_final_order_change_relative']:.8g})"
        )
    print(f"Overall gate: {report['overall_gate']}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
