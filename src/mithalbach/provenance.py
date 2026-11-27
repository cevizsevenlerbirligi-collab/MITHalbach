"""Minimum measurement metadata validation and raw-file provenance."""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path

REQUIRED=("experiment_id","protocol_version","instrument","probe_axes","calibration_status",
          "global_frame","background_procedure","temperature_K","operator","timestamp_utc")

def sha256_file(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            digest.update(block)
    return digest.hexdigest()

def validate_metadata(metadata):
    if not isinstance(metadata,dict):
        raise ValueError("metadata must be JSON object")
    missing=[k for k in REQUIRED if k not in metadata]
    if missing:
        raise ValueError("Missing metadata fields: "+", ".join(missing))
    if not isinstance(metadata["instrument"],dict):
        raise ValueError("instrument must be an object")
    if metadata["probe_axes"] not in (1,2,3):
        raise ValueError("probe_axes must be 1, 2 or 3")
    if not isinstance(metadata["global_frame"],dict) or not isinstance(metadata["background_procedure"],dict):
        raise ValueError("global_frame and background_procedure must be objects")
    try:
        temp=float(metadata["temperature_K"])
    except (TypeError,ValueError) as exc:
        raise ValueError("temperature_K must be numeric") from exc
    if not math.isfinite(temp) or temp<=0:
        raise ValueError("temperature_K must be finite and positive")
    for key in ("experiment_id","protocol_version","calibration_status","operator","timestamp_utc"):
        if not isinstance(metadata[key],str) or not metadata[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    return {"valid":True,"required_fields_checked":list(REQUIRED)}

def build_manifest(raw_path,metadata_path):
    raw=Path(raw_path); meta=Path(metadata_path)
    if not raw.is_file():
        raise FileNotFoundError(f"Raw data file not found: {raw}")
    if not meta.is_file():
        raise FileNotFoundError(f"Metadata file not found: {meta}")
    data=json.loads(meta.read_text(encoding="utf-8"))
    return {"schema_version":1,"evidence_status":"RAW_FILE_REGISTERED",
      "raw_file":raw.name,"raw_sha256":sha256_file(raw),"metadata_file":meta.name,
      "metadata_sha256":sha256_file(meta),"metadata_validation":validate_metadata(data),
      "warning":"Checksum proves file identity, not measurement validity or authenticity."}
