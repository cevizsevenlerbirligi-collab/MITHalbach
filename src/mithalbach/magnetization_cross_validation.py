"""Cross-validation of sector-based PM remanence and angular Fourier representations.

The comparison is a representation check. Both field solutions, when requested,
use the same polar finite-volume operator and solver; this is not independent
field-solver validation.
"""
from __future__ import annotations

import math

import numpy as np

from .magnetization_fourier import (
    MagnetizationSegment,
    compute_magnetization_fourier_coefficients,
    evaluate_magnetization_fourier,
)
from .polar_field_2d import MU0, build_polar_material_map, solve_polar_vector_potential

TAU = 2.0 * math.pi


def _wrap_segments(sector: dict, magnitude_am: float) -> list[MagnetizationSegment]:
    center = float(sector["theta_center_rad"]) % TAU
    width = float(sector["angular_width_rad"])
    alpha = float(sector["magnetization_angle_rad"])
    start, end = center - width / 2.0, center + width / 2.0
    sid = str(sector["sector_id"])
    if start < 0.0:
        return [
            MagnetizationSegment(0.0, end, alpha, magnitude_am, sid),
            MagnetizationSegment(start + TAU, TAU, alpha, magnitude_am, sid),
        ]
    if end > TAU:
        return [
            MagnetizationSegment(start, TAU, alpha, magnitude_am, sid),
            MagnetizationSegment(0.0, end - TAU, alpha, magnitude_am, sid),
        ]
    return [MagnetizationSegment(start, end, alpha, magnitude_am, sid)]


def _segments_for_ring(sectors: list[dict], prefix: str) -> tuple[list[MagnetizationSegment], str]:
    selected = [
        sector for sector in sectors
        if str(sector["sector_id"]).startswith(prefix)
        and float(sector["remanence_t"]) > 0.0
    ]
    if not selected:
        raise ValueError(f"no permanent-magnet sectors found for {prefix}")
    frames = {sector.get("magnetization_frame", "global_cartesian_fixed") for sector in selected}
    if len(frames) != 1:
        raise ValueError(f"inconsistent magnetization frames for {prefix}")
    frame = next(iter(frames))
    fourier_frame = (
        "global_vector_fixed" if frame == "global_cartesian_fixed"
        else "local_components_constant" if frame == "local_polar_components_constant"
        else None
    )
    if fourier_frame is None:
        raise ValueError(f"unsupported magnetization frame: {frame}")
    segments = []
    for sector in selected:
        segments.extend(
            _wrap_segments(sector, float(sector["remanence_t"]) / MU0)
        )
    return segments, fourier_frame


def _error_metrics(reference: np.ndarray, candidate: np.ndarray) -> dict:
    ref = np.asarray(reference, dtype=float)
    got = np.asarray(candidate, dtype=float)
    if ref.shape != got.shape:
        raise ValueError("reference and candidate arrays must have identical shapes")
    delta = got - ref
    ref_rms = float(np.sqrt(np.mean(ref * ref)))
    abs_rms = float(np.sqrt(np.mean(delta * delta)))
    abs_max = float(np.max(np.abs(delta))) if delta.size else 0.0
    return {
        "absolute_rms": abs_rms,
        "absolute_max": abs_max,
        "relative_rms": abs_rms / ref_rms if ref_rms > 0.0 else None,
        "relative_max": (
            abs_max / float(np.max(np.abs(ref)))
            if ref.size and float(np.max(np.abs(ref))) > 0.0 else None
        ),
        "reference_rms": ref_rms,
    }


def compare_sector_and_fourier_magnetization(
    benchmark: dict,
    *,
    outer_radius_m: float = 0.1,
    radial_cells: int = 100,
    angular_cells: int = 512,
    maximum_harmonic_order: int = 64,
    magnetization_pattern: str = "piecewise_global_vector",
    solve_fields: bool = True,
    relative_tolerance: float = 1e-8,
) -> dict:
    """Compare one declared sector PM distribution in sector and Fourier form.

    The selected scenario may use fixed global Cartesian vectors or constant
    local-polar remanence components. Fourier coefficients are integrated
    analytically over the same sector intervals and reconstructed at the same
    polar cell centres. The same mu_r map, grid, outer boundary and PCG solver
    are used for both field calculations.
    """
    from .gear_benchmarks import build_javanmardi_2024_sectors

    if isinstance(maximum_harmonic_order, bool) or not isinstance(maximum_harmonic_order, int) or maximum_harmonic_order < 1:
        raise ValueError("maximum_harmonic_order must be a positive integer")
    if angular_cells <= 2 * maximum_harmonic_order:
        raise ValueError("angular_cells must exceed twice maximum_harmonic_order")
    sectors, metadata = build_javanmardi_2024_sectors(
        benchmark, outer_radius_m,
        inner_rotor_angle_rad=0.0,
        outer_rotor_angle_rad=0.0,
        modulator_phase_rad=0.0,
        magnetization_pattern=magnetization_pattern,
    )
    material = build_polar_material_map(
        outer_radius_m, radial_cells, angular_cells, sectors
    )
    theta = material["theta_centers_rad"]
    radii = material["r_centers_m"]
    exact_mr = material["remanence_radial_t"] / MU0
    exact_mt = material["remanence_tangential_t"] / MU0
    fourier_mr = np.zeros_like(exact_mr)
    fourier_mt = np.zeros_like(exact_mt)

    ring_ranges = {}
    for prefix in ("inner_pm_", "outer_pm_"):
        ring = [
            sector for sector in sectors
            if str(sector["sector_id"]).startswith(prefix)
            and float(sector["remanence_t"]) > 0.0
        ]
        segments, fourier_frame = _segments_for_ring(sectors, prefix)
        coefficients = compute_magnetization_fourier_coefficients(
            segments, list(range(maximum_harmonic_order + 1)),
            frame=fourier_frame,
        )
        reconstructed_mr, reconstructed_mt = evaluate_magnetization_fourier(
            coefficients, theta
        )
        r_inner = min(float(item["r_inner_m"]) for item in ring)
        r_outer = max(float(item["r_outer_m"]) for item in ring)
        radial_mask = (radii >= r_inner) & (radii < r_outer)
        fourier_mr[radial_mask, :] = reconstructed_mr[None, :]
        fourier_mt[radial_mask, :] = reconstructed_mt[None, :]
        ring_ranges[prefix.rstrip("_")] = {
            "magnet_count": len(ring),
            "segment_count_after_wrap_splitting": len(segments),
            "r_inner_m": r_inner,
            "r_outer_m": r_outer,
            "coefficient_frame": coefficients["frame_convention"],
        }

    magnetization_metrics = {
        "M_r_A_per_m": _error_metrics(exact_mr, fourier_mr),
        "M_theta_A_per_m": _error_metrics(exact_mt, fourier_mt),
        "M_vector_magnitude_A_per_m": _error_metrics(
            np.hypot(exact_mr, exact_mt),
            np.hypot(fourier_mr, fourier_mt),
        ),
    }

    result = {
        "benchmark_id": benchmark["benchmark_id"],
        "source_doi": benchmark["source"]["doi"],
        "scenario": metadata["magnetization_scenario"],
        "coordinate_convention": {
            "global_x": "0 rad",
            "global_y": "+pi/2 rad, counterclockwise",
            "polar_angle": "theta measured from +x toward +y",
            "magnetization_angle": "global Cartesian vector angle for global-fixed mode; local radial offset for local-polar mode",
            "remanence_to_equivalent_M": "M = B_rem / mu_0; Fourier units A/m",
            "polar_components": "M_r=M_x*cos(theta)+M_y*sin(theta); M_theta=-M_x*sin(theta)+M_y*cos(theta)",
        },
        "grid": {
            "radial_cells": radial_cells,
            "angular_cells": angular_cells,
            "outer_radius_m": outer_radius_m,
            "maximum_harmonic_order": maximum_harmonic_order,
        },
        "rings": ring_ranges,
        "magnetization_error": magnetization_metrics,
        "field_solver_comparison": None,
        "evidence_scope": {
            "representation_comparison": "same continuous sector distribution; exact Fourier coefficients; truncated reconstruction",
            "field_comparison": "same permeability map, grid, outer boundary, finite-volume operator and PCG solver; not independent solver validation",
            "experimental_validation": False,
            "three_dimensional_validation": False,
        },
    }

    if not solve_fields:
        return result

    exact_solution = solve_polar_vector_potential(
        material["mu_r"],
        material["remanence_radial_t"],
        material["remanence_tangential_t"],
        outer_radius_m,
        relative_tolerance=relative_tolerance,
    )
    fourier_solution = solve_polar_vector_potential(
        material["mu_r"],
        MU0 * fourier_mr,
        MU0 * fourier_mt,
        outer_radius_m,
        relative_tolerance=relative_tolerance,
    )
    theta_grid = theta[None, :]
    def cartesian(br, bt):
        bx = br * np.cos(theta_grid) - bt * np.sin(theta_grid)
        by = br * np.sin(theta_grid) + bt * np.cos(theta_grid)
        return bx, by

    fields = {}
    geometry = benchmark["geometry_m"]
    for label, rlo, rhi in (
        ("inner_airgap", float(geometry["inner_pm_outer_radius"]), float(geometry["inner_airgap_outer_radius"])),
        ("outer_airgap", float(geometry["modulator_outer_radius"]), float(geometry["outer_airgap_outer_radius"])),
    ):
        mask = (radii >= rlo) & (radii < rhi)
        if not np.any(mask):
            continue
        br_ref = exact_solution["B_r_T"][mask, :]
        bt_ref = exact_solution["B_theta_T"][mask, :]
        br_fit = fourier_solution["B_r_T"][mask, :]
        bt_fit = fourier_solution["B_theta_T"][mask, :]
        bx_ref, by_ref = cartesian(br_ref, bt_ref)
        bx_fit, by_fit = cartesian(br_fit, bt_fit)
        fields[label] = {
            "B_r_T": _error_metrics(br_ref, br_fit),
            "B_theta_T": _error_metrics(bt_ref, bt_fit),
            "B_x_T": _error_metrics(bx_ref, bx_fit),
            "B_y_T": _error_metrics(by_ref, by_fit),
            "B_magnitude_T": _error_metrics(
                np.hypot(br_ref, bt_ref), np.hypot(br_fit, bt_fit)
            ),
        }
    result["field_solver_comparison"] = {
        "inner_solution": {
            "converged": bool(exact_solution["converged"]),
            "iterations": int(exact_solution["iterations"]),
            "relative_residual": float(exact_solution["relative_residual"]),
        },
        "fourier_solution": {
            "converged": bool(fourier_solution["converged"]),
            "iterations": int(fourier_solution["iterations"]),
            "relative_residual": float(fourier_solution["relative_residual"]),
        },
        "airgap_metrics": fields,
    }
    return result
