"""Compare two MagTense validation artifacts on their shared external grid.

The comparison is diagnostic only. It deliberately does not declare a
universal mesh- or quadrature-convergence pass threshold.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np


def _load(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read validation artifact {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"validation artifact must contain a JSON object: {path}")
    return value


def _finite_array(value, shape_tail, label):
    array = np.asarray(value, dtype=np.float64)
    if array.ndim != len(shape_tail) + 1 or array.shape[1:] != shape_tail:
        raise ValueError(f"{label} must have shape (N, {', '.join(map(str, shape_tail))})")
    if len(array) == 0 or not np.all(np.isfinite(array)):
        raise ValueError(f"{label} must be non-empty and finite")
    return array


def _field_metrics(left, reference):
    delta = left - reference
    rms = float(np.sqrt(np.mean(np.sum(delta * delta, axis=1))))
    reference_rms = float(np.sqrt(np.mean(np.sum(reference * reference, axis=1))))
    return {
        "rms_vector_difference_A_per_m": rms,
        "reference_rms_vector_field_A_per_m": reference_rms,
        "relative_rms_difference": rms / reference_rms if reference_rms > 0.0 else None,
        "max_abs_component_difference_A_per_m": float(np.max(np.abs(delta))),
    }



def _cell_data(artifact: dict, label: str):
    case = artifact.get("case", {})
    dimensions = np.asarray(case.get("dimensions_m"), dtype=np.float64)
    centre = np.asarray(case.get("center_global_m"), dtype=np.float64)
    subdivisions_raw = case.get("subdivisions")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError(f"{label} case dimensions_m must be three positive finite lengths")
    if centre.shape != (3,) or not np.all(np.isfinite(centre)):
        raise ValueError(f"{label} case center_global_m must be a finite 3-vector")
    if (
        not isinstance(subdivisions_raw, list)
        or len(subdivisions_raw) != 3
        or any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in subdivisions_raw)
    ):
        raise ValueError(f"{label} case subdivisions must be three positive integers")
    subdivisions = np.asarray(subdivisions_raw, dtype=int)
    entries = artifact.get("per_cell_comparison")
    if not isinstance(entries, list) or len(entries) != int(np.prod(subdivisions)):
        raise ValueError(f"{label} per_cell_comparison count does not match subdivisions")
    centres = _finite_array(
        [entry.get("centre_global_m") for entry in entries], (3,), f"{label} cell centres"
    )
    magnetization = _finite_array(
        [entry.get("magnetization_global_A_per_m") for entry in entries],
        (3,), f"{label} cell magnetization",
    )
    cell_size = dimensions / subdivisions
    half = dimensions / 2.0
    fractional = (centres - centre[None, :] + half[None, :]) / cell_size[None, :]
    indices = np.floor(fractional + 1e-10).astype(int)
    if np.any(indices < 0) or np.any(indices >= subdivisions[None, :]):
        raise ValueError(f"{label} cell centres fall outside declared physical prism")
    expected_centres = centre[None, :] - half[None, :] + (indices + 0.5) * cell_size[None, :]
    if not np.allclose(centres, expected_centres, rtol=0.0, atol=1e-12):
        raise ValueError(f"{label} cell centres do not match declared regular grid")
    linear = np.ravel_multi_index(indices.T, tuple(subdivisions))
    if len(np.unique(linear)) != len(linear):
        raise ValueError(f"{label} contains duplicate cell-grid locations")
    if len(linear) != int(np.prod(subdivisions)):
        raise ValueError(f"{label} cell grid is incomplete")
    return dimensions, subdivisions, centres, magnetization, indices


def _magnetization_metrics(left, reference):
    delta = left - reference
    rms = float(np.sqrt(np.mean(np.sum(delta * delta, axis=1))))
    reference_rms = float(np.sqrt(np.mean(np.sum(reference * reference, axis=1))))
    return {
        "rms_vector_difference_A_per_m": rms,
        "reference_rms_vector_magnetization_A_per_m": reference_rms,
        "relative_rms_difference": rms / reference_rms if reference_rms > 0.0 else None,
        "max_abs_component_difference_A_per_m": float(np.max(np.abs(delta))),
        "volume_weighted_mean_left_A_per_m": np.mean(left, axis=0).tolist(),
        "volume_weighted_mean_reference_A_per_m": np.mean(reference, axis=0).tolist(),
        "volume_weighted_rms_left_A_per_m": float(np.sqrt(np.mean(np.sum(left * left, axis=1)))),
        "volume_weighted_rms_reference_A_per_m": float(np.sqrt(np.mean(np.sum(reference * reference, axis=1)))),
        "minimum_magnitude_left_A_per_m": float(np.min(np.linalg.norm(left, axis=1))),
        "maximum_magnitude_left_A_per_m": float(np.max(np.linalg.norm(left, axis=1))),
        "minimum_magnitude_reference_A_per_m": float(np.min(np.linalg.norm(reference, axis=1))),
        "maximum_magnitude_reference_A_per_m": float(np.max(np.linalg.norm(reference, axis=1))),
    }


def _mesh_magnetization_comparison(left: dict, right: dict) -> dict:
    left_dims, left_n, left_centres, left_m, left_indices = _cell_data(left, "coarse")
    right_dims, right_n, right_centres, right_m, right_indices = _cell_data(right, "fine")
    if not np.array_equal(left_dims, right_dims):
        raise ValueError("mesh artifacts must describe identical physical dimensions")
    if np.any(right_n <= left_n) or np.any(right_n % left_n != 0):
        raise ValueError("fine subdivisions must be integer multiples of coarse subdivisions")
    ratios = right_n // left_n
    expected_children = int(np.prod(ratios))
    fine_to_coarse = right_indices // ratios[None, :]
    coarse_linear = np.ravel_multi_index(left_indices.T, tuple(left_n))
    fine_linear = np.ravel_multi_index(fine_to_coarse.T, tuple(left_n))
    aggregated = np.zeros_like(left_m)
    counts = np.zeros(len(left_m), dtype=int)
    for fine_index, coarse_index in enumerate(fine_linear):
        aggregated[coarse_index] += right_m[fine_index]
        counts[coarse_index] += 1
    if np.any(counts != expected_children):
        raise ValueError("fine cells do not form a complete nested child set for every coarse cell")
    aggregated /= counts[:, None]
    # Reorder coarse magnetization by canonical grid index, not JSON row order.
    coarse_ordered = np.empty_like(left_m)
    coarse_ordered[coarse_linear] = left_m
    child_deviation = right_m - aggregated[fine_linear]
    child_deviation_magnitude = np.linalg.norm(child_deviation, axis=1)
    child_spread = {
        "rms_vector_deviation_from_parent_average_A_per_m": float(
            np.sqrt(np.mean(np.sum(child_deviation**2, axis=1)))
        ),
        "max_vector_deviation_from_parent_average_A_per_m": float(
            np.max(child_deviation_magnitude)
        ),
        "max_abs_component_deviation_from_parent_average_A_per_m": float(
            np.max(np.abs(child_deviation))
        ),
        "interpretation": (
            "Within-parent fine-cell heterogeneity around the fine children "
            "volume average; this is separate from coarse-versus-fine average error."
        ),
    }
    return {
        "coarse_subdivisions": left_n.tolist(),
        "fine_subdivisions": right_n.tolist(),
        "refinement_ratio_per_axis": ratios.tolist(),
        "fine_children_per_coarse_cell": expected_children,
        "comparison": _magnetization_metrics(coarse_ordered, aggregated),
        "fine_child_spread_within_coarse_cells": child_spread,
        "interpretation": "Each coarse-cell vector is compared with the volume average of its nested fine children.",
    }


def _same_mesh_magnetization_comparison(left: dict, right: dict) -> dict:
    left_dims, left_n, left_centres, left_m, left_indices = _cell_data(left, "left")
    right_dims, right_n, right_centres, right_m, right_indices = _cell_data(right, "right")
    if not np.array_equal(left_dims, right_dims) or not np.array_equal(left_n, right_n):
        raise ValueError("same-mesh comparison requires identical dimensions and subdivisions")
    left_linear = np.ravel_multi_index(left_indices.T, tuple(left_n))
    right_linear = np.ravel_multi_index(right_indices.T, tuple(right_n))
    left_ordered = np.empty_like(left_m)
    right_ordered = np.empty_like(right_m)
    left_ordered[left_linear] = left_m
    right_ordered[right_linear] = right_m
    return _magnetization_metrics(left_ordered, right_ordered)


def _validate_shell_labels(grid: dict, points, centre, dimensions, label: str):
    point_count = len(points)
    raw_indices = grid.get("offset_shell_index")
    raw_fractions = grid.get("offset_fraction_per_point")
    indices = np.asarray(raw_indices)
    fractions = np.asarray(raw_fractions, dtype=np.float64)
    if (
        indices.shape != (point_count,)
        or not np.issubdtype(indices.dtype, np.integer)
        or np.any(indices < 0)
    ):
        raise ValueError(f"{label} offset_shell_index must contain one non-negative integer per point")
    if fractions.shape != (point_count,) or not np.all(np.isfinite(fractions)) or np.any(fractions <= 0.0):
        raise ValueError(f"{label} offset_fraction_per_point must contain one positive finite value per point")
    unique_indices = np.unique(indices)
    if not np.array_equal(unique_indices, np.arange(len(unique_indices))):
        raise ValueError(f"{label} offset shell indices must be contiguous from zero")
    shell_fractions = []
    shell_counts = []
    for shell_index in unique_indices:
        mask = indices == shell_index
        values = np.unique(fractions[mask])
        if len(values) != 1:
            raise ValueError(f"{label} each offset shell must have exactly one offset fraction")
        shell_fractions.append(float(values[0]))
        shell_counts.append(int(np.count_nonzero(mask)))
    if len(np.unique(shell_fractions)) != len(shell_fractions):
        raise ValueError(f"{label} offset fractions must be unique between shells")
    if len(set(shell_counts)) != 1:
        raise ValueError(f"{label} each offset shell must contain the same number of points")
    relative = points - centre[None, :]
    half = dimensions / 2.0
    max_dimension = float(np.max(dimensions))
    for shell_index, fraction in enumerate(shell_fractions):
        mask = indices == shell_index
        shell_points = relative[mask]
        outside_axes = np.abs(shell_points) > half[None, :] + 1e-12
        if np.any(np.sum(outside_axes, axis=1) != 1):
            raise ValueError(f"{label} each observation point must lie beyond exactly one prism face")
        # The outside coordinate identifies the unique face-normal axis.
        normal_axis = np.argmax(outside_axes, axis=1)
        normal_distance = (
            np.abs(shell_points[np.arange(len(shell_points)), normal_axis])
            - half[normal_axis]
        )
        expected_distance = fraction * max_dimension
        if not np.allclose(normal_distance, expected_distance, rtol=0.0, atol=1e-12):
            raise ValueError(f"{label} observation coordinates do not match their declared offset fraction")
        for axis in range(3):
            for sign in (-1.0, 1.0):
                face_count = int(np.count_nonzero(
                    outside_axes[:, axis]
                    & (np.sign(shell_points[:, axis]) == sign)
                ))
                if face_count != shell_counts[shell_index] // 6:
                    raise ValueError(f"{label} offset shell does not have balanced sampling on all six faces")
                face_mask = outside_axes[:, axis] & (np.sign(shell_points[:, axis]) == sign)
                face_points = shell_points[face_mask]
                tangential_axes = [index for index in range(3) if index != axis]
                first_values = np.unique(face_points[:, tangential_axes[0]])
                second_values = np.unique(face_points[:, tangential_axes[1]])
                if len(first_values) != len(second_values):
                    raise ValueError(
                        f"{label} face sampling must form a complete uniform "
                        "Cartesian sampling grid"
                    )
                samples_per_axis = len(first_values)
                expected_first = np.linspace(-half[tangential_axes[0]], half[tangential_axes[0]], samples_per_axis)
                expected_second = np.linspace(-half[tangential_axes[1]], half[tangential_axes[1]], samples_per_axis)
                if (
                    not np.allclose(first_values, expected_first, rtol=0.0, atol=1e-12)
                    or not np.allclose(second_values, expected_second, rtol=0.0, atol=1e-12)
                    or len(np.unique(face_points[:, tangential_axes], axis=0)) != samples_per_axis**2
                ):
                    raise ValueError(f"{label} face points do not form a complete uniform Cartesian sampling grid")
    return indices.astype(int), fractions, shell_fractions, shell_counts


def _field_metrics_by_shell(left, right, shell_indices, shell_fractions):
    result = {}
    for shell_index, fraction in enumerate(shell_fractions):
        mask = shell_indices == shell_index
        result[str(shell_index)] = {
            "offset_fraction_of_maximum_dimension": fraction,
            "point_count": int(np.count_nonzero(mask)),
            **_field_metrics(left[mask], right[mask]),
        }
    return result

def _kernel_diagnostics(artifact: dict, label: str) -> dict:
    if artifact.get("artifact_schema_version") != 3:
        raise ValueError(f"{label} must use validation artifact schema version 3")
    receiving = artifact.get("receiving_cell_average_comparison")
    if not isinstance(receiving, dict):
        raise ValueError(f"{label} missing receiving_cell_average_comparison")
    tensor = receiving.get("Newell_vs_MagTense_volume_tensor")
    energy = receiving.get("energy_crosscheck")
    if not isinstance(tensor, dict) or not isinstance(energy, dict):
        raise ValueError(f"{label} missing analytical tensor or energy cross-check")
    tensor_keys = (
        "max_abs_block_component_difference",
        "rms_block_frobenius_difference",
        "rms_MagTense_block_frobenius_norm",
        "relative_rms_block_difference",
    )
    energy_keys = (
        "Newell_demagnetizing_energy_J",
        "MagTense_demagnetizing_energy_J",
        "absolute_difference_J",
        "relative_difference",
    )
    values = {}
    for key in tensor_keys:
        value = tensor.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value) or value < 0:
            raise ValueError(f"{label} tensor diagnostic {key} must be finite and non-negative")
        values[key] = float(value)
    for key in energy_keys:
        value = energy.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value) or value < 0:
            raise ValueError(f"{label} energy diagnostic {key} must be finite and non-negative")
        values[key] = float(value)
    expected_tensor_relative = (
        values["rms_block_frobenius_difference"]
        / values["rms_MagTense_block_frobenius_norm"]
        if values["rms_MagTense_block_frobenius_norm"] > 0.0 else None
    )
    if expected_tensor_relative is None or not np.isclose(
        values["relative_rms_block_difference"],
        expected_tensor_relative, rtol=1e-10, atol=1e-14,
    ):
        raise ValueError(f"{label} tensor relative RMS diagnostic is inconsistent")
    expected_energy_absolute = abs(
        values["Newell_demagnetizing_energy_J"]
        - values["MagTense_demagnetizing_energy_J"]
    )
    if not np.isclose(
        values["absolute_difference_J"], expected_energy_absolute,
        rtol=1e-10, atol=1e-18,
    ):
        raise ValueError(f"{label} energy absolute difference is inconsistent")
    expected_energy_relative = (
        expected_energy_absolute / values["MagTense_demagnetizing_energy_J"]
        if values["MagTense_demagnetizing_energy_J"] > 0.0 else None
    )
    if expected_energy_relative is None or not np.isclose(
        values["relative_difference"], expected_energy_relative,
        rtol=1e-10, atol=1e-14,
    ):
        raise ValueError(f"{label} energy relative difference is inconsistent")
    return {
        "Newell_vs_MagTense_volume_tensor": {
            key: values[key] for key in tensor_keys
        },
        "energy_crosscheck": {
            key: values[key] for key in energy_keys
        },
    }


def _per_cell_field_comparison(left: dict, right: dict) -> dict:
    left_dims, left_n, _, _, left_indices = _cell_data(left, "left")
    right_dims, right_n, _, _, right_indices = _cell_data(right, "right")
    if not np.array_equal(left_dims, right_dims) or not np.array_equal(left_n, right_n):
        raise ValueError("per-cell field comparison requires identical physical meshes")
    left_linear = np.ravel_multi_index(left_indices.T, tuple(left_n))
    right_linear = np.ravel_multi_index(right_indices.T, tuple(right_n))
    fields = (
        "H_mithalbach_point_centre_global_A_per_m",
        "H_magtense_point_centre_global_A_per_m",
        "H_mithalbach_volume_average_global_A_per_m",
        "H_magtense_volume_average_prescribed_M_global_A_per_m",
    )
    result = {}
    for key in fields:
        left_values = _finite_array(
            [entry.get(key) for entry in left.get("per_cell_comparison", [])],
            (3,), f"left per-cell {key}",
        )
        right_values = _finite_array(
            [entry.get(key) for entry in right.get("per_cell_comparison", [])],
            (3,), f"right per-cell {key}",
        )
        if len(left_values) != len(left_linear) or len(right_values) != len(right_linear):
            raise ValueError(f"per-cell {key} row count does not match cell grid")
        left_ordered = np.empty_like(left_values)
        right_ordered = np.empty_like(right_values)
        left_ordered[left_linear] = left_values
        right_ordered[right_linear] = right_values
        result[key] = _field_metrics(left_ordered, right_ordered)
    return result


def compare_artifacts(left: dict, right: dict, mode: str) -> dict:
    if mode not in {"mesh", "quadrature"}:
        raise ValueError("mode must be 'mesh' or 'quadrature'")
    left_case = left.get("case")
    right_case = right.get("case")
    left_kernel = _kernel_diagnostics(left, "left artifact")
    right_kernel = _kernel_diagnostics(right, "right artifact")
    if not isinstance(left_case, dict) or not isinstance(right_case, dict):
        raise ValueError("both artifacts must contain a case object")

    for key in ("center_global_m", "dimensions_m", "temperature_K", "external_field_A_per_m"):
        if left_case.get(key) != right_case.get(key):
            raise ValueError(f"artifacts differ in required common case field: {key}")
    if left.get("material_fixture") != right.get("material_fixture"):
        raise ValueError("artifacts use different material fixtures")

    if mode == "mesh":
        if left_case.get("quadrature_order") != right_case.get("quadrature_order"):
            raise ValueError("mesh comparison requires identical quadrature order")
        if left_case.get("subdivisions") == right_case.get("subdivisions"):
            raise ValueError("mesh comparison requires different subdivisions")
    else:
        if left_case.get("subdivisions") != right_case.get("subdivisions"):
            raise ValueError("quadrature comparison requires identical subdivisions")
        if left_case.get("quadrature_order") == right_case.get("quadrature_order"):
            raise ValueError("quadrature comparison requires different quadrature orders")

    left_grid = left.get("fixed_external_observation_grid")
    right_grid = right.get("fixed_external_observation_grid")
    if not isinstance(left_grid, dict) or not isinstance(right_grid, dict):
        raise ValueError("both artifacts must contain fixed external observation grids")
    left_points = _finite_array(left_grid.get("points_global_m"), (3,), "left observation points")
    right_points = _finite_array(right_grid.get("points_global_m"), (3,), "right observation points")
    if left_points.shape != right_points.shape or not np.array_equal(left_points, right_points):
        raise ValueError("artifacts do not use exactly the same physical observation coordinates")
    expected_point_count = len(left_points)
    for label, grid in (("left", left_grid), ("right", right_grid)):
        declared_count = grid.get("point_count")
        if declared_count != expected_point_count:
            raise ValueError(
                f"{label} observation-grid point_count does not match stored coordinates"
            )
    dimensions = np.asarray(left_case["dimensions_m"], dtype=np.float64)
    centre = np.asarray(left_case["center_global_m"], dtype=np.float64)
    outside_full_prism = np.any(
        np.abs(left_points - centre[None, :]) > (dimensions / 2.0)[None, :] + 1e-12,
        axis=1,
    )
    if not np.all(outside_full_prism):
        raise ValueError("observation grid contains points inside or on the full prism")
    left_shells = _validate_shell_labels(
        left_grid, left_points, centre, dimensions, "left"
    )
    right_shells = _validate_shell_labels(
        right_grid, right_points, centre, dimensions, "right"
    )
    if (
        not np.array_equal(left_shells[0], right_shells[0])
        or not np.array_equal(left_shells[1], right_shells[1])
    ):
        raise ValueError("artifacts use different observation offset-shell assignments")

    comparisons = {}
    for key, label in (
        ("mithalbach_H_global_A_per_m", "MITHalbach external field"),
        ("magtense_H_global_A_per_m", "MagTense external field"),
    ):
        left_field = _finite_array(left_grid.get(key), (3,), f"left {label}")
        right_field = _finite_array(right_grid.get(key), (3,), f"right {label}")
        if left_field.shape != left_points.shape or right_field.shape != right_points.shape:
            raise ValueError(f"{label} row count does not match observation coordinates")
        comparisons[key] = _field_metrics(left_field, right_field)

    left_mith = _finite_array(
        left_grid.get("mithalbach_H_global_A_per_m"), (3,), "left MITHalbach field"
    )
    left_mag = _finite_array(
        left_grid.get("magtense_H_global_A_per_m"), (3,), "left MagTense field"
    )
    right_mith = _finite_array(
        right_grid.get("mithalbach_H_global_A_per_m"), (3,), "right MITHalbach field"
    )
    right_mag = _finite_array(
        right_grid.get("magtense_H_global_A_per_m"), (3,), "right MagTense field"
    )
    for artifact, grid, mith, mag in (
        ("left", left_grid, left_mith, left_mag),
        ("right", right_grid, right_mith, right_mag),
    ):
        stored_difference = _finite_array(
            grid.get("difference_H_global_A_per_m"), (3,),
            f"{artifact} stored cross-kernel difference",
        )
        if stored_difference.shape != left_points.shape or not np.allclose(
            stored_difference, mith - mag, rtol=1e-12, atol=1e-12
        ):
            raise ValueError(
                f"{artifact} stored cross-kernel difference does not match field arrays"
            )

    if mode == "mesh":
        magnetization_comparison = _mesh_magnetization_comparison(left, right)
        per_cell_fields = None
    else:
        magnetization_comparison = _same_mesh_magnetization_comparison(left, right)
        # The external observation grid alone cannot expose near-neighbour
        # cell-centre quadrature error. Compare all four stored per-cell fields.
        # The volume-average fields should be invariant to point quadrature.
        per_cell_fields = _per_cell_field_comparison(left, right)

    return {
        "comparison_mode": mode,
        "evidence_status": "DIAGNOSTIC_ONLY_NO_AUTOMATIC_PASS",
        "left_case": left_case,
        "right_case": right_case,
        "observation_grid": {
            "point_count": int(len(left_points)),
            "coordinates_identical": True,
        },
        "field_change_between_artifacts": comparisons,
        "field_change_by_offset_shell": {
            key: _field_metrics_by_shell(
                _finite_array(left_grid[key], (3,), f"left {key}"),
                _finite_array(right_grid[key], (3,), f"right {key}"),
                left_shells[0],
                left_shells[2],
            )
            for key in (
                "mithalbach_H_global_A_per_m",
                "magtense_H_global_A_per_m",
            )
        },
        "kernel_agreement_by_offset_shell": {
            "left": _field_metrics_by_shell(left_mith, left_mag, left_shells[0], left_shells[2]),
            "right": _field_metrics_by_shell(right_mith, right_mag, left_shells[0], left_shells[2]),
        },
        "cell_magnetization_comparison": magnetization_comparison,
        "per_cell_field_change_between_artifacts": per_cell_fields,
        "analytical_kernel_and_energy_agreement": {
            "left": left_kernel,
            "right": right_kernel,
        },
        "kernel_agreement_within_each_artifact": {
            "left": _field_metrics(left_mith, left_mag),
            "right": _field_metrics(right_mith, right_mag),
        },
        "interpretation": (
            "Metrics quantify changes and cross-kernel disagreement only. "
            "Acceptance tolerances must be pre-registered from the application "
            "error budget; this tool does not infer convergence from a small mean."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("mesh", "quadrature"), required=True)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = compare_artifacts(_load(args.left), _load(args.right), args.mode)
        encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            if args.output.exists():
                raise ValueError(f"refusing to overwrite existing report: {args.output}")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded, encoding="utf-8")
        else:
            print(encoded, end="")
    except Exception as exc:
        print(f"artifact comparison failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
