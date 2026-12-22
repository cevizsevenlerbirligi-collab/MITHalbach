#!/usr/bin/env python3
"""Run independent 2D GetDP FEM cross-validation for both CMG PM frames."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np

from mithalbach.cmg_fem_case import (
    build_cmg_2d_sample_points,
    write_cmg_2d_case,
)
from mithalbach.fem_backend import (
    parse_getdp_point_samples,
    run_getdp_case,
    write_getdp_point_sampling_deck,
)
from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.polar_field_2d import (
    build_polar_material_map,
    solve_polar_vector_potential,
)

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads(
    (ROOT / "data" / "javanmardi_2024_reference_case.json").read_text(
        encoding="utf-8"
    )
)
OUTPUT = ROOT / "artifacts" / "cmg_2d_fem_cross_validation"


def _polar_interpolate(solution: dict, point: list[float]) -> tuple[float, float]:
    x, y = float(point[0]), float(point[1])
    radius = math.hypot(x, y)
    theta = math.atan2(y, x) % (2.0 * math.pi)
    r = np.asarray(solution["r_centers_m"], dtype=float)
    angles = np.asarray(solution["theta_centers_rad"], dtype=float)
    if radius < r[0] or radius > r[-1]:
        raise ValueError("sample point lies outside polar solver cell centres")
    ir = int(np.searchsorted(r, radius) - 1)
    ir = max(0, min(ir, len(r) - 2))
    tr = (radius - r[ir]) / (r[ir + 1] - r[ir])
    dtheta = float(angles[1] - angles[0])
    q = ((theta - float(angles[0])) % (2.0 * math.pi)) / dtheta
    j0 = int(math.floor(q)) % len(angles)
    j1 = (j0 + 1) % len(angles)
    tt = q - math.floor(q)

    def interp(name: str) -> float:
        values = np.asarray(solution[name], dtype=float)
        low = (1.0 - tr) * values[ir, j0] + tr * values[ir + 1, j0]
        high = (1.0 - tr) * values[ir, j1] + tr * values[ir + 1, j1]
        return float((1.0 - tt) * low + tt * high)

    return interp("B_r_T"), interp("B_theta_T")


def _vector_metrics(reference: np.ndarray, candidate: np.ndarray) -> dict:
    ref = np.asarray(reference, dtype=float)
    got = np.asarray(candidate, dtype=float)
    delta = got - ref
    rms = float(np.sqrt(np.mean(np.sum(delta * delta, axis=1))))
    ref_rms = float(np.sqrt(np.mean(np.sum(ref * ref, axis=1))))
    return {
        "absolute_vector_rms_T": rms,
        "relative_vector_rms": rms / ref_rms if ref_rms else None,
        "reference_vector_rms_T": ref_rms,
        "maximum_vector_error_T": float(np.max(np.linalg.norm(delta, axis=1))),
    }


def run() -> dict:
    if not os.environ.get("GITHUB_ACTIONS") and os.environ.get("MITHALBACH_ALLOW_LOCAL_FEM") != "1":
        raise RuntimeError("Set MITHALBACH_ALLOW_LOCAL_FEM=1 to run external FEM locally")
    ids, points = build_cmg_2d_sample_points(CASE, samples_per_gap=24)
    output = {
        "benchmark_id": CASE["benchmark_id"],
        "source_doi": CASE["source"]["doi"],
        "model": "2D planar magnetostatic A_z; linear isotropic materials",
        "outer_boundary_radius_m": 0.1,
        "sample_points": {"measurement_ids": ids, "points_xyz_m": points},
        "scenarios": {},
        "limitations": [
            "This is a 2D magnetostatic cross-section; no axial end effects or finite axial length.",
            "The 2024 case-specific magnetization pattern and absolute phase remain unresolved.",
            "The finite outer A_z=0 boundary is matched to the polar solver and requires separate boundary sensitivity.",
            "Linear isotropic mu_r=2000 iron and mu_r=1 PM are assumptions from the reference case, not nonlinear material validation.",
            "This FEM comparison validates field solvers for the declared assumptions, not physical hardware or torque capacity.",
        ],
    }

    polar_results = {}
    for pattern in ("piecewise_global_vector", "radial_local_components"):
        sectors, _ = build_javanmardi_2024_sectors(
            CASE, 0.1, magnetization_pattern=pattern
        )
        material = build_polar_material_map(0.1, 240, 512, sectors)
        polar = solve_polar_vector_potential(
            material["mu_r"], material["remanence_radial_t"],
            material["remanence_tangential_t"], 0.1,
            relative_tolerance=1e-7,
        )
        polar_xy = []
        polar_polar = []
        for point in points:
            br, bt = _polar_interpolate(polar, point)
            theta = math.atan2(point[1], point[0])
            polar_polar.append([br, bt])
            polar_xy.append([
                br * math.cos(theta) - bt * math.sin(theta),
                br * math.sin(theta) + bt * math.cos(theta),
                0.0,
            ])
        polar_results[pattern] = {
            "polar_solution": polar,
            "polar_xy": np.asarray(polar_xy),
            "polar_components": np.asarray(polar_polar),
        }

    for pattern in ("piecewise_global_vector", "radial_local_components"):
        rows = []
        mesh_results = []
        for level, fine_size in enumerate((0.0012, 0.0008, 0.0005), start=1):
            case_dir = OUTPUT / pattern / f"mesh_{level}"
            generated = write_cmg_2d_case(
                case_dir, CASE, magnetization_pattern=pattern,
                outer_radius_m=0.1, fine_mesh_size_m=fine_size,
                coarse_mesh_size_m=0.004,
            )
            sampling = write_getdp_point_sampling_deck(
                case_dir, generated["model_file"], "cmg_2d_with_samples.pro",
                points, ids, post_processing_id="Mag",
                post_operation_id="MITHalbachPointSamples",
                field_quantity="b", output_directory="fem_samples",
            )
            try:
                manifest = run_getdp_case(
                    case_dir, generated["geometry_file"],
                    "cmg_2d_with_samples.pro", "Mag",
                    "MITHalbachPointSamples",
                    sampling["expected_output_files"],
                    mesh_file="cmg_2d.msh", mesh_dimension=2,
                    timeout_seconds=900, max_mesh_size_mb=256,
                )
            except Exception:
                for log_name in ("gmsh.stdout.log", "gmsh.stderr.log",
                                 "getdp.stdout.log", "getdp.stderr.log"):
                    log_path = case_dir / log_name
                    if log_path.is_file():
                        print(f"--- {pattern} mesh {level}: {log_name} ---")
                        print(log_path.read_text(encoding="utf-8", errors="replace"))
                raise
            fem = parse_getdp_point_samples(case_dir, ids, points)
            fem_xyz = np.asarray(fem["predicted_B_T"], dtype=float)
            polar_xyz = polar_results[pattern]["polar_xy"]
            polar_brbt = polar_results[pattern]["polar_components"]
            theta = np.asarray([math.atan2(p[1], p[0]) for p in points])
            fem_br = fem_xyz[:, 0] * np.cos(theta) + fem_xyz[:, 1] * np.sin(theta)
            fem_bt = -fem_xyz[:, 0] * np.sin(theta) + fem_xyz[:, 1] * np.cos(theta)
            rows.append({
                "mesh_level": level,
                "fine_mesh_size_m": fine_size,
                "mesh_file": manifest["mesh"],
                "run_manifest_sha256": manifest["manifest_sha256"],
                "getdp_sample_output_sha256": [item["sha256"] for item in fem["outputs"]],
                "polar_solver": {
                    "converged": bool(polar_results[pattern]["polar_solution"]["converged"]),
                    "relative_residual": float(polar_results[pattern]["polar_solution"]["relative_residual"]),
                },
                "cross_solver_error": {
                    "BxBy_vector": _vector_metrics(polar_xyz, fem_xyz),
                    "Br": _vector_metrics(
                        polar_brbt[:, 0:1], fem_br[:, None]
                    ),
                    "Btheta": _vector_metrics(
                        polar_brbt[:, 1:2], fem_bt[:, None]
                    ),
                    "B_magnitude_T": _vector_metrics(
                        np.linalg.norm(polar_xyz[:, :2], axis=1)[:, None],
                        np.linalg.norm(fem_xyz[:, :2], axis=1)[:, None],
                    ),
                },
                "fem_BxBy_T": fem_xyz.tolist(),
            })
            mesh_results.append(fem_xyz)
        finest = mesh_results[-1]
        for index, row in enumerate(rows[:-1]):
            row["mesh_convergence_to_finest"] = _vector_metrics(finest, mesh_results[index])
        rows[-1]["mesh_convergence_to_finest"] = {
            "absolute_vector_rms_T": 0.0,
            "relative_vector_rms": 0.0,
            "reference_vector_rms_T": float(np.sqrt(np.mean(np.sum(finest * finest, axis=1)))),
            "maximum_vector_error_T": 0.0,
        }
        output["scenarios"][pattern] = {
            "polar_solver_residual": float(polar_results[pattern]["polar_solution"]["relative_residual"]),
            "fem_mesh_studies": rows,
        }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    result_file = OUTPUT / "cmg_2d_fem_cross_validation.json"
    result_file.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))
    return output


if __name__ == "__main__":
    run()
