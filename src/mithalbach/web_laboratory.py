"""Bounded public calculation contracts backed by the canonical field engine."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import re
from typing import Any, BinaryIO

import numpy as np

from .halbach import evaluate_regions, generate_ring
from .multimagnet import field as multi_magnet_field, validate_system
from .optimization import optimize_angles

API_VERSION = "v1"
MAX_REQUEST_BYTES = 32_768
MAX_RESPONSE_BYTES = 256 * 1024
MAX_FIELD_MAGNETS = 12
MAX_FIELD_AXIS_POINTS = 25
MAX_HALBACH_MAGNETS = 6
MAX_OPTIMIZATION_SWEEPS = 1
FIELD_PATH = "/api/v1/field"
HALBACH_PATH = "/api/v1/halbach"
MODEL_ID = "uniformly_magnetized_rectangular_prism_exterior"

_REGIONS_PATH = Path.cwd() / "config" / "regions.example.json"
_SEARCH_RESOLUTION = (2, 8, 2)


class RequestBodyError(ValueError):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _header_values(headers: Any, name: str) -> list[str]:
    get_all = getattr(headers, "get_all", None)
    if get_all is not None:
        return get_all(name, [])
    value = headers.get(name)
    return [] if value is None else [value]


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON number is not allowed: {value}")


def read_json_request(stream: BinaryIO, headers: Any) -> Any:
    """Read one small, unambiguous JSON request; the caller closes the connection."""
    content_lengths = _header_values(headers, "Content-Length")
    transfer_encodings = _header_values(headers, "Transfer-Encoding")
    if len(content_lengths) > 1 or transfer_encodings:
        raise RequestBodyError(400, "Ambiguous request framing")
    if not content_lengths:
        raise RequestBodyError(411, "Content-Length is required")
    raw_length = content_lengths[0].strip()
    if not raw_length or not raw_length.isascii() or not raw_length.isdigit():
        raise RequestBodyError(400, "Invalid Content-Length")
    normalized_length = raw_length.lstrip("0") or "0"
    if len(normalized_length) > len(str(MAX_REQUEST_BYTES)):
        raise RequestBodyError(413, "Request body exceeds the size limit")
    length = int(normalized_length)
    if length == 0:
        raise RequestBodyError(400, "A JSON request body is required")
    if length > MAX_REQUEST_BYTES:
        raise RequestBodyError(413, "Request body exceeds the size limit")
    body = stream.read(length)
    if len(body) != length:
        raise RequestBodyError(400, "Request body length does not match Content-Length")
    try:
        return json.loads(
            body.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise RequestBodyError(400, str(exc)) from exc


def encode_json_response(payload: dict[str, Any]) -> bytes:
    try:
        body = json.dumps(
            payload, allow_nan=False, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Calculation produced an invalid JSON result") from exc
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("Calculation result exceeds the response size limit")
    return body


def _object(value: Any, name: str, expected: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    unknown = set(value) - expected
    missing = expected - set(value)
    if unknown:
        raise ValueError(f"{name} contains unsupported fields: {', '.join(sorted(unknown))}")
    if missing:
        raise ValueError(f"{name} is missing fields: {', '.join(sorted(missing))}")
    return value


def _number(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{name} must be finite and between {low:g} and {high:g}")
    return result


def _integer(value: Any, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer between {low} and {high}")
    return value


def _vector(
    value: Any, name: str, low: float, high: float, length: int = 3
) -> list[float]:
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{name} must contain exactly {length} numbers")
    return [_number(item, f"{name}[{index}]", low, high) for index, item in enumerate(value)]


def _fingerprint(value: dict[str, Any]) -> str:
    canonical = json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _version_metadata() -> dict[str, str]:
    return {
        "engine_version": importlib.metadata.version("mithalbach-analysis-engine"),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
    }


def validate_field_request(payload: Any) -> dict[str, Any]:
    request = _object(payload, "request", {"schema_version", "magnets", "grid"})
    if request["schema_version"] != "1":
        raise ValueError("schema_version must be '1'")
    raw_magnets = request["magnets"]
    if not isinstance(raw_magnets, list) or not 1 <= len(raw_magnets) <= MAX_FIELD_MAGNETS:
        raise ValueError(f"magnets must contain between 1 and {MAX_FIELD_MAGNETS} items")
    magnets = []
    seen_ids = set()
    magnet_fields = {
        "magnet_id", "center_m", "dimensions_m",
        "geometry_angle_rad", "magnetization_magnitude_Am",
        "magnetization_angle_rad",
    }
    for index, raw_magnet in enumerate(raw_magnets):
        item = _object(raw_magnet, f"magnets[{index}]", magnet_fields)
        magnet_id = item["magnet_id"]
        if not isinstance(magnet_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,16}", magnet_id):
            raise ValueError(f"magnets[{index}].magnet_id must be 1-16 safe ASCII characters")
        if magnet_id in seen_ids:
            raise ValueError(f"Duplicate magnet_id: {magnet_id}")
        seen_ids.add(magnet_id)
        magnets.append({
            "magnet_id": magnet_id,
            "center_m": _vector(item["center_m"], f"magnets[{index}].center_m", -0.5, 0.5),
            "dimensions_m": _vector(item["dimensions_m"], f"magnets[{index}].dimensions_m", 0.001, 0.2),
            "geometry_angle_rad": _number(
                item["geometry_angle_rad"],
                f"magnets[{index}].geometry_angle_rad",
                -2.0 * math.pi, 2.0 * math.pi,
            ),
            "magnetization_magnitude_Am": _number(
                item["magnetization_magnitude_Am"],
                f"magnets[{index}].magnetization_magnitude_Am", 1.0, 2e6,
            ),
            "magnetization_angle_rad": _number(
                item["magnetization_angle_rad"],
                f"magnets[{index}].magnetization_angle_rad",
                -2.0 * math.pi, 2.0 * math.pi,
            ),
        })

    raw_grid = _object(request["grid"], "grid", {
        "x_min_m", "x_max_m", "y_min_m", "y_max_m", "z_m", "n_x", "n_y",
    })
    grid = {
        "x_min_m": _number(raw_grid["x_min_m"], "grid.x_min_m", -0.25, 0.25),
        "x_max_m": _number(raw_grid["x_max_m"], "grid.x_max_m", -0.25, 0.25),
        "y_min_m": _number(raw_grid["y_min_m"], "grid.y_min_m", -0.25, 0.25),
        "y_max_m": _number(raw_grid["y_max_m"], "grid.y_max_m", -0.25, 0.25),
        "z_m": _number(raw_grid["z_m"], "grid.z_m", -0.5, 0.5),
        "n_x": _integer(raw_grid["n_x"], "grid.n_x", 3, MAX_FIELD_AXIS_POINTS),
        "n_y": _integer(raw_grid["n_y"], "grid.n_y", 3, MAX_FIELD_AXIS_POINTS),
    }
    if grid["x_min_m"] >= grid["x_max_m"] or grid["y_min_m"] >= grid["y_max_m"]:
        raise ValueError("Grid minimum coordinates must be less than their maxima")
    if (grid["x_max_m"] - grid["x_min_m"] > 0.5
            or grid["y_max_m"] - grid["y_min_m"] > 0.5):
        raise ValueError("Grid span cannot exceed 0.5 m")
    return {"schema_version": "1", "magnets": magnets, "grid": grid}


def calculate_field(payload: Any) -> dict[str, Any]:
    request = validate_field_request(payload)
    magnets = []
    for item in request["magnets"]:
        angle = item["magnetization_angle_rad"]
        magnitude = item["magnetization_magnitude_Am"]
        geometry_angle = item["geometry_angle_rad"]
        cosine = math.cos(geometry_angle)
        sine = math.sin(geometry_angle)
        magnets.append({
            "magnet_id": item["magnet_id"],
            "center_m": item["center_m"],
            "dimensions_m": item["dimensions_m"],
            "rotation_global_from_local": [
                [cosine, -sine, 0.0],
                [sine, cosine, 0.0],
                [0.0, 0.0, 1.0],
            ],
            "magnetization_global_Am": [
                magnitude * math.cos(angle),
                magnitude * math.sin(angle),
                0.0,
            ],
        })
    try:
        magnets = validate_system(magnets)
    except ValueError as exc:
        raise ValueError(f"Magnet geometry is invalid: {exc}") from exc

    grid = request["grid"]
    x_values = np.linspace(grid["x_min_m"], grid["x_max_m"], grid["n_x"])
    y_values = np.linspace(grid["y_min_m"], grid["y_max_m"], grid["n_y"])
    xx, yy = np.meshgrid(x_values, y_values, indexing="xy")
    points = np.column_stack((
        xx.ravel(),
        yy.ravel(),
        np.full(xx.size, grid["z_m"], dtype=float),
    ))
    try:
        values = multi_magnet_field(points, magnets, solver="analytic")
    except ValueError as exc:
        raise ValueError(
            "The sampling plane intersects a magnet or its boundary; move the plane "
            "outside all magnet volumes."
        ) from exc
    field_grid = values.reshape((grid["n_y"], grid["n_x"], 3))
    magnitudes = np.linalg.norm(field_grid, axis=2)
    if not np.all(np.isfinite(field_grid)) or not np.all(np.isfinite(magnitudes)):
        raise ValueError("The magnetic model produced non-finite field values")
    max_flat_index = int(np.argmax(magnitudes))
    max_y, max_x = divmod(max_flat_index, grid["n_x"])
    normalized = {**request, "solver": "analytic"}
    return {
        "schema_version": "1",
        "api_version": API_VERSION,
        "model_id": MODEL_ID,
        "evidence_status": "ANALYTIC_MODEL_OUTPUT_NOT_EXPERIMENTALLY_VALIDATED",
        "input_sha256": _fingerprint(normalized),
        "input": request,
        "units": {
            "position": "m",
            "magnetization": "A/m",
            "magnetization_angle": "rad",
            "geometry_angle": "rad",
            "magnetic_flux_density": "T",
        },
        "model_assumptions": [
            "Each magnet has prescribed, spatially uniform magnetization.",
            "Field contributions are linearly superposed in vacuum.",
            "The analytic finite-prism solver supports exterior points only; surface and interior samples are rejected.",
            "Mutual demagnetization response, nonlinear materials, temperature effects, manufacturing tolerances and measured-device behavior are not modeled.",
            "Field samples are model output, not experimental measurements.",
        ],
        "reproducibility": {
            **_version_metadata(),
            "solver": "analytic finite rectangular prism",
            "coordinate_frame": "global Cartesian",
            "sample_order": "rows follow increasing y; columns follow increasing x",
            "grid_points": int(len(points)),
        },
        "grid": {
            "x_m": x_values.tolist(),
            "y_m": y_values.tolist(),
            "z_m": grid["z_m"],
            "field_B_T": field_grid.tolist(),
            "magnitude_T": magnitudes.tolist(),
        },
        "summary": {
            "minimum_magnitude_T": float(np.min(magnitudes)),
            "mean_magnitude_T": float(np.mean(magnitudes)),
            "maximum_magnitude_T": float(np.max(magnitudes)),
            "maximum_location_m": [
                float(x_values[max_x]), float(y_values[max_y]), grid["z_m"],
            ],
        },
    }


def _region_configuration() -> tuple[dict[str, Any], str]:
    try:
        data = _REGIONS_PATH.read_bytes()
        regions = json.loads(data.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("The versioned Halbach evaluation regions are unavailable") from exc
    if not isinstance(regions, dict) or set(regions) != {"target_region", "leakage_region"}:
        raise RuntimeError("The versioned Halbach evaluation regions are invalid")
    return regions, hashlib.sha256(data).hexdigest()


def validate_halbach_request(payload: Any) -> dict[str, Any]:
    request = _object(payload, "request", {
        "schema_version", "ring", "objective_weights", "optimization",
    })
    if request["schema_version"] != "1":
        raise ValueError("schema_version must be '1'")
    ring = _object(request["ring"], "ring", {
        "ring_id", "count", "radius_m", "z_center_m", "dimensions_m",
        "magnetization_magnitude_Am", "rotor_phase_rad",
        "magnetization_angles_rad",
    })
    ring_id = ring["ring_id"]
    if not isinstance(ring_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,12}", ring_id):
        raise ValueError("ring.ring_id must be 1-12 safe ASCII characters")
    count = _integer(ring["count"], "ring.count", 3, MAX_HALBACH_MAGNETS)
    angles = ring["magnetization_angles_rad"]
    if not isinstance(angles, list) or len(angles) != count:
        raise ValueError("ring.magnetization_angles_rad must match ring.count")
    ring_spec = {
        "ring_id": ring_id,
        "count": count,
        "radius_m": _number(ring["radius_m"], "ring.radius_m", 0.04, 0.05),
        "z_center_m": _number(ring["z_center_m"], "ring.z_center_m", -0.03, 0.03),
        "dimensions_m": _vector(ring["dimensions_m"], "ring.dimensions_m", 0.003, 0.015),
        "magnetization_magnitude_Am": _number(
            ring["magnetization_magnitude_Am"],
            "ring.magnetization_magnitude_Am", 1.0, 2e6,
        ),
        "pattern": "custom",
        "rotor_phase_rad": _number(
            ring["rotor_phase_rad"], "ring.rotor_phase_rad", -2.0 * math.pi, 2.0 * math.pi
        ),
        "magnetization_pattern_phase_rad": 0.0,
        "magnetization_angles_rad": [
            _number(value, f"ring.magnetization_angles_rad[{index}]", -2.0 * math.pi, 2.0 * math.pi)
            for index, value in enumerate(angles)
        ],
    }
    weights = _object(request["objective_weights"], "objective_weights", {
        "focus", "homogeneity", "direction",
    })
    normalized_weights = {
        name: _number(weights[name], f"objective_weights.{name}", 0.0, 10.0)
        for name in ("focus", "homogeneity", "direction")
    }
    if sum(normalized_weights.values()) <= 0:
        raise ValueError("At least one objective weight must be positive")
    optimization = _object(request["optimization"], "optimization", {"max_sweeps"})
    max_sweeps = _integer(
        optimization["max_sweeps"], "optimization.max_sweeps", 1, MAX_OPTIMIZATION_SWEEPS
    )
    return {
        "schema_version": "1",
        "ring": ring_spec,
        "objective_weights": normalized_weights,
        "optimization": {"max_sweeps": max_sweeps},
    }


def evaluate_halbach(payload: Any) -> dict[str, Any]:
    request = validate_halbach_request(payload)
    regions, regions_sha256 = _region_configuration()
    ring_spec = request["ring"]
    try:
        optimized = optimize_angles(
            [ring_spec],
            ring_spec["magnetization_angles_rad"],
            regions["target_region"],
            regions["leakage_region"],
            request["objective_weights"],
            solver="analytic",
            target_resolution=_SEARCH_RESOLUTION,
            leakage_resolution=_SEARCH_RESOLUTION,
            initial_step_rad=0.2,
            minimum_step_rad=0.1,
            max_sweeps=request["optimization"]["max_sweeps"],
        )
        baseline_magnets = validate_system(generate_ring(**ring_spec))
        baseline = evaluate_regions(
            baseline_magnets,
            regions["target_region"],
            regions["leakage_region"],
            solver="analytic",
            target_resolution=_SEARCH_RESOLUTION,
            leakage_resolution=_SEARCH_RESOLUTION,
        )
    except ValueError as exc:
        raise ValueError(f"Halbach calculation rejected: {exc}") from exc
    normalized = {**request, "solver": "analytic", "regions_sha256": regions_sha256}
    before = baseline["metrics"]
    after = optimized["best_metrics"]
    comparison_names = (
        "integrated_focus_ratio_eta",
        "target_relative_magnitude_inhomogeneity_Hrel",
        "target_mean_direction_deviation_deg",
    )
    comparison = {
        name: {
            "baseline": before.get(name),
            "optimized": after.get(name),
            "change": (
                None
                if before.get(name) is None or after.get(name) is None
                else float(after[name] - before[name])
            ),
        }
        for name in comparison_names
    }
    return {
        "schema_version": "1",
        "api_version": API_VERSION,
        "model_id": "finite_prism_halbach_region_metrics",
        "evidence_status": "SIMULATED_HALBACH_LOCAL_SEARCH_NOT_EXPERIMENTALLY_VALIDATED",
        "input_sha256": _fingerprint(normalized),
        "input": request,
        "units": {"position": "m", "angle": "rad", "magnetization": "A/m", "field": "T"},
        "model_assumptions": [
            "Uniform prescribed magnetization and linear superposition of finite rectangular-prism fields.",
            "The objective and reported comparison use fixed target/leakage regions and 2 x 8 x 2 quadrature.",
            "Coordinate search changes individual local magnetization angles; it is a bounded local heuristic, not a global-optimum proof.",
            "No manufacturing, mechanical, demagnetization-response, temperature or experimental constraints are included.",
            "Default geometry values are illustrative design parameters, not measured hardware.",
        ],
        "reproducibility": {
            **_version_metadata(),
            "solver": "analytic finite rectangular prism",
            "target_region": regions["target_region"],
            "leakage_region": regions["leakage_region"],
            "target_resolution": list(_SEARCH_RESOLUTION),
            "leakage_resolution": list(_SEARCH_RESOLUTION),
            "regions_sha256": regions_sha256,
            "optimizer_method": optimized["method"],
            "objective_weights": optimized["objective_weights"],
            "max_sweeps": request["optimization"]["max_sweeps"],
            "evaluations": optimized["evaluations"],
        },
        "baseline": {
            "magnetization_angles_rad": ring_spec["magnetization_angles_rad"],
            "metrics": before,
        },
        "optimized": {
            "magnetization_angles_rad": optimized["best_angles_rad"],
            "metrics": after,
            "objective_score": optimized["best_score"],
            "trace": optimized["trace"],
            "search_metrics": optimized["best_metrics"],
            "rejected_candidates": optimized["rejected_candidates"],
            "warning": optimized["warning"],
        },
        "comparison": comparison,
    }
