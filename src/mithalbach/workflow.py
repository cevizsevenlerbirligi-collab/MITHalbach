"""Calibration, frozen evaluation and no-refit transfer workflows."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

from .data import load_measurements, select
from .dipole import field, fit_moment
from .metrics import calculate


def _sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_magnet_config(path: str | Path) -> dict:
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if "magnets" not in config or not isinstance(config["magnets"], dict):
        raise ValueError("Magnet config must contain a 'magnets' object")
    return config["magnets"]


def _magnet(magnets: dict, magnet_id: str) -> dict:
    if magnet_id not in magnets:
        raise ValueError(f"Magnet {magnet_id!r} not found in magnet config")
    item = magnets[magnet_id]
    center = np.asarray(item["center_m"], dtype=float)
    direction = np.asarray(item["moment_direction_global"], dtype=float)
    volume = float(item["volume_m3"])
    if center.shape != (3,) or direction.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError(f"Invalid center or direction for magnet {magnet_id}")
    if not np.all(np.isfinite(direction)) or np.linalg.norm(direction) == 0:
        raise ValueError(f"Moment direction for magnet {magnet_id} must be finite and nonzero")
    if not np.isfinite(volume) or volume <= 0:
        raise ValueError(f"Volume for magnet {magnet_id} must be positive and finite")
    return {"center_m": center, "direction": direction / np.linalg.norm(direction), "volume_m3": volume}


def calibrate(data_path: str | Path, magnet_config_path: str | Path,
              magnet_id: str) -> dict:
    data = load_measurements(data_path)
    subset = select(data, magnet_id, "calibration")
    magnets = read_magnet_config(magnet_config_path)
    spec = _magnet(magnets, magnet_id)
    fit = fit_moment(subset["points_m"], subset["measured_B_T"],
                     spec["center_m"], subset["sigma_B_T"])
    predicted = fit["predicted_B_T"]
    fit_metrics = calculate(subset["measured_B_T"], predicted,
                            subset["sigma_B_T"], fitted_parameters=3)
    return {
        "schema_version": 1,
        "evidence_status": "FITTED",
        "model": "point_dipole",
        "model_scope": "far-field baseline; not a finite-size magnet solver",
        "calibrated_magnet_id": magnet_id,
        "calibration_split": "calibration",
        "fit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_data_sha256": _sha256(data_path),
        "source_config_sha256": _sha256(magnet_config_path),
        "fit_measurement_ids": subset["measurement_id"],
        "center_m": spec["center_m"].tolist(),
        "volume_m3": spec["volume_m3"],
        "moment_Am2": fit["moment_Am2"],
        "moment_magnitude_Am2": float(np.linalg.norm(fit["moment_Am2"])),
        "identifiability": {
            "design_matrix_rank": fit["rank"],
            "condition_number": fit["condition_number"],
            "singular_values": fit["singular_values"],
        },
        "calibration_fit_metrics": fit_metrics,
        "parameter_state": "FROZEN_AFTER_CALIBRATION",
        "warning": "Calibration fit metrics are not independent validation evidence."
    }


def evaluate(data_path: str | Path, params_path: str | Path,
             magnet_id: str, split: str) -> dict:
    params = json.loads(Path(params_path).read_text(encoding="utf-8"))
    if params.get("model") != "point_dipole":
        raise ValueError("Unsupported model in parameter file")
    if split == "calibration":
        raise ValueError("Evaluation command refuses calibration split; use validation or test")
    data = load_measurements(data_path)
    subset = select(data, magnet_id, split)
    predicted = field(subset["points_m"], np.asarray(params["center_m"]),
                      np.asarray(params["moment_Am2"]))
    result_metrics = calculate(subset["measured_B_T"], predicted,
                               subset["sigma_B_T"])
    return {
        "evidence_status": "VALIDATION_METRICS" if split == "validation" else "TEST_METRICS",
        "model": params["model"],
        "parameter_source_magnet": params["calibrated_magnet_id"],
        "evaluated_magnet_id": magnet_id,
        "split": split,
        "parameter_file_sha256": _sha256(params_path),
        "data_file_sha256": _sha256(data_path),
        "refitting_performed": False,
        "measurement_ids": subset["measurement_id"],
        "metrics": result_metrics,
    }


def transfer(data_path: str | Path, params_path: str | Path,
             magnet_config_path: str | Path, target_magnet_id: str,
             mode: str, split: str = "test") -> dict:
    params = json.loads(Path(params_path).read_text(encoding="utf-8"))
    if params.get("model") != "point_dipole":
        raise ValueError("Unsupported model in parameter file")
    if mode not in {"strict", "shared"}:
        raise ValueError("mode must be 'strict' or 'shared'")
    if split == "calibration":
        raise ValueError("Transfer evaluation cannot use calibration split")
    magnets = read_magnet_config(magnet_config_path)
    target = _magnet(magnets, target_magnet_id)
    source_magnitude = float(params["moment_magnitude_Am2"])
    if mode == "strict":
        target_magnitude = source_magnitude
        definition = "A moment magnitude unchanged; B center and direction are independent measured geometric inputs."
    else:
        source_volume = float(params["volume_m3"])
        if source_volume <= 0:
            raise ValueError("Source magnet volume must be positive")
        effective_magnetization_Am = source_magnitude / source_volume
        target_magnitude = effective_magnetization_Am * target["volume_m3"]
        definition = "A effective magnetization held fixed; B independently measured volume, center and direction are inputs."
    target_moment = target["direction"] * target_magnitude
    data = load_measurements(data_path)
    subset = select(data, target_magnet_id, split)
    predicted = field(subset["points_m"], target["center_m"], target_moment)
    metrics = calculate(subset["measured_B_T"], predicted, subset["sigma_B_T"])
    return {
        "evidence_status": "TRANSFER_TEST_METRICS",
        "model": params["model"],
        "source_magnet_id": params["calibrated_magnet_id"],
        "target_magnet_id": target_magnet_id,
        "transfer_mode": mode,
        "transfer_definition": definition,
        "split": split,
        "refitting_performed": False,
        "source_parameter_file_sha256": _sha256(params_path),
        "target_config_sha256": _sha256(magnet_config_path),
        "data_file_sha256": _sha256(data_path),
        "predicted_moment_Am2": target_moment.tolist(),
        "metrics": metrics,
        "warning": "A transfer metric is only scientifically interpretable when B geometry/orientation and measurement coordinates were independently established."
    }


def write_json(payload: dict, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                      encoding="utf-8")
