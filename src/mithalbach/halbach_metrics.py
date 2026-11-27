"""Volume-sampled Halbach performance metrics; optimizer is not included."""
from __future__ import annotations
import numpy as np


def _validate_field(values: np.ndarray, name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 3 or len(arr) == 0 or not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must be a non-empty finite array with shape (N, 3)")
    return arr


def _weighted_mean(values: np.ndarray, weights: np.ndarray | None) -> tuple[float, np.ndarray]:
    if weights is None:
        w = np.full(len(values), 1.0 / len(values))
    else:
        w = np.asarray(weights, dtype=float)
        if w.shape != (len(values),) or np.any(~np.isfinite(w)) or np.any(w <= 0):
            raise ValueError("weights must be positive, finite and have shape (N,)")
        w = w / np.sum(w)
    return float(np.sum(w * values)), w


def calculate_region_metrics(target_B_T: np.ndarray, leakage_B_T: np.ndarray,
                             target_volume_m3: float, leakage_volume_m3: float,
                             target_weights: np.ndarray | None = None,
                             leakage_weights: np.ndarray | None = None) -> dict:
    """Calculate target/leakage field, focus ratio and homogeneity.

    Weights are normalized quadrature/sample weights within each region. If omitted,
    points are assumed uniformly representative of equal-volume cells. Volumes must
    be specified independently; eta is an integrated-field ratio and depends on them.
    """
    target = _validate_field(target_B_T, "target_B_T")
    leakage = _validate_field(leakage_B_T, "leakage_B_T")
    vt, vl = float(target_volume_m3), float(leakage_volume_m3)
    if not np.isfinite(vt) or not np.isfinite(vl) or vt <= 0 or vl <= 0:
        raise ValueError("Region volumes must be positive and finite")
    target_mag = np.linalg.norm(target, axis=1)
    leakage_mag = np.linalg.norm(leakage, axis=1)
    mean_t, wt = _weighted_mean(target_mag, target_weights)
    mean_l, wl = _weighted_mean(leakage_mag, leakage_weights)
    if mean_t <= 0:
        raise ValueError("Target mean field must be positive to define relative homogeneity")
    if mean_l <= 0:
        eta = None
    else:
        eta = (mean_t * vt) / (mean_l * vl)
    variance_t = float(np.sum(wt * (target_mag - mean_t) ** 2))
    h_rel = float(np.sqrt(variance_t) / mean_t)

    # Direction spread is computed only for target points above a tiny numerical floor.
    floor = np.finfo(float).eps
    valid = target_mag > floor
    if np.any(valid):
        unit = target[valid] / target_mag[valid, None]
        wv = wt[valid]
        wv = wv / np.sum(wv)
        mean_direction = np.sum(unit * wv[:, None], axis=0)
        norm_direction = np.linalg.norm(mean_direction)
        if norm_direction > floor:
            mean_direction /= norm_direction
            angles = np.arccos(np.clip(unit @ mean_direction, -1.0, 1.0))
            direction_spread_deg = float(np.degrees(np.sum(wv * angles)))
        else:
            direction_spread_deg = 180.0
    else:
        direction_spread_deg = None

    return {
        "target_mean_magnitude_T": mean_t,
        "leakage_mean_magnitude_T": mean_l,
        "target_volume_m3": vt,
        "leakage_volume_m3": vl,
        "target_integrated_magnitude_T_m3": mean_t * vt,
        "leakage_integrated_magnitude_T_m3": mean_l * vl,
        "integrated_focus_ratio_eta": eta,
        "target_relative_magnitude_inhomogeneity_Hrel": h_rel,
        "target_mean_direction_deviation_deg": direction_spread_deg,
        "n_target_points": int(len(target)),
        "n_leakage_points": int(len(leakage)),
        "weighting": "uniform samples" if target_weights is None and leakage_weights is None else "explicit normalized quadrature weights",
        "note": "Magnitude homogeneity and vector-direction variation are distinct. Gradient and tolerance sensitivity are not calculated here."
    }
