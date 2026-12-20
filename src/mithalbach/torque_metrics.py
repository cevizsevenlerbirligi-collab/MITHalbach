"""Periodic torque and ripple metrics for sampled rotor-position sweeps."""
from __future__ import annotations

import math

import numpy as np


def periodic_torque_metrics(rotor_angles_rad, torque_Nm, *, period_rad=2.0 * math.pi):
    """Compute periodic mean torque and ripple metrics from one sampled cycle.

    Angles may be unordered and may lie outside [0, period); they are wrapped
    and sorted. Duplicate wrapped angles are rejected, so a repeated endpoint
    at both 0 and 2*pi must be supplied only once. Piecewise-linear periodic
    interpolation is used for angular integrals, including the wrap interval.

    The reported peak-to-peak value is max(sampled torque)-min(sampled torque);
    because the interpolation is piecewise linear, its extrema occur at sample
    points. This function measures a supplied torque trace; it does not produce
    or validate the underlying electromagnetic torque.
    """
    if isinstance(period_rad, (bool, np.bool_)):
        raise ValueError("period_rad must be finite and positive")
    try:
        period = float(period_rad)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("period_rad must be finite and positive") from exc
    if not math.isfinite(period) or period <= 0.0:
        raise ValueError("period_rad must be finite and positive")

    raw_angles = np.asarray(rotor_angles_rad)
    raw_torque = np.asarray(torque_Nm)
    if raw_angles.dtype.kind not in "iuf" or raw_torque.dtype.kind not in "iuf":
        raise ValueError("angles and torque must be real numeric arrays")
    angles = np.asarray(raw_angles, dtype=float)
    torque = np.asarray(raw_torque, dtype=float)
    if angles.ndim != 1 or torque.ndim != 1 or angles.shape != torque.shape or len(angles) < 3:
        raise ValueError("angles and torque must be matching one-dimensional arrays with at least 3 samples")
    if not np.all(np.isfinite(angles)) or not np.all(np.isfinite(torque)):
        raise ValueError("angles and torque must contain only finite values")

    wrapped = np.mod(angles, period)
    order = np.argsort(wrapped, kind='mergesort')
    wrapped = wrapped[order]
    torque = torque[order]
    duplicate_tolerance = 64.0 * np.finfo(float).eps * period
    gaps = np.diff(np.concatenate((wrapped, [wrapped[0] + period])))
    if np.any(gaps <= duplicate_tolerance):
        raise ValueError("rotor angles contain duplicate positions within one period")

    next_torque = np.roll(torque, -1)
    segment_mean_integrals = 0.5 * (torque + next_torque) * gaps
    mean_torque = float(np.sum(segment_mean_integrals) / period)
    deviation = torque - mean_torque
    next_deviation = np.roll(deviation, -1)
    variance_integrals = (gaps / 3.0) * (
        deviation * deviation
        + deviation * next_deviation
        + next_deviation * next_deviation
    )
    rms_ripple = math.sqrt(max(float(np.sum(variance_integrals) / period), 0.0))
    peak_to_peak = float(np.max(torque) - np.min(torque))
    mean_zero_tolerance = (
        64.0 * np.finfo(float).eps * max(float(np.max(np.abs(torque))), 1.0)
    )
    normalized = (
        peak_to_peak / abs(mean_torque)
        if abs(mean_torque) > mean_zero_tolerance else None
    )

    return {
        "mean_torque_Nm": mean_torque,
        "peak_to_peak_ripple_Nm": peak_to_peak,
        "rms_ripple_Nm": rms_ripple,
        "normalized_peak_to_peak_ripple": normalized,
        "sample_count": int(len(torque)),
        "period_rad": period,
        "maximum_angular_gap_rad": float(np.max(gaps)),
        "maximum_angular_gap_fraction": float(np.max(gaps) / period),
        "integration": "periodic_piecewise_linear_trapezoid",
        "evidence_status": "METRICS_FROM_SUPPLIED_TORQUE_SAMPLES_ONLY",
    }