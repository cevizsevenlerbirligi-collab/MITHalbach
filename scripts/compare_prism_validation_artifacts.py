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


def compare_artifacts(left: dict, right: dict, mode: str) -> dict:
    if mode not in {"mesh", "quadrature"}:
        raise ValueError("mode must be 'mesh' or 'quadrature'")
    left_case = left.get("case")
    right_case = right.get("case")
    if not isinstance(left_case, dict) or not isinstance(right_case, dict):
        raise ValueError("both artifacts must contain a case object")

    for key in ("dimensions_m", "temperature_K", "external_field_A_per_m"):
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
        encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\\n"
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
