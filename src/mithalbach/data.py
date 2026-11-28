"""Strict CSV ingestion for measurement records."""
from __future__ import annotations

import csv
from pathlib import Path
import numpy as np

REQUIRED = ("measurement_id", "magnet_id", "split", "x_m", "y_m", "z_m",
            "bx_T", "by_T", "bz_T")
SIGMA = ("sigma_bx_T", "sigma_by_T", "sigma_bz_T")
POSITION_SIGMA = ("sigma_x_m", "sigma_y_m", "sigma_z_m")
VALID_SPLITS = {"calibration", "validation", "test"}


def load_measurements(path: str | Path) -> dict:
    path = Path(path)
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header")
        if any(not isinstance(name, str) or not name.strip() for name in reader.fieldnames):
            raise ValueError("CSV header names must be non-empty strings")
        if any(name != name.strip() for name in reader.fieldnames):
            raise ValueError("CSV header names must not contain leading or trailing whitespace")
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV header names must be unique")
        missing = [name for name in REQUIRED if name not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing required CSV columns: {', '.join(missing)}")
        has_sigma = [name in reader.fieldnames for name in SIGMA]
        if any(has_sigma) and not all(has_sigma):
            raise ValueError("Field uncertainty columns must be supplied all together or not at all")
        has_position_sigma = [name in reader.fieldnames for name in POSITION_SIGMA]
        if any(has_position_sigma) and not all(has_position_sigma):
            raise ValueError("Position uncertainty columns must be supplied all together or not at all")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV contains no measurement rows")
    ids = [row["measurement_id"].strip() for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("measurement_id values must be non-empty and unique")
    for row in rows:
        if row["split"].strip() not in VALID_SPLITS:
            raise ValueError(f"Invalid split {row['split']!r}; use calibration, validation or test")
        if not row["magnet_id"].strip():
            raise ValueError("magnet_id cannot be empty")

    def numeric(columns):
        try:
            values = np.asarray([[float(row[col]) for col in columns] for row in rows], dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Non-numeric or empty values in columns {columns}") from exc
        if not np.all(np.isfinite(values)):
            raise ValueError(f"Non-finite values in columns {columns}")
        return values

    result = {
        "measurement_id": ids,
        "magnet_id": [row["magnet_id"].strip() for row in rows],
        "split": [row["split"].strip() for row in rows],
        "points_m": numeric(("x_m", "y_m", "z_m")),
        "measured_B_T": numeric(("bx_T", "by_T", "bz_T")),
        "sigma_B_T": numeric(SIGMA) if all(has_sigma) else None,
        "sigma_position_m": numeric(POSITION_SIGMA) if all(has_position_sigma) else None,
    }
    if result["sigma_B_T"] is not None and np.any(result["sigma_B_T"] <= 0):
        raise ValueError("All supplied component standard uncertainties must be positive")
    if result["sigma_position_m"] is not None and np.any(result["sigma_position_m"] <= 0):
        raise ValueError("All supplied position standard uncertainties must be positive")
    return result


def select(data: dict, magnet_id: str, split: str) -> dict:
    mask = np.asarray([(m == magnet_id and s == split)
                       for m, s in zip(data["magnet_id"], data["split"])])
    if not np.any(mask):
        raise ValueError(f"No rows found for magnet_id={magnet_id!r}, split={split!r}")
    indices = np.flatnonzero(mask)
    return {
        "measurement_id": [data["measurement_id"][i] for i in indices],
        "points_m": data["points_m"][mask],
        "measured_B_T": data["measured_B_T"][mask],
        "sigma_B_T": data["sigma_B_T"][mask] if data["sigma_B_T"] is not None else None,
        "sigma_position_m": data["sigma_position_m"][mask] if data.get("sigma_position_m") is not None else None,
    }


def load_points_csv(path: str | Path) -> np.ndarray:
    """Load global observation points from a CSV with x_m, y_m and z_m columns."""
    path = Path(path)
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = ("x_m", "y_m", "z_m")
        if reader.fieldnames is None:
            raise ValueError("Points CSV has no header")
        missing = [name for name in required if name not in reader.fieldnames]
        if missing:
            raise ValueError(f"Missing point columns: {', '.join(missing)}")
        rows = list(reader)
    if not rows:
        raise ValueError("Points CSV contains no rows")
    try:
        points = np.asarray(
            [[float(row[name]) for name in required] for row in rows], dtype=float
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("Point coordinates must be numeric and non-empty") from exc
    if not np.all(np.isfinite(points)):
        raise ValueError("Point coordinates must be finite")
    return points
