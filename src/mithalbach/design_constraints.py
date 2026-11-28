"""Preflight design constraints for virtual Halbach configurations.

This module validates geometry, conservative continuous-region clearance and
sampled evaluation-domain feasibility. It
does not claim mechanical strength, thermal safety or magnetic-material limits.
"""
from __future__ import annotations

import numpy as np
from itertools import combinations, product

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



def _oriented_box_radial_bounds(magnet):
    """Exact radial min/max of an OBB's XY projection, plus exact z interval.

    The radial projection is a convex polygon. Its maximum radius is attained
    at a projected vertex. Its minimum is zero if the origin lies in the convex
    hull; otherwise the closest point lies on a hull edge. Checking all vertex
    triangles and segments therefore gives the exact 2D projection bounds.
    """
    center = np.asarray(magnet["center_m"], dtype=float)
    dimensions = np.asarray(magnet["dimensions_m"], dtype=float)
    rotation = np.asarray(magnet["rotation_global_from_local"], dtype=float)
    half = dimensions / 2.0
    signs = np.asarray(list(product((-1.0, 1.0), repeat=3)))
    corners_local = signs * half[None, :]
    corners_global = corners_local @ rotation.T + center[None, :]
    projected = corners_global[:, :2]
    radii = np.linalg.norm(projected, axis=1)
    radial_max = float(np.max(radii))
    scale = max(float(np.max(np.abs(projected))), float(np.max(dimensions)), 1e-12)
    tolerance = 1e-12 * scale
    origin_inside = False

    for indices in combinations(range(len(projected)), 3):
        triangle = projected[list(indices)]
        matrix = np.vstack((triangle.T, np.ones(3)))
        if abs(float(np.linalg.det(matrix))) <= 1e-14 * scale * scale:
            continue
        barycentric = np.linalg.solve(matrix, np.array([0.0, 0.0, 1.0]))
        if np.all(barycentric >= -1e-12) and np.all(barycentric <= 1.0 + 1e-12):
            origin_inside = True
            break

    if origin_inside:
        radial_min = 0.0
    else:
        radial_min = float("inf")
        for i, j in combinations(range(len(projected)), 2):
            start = projected[i]
            direction = projected[j] - start
            denominator = float(direction @ direction)
            if denominator <= tolerance * tolerance:
                distance = float(np.linalg.norm(start))
            else:
                fraction = float(np.clip(-(start @ direction) / denominator, 0.0, 1.0))
                distance = float(np.linalg.norm(start + fraction * direction))
            radial_min = min(radial_min, distance)

    z_extent = float(np.sum(np.abs(rotation[2, :]) * half))
    return (
        radial_min,
        radial_max,
        float(center[2] - z_extent),
        float(center[2] + z_extent),
    )


def _continuous_region_overlap_candidates(region_bounds, magnets, region_label):
    """Conservative 3D clearance gate for coaxial cylindrical/annular regions.

    Radial and axial projections are checked independently. If either interval
    is disjoint, intersection is impossible. If both overlap, the design is
    conservatively rejected as a possible intersection. This can yield false
    positives, but cannot miss a true region/OBB intersection.
    """
    candidates = []
    r_min, r_max, z_min, z_max = region_bounds
    for magnet in magnets:
        box_r_min, box_r_max, box_z_min, box_z_max = _oriented_box_radial_bounds(magnet)
        radial_gap = _interval_gap(r_min, r_max, box_r_min, box_r_max)
        axial_gap = _interval_gap(z_min, z_max, box_z_min, box_z_max)
        tolerance = 1e-12 * max(
            abs(r_max), abs(z_min), abs(z_max),
            float(np.max(magnet["dimensions_m"])), 1e-12,
        )
        if radial_gap <= tolerance and axial_gap <= tolerance:
            candidates.append({
                "region": region_label,
                "magnet_id": magnet["magnet_id"],
                "magnet_radial_projection_bounds_m": [box_r_min, box_r_max],
                "magnet_axial_projection_bounds_m": [box_z_min, box_z_max],
                "region_radial_bounds_m": [r_min, r_max],
                "region_axial_bounds_m": [z_min, z_max],
                "radial_interval_gap_m": radial_gap,
                "axial_interval_gap_m": axial_gap,
                "classification": "CONSERVATIVE_POSSIBLE_INTERSECTION",
            })
    return candidates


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
    target_continuous_candidates = _continuous_region_overlap_candidates(
        target_bounds, magnets, "target_region"
    )
    leakage_continuous_candidates = _continuous_region_overlap_candidates(
        leakage_bounds, magnets, "leakage_region"
    )
    if target_continuous_candidates or leakage_continuous_candidates:
        raise ValueError(
            "Continuous conservative clearance check found possible region/magnet overlap: "
            f"target={target_continuous_candidates}, "
            f"leakage={leakage_continuous_candidates}"
        )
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
            "target_continuous_conservative_clearance": True,
            "leakage_continuous_conservative_clearance": True,
        },
        "ring_summaries": ring_summaries,
        "magnet_count": len(magnets),
        "target_region_volume_m3": target_volume,
        "leakage_region_volume_m3": leakage_volume,
        "target_sample_count": int(len(target_points)),
        "leakage_sample_count": int(len(leakage_points)),
        "target_leakage_separation_lower_bound_m": region_separation_lower_bound,
        "continuous_clearance_method": "Exact radial bounds of each oriented-box XY projection plus exact axial projection interval; independent interval overlap is a conservative no-false-negative gate and may reject some non-intersecting configurations.",
        "solver_domain_scope": "Continuous conservative region-to-magnet clearance plus explicit quadrature-point checks; mechanical and material constraints remain outside this gate.",
        "excluded_physics": [
            "mechanical stress and structural stability",
            "thermal limits and temperature-dependent magnetization",
            "mutual demagnetization and nonlinear constitutive response",
            "manufacturing tolerances unless separately supplied to robustness analysis",
        ],
    }
