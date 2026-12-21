"""Compare MITHalbach cell-centred prism recoil fields with MagTense.

MagTense is an optional, independent analytical-prism reference. This script
compares prescribed cell magnetizations first; it does not refit material data
or claim FEM/experimental validation.
"""
from __future__ import annotations

import argparse
import json
import platform
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import sys

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.material import PermanentMagnetMaterial
from mithalbach.prism import field as prism_field
from mithalbach.prism_demagnetization import solve_prism_recoil_cells
from mithalbach.newell_demagnetization import build_newell_prism_mesh_tensor


REFERENCE_FIELD_ABSOLUTE_FLOOR_A_PER_M = 1e-9


def _relative_field_rms(difference_rms: float, reference_rms: float) -> float | None:
    """Return a relative RMS only above the declared absolute field floor."""
    if not np.isfinite(difference_rms) or not np.isfinite(reference_rms):
        return None
    if reference_rms <= REFERENCE_FIELD_ABSOLUTE_FLOOR_A_PER_M:
        return None
    return difference_rms / reference_rms


def _material() -> PermanentMagnetMaterial:
    return PermanentMagnetMaterial(
        grade="N50 candidate",
        supplier="Shin-Etsu",
        br_reference_T=1.415,
        br_min_T=1.39,
        br_max_T=1.44,
        mu_recoil=1.05,
        reference_temperature_K=293.15,
        alpha_br_per_K=-0.0012,
        valid_temperature_min_K=293.15,
        valid_temperature_max_K=413.15,
        hcB_min_A_per_m=939e3,
        hcJ_min_A_per_m=995e3,
        alpha_hcJ_per_K=-0.0064,
        source="Shin-Etsu N50 datasheet; selected midpoint fixture",
    )




def _fixed_external_observation_points(
    center_global_m: np.ndarray,
    dimensions_m: np.ndarray,
    samples_per_axis: int = 3,
    offset_fractions: tuple[float, ...] = (0.02, 0.10, 0.25),
) -> np.ndarray:
    """Build one mesh-independent set of points outside all six prism faces."""
    center = np.asarray(center_global_m, dtype=np.float64)
    dimensions = np.asarray(dimensions_m, dtype=np.float64)
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("observation-grid centre must be a finite 3-vector")
    if (
        dimensions.shape != (3,)
        or not np.all(np.isfinite(dimensions))
        or np.any(dimensions <= 0.0)
    ):
        raise ValueError("observation-grid dimensions must be three positive lengths")
    if (
        isinstance(samples_per_axis, bool)
        or not isinstance(samples_per_axis, int)
        or samples_per_axis < 2
    ):
        raise ValueError("samples_per_axis must be an integer >= 2")
    offsets = np.asarray(offset_fractions, dtype=np.float64)
    if (
        offsets.ndim != 1
        or len(offsets) == 0
        or not np.all(np.isfinite(offsets))
        or np.any(offsets <= 0.0)
        or len(np.unique(offsets)) != len(offsets)
    ):
        raise ValueError("offset_fractions must be a non-empty sequence of unique positive finite values")

    half = dimensions / 2.0
    coordinates = [
        np.linspace(-half[index], half[index], samples_per_axis)
        for index in range(3)
    ]
    points = []
    for offset_fraction in offsets:
        offset = float(offset_fraction) * float(np.max(dimensions))
        for axis in range(3):
            other = [index for index in range(3) if index != axis]
            first, second = np.meshgrid(
                coordinates[other[0]], coordinates[other[1]], indexing="ij"
            )
            for sign in (-1.0, 1.0):
                face_points = np.zeros((first.size, 3), dtype=np.float64)
                face_points[:, axis] = sign * (half[axis] + offset)
                face_points[:, other[0]] = first.reshape(-1)
                face_points[:, other[1]] = second.reshape(-1)
                points.append(face_points + center[None, :])
    return np.concatenate(points, axis=0)

def compare_case(
    dimensions_m: tuple[float, float, float],
    subdivisions: tuple[int, int, int],
    quadrature_order: int,
    temperature_K: float,
    external_field_A_per_m: tuple[float, float, float],
    decompose_sources: bool = False,
) -> dict[str, object]:
    try:
        from magtense.magstatics import Tiles, get_H_field, get_demag_tensor
    except ImportError as exc:
        raise RuntimeError(
            "MagTense is optional. Install with: "
            "python -m pip install -e \".[magtense-validation]\""
        ) from exc

    material = _material()
    result = solve_prism_recoil_cells(
        material,
        (0.0, 0.0, 0.0),
        dimensions_m,
        temperature_K=temperature_K,
        external_field_global_A_per_m=external_field_A_per_m,
        subdivisions=subdivisions,
        quadrature_order=quadrature_order,
        tolerance=1e-7,
        max_iterations=100,
        relaxation=0.8,
        max_cells=64,
    )

    centres = np.asarray(result["cell_centres_global_m"], dtype=np.float64)
    cell_dimensions = np.asarray(result["cell_dimensions_m"], dtype=np.float64)
    if (
        cell_dimensions.shape != (3,)
        or not np.all(np.isfinite(cell_dimensions))
        or np.any(cell_dimensions <= 0.0)
    ):
        raise RuntimeError(
            "Solver must return one finite positive 3-vector in cell_dimensions_m"
        )
    easy_axis = np.asarray(result["easy_axis_global"], dtype=np.float64)
    scalar_m = np.asarray(
        result["cell_magnetization_parallel_A_per_m"], dtype=np.float64
    )
    b_internal = np.asarray(result["cell_B_internal_global_T"], dtype=np.float64)
    expected_count = int(np.prod(subdivisions))
    expected_cell_dimensions = np.asarray(dimensions_m, dtype=np.float64) / np.asarray(
        subdivisions, dtype=np.float64
    )
    if centres.shape != (expected_count, 3) or not np.all(np.isfinite(centres)):
        raise RuntimeError(
            "Solver cell_centres_global_m must be a finite (prod(subdivisions), 3) array"
        )
    if not np.allclose(
        cell_dimensions, expected_cell_dimensions, rtol=1e-12, atol=1e-15
    ):
        raise RuntimeError(
            "Solver cell_dimensions_m do not match dimensions_m / subdivisions"
        )
    if easy_axis.shape != (3,) or not np.all(np.isfinite(easy_axis)):
        raise RuntimeError("Solver easy_axis_global must be a finite 3-vector")
    easy_axis_norm = float(np.linalg.norm(easy_axis))
    if not np.isclose(easy_axis_norm, 1.0, rtol=0.0, atol=1e-10):
        raise RuntimeError("Solver easy_axis_global must be normalized")
    if scalar_m.shape != (expected_count,) or not np.all(np.isfinite(scalar_m)):
        raise RuntimeError(
            "Solver cell magnetization must be a finite vector with one value per cell"
        )
    if b_internal.shape != (expected_count, 3) or not np.all(np.isfinite(b_internal)):
        raise RuntimeError(
            "Solver cell_B_internal_global_T must be a finite (n_cells, 3) array"
        )
    magnetization = scalar_m[:, None] * easy_axis[None, :]
    magnitudes = np.linalg.norm(magnetization, axis=1)
    if np.any(magnitudes <= 0.0):
        raise ValueError("MagTense comparison does not accept zero-magnetization cells")
    directions = magnetization / magnitudes[:, None]

    tiles = Tiles(
        n=len(centres),
        tile_type=2,
        size=np.repeat(cell_dimensions[None, :], len(centres), axis=0).tolist(),
        offset=centres.tolist(),
        M_rem=magnitudes.tolist(),
        easy_axis=directions.tolist(),
        mu_r_ea=1.0,
        mu_r_oa=1.0,
        magnet_type=1,
    )
    # The comparison is for prescribed M, not MagTense's own material iteration.
    # Assign the exact vectors after construction to avoid direction-rounding
    # in Tiles.u_ea becoming a hidden difference between the two solvers.
    tiles.M = magnetization.tolist()
    np.testing.assert_allclose(
        np.asarray(tiles.M), magnetization, rtol=1e-10, atol=1e-8,
        err_msg="MagTense tile construction changed prescribed magnetization",
    )

    points = np.asarray(centres, dtype=np.float64, order="F")
    h_magtense = np.asarray(get_H_field(tiles, points), dtype=np.float64)
    if h_magtense.shape != magnetization.shape or not np.all(np.isfinite(h_magtense)):
        raise RuntimeError(
            f"Unexpected MagTense field output shape/value: {h_magtense.shape}"
        )
    h_magtense += np.asarray(external_field_A_per_m, dtype=float)[None, :]

    # Second reference: volume-average the demagnetizing field over each
    # receiving prism cell. This is physically distinct from point collocation
    # and is the appropriate finite-volume comparison for cell constitutive
    # updates. Keep both results; never compare them as if they were identical.
    averaged_tiles = Tiles(
        n=len(centres),
        tile_type=8,
        size=np.repeat(cell_dimensions[None, :], len(centres), axis=0).tolist(),
        offset=centres.tolist(),
        M_rem=magnitudes.tolist(),
        easy_axis=directions.tolist(),
        mu_r_ea=1.0,
        mu_r_oa=1.0,
        magnet_type=1,
    )
    averaged_tiles.M = magnetization.tolist()
    observation_cell_sizes = np.repeat(
        cell_dimensions[None, :], len(points), axis=0
    )
    magtense_volume_demag_tensor = np.asarray(
        get_demag_tensor(
            averaged_tiles,
            points,
            obs_size=observation_cell_sizes,
        ),
        dtype=np.float64,
    )
    expected_tensor_shape = (len(centres), len(points), 3, 3)
    if (
        magtense_volume_demag_tensor.shape != expected_tensor_shape
        or not np.all(np.isfinite(magtense_volume_demag_tensor))
    ):
        raise RuntimeError(
            "Unexpected MagTense volume-averaged demagnetization tensor "
            f"shape/value: {magtense_volume_demag_tensor.shape}; "
            f"expected {expected_tensor_shape}"
        )
    h_magtense_volume_average_demag_only = np.einsum(
        "spab,sb->pa", magtense_volume_demag_tensor, magnetization,
        optimize=True,
    )
    h_magtense_volume_average = h_magtense_volume_average_demag_only.copy()
    h_magtense_volume_average += np.asarray(
        external_field_A_per_m, dtype=float
    )[None, :]
    h_magtense_volume_average_prescribed_M = (
        h_magtense_volume_average.copy()
    )
    newell_result = build_newell_prism_mesh_tensor(
        dimensions_m, subdivisions
    )
    newell_tensor = np.asarray(
        newell_result["interaction_tensor"], dtype=np.float64
    )
    # MagTense stores the demagnetizing operator with H = N_mag @ M;
    # Newell uses H = -N_newell @ M. Transpose source/receiver axes only.
    magtense_positive_tensor = -np.transpose(
        magtense_volume_demag_tensor, (1, 0, 2, 3)
    )
    tensor_difference = newell_tensor - magtense_positive_tensor
    magtense_demagnetizing_energy_J = float(
        -0.5 * MU0 * float(np.prod(cell_dimensions))
        * np.einsum(
            "ia,ia->", magnetization,
            h_magtense_volume_average_demag_only,
            optimize=True,
        )
    )
    newell_demagnetizing_energy_J = float(
        result["linear_system_diagnostic"]["demagnetizing_energy_J"]
    )
    energy_difference_J = abs(
        newell_demagnetizing_energy_J - magtense_demagnetizing_energy_J
    )
    energy_relative_difference = (
        energy_difference_J / magtense_demagnetizing_energy_J
        if magtense_demagnetizing_energy_J > 0.0 else None
    )
    tensor_reference_rms = float(
        np.sqrt(np.mean(np.sum(magtense_positive_tensor**2, axis=(2, 3))))
    )
    tensor_difference_rms = float(
        np.sqrt(np.mean(np.sum(tensor_difference**2, axis=(2, 3))))
    )
    # Compare point and receiver-volume averages for the SAME prescribed M.
    # The independent MagTense recoil iterate has a different M and must not
    # contaminate this discretization-only diagnostic.
    volume_average_minus_point_delta = (
        h_magtense_volume_average_prescribed_M - h_magtense
    )
    volume_average_reference_rms = float(
        np.sqrt(np.mean(np.sum(h_magtense_volume_average_prescribed_M**2, axis=1)))
    )
    point_vs_volume_average_rms = float(
        np.sqrt(np.mean(np.sum(volume_average_minus_point_delta**2, axis=1)))
    )

    # Independent constitutive fixed point using MagTense's analytical
    # receiving-cell volume-averaged tensor (tile_type=8). This solves a
    # different, finite-volume discretization from MITHalbach's point scheme.
    average_magnetization = np.full(
        len(centres), material.br_at_temperature(temperature_K) / MU0,
        dtype=np.float64,
    )
    recoil_susceptibility = material.mu_recoil - 1.0
    applied_external = np.asarray(external_field_A_per_m, dtype=np.float64)
    average_iteration_history = []
    average_relaxation = 0.5
    average_tolerance = 1e-9
    average_max_iterations = 500
    average_converged = False
    for average_iteration in range(1, average_max_iterations + 1):
        h_average_iter = np.einsum(
            "spab,sb->pa",
            magtense_volume_demag_tensor,
            average_magnetization[:, None] * easy_axis[None, :],
            optimize=True,
        )
        if h_average_iter.shape != magnetization.shape or not np.all(
            np.isfinite(h_average_iter)
        ):
            raise RuntimeError(
                "MagTense volume-average iteration returned invalid field"
            )
        h_average_parallel = (
            h_average_iter + applied_external[None, :]
        ) @ easy_axis
        average_target = (
            material.br_at_temperature(temperature_K) / MU0
            + recoil_susceptibility * h_average_parallel
        )
        average_defect = average_target - average_magnetization
        average_relative_residual = float(
            np.max(np.abs(average_defect))
            / max(1.0, float(np.max(np.abs(average_target))))
        )
        average_iteration_history.append(average_relative_residual)
        if average_relative_residual <= average_tolerance:
            average_converged = True
            break
        average_magnetization += average_relaxation * average_defect
    if not average_converged:
        raise RuntimeError(
            "MagTense volume-averaged constitutive iteration did not converge; "
            f"last relative residual={average_iteration_history[-1]:.6g}"
        )
    h_magtense_volume_average = np.einsum(
        "spab,sb->pa",
        magtense_volume_demag_tensor,
        average_magnetization[:, None] * easy_axis[None, :],
        optimize=True,
    )
    h_magtense_volume_average += applied_external[None, :]
    average_final_target = (
        material.br_at_temperature(temperature_K) / MU0
        + recoil_susceptibility
        * (h_magtense_volume_average @ easy_axis)
    )
    average_final_residual = float(
        np.max(np.abs(average_magnetization - average_final_target))
        / max(1.0, float(np.max(np.abs(average_final_target))))
    )
    average_magnetization_delta = (
        average_magnetization - scalar_m
    )

    # Compare both source discretizations on one fixed physical observation
    # grid outside the complete magnet. The grid depends only on the physical
    # prism geometry, never on the cell subdivision.
    observation_points = _fixed_external_observation_points(
        np.zeros(3, dtype=np.float64),
        np.asarray(dimensions_m, dtype=np.float64),
    )
    h_mithalbach_external = np.zeros_like(observation_points)
    for source_index, source_centre in enumerate(centres):
        source_b = prism_field(
            observation_points,
            source_centre,
            cell_dimensions,
            magnetization[source_index],
            rotation_global_from_local=None,
            order=quadrature_order,
        )
        h_mithalbach_external += source_b / MU0
    h_magtense_external = np.asarray(
        get_H_field(tiles, np.asarray(observation_points, dtype=np.float64, order="F")),
        dtype=np.float64,
    )
    if (
        h_magtense_external.shape != observation_points.shape
        or not np.all(np.isfinite(h_magtense_external))
    ):
        raise RuntimeError(
            "Unexpected MagTense external observation-grid field shape/value: "
            f"{h_magtense_external.shape}"
        )
    applied_external = np.asarray(external_field_A_per_m, dtype=np.float64)
    h_mithalbach_external += applied_external[None, :]
    h_magtense_external += applied_external[None, :]
    external_delta = h_mithalbach_external - h_magtense_external
    external_reference_rms = float(
        np.sqrt(np.mean(np.sum(h_magtense_external**2, axis=1)))
    )
    external_difference_rms = float(
        np.sqrt(np.mean(np.sum(external_delta**2, axis=1)))
    )

    # MITHalbach stores B_internal = mu0 * (H_internal + M_target).
    # Remove only the target cell's own +M term to recover its H vector.
    # Keep pointwise and receiver-volume-averaged observables separate.
    h_mithalbach_volume_average = b_internal / MU0 - magnetization

    # Reconstruct the MITHalbach point-collocation field from the finite-prism
    # surface-charge kernel at exactly the same cell-centre points as MagTense.
    # prism_field returns B and includes +mu0*M for the source cell containing
    # each observation point, so remove the target cell's own M once.
    b_mithalbach_point_total = np.zeros_like(b_internal)
    for source_index, source_centre in enumerate(centres):
        b_mithalbach_point_total += prism_field(
            centres,
            source_centre,
            cell_dimensions,
            magnetization[source_index],
            rotation_global_from_local=None,
            order=quadrature_order,
        )
    h_mithalbach_point = (
        b_mithalbach_point_total / MU0
        - magnetization
        + np.asarray(external_field_A_per_m, dtype=np.float64)[None, :]
    )

    # Point-to-point only. Volume-average agreement is reported separately.
    delta = h_mithalbach_point - h_magtense

    reference_rms = float(np.sqrt(np.mean(np.sum(h_magtense**2, axis=1))))
    difference_rms = float(np.sqrt(np.mean(np.sum(delta**2, axis=1))))
    relative_rms = _relative_field_rms(difference_rms, reference_rms)
    parallel_mithalbach = h_mithalbach_point @ easy_axis
    parallel_magtense = h_magtense @ easy_axis
    try:
        magtense_version = version("magtense")
    except PackageNotFoundError:
        magtense_version = "UNKNOWN"
    try:
        engine_version = version("mithalbach-analysis-engine")
    except PackageNotFoundError:
        engine_version = "UNKNOWN"

    runtime_provenance = {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "numpy_version": np.__version__,
        "mithalbach_engine_distribution_version": engine_version,
        "magtense_distribution_version": magtense_version,
    }

    source_decomposition = None
    if decompose_sources:
        # Decompose the field into source-cell contributions. This is an
        # O(N_cells^2) diagnostic and is opt-in; no constitutive refit occurs.
        mith_source = np.zeros((len(centres), len(centres), 3), dtype=float)
        mag_source = np.zeros_like(mith_source)
        for source_index in range(len(centres)):
            source_m = magnetization[source_index]
            source_b = prism_field(
                centres,
                centres[source_index],
                cell_dimensions,
                source_m,
                rotation_global_from_local=None,
                order=quadrature_order,
            )
            source_h = source_b / MU0
            # prism_field adds +mu0*M at points inside its source prism.
            source_h[source_index] -= source_m
            mith_source[:, source_index, :] = source_h

            source_magnitude = float(np.linalg.norm(source_m))
            source_direction = source_m / source_magnitude
            source_tile = Tiles(
                n=1,
                tile_type=2,
                size=[cell_dimensions.tolist()],
                offset=[centres[source_index].tolist()],
                M_rem=[source_magnitude],
                easy_axis=[source_direction.tolist()],
                mu_r_ea=1.0,
                mu_r_oa=1.0,
                magnet_type=1,
            )
            source_tile.M = [source_m.tolist()]
            source_h_mag = np.asarray(
                get_H_field(source_tile, points), dtype=np.float64
            )
            if source_h_mag.shape != (len(centres), 3) or not np.all(np.isfinite(source_h_mag)):
                raise RuntimeError(
                    "Unexpected per-source MagTense field shape/value: "
                    f"{source_h_mag.shape}"
                )
            mag_source[:, source_index, :] = source_h_mag

        mith_sum = np.sum(mith_source, axis=1)
        mag_sum = np.sum(mag_source, axis=1)
        h_mith_demag = h_mithalbach_point - np.asarray(
            external_field_A_per_m, dtype=float
        )[None, :]
        source_delta = mith_source - mag_source
        source_decomposition = {
            "definition": "H[target_cell, source_cell, xyz] in A/m; applied external field excluded",
            "mithalbach_source_sum_max_abs_residual_A_per_m": float(
                np.max(np.abs(mith_sum - h_mith_demag))
            ),
            "magtense_source_sum_max_abs_residual_A_per_m": float(
                np.max(np.abs(mag_sum - (h_magtense - np.asarray(external_field_A_per_m)[None, :])))
            ),
            "source_field_difference_rms_A_per_m": float(
                np.sqrt(np.mean(np.sum(source_delta**2, axis=2)))
            ),
            "source_field_difference_max_abs_component_A_per_m": float(
                np.max(np.abs(source_delta))
            ),
            "per_target_source_contributions": [
                {
                    "target_cell_index": target_index,
                    "sources": [
                        {
                            "source_cell_index": source_index,
                            "H_mithalbach_A_per_m": mith_source[target_index, source_index].tolist(),
                            "H_magtense_A_per_m": mag_source[target_index, source_index].tolist(),
                            "difference_A_per_m": source_delta[target_index, source_index].tolist(),
                        }
                        for source_index in range(len(centres))
                    ],
                }
                for target_index in range(len(centres))
            ],
        }

    analytic_self_reference = None
    if len(centres) == 1:
        # Distinguish point-centre factors from receiver-volume-averaged
        # factors. They are different observables for a non-cubic prism.
        a, b, c = cell_dimensions
        dimensions_squared = a*a + b*b + c*c
        point_factors = np.asarray([
            (2.0 / np.pi) * np.arctan(
                (b*c) / (a * np.sqrt(dimensions_squared))
            ),
            (2.0 / np.pi) * np.arctan(
                (a*c) / (b * np.sqrt(dimensions_squared))
            ),
            (2.0 / np.pi) * np.arctan(
                (a*b) / (c * np.sqrt(dimensions_squared))
            ),
        ])
        applied_h = np.asarray(external_field_A_per_m, dtype=float)
        expected_point_h = (
            -np.diag(point_factors) @ magnetization[0] + applied_h
        )
        expected_newell_average_h = (
            -newell_tensor[0, 0] @ magnetization[0] + applied_h
        )
        expected_magtense_average_h = (
            -magtense_positive_tensor[0, 0] @ magnetization[0] + applied_h
        )
        analytic_self_reference = {
            "point_centre_demagnetizing_factors_local_xyz": point_factors.tolist(),
            "point_centre_factor_sum": float(np.sum(point_factors)),
            "Newell_volume_averaged_self_tensor_global": newell_tensor[0, 0].tolist(),
            "expected_point_centre_H_global_A_per_m": expected_point_h.tolist(),
            "expected_Newell_volume_average_H_global_A_per_m": expected_newell_average_h.tolist(),
            "expected_MagTense_volume_average_H_global_A_per_m": expected_magtense_average_h.tolist(),
            "mithalbach_volume_average_absolute_error_A_per_m": float(
                np.linalg.norm(h_mithalbach_volume_average[0] - expected_newell_average_h)
            ),
            "magtense_point_centre_absolute_error_A_per_m": float(
                np.linalg.norm(h_magtense[0] - expected_point_h)
            ),
            "magtense_volume_average_absolute_error_A_per_m": float(
                np.linalg.norm(
                    h_magtense_volume_average_prescribed_M[0] - expected_magtense_average_h
                )
            ),
            "MagTense_recoil_solution_volume_average_absolute_error_A_per_m": float(
                np.linalg.norm(
                    h_magtense_volume_average[0]
                    - (
                        -magtense_positive_tensor[0, 0]
                        @ (average_magnetization[0] * easy_axis)
                        + applied_h
                    )
                )
            ),
        }

    return {
        "artifact_schema_version": 3,
        "case": {
            "center_global_m": [0.0, 0.0, 0.0],
            "dimensions_m": list(dimensions_m),
            "subdivisions": list(subdivisions),
            "cell_count": len(centres),
            "quadrature_order": quadrature_order,
            "temperature_K": temperature_K,
            "external_field_A_per_m": list(external_field_A_per_m),
        },
        "reference_implementation": {
            "name": "MagTense",
            "version": magtense_version,
            "api": "magtense.magstatics.Tiles + get_demag_tensor(obs_size=...) + explicit tensor-vector contraction",
        },
        "runtime_provenance": runtime_provenance,
        "mithalbach_solver": {
            "interaction_method": result.get("interaction_method"),
            "quadrature_order_scope": result.get("quadrature_order_scope"),
            "evidence_status": result.get("evidence_status"),
            "iterations": result.get("iterations"),
            "final_relative_constitutive_residual": result.get(
                "final_relative_constitutive_residual"
            ),
            "demagnetizing_energy_J": result[
                "linear_system_diagnostic"
            ]["demagnetizing_energy_J"],
            "energy_interpretation": result[
                "linear_system_diagnostic"
            ].get("energy_interpretation", "NOT_AVAILABLE_IN_SOLVER_RESULT"),
        },
        "material_fixture": {
            "grade": "N50 candidate",
            "Br_reference_T": 1.415,
            "mu_recoil": 1.05,
            "status": "PROVISIONAL_SELECTED_MIDPOINT_NOT_SPECIMEN_MEASUREMENT",
        },
        "magnetization": {
            "max_abs_cell_M_difference_A_per_m": float(
                np.max(np.abs(np.linalg.norm(np.asarray(tiles.M), axis=1) - magnitudes))
            ),
            "mithalbach_min_A_per_m": float(np.min(scalar_m)),
            "mithalbach_max_A_per_m": float(np.max(scalar_m)),
        },
        "receiving_cell_average_comparison": {
            "reference": "MagTense get_demag_tensor(tile_type=8, obs_size=receiving_cell_dimensions)",
            "point_reference": "MagTense tile_type=2 point-evaluated field",
            "receiver_obs_size_per_point_m": observation_cell_sizes.tolist(),
            "MagTense_tensor_sign_convention": "H_demag = N_magtense @ M; Newell convention is H_demag = -N_newell @ M",
            "volume_averaged_H_for_MITHalbach_prescribed_M_global_A_per_m": (
                h_magtense_volume_average_prescribed_M.tolist()
            ),
            "volume_averaged_H_for_independent_recoil_solution_global_A_per_m": (
                h_magtense_volume_average.tolist()
            ),
            "energy_crosscheck": {
                "Newell_demagnetizing_energy_J": newell_demagnetizing_energy_J,
                "MagTense_demagnetizing_energy_J": magtense_demagnetizing_energy_J,
                "absolute_difference_J": energy_difference_J,
                "relative_difference": energy_relative_difference,
                "MagTense_energy_definition": (
                    "-mu0/2 * Vcell * sum_i dot(M_i, H_demag_avg_i); "
                    "applied external field excluded"
                ),
            },
            "Newell_vs_MagTense_volume_tensor": {
                "newell_method": newell_result["method"],
                "MagTense_API": "get_demag_tensor(..., obs_size=receiving_cell_dimensions)",
                "max_abs_block_component_difference": float(np.max(np.abs(tensor_difference))),
                "rms_block_frobenius_difference": tensor_difference_rms,
                "rms_MagTense_block_frobenius_norm": tensor_reference_rms,
                "relative_rms_block_difference": (
                    tensor_difference_rms / tensor_reference_rms
                    if tensor_reference_rms > 0.0 else None
                ),
                "max_abs_reciprocity_defect_Newell": newell_result["max_abs_reciprocity_defect"],
                "max_abs_self_tensor_symmetry_defect_Newell": newell_result["max_abs_self_tensor_symmetry_defect"],
                "self_tensor_trace_min_Newell": newell_result["self_tensor_trace_min"],
                "self_tensor_trace_max_Newell": newell_result["self_tensor_trace_max"],
                "symmetric_operator_min_eigenvalue_Newell": newell_result["symmetric_operator_min_eigenvalue"],
                "symmetric_operator_max_eigenvalue_Newell": newell_result["symmetric_operator_max_eigenvalue"],
            },
            "independent_volume_averaged_recoil_solution": {
                "method": "MagTense analytical tile_type=8 receiver-volume tensor + MITHalbach scalar linear recoil law",
                "magnetization_parallel_A_per_m": average_magnetization.tolist(),
                "max_abs_magnetization_difference_vs_point_collocation_A_per_m": float(
                    np.max(np.abs(average_magnetization_delta))
                ),
                "rms_magnetization_difference_vs_point_collocation_A_per_m": float(
                    np.sqrt(np.mean(average_magnetization_delta**2))
                ),
                "iterations": average_iteration,
                "relative_constitutive_residual": average_final_residual,
                "relative_residual_history": average_iteration_history,
                "relaxation": average_relaxation,
                "tolerance": average_tolerance,
                "converged": average_converged,
                "interpretation": (
                    "INDEPENDENT_FINITE_VOLUME_REFERENCE: same material law, "
                    "but cell-volume-averaged analytical demagnetization field; "
                    "difference from MITHalbach measures collocation discretization effect."
                ),
            },
            "volume_average_minus_point_H_global_A_per_m": volume_average_minus_point_delta.tolist(),
            "rms_point_vs_volume_average_difference_A_per_m": point_vs_volume_average_rms,
            "rms_volume_averaged_reference_field_A_per_m": volume_average_reference_rms,
            "relative_rms_difference_to_volume_average": (
                _relative_field_rms(
                    point_vs_volume_average_rms,
                    volume_average_reference_rms,
                )
            ),
            "interpretation": (
                "DISCRETIZATION_SENSITIVITY: point-centred and receiver-volume-averaged "
                "fields are different observables; the difference quantifies the "
                "collocation-versus-finite-volume effect and is not a solver error."
            ),
        },
        "per_cell_comparison": [
            {
                "cell_index": index,
                "centre_global_m": centres[index].tolist(),
                "magnetization_global_A_per_m": magnetization[index].tolist(),
                "H_mithalbach_global_A_per_m": h_mithalbach_point[index].tolist(),
                "H_magtense_global_A_per_m": h_magtense[index].tolist(),
                "H_mithalbach_point_centre_global_A_per_m": h_mithalbach_point[index].tolist(),
                "H_magtense_point_centre_global_A_per_m": h_magtense[index].tolist(),
                "H_mithalbach_volume_average_global_A_per_m": h_mithalbach_volume_average[index].tolist(),
                "H_magtense_volume_average_prescribed_M_global_A_per_m": h_magtense_volume_average_prescribed_M[index].tolist(),
                "H_difference_global_A_per_m": delta[index].tolist(),
            }
            for index in range(len(centres))
        ],
        "fixed_external_observation_grid": {
            "definition": "six offset face planes; same physical coordinates for every subdivision of this prism",
            "point_count": int(len(observation_points)),
            "offset_fractions_of_maximum_prism_dimension": [0.02, 0.10, 0.25],
            "offset_shell_index": np.repeat(
                np.arange(3, dtype=int), len(observation_points) // 3
            ).tolist(),
            "offset_fraction_per_point": np.repeat(
                np.asarray([0.02, 0.10, 0.25], dtype=np.float64),
                len(observation_points) // 3,
            ).tolist(),
            "points_global_m": observation_points.tolist(),
            "mithalbach_H_global_A_per_m": h_mithalbach_external.tolist(),
            "magtense_H_global_A_per_m": h_magtense_external.tolist(),
            "difference_H_global_A_per_m": external_delta.tolist(),
            "rms_vector_difference_A_per_m": external_difference_rms,
            "rms_reference_field_A_per_m": external_reference_rms,
            "relative_rms_vector_difference": (
                _relative_field_rms(
                    external_difference_rms,
                    external_reference_rms,
                )
            ),
            "max_abs_component_difference_A_per_m": float(
                np.max(np.abs(external_delta))
            ),
        },
        "field_comparison": {
            "observable": "POINTWISE_CELL_CENTRE_DEMAGNETIZING_FIELD; POINT_TO_POINT",
            "rms_vector_difference_A_per_m": difference_rms,
            "rms_reference_field_A_per_m": reference_rms,
            "relative_rms_vector_difference": relative_rms,
            "max_abs_component_difference_A_per_m": float(np.max(np.abs(delta))),
            "rms_easy_axis_projection_difference_A_per_m": float(
                np.sqrt(np.mean((parallel_mithalbach - parallel_magtense) ** 2))
            ),
            "max_abs_easy_axis_projection_difference_A_per_m": float(
                np.max(np.abs(parallel_mithalbach - parallel_magtense))
            ),
        },
        "volume_average_field_comparison": {
            "observable": "RECEIVER_CELL_VOLUME_AVERAGED_DEMAGNETIZING_FIELD; SAME_PRESCRIBED_CELL_MAGNETIZATION",
            "mithalbach_H_global_A_per_m": h_mithalbach_volume_average.tolist(),
            "magtense_H_global_A_per_m": h_magtense_volume_average_prescribed_M.tolist(),
            "rms_vector_difference_A_per_m": float(np.sqrt(np.mean(np.sum(
                (h_mithalbach_volume_average - h_magtense_volume_average_prescribed_M) ** 2,
                axis=1,
            )))),
            "max_abs_component_difference_A_per_m": float(np.max(np.abs(
                h_mithalbach_volume_average - h_magtense_volume_average_prescribed_M
            ))),
        },
        "analytic_self_demagnetization_check": analytic_self_reference,
        "source_decomposition": source_decomposition,
        "iteration": {
            "iterations": result["iterations"],
            "max_constitutive_residual_A_per_m": result[
                "max_constitutive_residual_A_per_m"
            ],
        },
        "linear_system_diagnostic": result["linear_system_diagnostic"],
        "evidence_status": "INDEPENDENT_ANALYTICAL_KERNEL_DIAGNOSTIC",
        "limitations": [
            "source-equivalent MITHalbach result uses cell-centred surface-charge quadrature",
            "MagTense result uses its analytical prism demagnetization tensor",
            "one-cell self-field is checked against exact rectangular-prism centre factors; multi-cell comparison is at target cell centres, not a continuous-domain mesh-convergence proof",
            "linear reversible recoil only; no hysteresis or irreversible demagnetization",
            "N50 material values are a provisional selected fixture, not measured specimen data",
            "not FEM or experimental validation",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dimensions-mm", nargs=3, type=float, default=(10.0, 10.0, 10.0),
        metavar=("LX", "LY", "LZ"),
    )
    parser.add_argument(
        "--subdivisions", nargs=3, type=int, default=(2, 2, 2),
        metavar=("NX", "NY", "NZ"),
    )
    parser.add_argument("--quadrature-order", type=int, default=16)
    parser.add_argument(
        "--decompose-sources", action="store_true",
        help="Compare every source-cell contribution separately (O(N_cells^2)).",
    )
    parser.add_argument("--temperature-K", type=float, default=293.15)
    parser.add_argument(
        "--external-field-A-per-m", nargs=3, type=float, default=(0.0, 0.0, 0.0),
        metavar=("HX", "HY", "HZ"),
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    try:
        report = compare_case(
            tuple(value * 1e-3 for value in args.dimensions_mm),
            tuple(args.subdivisions),
            args.quadrature_order,
            args.temperature_K,
            tuple(args.external_field_A_per_m),
            decompose_sources=args.decompose_sources,
        )
    except Exception as exc:
        print(f"MagTense comparison failed: {exc}", file=sys.stderr)
        return 2

    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.output.exists():
            print(f"Refusing to overwrite existing evidence: {args.output}", file=sys.stderr)
            return 2
        args.output.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
