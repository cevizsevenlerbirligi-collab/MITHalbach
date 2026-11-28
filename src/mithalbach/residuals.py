"""Per-measurement residual analysis for frozen field predictions.

Residual convention throughout this module is measured minus predicted.
This module diagnoses numerical discrepancies; it does not identify their
physical cause automatically.
"""
from __future__ import annotations

import numpy as np

from .metrics import calculate


def analyze(measurement_ids, points_m, measured_B_T, predicted_B_T,
            center_m=None, sigma_B_T=None, distance_bin_edges_m=None,
            angle_floor_T=0.0, spatial_bin_edges_m=None) -> dict:
    """Return auditable per-row residuals and optional distance-bin summaries.

    Distance bins are explicitly supplied by the caller. The first and last
    edges are inclusive; interior bins are left-closed/right-open.
    """
    raw_ids = list(measurement_ids)
    if any(value is None for value in raw_ids):
        raise ValueError("measurement_ids cannot contain null values")
    ids = [str(value).strip() for value in raw_ids]
    if not ids or any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("measurement_ids must be non-empty, unique identifiers")

    points = np.asarray(points_m, dtype=float)
    measured = np.asarray(measured_B_T, dtype=float)
    predicted = np.asarray(predicted_B_T, dtype=float)
    n = len(ids)
    if points.shape != (n, 3) or not np.all(np.isfinite(points)):
        raise ValueError("points_m must be finite with shape (N, 3)")
    if measured.shape != (n, 3) or predicted.shape != (n, 3):
        raise ValueError("measured_B_T and predicted_B_T must both have shape (N, 3)")
    if not np.all(np.isfinite(measured)) or not np.all(np.isfinite(predicted)):
        raise ValueError("Measured and predicted fields must be finite")
    if not np.isfinite(angle_floor_T) or angle_floor_T < 0:
        raise ValueError("angle_floor_T must be finite and non-negative")

    sigma = None
    if sigma_B_T is not None:
        sigma = np.asarray(sigma_B_T, dtype=float)
        if sigma.shape != (n, 3) or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
            raise ValueError("sigma_B_T must be positive, finite and have shape (N, 3)")

    center = None
    distances = None
    if center_m is not None:
        center = np.asarray(center_m, dtype=float)
        if center.shape != (3,) or not np.all(np.isfinite(center)):
            raise ValueError("center_m must be a finite 3-vector")
        distances = np.linalg.norm(points - center[None, :], axis=1)

    edges = None
    if distance_bin_edges_m is not None:
        if distances is None:
            raise ValueError("center_m is required when distance bins are requested")
        edges = np.asarray(distance_bin_edges_m, dtype=float)
        if (edges.ndim != 1 or len(edges) < 2 or not np.all(np.isfinite(edges))
                or np.any(edges < 0) or np.any(np.diff(edges) <= 0)):
            raise ValueError("distance_bin_edges_m must be finite, non-negative and strictly increasing")


    spatial_edges = None
    if spatial_bin_edges_m is not None:
        if not isinstance(spatial_bin_edges_m, (list, tuple)) or len(spatial_bin_edges_m) != 3:
            raise ValueError("spatial_bin_edges_m must contain x, y and z edge arrays")
        spatial_edges = [np.asarray(axis, dtype=float) for axis in spatial_bin_edges_m]
        for axis_name, axis_edges in zip(("x", "y", "z"), spatial_edges):
            if (axis_edges.ndim != 1 or len(axis_edges) < 2
                    or not np.all(np.isfinite(axis_edges))
                    or np.any(np.diff(axis_edges) <= 0)):
                raise ValueError(f"Spatial {axis_name} edges must be finite and strictly increasing")

    residual = measured - predicted
    residual_norm = np.linalg.norm(residual, axis=1)
    summary = calculate(
        measured, predicted, sigma_B_T=sigma, angle_floor_T=angle_floor_T
    )
    records = []
    for i, measurement_id in enumerate(ids):
        record = {
            "measurement_id": measurement_id,
            "residual_measured_minus_predicted_T": residual[i].tolist(),
            "residual_norm_T": float(residual_norm[i]),
        }
        if distances is not None:
            record["distance_from_center_m"] = float(distances[i])
        if sigma is not None:
            record["standardized_residual"] = (residual[i] / sigma[i]).tolist()
        records.append(record)

    distance_analysis = None
    if edges is not None:
        bins = []
        in_range = (distances >= edges[0]) & (distances <= edges[-1])
        for index, (lower, upper) in enumerate(zip(edges[:-1], edges[1:])):
            if index == len(edges) - 2:
                mask = in_range & (distances >= lower) & (distances <= upper)
            else:
                mask = in_range & (distances >= lower) & (distances < upper)
            count = int(np.count_nonzero(mask))
            item = {
                "lower_edge_m": float(lower),
                "upper_edge_m": float(upper),
                "interval": "closed" if index == len(edges) - 2 else "left_closed_right_open",
                "n_points": count,
            }
            if count:
                selected = residual[mask]
                item.update({
                    "vector_rmse_T": float(np.sqrt(np.mean(np.sum(selected ** 2, axis=1)))),
                    "mean_residual_norm_T": float(np.mean(residual_norm[mask])),
                    "mean_component_residual_measured_minus_predicted_T":
                        np.mean(selected, axis=0).tolist(),
                })
                if sigma is not None:
                    z = selected / sigma[mask]
                    item["component_coverage_1sigma"] = float(np.mean(np.abs(z) <= 1.0))
                    item["component_coverage_2sigma"] = float(np.mean(np.abs(z) <= 2.0))
            bins.append(item)
        distance_analysis = {
            "center_m": center.tolist(),
            "bin_edges_m": edges.tolist(),
            "n_points_in_bins": int(np.count_nonzero(in_range)),
            "n_points_outside_bins": int(n - np.count_nonzero(in_range)),
            "bins": bins,
            "warning": "Distance association is descriptive; it does not establish the cause of residual trends.",
        }


    spatial_analysis = None
    if spatial_edges is not None:
        bins = {}
        inside = np.ones(n, dtype=bool)
        indices = []
        for axis_index, axis_edges in enumerate(spatial_edges):
            coordinate = points[:, axis_index]
            axis_inside = (coordinate >= axis_edges[0]) & (coordinate <= axis_edges[-1])
            inside &= axis_inside
            axis_index_values = np.searchsorted(axis_edges, coordinate, side="right") - 1
            axis_index_values[coordinate == axis_edges[-1]] = len(axis_edges) - 2
            indices.append(axis_index_values)
        for row_index in np.flatnonzero(inside):
            key = tuple(int(axis[row_index]) for axis in indices)
            bins.setdefault(key, []).append(int(row_index))
        cells = []
        for key in sorted(bins):
            selected_indices = np.asarray(bins[key], dtype=int)
            selected_residuals = residual[selected_indices]
            bounds = {
                axis_name: [
                    float(spatial_edges[axis_index][key[axis_index]]),
                    float(spatial_edges[axis_index][key[axis_index] + 1]),
                ]
                for axis_index, axis_name in enumerate(("x", "y", "z"))
            }
            cell = {
                "bin_index_xyz": list(key),
                "bounds_m": bounds,
                "n_points": int(len(selected_indices)),
                "measurement_ids": [ids[index] for index in selected_indices],
                "mean_residual_measured_minus_predicted_T":
                    np.mean(selected_residuals, axis=0).tolist(),
                "mean_residual_norm_T":
                    float(np.mean(residual_norm[selected_indices])),
                "vector_rmse_T": float(np.sqrt(np.mean(
                    np.sum(selected_residuals ** 2, axis=1)
                ))),
            }
            cells.append(cell)
        spatial_analysis = {
            "bin_edges_m": [axis.tolist() for axis in spatial_edges],
            "grid_shape": [len(axis) - 1 for axis in spatial_edges],
            "n_points_in_grid": int(np.count_nonzero(inside)),
            "n_points_outside_grid": int(n - np.count_nonzero(inside)),
            "occupied_cells": cells,
            "warning": "Cells preserve sample coordinates and IDs; empty cells are omitted and no interpolation is performed.",
        }

    return {
        "schema_version": 1,
        "evidence_status": "RESIDUAL_DIAGNOSTICS",
        "residual_sign_convention": "measured_B_T - predicted_B_T",
        "n_points": n,
        "summary_metrics": summary,
        "records": records,
        "distance_analysis": distance_analysis,
        "spatial_analysis": spatial_analysis,
        "interpretation_warning": (
            "Residual patterns can indicate model mismatch, coordinate error, "
            "background-field effects, sensor effects or other causes. This "
            "report does not distinguish those causes by itself."
        ),
    }
