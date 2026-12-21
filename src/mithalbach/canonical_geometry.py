"""Canonical fixed-example geometry loading for MITHalbach platform entry points."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import numpy as np

from .halbach import generate_system
from .multimagnet import validate_system


ROOT = Path(__file__).resolve().parents[2]
HALBACH_CONFIG_PATH = ROOT / "config" / "halbach.example.json"
REGIONS_CONFIG_PATH = ROOT / "config" / "regions.example.json"
GEOMETRY_SCHEMA_VERSION = 1
MAX_GEOMETRY_MAGNETS = 64
MAX_GEOMETRY_COORDINATE_M = 1.0
MAX_GEOMETRY_DIMENSION_M = 1.0
MAX_MAGNETIZATION_AM = 1e7
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _geometry_digest(value: dict[str, Any]) -> str:
    encoded = json.dumps(
        value, ensure_ascii=True, allow_nan=False,
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _finite_vector(value: Any, name: str) -> list[float]:
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f"{name} must be a three-element array")
    if any(isinstance(item, bool) or not isinstance(item, (int, float))
           for item in value):
        raise ValueError(f"{name} values must be numbers")
    try:
        vector = [float(item) for item in value]
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{name} values must be finite numbers") from exc
    if not np.all(np.isfinite(vector)):
        raise ValueError(f"{name} values must be finite")
    return vector


def validate_geometry_payload(payload: Any) -> dict[str, Any]:
    """Validate and normalize a versioned, user-supplied finite-prism geometry."""
    if not isinstance(payload, dict):
        raise ValueError("Geometry must be a JSON object")
    if set(payload) != {"schema_version", "coordinate_frame", "units", "magnets"}:
        raise ValueError("Geometry contains missing or unsupported fields")
    if (isinstance(payload["schema_version"], bool)
            or not isinstance(payload["schema_version"], int)
            or payload["schema_version"] != GEOMETRY_SCHEMA_VERSION):
        raise ValueError("Unsupported geometry schema_version")
    if payload["coordinate_frame"] != "global_cartesian":
        raise ValueError("coordinate_frame must be global_cartesian")
    if payload["units"] != {"length": "m", "magnetization": "A/m"}:
        raise ValueError("Geometry units must be metres and amperes per metre")

    magnets = payload["magnets"]
    if not isinstance(magnets, list) or not 1 <= len(magnets) <= MAX_GEOMETRY_MAGNETS:
        raise ValueError(
            f"magnets must contain between 1 and {MAX_GEOMETRY_MAGNETS} items"
        )

    normalized_magnets = []
    for index, magnet in enumerate(magnets):
        if not isinstance(magnet, dict) or set(magnet) != {
            "magnet_id", "ring_id", "center_m", "dimensions_m",
            "magnetization_global_Am", "rotation_global_from_local",
        }:
            raise ValueError(f"Magnet {index} has missing or unsupported fields")
        magnet_id = magnet["magnet_id"]
        ring_id = magnet["ring_id"]
        if (not isinstance(magnet_id, str) or not _IDENTIFIER_RE.fullmatch(magnet_id)
                or not isinstance(ring_id, str) or not _IDENTIFIER_RE.fullmatch(ring_id)):
            raise ValueError(f"Magnet {index} IDs must be valid non-empty identifiers")
        center = _finite_vector(magnet["center_m"], f"{magnet_id}.center_m")
        dimensions = _finite_vector(magnet["dimensions_m"], f"{magnet_id}.dimensions_m")
        magnetization = _finite_vector(
            magnet["magnetization_global_Am"],
            f"{magnet_id}.magnetization_global_Am",
        )
        rotation_value = magnet["rotation_global_from_local"]
        if (not isinstance(rotation_value, list) or len(rotation_value) != 3
                or any(not isinstance(row, list) or len(row) != 3
                       for row in rotation_value)):
            raise ValueError(
                f"{magnet_id}.rotation_global_from_local must be a 3x3 array"
            )
        rotation = np.asarray([
            _finite_vector(row, f"{magnet_id}.rotation_global_from_local")
            for row in rotation_value
        ], dtype=float)
        if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
                or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)):
            raise ValueError(
                f"{magnet_id}.rotation_global_from_local must be a proper rotation"
            )
        if any(abs(value) > MAX_GEOMETRY_COORDINATE_M for value in center):
            raise ValueError(
                f"{magnet_id}.center_m exceeds the ±{MAX_GEOMETRY_COORDINATE_M:g} m bound"
            )
        if any(value <= 0 or value > MAX_GEOMETRY_DIMENSION_M for value in dimensions):
            raise ValueError(
                f"{magnet_id}.dimensions_m must be positive and at most "
                f"{MAX_GEOMETRY_DIMENSION_M:g} m"
            )
        if float(np.linalg.norm(magnetization)) > MAX_MAGNETIZATION_AM:
            raise ValueError(
                f"{magnet_id}.magnetization_global_Am exceeds "
                f"{MAX_MAGNETIZATION_AM:g} A/m"
            )
        normalized_magnets.append({
            "magnet_id": magnet_id,
            "ring_id": ring_id,
            "center_m": center,
            "dimensions_m": dimensions,
            "magnetization_global_Am": magnetization,
            "rotation_global_from_local": rotation.tolist(),
        })

    validate_system(normalized_magnets)
    identity = {
        "schema_version": GEOMETRY_SCHEMA_VERSION,
        "coordinate_frame": "global_cartesian",
        "units": {"length": "m", "magnetization": "A/m"},
        "magnets": normalized_magnets,
    }
    digest = _geometry_digest(identity)
    return {
        **identity,
        "geometry_id": f"user-{digest[:16]}",
        "geometry_sha256": digest,
        "magnet_count": len(normalized_magnets),
        "ring_count": len({magnet["ring_id"] for magnet in normalized_magnets}),
        "evidence_status": "USER_DEFINED_SIMULATION_CONFIGURATION",
    }


def load_canonical_halbach_config() -> dict[str, Any]:
    """Load and validate the repository's 16-magnet, 2-ring reference geometry."""
    resolved = HALBACH_CONFIG_PATH.resolve(strict=True)
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ValueError("Canonical geometry escapes the repository")
    config = json.loads(resolved.read_text(encoding="utf-8"))
    rings = config.get("rings")
    if not isinstance(rings, list) or len(rings) != 2:
        raise ValueError("Canonical geometry must contain exactly two rings")
    ring_counts = []
    ring_ids = set()
    for ring in rings:
        ring_id = ring.get("ring_id")
        count = ring.get("count")
        if ring_id in ring_ids:
            raise ValueError("Canonical ring IDs must be unique")
        ring_ids.add(ring_id)
        if not isinstance(count, int) or isinstance(count, bool):
            raise ValueError("Canonical ring count must be an integer")
        ring_counts.append(count)
    if ring_counts != [8, 8]:
        raise ValueError("Canonical geometry must contain 8 magnets in each ring")
    magnets = generate_system(rings)
    if len(magnets) != 16:
        raise ValueError("Canonical geometry must contain exactly 16 magnets")
    if len({magnet["magnet_id"] for magnet in magnets}) != 16:
        raise ValueError("Canonical magnet IDs must be unique")
    return config


def canonical_geometry_snapshot() -> dict[str, Any]:
    config = load_canonical_halbach_config()
    magnets = generate_system(config["rings"])
    json_magnets = []
    for magnet in magnets:
        ring_id = str(magnet["magnet_id"]).rsplit("_", 1)[0]
        json_magnets.append({
            "magnet_id": magnet["magnet_id"],
            "ring_id": ring_id,
            "center_m": [float(value) for value in magnet["center_m"]],
            "dimensions_m": [float(value) for value in magnet["dimensions_m"]],
            "magnetization_global_Am": [
                float(value) for value in magnet["magnetization_global_Am"]
            ],
            "rotation_global_from_local": [
                [float(value) for value in row]
                for row in magnet["rotation_global_from_local"]
            ],
        })
    return {
        "geometry_id": "mithalbach-reference-2x8",
        "geometry_sha256": _sha256(HALBACH_CONFIG_PATH),
        "regions_sha256": _sha256(REGIONS_CONFIG_PATH),
        "ring_count": len(config["rings"]),
        "magnet_count": len(magnets),
        "magnets": json_magnets,
        "configuration_evidence_status": config.get(
            "evidence_status", "UNSPECIFIED"
        ),
    }
