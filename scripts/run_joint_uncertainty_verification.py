"""End-to-end synthetic joint uncertainty study for a finite cuboid magnet."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.joint_uncertainty import propagate_joint, propagate_joint_monte_carlo
from mithalbach.prism_analytic import field as prism_field

BASE_POINTS_M = np.array([
    [0.020, 0.002, 0.003],
    [-0.020, 0.002, 0.003],
    [0.002, 0.020, 0.003],
], dtype=float)
VARIABLES = [
    ("Br", "remanence", 1.20, "T", "magnet_local", 1.0, "magnet_material"),
    ("center_x", "specimen_center_x", 0.0, "m", "global", 0.01, "geometry"),
    ("center_y", "specimen_center_y", 0.0, "m", "global", 0.01, "geometry"),
    ("center_z", "specimen_center_z", 0.0, "m", "global", 0.01, "geometry"),
    ("dim_x", "magnet_dimension_x", 0.010, "m", "magnet_local", 0.01, "geometry"),
    ("dim_y", "magnet_dimension_y", 0.010, "m", "magnet_local", 0.01, "geometry"),
    ("dim_z", "magnet_dimension_z", 0.010, "m", "magnet_local", 0.01, "geometry"),
    ("theta", "magnet_orientation_theta", 0.15, "rad", "global", 1.0, "orientation"),
    ("phi", "magnet_orientation_phi", 0.20, "rad", "global", 1.0, "orientation"),
    ("probe_dx", "probe_registration_x", 0.0, "m", "global", 0.01, "probe"),
    ("probe_dy", "probe_registration_y", 0.0, "m", "global", 0.01, "probe"),
    ("probe_dz", "probe_registration_z", 0.0, "m", "global", 0.01, "probe"),
]
STANDARD_UNCERTAINTIES = np.array([
    0.005, 50e-6, 50e-6, 50e-6, 25e-6, 25e-6, 25e-6,
    0.001, 0.001, 30e-6, 30e-6, 30e-6,
], dtype=float)


def build_spec() -> dict:
    count = len(VARIABLES)
    correlation = np.eye(count)
    # Correlations are deliberately explicit synthetic fixture assumptions.
    for i, j, rho in (
        (1, 2, 0.20), (1, 3, 0.20), (2, 3, 0.20),
        (4, 5, 0.25), (4, 6, 0.25), (5, 6, 0.25),
        (9, 10, 0.20), (9, 11, 0.20), (10, 11, 0.20),
        (1, 9, -0.35), (7, 10, 0.20),
    ):
        correlation[i, j] = correlation[j, i] = rho
    covariance = correlation * np.outer(STANDARD_UNCERTAINTIES, STANDARD_UNCERTAINTIES)
    source_rows = [
        ("magnet_material", "magnet_material", "synthetic-material-fixture-v1"),
        ("geometry", "specimen_geometry_metrology", "synthetic-geometry-fixture-v1"),
        ("orientation", "magnet_orientation_metrology", "synthetic-orientation-fixture-v1"),
        ("probe", "probe_registration", "synthetic-probe-fixture-v1"),
    ]
    sources = [
        {"id": source_id, "kind": kind, "evidence_status": "synthetic",
         "record_ref": record_ref}
        for source_id, kind, record_ref in source_rows
    ]
    variables = [
        {"id": row[0], "role": row[1], "value": row[2], "unit": row[3],
         "frame": row[4], "characteristic_scale": row[5], "source_id": row[6]}
        for row in VARIABLES
    ]
    return {
        "schema_version": 1,
        "variables": variables,
        "sources": sources,
        "covariance": covariance.tolist(),
        "covariance_semantics": "full joint covariance; rows and columns follow variables order; entries carry products of declared units",
        "provenance": {
            "record_id": "synthetic-joint-uncertainty-study-2026-11-28-v1",
            "code_revision": subprocess.run(
                ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
            ).stdout.strip(),
        },
    }


def rotation_matrix(theta: float, phi: float) -> np.ndarray:
    ct, st = np.cos(theta), np.sin(theta)
    cp, sp = np.cos(phi), np.sin(phi)
    rz = np.array([[ct, -st, 0.0], [st, ct, 0.0], [0.0, 0.0, 1.0]])
    ry = np.array([[cp, 0.0, sp], [0.0, 1.0, 0.0], [-sp, 0.0, cp]])
    return rz @ ry


def predictor(state: np.ndarray) -> np.ndarray:
    br = state[0]
    center = state[1:4]
    dimensions = state[4:7]
    rotation = rotation_matrix(state[7], state[8])
    probe_offset = state[9:12]
    magnetization = rotation @ np.array([0.0, 0.0, br / MU0])
    points = BASE_POINTS_M + probe_offset
    return prism_field(points, center, dimensions, magnetization, rotation)


def main() -> int:
    spec = build_spec()
    linear = propagate_joint(predictor, spec, relative_step=1e-5)
    monte_carlo = propagate_joint_monte_carlo(
        predictor, spec, sample_count=5000, seed=20261128,
        minimum_valid_fraction=0.999,
    )
    linear_sigma = np.asarray(linear["field_sigma_T"], dtype=float)
    mc_sigma = np.asarray(monte_carlo["field_sigma_T"], dtype=float)
    relative_sigma_difference = np.abs(linear_sigma - mc_sigma) / np.maximum(mc_sigma, 1e-15)
    max_sigma_difference = float(np.max(relative_sigma_difference))
    # Cross-point covariance is required because shared state variables correlate observations.
    full_covariance = np.asarray(monte_carlo["full_output_covariance_T2"], dtype=float)
    cross_point_block = full_covariance[:3, 3:6]
    max_cross_point_covariance = float(np.max(np.abs(cross_point_block)))
    sigma_comparison_pass = max_sigma_difference <= 0.08
    valid_fraction_pass = monte_carlo["valid_fraction"] >= 0.999
    cross_point_pass = max_cross_point_covariance > 0.0
    overall = sigma_comparison_pass and valid_fraction_pass and cross_point_pass

    report = {
        "schema_version": 1,
        "evidence_status": "SYNTHETIC_END_TO_END_JOINT_UNCERTAINTY_VERIFICATION",
        "git_commit": spec["provenance"]["code_revision"],
        "spec": spec,
        "linearized": linear,
        "monte_carlo": monte_carlo,
        "comparison": {
            "max_relative_sigma_difference": max_sigma_difference,
            "preregistered_max_relative_sigma_difference": 0.08,
            "max_cross_point_covariance_T2": max_cross_point_covariance,
            "minimum_valid_fraction": 0.999,
            "sigma_comparison_gate": "PASS" if sigma_comparison_pass else "FAIL",
            "valid_sample_gate": "PASS" if valid_fraction_pass else "FAIL",
            "cross_point_covariance_gate": "PASS" if cross_point_pass else "FAIL",
        },
        "overall_gate": "PASS" if overall else "FAIL",
        "limitations": [
            "All input uncertainties and correlations in this run are synthetic fixtures, not measured instrument or specimen uncertainties.",
            "The study verifies software handling of units, frames, provenance, full covariance, cross-source correlation and seeded propagation.",
            "Physical uncertainty distributions and covariance values must be replaced by traceable measurements before experimental claims.",
        ],
    }
    output = Path("artifacts/joint-uncertainty")
    output.mkdir(parents=True, exist_ok=True)
    path = output / "joint_uncertainty_evidence.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"JOINT_UNCERTAINTY_EVIDENCE: {path}")
    print(f"Monte Carlo valid fraction: {monte_carlo['valid_fraction']:.6f}")
    print(f"Maximum linearized-vs-MC sigma difference: {max_sigma_difference:.6%}")
    print(f"Maximum cross-point covariance: {max_cross_point_covariance:.8e} T^2")
    print(f"Overall gate: {report['overall_gate']}")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
