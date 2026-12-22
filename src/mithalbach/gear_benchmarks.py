"""Source-reconstructed coaxial magnetic-gear benchmark geometries."""
from __future__ import annotations

import math


TAU = 2.0 * math.pi


def build_javanmardi_2024_sectors(
    benchmark: dict,
    outer_radius_m: float,
    *,
    inner_rotor_angle_rad: float = 0.0,
    outer_rotor_angle_rad: float = 0.0,
    modulator_phase_rad: float = 0.0,
    magnetization_pattern: str = "piecewise_global_vector",
) -> tuple[list[dict], dict]:
    """Build an explicitly assumed magnetization scenario for the 2024 case.

    Published radii, pole counts, tooth count, width ratios and linear material
    values are read from the supplied benchmark dictionary. The paper does not
    identify the case-specific PM magnetization pattern or absolute phase.
    ``piecewise_global_vector`` assigns each PM a fixed Cartesian vector aligned
    radially at its centre; ``radial_local_components`` instead holds the local
    polar remanence components constant across each PM arc. These are different
    physical distributions and neither is claimed as the exact 2024 case.
    """
    if not isinstance(benchmark, dict):
        raise ValueError("benchmark must be a dictionary")
    radius = float(outer_radius_m)
    if not math.isfinite(radius) or radius <= 0.05:
        raise ValueError("outer_radius_m must exceed the published 50 mm yoke radius")

    geometry = benchmark["geometry_m"]
    topology = benchmark["topology"]
    materials = benchmark["materials"]
    inner_angle = float(inner_rotor_angle_rad)
    outer_angle = float(outer_rotor_angle_rad)
    mod_phase = float(modulator_phase_rad)
    if not all(math.isfinite(x) for x in (inner_angle, outer_angle, mod_phase)):
        raise ValueError("rotor and modulator angles must be finite")
    if magnetization_pattern not in ("piecewise_global_vector", "radial_local_components"):
        raise ValueError("unsupported magnetization_pattern")

    mu_fm = float(materials["ferromagnetic_relative_permeability"])
    mu_pm = float(materials["pm_recoil_relative_permeability"])
    br = float(materials["pm_remanence_t"])
    if not all(math.isfinite(x) and x > 0 for x in (mu_fm, mu_pm, br)):
        raise ValueError("benchmark material values must be positive and finite")

    sectors: list[dict] = []

    def add_annulus(r_inner: float, r_outer: float, permeability: float, label: str):
        sectors.append({
            "sector_id": label,
            "r_inner_m": float(r_inner),
            "r_outer_m": float(r_outer),
            "theta_center_rad": 0.0,
            "angular_width_rad": TAU,
            "mu_r": permeability,
            "remanence_t": 0.0,
            "magnetization_angle_rad": 0.0,
        })

    # Full cross-section: shaft, back irons, PM rings, modulator and air gaps.
    add_annulus(0.0, geometry["shaft_outer_radius"], mu_fm, "shaft")
    add_annulus(
        geometry["shaft_outer_radius"],
        geometry["inner_back_iron_outer_radius"],
        mu_fm,
        "inner_back_iron",
    )

    def add_radial_alternating_pm_ring(
        count: int, r_inner: float, r_outer: float, width_ratio: float,
        rotor_angle: float, label: str,
    ):
        pitch = TAU / count
        width = width_ratio * pitch
        for j in range(count):
            center = rotor_angle + j * pitch
            alpha = (
                center + (math.pi if j % 2 else 0.0)
                if magnetization_pattern == "piecewise_global_vector"
                else (math.pi if j % 2 else 0.0)
            )
            sectors.append({
                "sector_id": f"{label}_pm_{j:02d}",
                "r_inner_m": float(r_inner),
                "r_outer_m": float(r_outer),
                "theta_center_rad": center,
                "angular_width_rad": width,
                "mu_r": mu_pm,
                "remanence_t": br,
                "magnetization_angle_rad": alpha,
                "magnetization_frame": (
                    "global_cartesian_fixed"
                    if magnetization_pattern == "piecewise_global_vector"
                    else "local_polar_components_constant"
                ),
            })

    add_radial_alternating_pm_ring(
        int(topology["inner_pole_count"]),
        geometry["inner_pm_inner_radius_derived"],
        geometry["inner_pm_outer_radius"],
        float(topology["inner_pm_width_to_pole_pitch"]),
        inner_angle,
        "inner",
    )

    tooth_count = int(topology["modulator_tooth_count"])
    slot_fraction = float(topology["slot_span_to_pitch"])
    if not 0 < slot_fraction < 1:
        raise ValueError("slot_span_to_pitch must be in (0, 1)")
    tooth_fill = 1.0 - slot_fraction
    tooth_pitch = TAU / tooth_count
    tooth_width = tooth_fill * tooth_pitch
    for j in range(tooth_count):
        sectors.append({
            "sector_id": f"modulator_tooth_{j:02d}",
            "r_inner_m": float(geometry["inner_airgap_outer_radius"]),
            "r_outer_m": float(geometry["modulator_outer_radius"]),
            "theta_center_rad": mod_phase + j * tooth_pitch,
            "angular_width_rad": tooth_width,
            "mu_r": mu_fm,
            "remanence_t": 0.0,
            "magnetization_angle_rad": 0.0,
        })

    add_radial_alternating_pm_ring(
        int(topology["outer_pole_count"]),
        geometry["outer_pm_inner_radius_derived"],
        geometry["outer_pm_outer_radius"],
        float(topology["outer_pm_width_to_pole_pitch"]),
        outer_angle,
        "outer",
    )
    add_annulus(
        geometry["outer_pm_outer_radius"],
        geometry["outer_back_iron_outer_radius"],
        mu_fm,
        "outer_back_iron",
    )

    metadata = {
        "benchmark_id": benchmark.get("benchmark_id"),
        "source_doi": benchmark.get("source", {}).get("doi"),
        "magnetization_scenario": (
            "piecewise_global_vector_radial_at_magnet_centres_assumed_not_source_confirmed"
            if magnetization_pattern == "piecewise_global_vector"
            else "radial_local_polar_components_assumed_not_source_confirmed"
        ),
        "magnetization_pattern_parameter": magnetization_pattern,
        "inner_rotor_angle_rad": inner_angle,
        "outer_rotor_angle_rad": outer_angle,
        "modulator_phase_rad": mod_phase,
        "tooth_fill_fraction_assumed": tooth_fill,
        "outer_air_boundary_radius_m": radius,
        "axial_length_not_specified_by_source": True,
    }
    return sectors, metadata
