"""Run the 2D Maxwell-stress air-gap contour and mesh-convergence study.

Run from the repository root:
    python scripts/run_airgap_contour_convergence.py

This is a numerical consistency study for a synthetic 2D fixed-permeability
configuration. It is not a 3D magnetic-gear performance prediction.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from mithalbach.polar_field_2d import (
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
        # These radial boundaries align with cell faces on every study mesh.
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


def _relative_spread(values: list[float]) -> float | None:
    """Scale-aware contour spread; None only when every torque is exactly zero."""
    scale = max((abs(value) for value in values), default=0.0)
    if scale == 0.0:
        return None
    return (max(values) - min(values)) / scale


def _relative_change(current: float, previous: float) -> float | None:
    scale = max(abs(current), abs(previous))
    if scale == 0.0:
        return 0.0
    return abs(current - previous) / scale


def _assert_same_geometry_on_all_meshes() -> None:
    """Require every sector boundary to coincide with grid faces at each level."""
    for radial_cells, angular_cells in MESHES:
        dr = R_MAX_M / radial_cells
        dtheta = 2.0 * math.pi / angular_cells
        for sector in SECTORS:
            for key in ("r_inner_m", "r_outer_m"):
                face_index = sector[key] / dr
                if not math.isclose(face_index, round(face_index), rel_tol=0.0, abs_tol=1e-10):
                    raise ValueError(
                        f"{sector['sector_id']} {key} is not a radial cell face "
                        f"for mesh {radial_cells}x{angular_cells}"
                    )
            for angle in (
                sector["theta_center_rad"] - sector["angular_width_rad"] / 2.0,
                sector["theta_center_rad"] + sector["angular_width_rad"] / 2.0,
            ):
                face_index = angle / dtheta
                if not math.isclose(face_index, round(face_index), rel_tol=0.0, abs_tol=1e-10):
                    raise ValueError(
                        f"{sector['sector_id']} angular boundary is not an angular "
                        f"cell face for mesh {radial_cells}x{angular_cells}"
                    )


def _source_hashes() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    paths = {
        "runner_sha256": Path(__file__).resolve(),
        "solver_sha256": root / "src" / "mithalbach" / "polar_field_2d.py",
    }
    return {
        key: hashlib.sha256(path.read_bytes()).hexdigest()
        for key, path in paths.items()
    }


def main() -> None:
    _assert_same_geometry_on_all_meshes()
    source_hashes = _source_hashes()
    air_annulus = (
        max(sector["r_outer_m"] for sector in SECTORS if sector["r_outer_m"] < min(CONTOUR_RADII_M)),
        min(sector["r_inner_m"] for sector in SECTORS if sector["r_inner_m"] > max(CONTOUR_RADII_M)),
    )
    if not air_annulus[0] < min(CONTOUR_RADII_M) <= max(CONTOUR_RADII_M) < air_annulus[1]:
        raise ValueError("all comparison contours must lie in one continuous source-free air annulus")

    input_payload = {
        "r_max_m": R_MAX_M,
        "axial_length_m": AXIAL_LENGTH_M,
        "contour_radii_m": CONTOUR_RADII_M,
        "comparison_air_annulus_m": air_annulus,
        "meshes": MESHES,
        "sectors": SECTORS,
        "solver_relative_tolerance": SOLVER_RELATIVE_TOLERANCE,
        "geometry_cell_face_alignment_required": True,
    }
    input_hash = hashlib.sha256(
        json.dumps(input_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    results = []
    previous_by_radius: dict[float, float] = {}
    for radial_cells, angular_cells in MESHES:
        material = build_polar_material_map(
            R_MAX_M, radial_cells, angular_cells, SECTORS
        )
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            R_MAX_M,
            relative_tolerance=SOLVER_RELATIVE_TOLERANCE,
        )
        torque_by_radius = {}
        for radius in CONTOUR_RADII_M:
            torque = maxwell_stress_torque(
                solution, radius, AXIAL_LENGTH_M
            )["torque_z_Nm"]
            nearest_sector_boundary = min(
                abs(radius - boundary)
                for sector in SECTORS
                for boundary in (sector["r_inner_m"], sector["r_outer_m"])
            )
            torque_by_radius[str(radius)] = {
                "torque_Nm": torque,
                "minimum_radial_clearance_to_sector_boundary_m": nearest_sector_boundary,
                "relative_change_from_previous_mesh": (
                    _relative_change(torque, previous_by_radius[radius])
                    if radius in previous_by_radius else None
                ),
            }
            previous_by_radius[radius] = torque

        values = [torque_by_radius[str(radius)]["torque_Nm"]
                  for radius in CONTOUR_RADII_M]
        results.append({
            "radial_cells": radial_cells,
            "angular_cells": angular_cells,
            "dr_m": material["dr_m"],
            "dtheta_rad": material["dtheta_rad"],
            "pcg_iterations": solution["iterations"],
            "pcg_relative_residual": solution["relative_residual"],
            "converged": solution["converged"],
            "torque_by_contour": torque_by_radius,
            "absolute_contour_spread_Nm": max(values) - min(values),
            "relative_contour_spread": _relative_spread(values),
            "mean_contour_torque_Nm": sum(values) / len(values),
        })

    report = {
        "schema_version": 2,
        "study": "2D Maxwell-stress air-gap contour and mesh convergence",
        "evidence_status": "NUMERICAL_STUDY_OUTPUT_NOT_YET_REVIEWED",
        "model_scope": (
            "2D linear isotropic fixed-permeability magnetostatic synthetic "
            "geometry; no 3D end effects, nonlinear B-H, recoil coupling, "
            "eddy currents, motion, or experimental validation"
        ),
        "geometry_alignment_verified": True,
        "source_hashes": source_hashes,
        "input_sha256": input_hash,
        "input": input_payload,
        "results": results,
    }
    output = Path("artifacts") / "airgap_contour_convergence.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output),
        "input_sha256": input_hash,
        "source_hashes": source_hashes,
        "mesh_results": [
            {
                "mesh": f"{item['radial_cells']}x{item['angular_cells']}",
                "relative_contour_spread": item["relative_contour_spread"],
                "mean_torque_Nm": item["mean_contour_torque_Nm"],
                "pcg_relative_residual": item["pcg_relative_residual"],
            }
            for item in results
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
