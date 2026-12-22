"""Inspectable 3D extrusion geometry for the Javanmardi-Rahideh CMG case.

This module exports calculation-derived cross-sectional sectors as simple
annular-sector extrusions. It is geometry data, not a 3D field solver.
The benchmark does not specify active axial length; callers must supply it.
"""
from __future__ import annotations

import math

from .gear_benchmarks import build_javanmardi_2024_sectors

TAU = 2.0 * math.pi


def build_cmg_3d_assembly(
    benchmark: dict,
    *,
    axial_length_m: float,
    inner_rotor_angle_rad: float = 0.0,
    outer_rotor_angle_rad: float = 0.0,
    modulator_phase_rad: float = 0.0,
) -> dict:
    """Build a renderer-neutral 3D assembly from the 2D benchmark geometry.

    Each sector is extruded along +z from -L/2 to +L/2. The supplied length is
    an explicit user/model assumption because the cited 2024 benchmark does
    not report an active axial length. No bearings, housing, shafts beyond the
    benchmark shaft, or end effects are invented.
    """
    try:
        length = float(axial_length_m)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("axial_length_m must be finite and positive") from exc
    if not math.isfinite(length) or length <= 0.0:
        raise ValueError("axial_length_m must be finite and positive")

    outer_radius = float(benchmark["geometry_m"]["outer_back_iron_outer_radius"])
    # The 2D solver's outer air boundary is not a physical assembly component.
    sectors, metadata = build_javanmardi_2024_sectors(
        benchmark,
        max(2.0 * outer_radius, outer_radius + 0.01),
        inner_rotor_angle_rad=inner_rotor_angle_rad,
        outer_rotor_angle_rad=outer_rotor_angle_rad,
        modulator_phase_rad=modulator_phase_rad,
    )

    components = []
    for sector in sectors:
        sector_id = sector["sector_id"]
        is_pm = sector_id.startswith(("inner_pm_", "outer_pm_"))
        is_tooth = sector_id.startswith("modulator_tooth_")
        if sector_id == "shaft":
            component_type = "shaft"
        elif sector_id.endswith("back_iron"):
            component_type = "back_iron"
        elif is_pm:
            component_type = "permanent_magnet"
        elif is_tooth:
            component_type = "modulator_tooth"
        else:
            component_type = "unspecified_sector"

        alpha = float(sector["magnetization_angle_rad"])
        components.append({
            "component_id": sector_id,
            "component_type": component_type,
            "geometry": {
                "primitive": "annular_sector_extrusion",
                "r_inner_m": float(sector["r_inner_m"]),
                "r_outer_m": float(sector["r_outer_m"]),
                "theta_center_rad": float(sector["theta_center_rad"]),
                "angular_width_rad": float(sector["angular_width_rad"]),
                "z_min_m": -0.5 * length,
                "z_max_m": 0.5 * length,
                "axial_length_m": length,
            },
            "material": {
                "relative_permeability": float(sector["mu_r"]),
                "remanence_T": float(sector["remanence_t"]),
                "magnetization_angle_global_rad": alpha if is_pm else None,
                "magnetization_unit_vector_xy": (
                    [math.cos(alpha), math.sin(alpha), 0.0] if is_pm else None
                ),
            },
            "kinematic_group": (
                "inner_rotor" if sector_id == "shaft"
                or sector_id == "inner_back_iron"
                or sector_id.startswith("inner_pm_")
                else "outer_rotor" if sector_id == "outer_back_iron"
                or sector_id.startswith("outer_pm_")
                else "stationary_modulator" if is_tooth
                else "stationary"
            ),
            "source_sector_id": sector_id,
        })

    return {
        "schema_version": 1,
        "assembly_id": metadata["benchmark_id"],
        "coordinate_system": {
            "origin": "gear_axis_intersection_with_midplane",
            "x_axis": "global_reference_direction",
            "y_axis": "global_counterclockwise",
            "z_axis": "axial",
            "angle_unit": "rad",
            "length_unit": "m",
        },
        "axial_length": {
            "value_m": length,
            "provenance": "EXPLICIT_CALLER_ASSUMPTION_NOT_SPECIFIED_BY_2024_SOURCE",
        },
        "components": components,
        "model_scope": {
            "geometry_source": "build_javanmardi_2024_sectors",
            "magnetization_scenario": metadata["magnetization_scenario"],
            "field_solver_dimension": "2D_cross_section_extruded_for_visualization",
            "3d_electromagnetic_solution": False,
            "bearing_geometry_included": False,
            "housing_geometry_included": False,
            "axial_end_effects_included": False,
        },
        "operating_angles_rad": {
            "inner_rotor": float(inner_rotor_angle_rad),
            "outer_rotor": float(outer_rotor_angle_rad),
            "modulator": float(modulator_phase_rad),
        },
    }
