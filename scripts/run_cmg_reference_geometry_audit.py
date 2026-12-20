"""Audit the literature-anchored 2D coaxial magnetic-gear reference geometry.

This is a geometry/schema preflight, not a field solve or paper reproduction.
The PM magnetization pattern remains an explicit radial-alternating scenario.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.polar_field_2d import build_polar_material_map

ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "data" / "javanmardi_2024_reference_case.json"
OUTER_RADIUS_M = 0.100
RADIAL_CELLS = 200
ANGULAR_CELLS = 512


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    case_bytes = CASE_PATH.read_bytes()
    case = json.loads(case_bytes)
    g = case["geometry_m"]
    t = case["topology"]
    materials = case["materials"]

    layers = [
        ("shaft", 0.0, g["shaft_outer_radius"]),
        ("inner_back_iron", g["shaft_outer_radius"], g["inner_back_iron_outer_radius"]),
        ("inner_pm", g["inner_pm_inner_radius_derived"], g["inner_pm_outer_radius"]),
        ("inner_air_gap", g["inner_pm_outer_radius"], g["inner_airgap_outer_radius"]),
        ("modulator", g["inner_airgap_outer_radius"], g["modulator_outer_radius"]),
        ("outer_air_gap", g["modulator_outer_radius"], g["outer_airgap_outer_radius"]),
        ("outer_pm", g["outer_pm_inner_radius_derived"], g["outer_pm_outer_radius"]),
        ("outer_back_iron", g["outer_pm_outer_radius"], g["outer_back_iron_outer_radius"]),
    ]
    for name, lower, upper in layers:
        require(math.isfinite(lower) and math.isfinite(upper), f"{name}: non-finite radius")
        require(0.0 <= lower < upper, f"{name}: invalid radial interval")

    for previous, current in zip(layers, layers[1:]):
        require(
            math.isclose(previous[2], current[1], rel_tol=0.0, abs_tol=1e-12),
            f"radial stack discontinuity: {previous[0]} -> {current[0]}",
        )

    require(t["inner_pole_count"] == 2 * t["inner_pole_pairs"],
            "inner pole count must equal twice the pole-pair count")
    require(t["outer_pole_count"] == 2 * t["outer_pole_pairs"],
            "outer pole count must equal twice the pole-pair count")
    require(t["modulator_tooth_count"] == t["inner_pole_pairs"] + t["outer_pole_pairs"],
            "stationary-modulator harmonic relation Ns = pi + po failed")

    pi = float(t["inner_pole_pairs"])
    po = float(t["outer_pole_pairs"])
    expected_speed_ratio = -po / pi
    require(
        math.isclose(float(t["speed_ratio_inner_over_outer"]), expected_speed_ratio,
                     rel_tol=0.0, abs_tol=1e-12),
        "stored speed ratio conflicts with pole-pair kinematics",
    )

    slot_span = float(t["slot_span_to_pitch"])
    tooth_fill = 1.0 - slot_span
    require(0.0 < slot_span < 1.0, "slot span fraction must be in (0, 1)")
    require(
        math.isclose(float(t["provisional_tooth_fill_fraction"]), tooth_fill,
                     rel_tol=0.0, abs_tol=1e-12),
        "stored tooth fill must equal 1 - slot span fraction",
    )

    # All published radial interfaces in this reference case must coincide
    # with cell faces on the selected audit grid.
    dr = OUTER_RADIUS_M / RADIAL_CELLS
    interface_radii = sorted({value for _, lower, upper in layers for value in (lower, upper)})
    alignment = {}
    for radius in interface_radii:
        index = radius / dr
        residual = abs(index - round(index))
        alignment[f"{radius:.9f}"] = residual
        require(residual <= 1e-10, f"radial interface {radius} m is not cell-face aligned")

    sectors, metadata = build_javanmardi_2024_sectors(
        case, OUTER_RADIUS_M,
        inner_rotor_angle_rad=0.0,
        outer_rotor_angle_rad=0.0,
        modulator_phase_rad=0.0,
    )
    material = build_polar_material_map(
        OUTER_RADIUS_M, RADIAL_CELLS, ANGULAR_CELLS, sectors
    )

    ids = material["sector_ids"]
    inner_ids = [name for name in ids if name.startswith("inner_pm_")]
    outer_ids = [name for name in ids if name.startswith("outer_pm_")]
    tooth_ids = [name for name in ids if name.startswith("modulator_tooth_")]
    require(len(inner_ids) == t["inner_pole_count"], "inner PM sector count mismatch")
    require(len(outer_ids) == t["outer_pole_count"], "outer PM sector count mismatch")
    require(len(tooth_ids) == t["modulator_tooth_count"], "modulator tooth count mismatch")

    occupied_cells = {
        name: int(np.count_nonzero(material["sector_masks"][name]))
        for name in ids
    }
    require(all(count > 0 for count in occupied_cells.values()),
            "one or more declared sectors occupy no grid cells")

    # Stress contours are derived from the published air-gap intervals.
    contours = {
        "inner": 0.5 * (g["inner_pm_outer_radius"] + g["inner_airgap_outer_radius"]),
        "outer": 0.5 * (g["modulator_outer_radius"] + g["outer_airgap_outer_radius"]),
    }
    contour_checks = {}
    r = material["r_centers_m"]
    for label, radius in contours.items():
        upper = int(np.searchsorted(r, radius, side="right"))
        lower = max(0, upper - 1)
        indices = sorted({lower, min(upper, len(r) - 1)})
        require(
            all(np.allclose(material["mu_r"][idx], 1.0, rtol=0.0, atol=1e-12)
                for idx in indices),
            f"{label} stress contour interpolation cells are not all air",
        )
        require(
            all(np.allclose(material["remanence_radial_t"][idx], 0.0, rtol=0.0, atol=1e-12)
                and np.allclose(material["remanence_tangential_t"][idx], 0.0,
                                rtol=0.0, atol=1e-12)
                for idx in indices),
            f"{label} stress contour interpolation cells contain remanence",
        )
        contour_checks[label] = {
            "radius_m": radius,
            "air_gap_bounds_m": (
                [g["inner_pm_outer_radius"], g["inner_airgap_outer_radius"]]
                if label == "inner"
                else [g["modulator_outer_radius"], g["outer_airgap_outer_radius"]]
            ),
            "interpolation_radial_indices": indices,
            "interpolation_cells_are_air_and_remanence_free": True,
        }

    # Check the stationary-modulator kinematic constraint over a deterministic
    # trajectory. This is not a torque sweep or a dynamic simulation.
    kinematic_max_residual = 0.0
    for theta_i in np.linspace(-2.0 * math.pi, 2.0 * math.pi, 101):
        theta_o = -(pi / po) * theta_i
        residual = abs(pi * theta_i + po * theta_o)
        kinematic_max_residual = max(kinematic_max_residual, residual)
    require(kinematic_max_residual <= 1e-12, "kinematic trajectory residual is too large")

    report = {
        "schema_version": 1,
        "study": "Javanmardi 2024 CMG reference geometry preflight",
        "evidence_status": "GEOMETRY_PREFLIGHT_EXECUTED_NOT_YET_REVIEWED",
        "case_sha256": hashlib.sha256(case_bytes).hexdigest(),
        "builder_sha256": sha256(ROOT / "src" / "mithalbach" / "gear_benchmarks.py"),
        "solver_map_sha256": sha256(ROOT / "src" / "mithalbach" / "polar_field_2d.py"),
        "reference": {
            "benchmark_id": case["benchmark_id"],
            "source_doi": case["source"]["doi"],
            "magnetization_scenario": metadata["magnetization_scenario"],
            "exact_paper_magnetization_reproduction": False,
        },
        "grid": {
            "outer_radius_m": OUTER_RADIUS_M,
            "radial_cells": RADIAL_CELLS,
            "angular_cells": ANGULAR_CELLS,
            "dr_m": dr,
            "radial_interface_cell_face_alignment_residuals": alignment,
        },
        "radial_layers": [
            {"name": name, "r_inner_m": lower, "r_outer_m": upper,
             "thickness_m": upper - lower}
            for name, lower, upper in layers
        ],
        "topology": {
            "inner_poles": t["inner_pole_count"],
            "inner_pole_pairs": t["inner_pole_pairs"],
            "outer_poles": t["outer_pole_count"],
            "outer_pole_pairs": t["outer_pole_pairs"],
            "modulator_teeth": t["modulator_tooth_count"],
            "harmonic_relation_residual": (
                t["modulator_tooth_count"] - t["inner_pole_pairs"] - t["outer_pole_pairs"]
            ),
            "speed_ratio_inner_over_outer": expected_speed_ratio,
            "slot_span_fraction": slot_span,
            "tooth_fill_fraction": tooth_fill,
            "kinematic_max_residual": kinematic_max_residual,
        },
        "materials": materials,
        "sector_counts": {
            "inner_pm": len(inner_ids),
            "outer_pm": len(outer_ids),
            "modulator_teeth": len(tooth_ids),
            "total": len(ids),
        },
        "sector_occupied_cell_counts": occupied_cells,
        "stress_contours": contour_checks,
        "limitations": [
            "geometry/schema preflight only; no PDE solve or torque calculation",
            "radial-alternating PM magnetization remains an assumed scenario",
            "absolute rotor/modulator phase reconstruction remains unresolved",
            "2D linear model omits nonlinear steel, axial end effects, eddy currents and motion",
        ],
    }

    output = ROOT / "artifacts" / "cmg_reference_geometry_audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "case_sha256": report["case_sha256"],
        "radial_stack_contiguous": True,
        "grid_interfaces_aligned": True,
        "sector_counts": report["sector_counts"],
        "stress_contours_air_only": True,
        "kinematic_max_residual": kinematic_max_residual,
        "evidence_status": report["evidence_status"],
    }, indent=2))


if __name__ == "__main__":
    main()
