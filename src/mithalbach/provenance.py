"""Minimum measurement metadata validation and raw-file provenance."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path


REQUIRED = (
    "experiment_id", "protocol_version", "instrument", "probe_axes",
    "calibration_status", "global_frame", "background_procedure",
    "temperature_K", "operator", "timestamp_utc",
)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_metadata(metadata):
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be JSON object")
    missing = [key for key in REQUIRED if key not in metadata]
    if missing:
        raise ValueError("Missing metadata fields: " + ", ".join(missing))
    if not isinstance(metadata["instrument"], dict):
        raise ValueError("instrument must be an object")
    probe_axes = metadata["probe_axes"]
    if isinstance(probe_axes, bool) or not isinstance(probe_axes, int) or probe_axes not in (1, 2, 3):
        raise ValueError("probe_axes must be integer 1, 2 or 3")
    if not isinstance(metadata["global_frame"], dict) or not isinstance(metadata["background_procedure"], dict):
        raise ValueError("global_frame and background_procedure must be objects")

    raw_temperature = metadata["temperature_K"]
    if isinstance(raw_temperature, bool) or not isinstance(raw_temperature, (int, float)):
        raise ValueError("temperature_K must be a JSON number")
    temperature = float(raw_temperature)
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("temperature_K must be finite and positive")

    for key in ("experiment_id", "protocol_version", "calibration_status", "operator"):
        if not isinstance(metadata[key], str) or not metadata[key].strip():
            raise ValueError(f"{key} must be a non-empty string")

    timestamp = metadata["timestamp_utc"]
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise ValueError("timestamp_utc must be a non-empty ISO-8601 UTC string")
    try:
        parsed = datetime.fromisoformat(timestamp.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp_utc must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("timestamp_utc must include a UTC timezone offset")
    return {"valid": True, "required_fields_checked": list(REQUIRED)}


def build_manifest(raw_path, metadata_path):
    raw = Path(raw_path)
    meta = Path(metadata_path)
    if not raw.is_file():
        raise FileNotFoundError(f"Raw data file not found: {raw}")
    if not meta.is_file():
        raise FileNotFoundError(f"Metadata file not found: {meta}")
    data = json.loads(meta.read_text(encoding="utf-8"))
    return {
        "schema_version": 1,
        "evidence_status": "RAW_FILE_REGISTERED",
        "raw_file": raw.name,
        "raw_sha256": sha256_file(raw),
        "metadata_file": meta.name,
        "metadata_sha256": sha256_file(meta),
        "metadata_validation": validate_metadata(data),
        "warning": "Checksum proves file identity, not measurement validity or authenticity.",
    }
