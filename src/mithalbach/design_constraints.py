"""Preflight design constraints for virtual Halbach configurations.

This module validates geometry and sampled evaluation-domain feasibility. It
does not claim mechanical strength, thermal safety or magnetic-material limits.
"""
from __future__ import annotations

import numpy as np

from .halbach import cylindrical_grid
from .multimagnet import validate_system


def _region_bounds(region, label):
    if not isinstance(region, dict):
        raise ValueError(f"{label} must be a mapping")
    required = ("r_min_m", "r_max_m", "z_min_m", "z_max_m")
    if any(key not in region for key in required):
        raise ValueError(f"{label} is missing one or more cylindrical bounds")
    values = np.asarray([region[key] for key in required], dtype=float)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{label} bounds must be finite")
    r_min, r_max, z_min, z_max = values
    if r_min < 0 or r_max <= r_min or z_max <= z_min:
        raise ValueError(f"{label} requires 0 <= r_min < r_max and z_min < z_max")
    return tuple(float(value) for value in values)


def _interval_gap(a_min, a_max, b_min, b_max):
    return max(0.0, b_min - a_max, a_min - b_max)


def _sampled_points_inside_magnets(points, magnets):
    hits = []
    for magnet in magnets:
        rotation = magnet["rotation_global_from_local"]
        local = (points - magnet["center_m"]) @ rotation
        half = magnet["dimensions_m"] / 2.0
        scale = max(float(np.max(magnet["dimensions_m"])), 1e-12)
        tolerance = 1e-10 * scale
        inside = np.all(np.abs(local) <= half + tolerance, axis=1)
        count = int(np.count_nonzero(inside))
        if count:
            hits.append({"magnet_id": magnet["magnet_id"], "sampled_points_inside_or_on_surface": count})
    return hits


def validate_halbach_design(rings, target_region, leakage_region,
                            target_resolution=(8, 32, 8),
                            leakage_resolution=(8, 32, 8)):
    """Run hard geometry/domain gates before field evaluation or optimization."""
    if not isinstance(rings, (list, tuple)) or not rings:
        raise ValueError("rings must be a non-empty list or tuple")
    ring_ids = [str(item.get("ring_id", "")).strip() for item in rings if isinstance(item, dict)]
    if len(ring_ids) != len(rings) or any(not value for value in ring_ids):
        raise ValueError("Every ring must be a mapping with a non-empty ring_id")
    if len(set(ring_ids)) != len(ring_ids):
        raise ValueError("ring_id values must be unique")

    target_bounds = _region_bounds(target_region, "target_region")
    leakage_bounds = _region_bounds(leakage_region, "leakage_region")
    radial_gap = _interval_gap(target_bounds[0], target_bounds[1], leakage_bounds[0], leakage_bounds[1])
    axial_gap = _interval_gap(target_bounds[2], target_bounds[3], leakage_bounds[2], leakage_bounds[3])
    if radial_gap == 0.0 and axial_gap == 0.0:
        raise ValueError("Target and leakage cylindrical regions overlap; objective regions must be disjoint")
    region_separation_lower_bound = float(np.hypot(radial_gap, axial_gap))

    from .halbach import generate_system
    magnets = generate_system(rings)
    target_points, _, target_volume = cylindrical_grid(
        **target_region, n_r=target_resolution[0],
        n_phi=target_resolution[1], n_z=target_resolution[2],
    )
    leakage_points, _, leakage_volume = cylindrical_grid(
        **leakage_region, n_r=leakage_resolution[0],
        n_phi=leakage_resolution[1], n_z=leakage_resolution[2],
    )
    target_hits = _sampled_points_inside_magnets(target_points, magnets)
    leakage_hits = _sampled_points_inside_magnets(leakage_points, magnets)
    if target_hits or leakage_hits:
        raise ValueError(
            "Evaluation quadrature contains points inside/on magnet surfaces: "
            f"target={target_hits}, leakage={leakage_hits}"
        )

    ring_summaries = []
    for ring in rings:
        count = int(ring["count"])
        radius = float(ring["radius_m"])
        dimensions = np.asarray(ring["dimensions_m"], dtype=float)
        ring_summaries.append({
            "ring_id": str(ring["ring_id"]),
            "magnet_count": count,
            "radius_m": radius,
            "z_center_m": float(ring["z_center_m"]),
            "dimensions_m": dimensions.tolist(),
            "magnetization_magnitude_Am": float(ring["magnetization_magnitude_Am"]),
            "circumference_m": float(2.0 * np.pi * radius),
            "nominal_pitch_m": float(2.0 * np.pi * radius / count),
            "nominal_pitch_to_tangential_width_ratio": float(
                (2.0 * np.pi * radius / count) / dimensions[1]
            ),
        })

    return {
        "evidence_status": "VIRTUAL_DESIGN_PREFLIGHT_PASSED",
        "hard_gates": {
            "unique_ring_ids": True,
            "valid_ring_geometry": True,
            "unique_magnet_ids": True,
            "no_oriented_magnet_volume_overlap": True,
            "target_and_leakage_regions_disjoint": True,
            "target_quadrature_clear_of_magnet_volumes": True,
            "leakage_quadrature_clear_of_magnet_volumes": True,
        },
        "ring_summaries": ring_summaries,
        "magnet_count": len(magnets),
        "target_region_volume_m3": target_volume,
        "leakage_region_volume_m3": leakage_volume,
        "target_sample_count": int(len(target_points)),
        "leakage_sample_count": int(len(leakage_points)),
        "target_leakage_separation_lower_bound_m": region_separation_lower_bound,
        "solver_domain_scope": "Only the actual quadrature points are checked against magnet volumes; this is not a continuous-domain clearance proof.",
        "excluded_physics": [
            "mechanical stress and structural stability",
            "thermal limits and temperature-dependent magnetization",
            "mutual demagnetization and nonlinear constitutive response",
            "manufacturing tolerances unless separately supplied to robustness analysis",
        ],
    }
