"""Fourier coefficients for piecewise magnetized 2D PM-ring segments.

Two frame conventions are supported:
- local_components_constant: M_r and M_theta are constant within each segment;
  this matches the piecewise local-component assumption used by analytical
  Halbach-array CMG formulations.
- global_vector_fixed: each segment has one fixed global magnetization vector;
  local radial/tangential projections vary across its angular span. This is the
  closer 2D projection of the current 3D prism magnetization representation.
"""
from dataclasses import dataclass
from math import cos, isfinite, pi, sin
from typing import Sequence


TAU = 2.0 * pi


def _finite(name, value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be numeric")
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True)
class MagnetizationSegment:
    start_angle_rad: float
    end_angle_rad: float
    orientation_angle_rad: float
    magnetization_magnitude_Am: float
    segment_id: str = ""

    def __post_init__(self):
        start = _finite("start_angle_rad", self.start_angle_rad)
        end = _finite("end_angle_rad", self.end_angle_rad)
        _finite("orientation_angle_rad", self.orientation_angle_rad)
        magnitude = _finite("magnetization_magnitude_Am", self.magnetization_magnitude_Am)
        if start < 0 or end > TAU or end <= start:
            raise ValueError("segment angles must satisfy 0 <= start < end <= 2*pi")
        if magnitude < 0:
            raise ValueError("magnetization magnitude must be non-negative")


def _integral_cos(order, start, end):
    if order == 0:
        return end - start
    return (sin(order * end) - sin(order * start)) / order


def _integral_sin(order, start, end):
    if order == 0:
        return 0.0
    return (cos(order * start) - cos(order * end)) / order


def _global_fixed_segment_coefficients(segment, harmonic_order):
    """Integrate projections of one fixed global vector over one segment."""
    start = segment.start_angle_rad
    end = segment.end_angle_rad
    center = 0.5 * (start + end)
    global_angle = center + segment.orientation_angle_rad
    magnitude = segment.magnetization_magnitude_Am
    n = harmonic_order

    # Product-to-sum integrals over the segment.
    i_cc = 0.5 * (
        _integral_cos(n - 1, start, end)
        + _integral_cos(n + 1, start, end)
    )
    i_sc = 0.5 * (
        _integral_sin(n + 1, start, end)
        + _integral_sin(1 - n, start, end)
    )
    i_cs = 0.5 * (
        _integral_sin(n + 1, start, end)
        + _integral_sin(n - 1, start, end)
    )
    i_ss = 0.5 * (
        _integral_cos(1 - n, start, end)
        - _integral_cos(n + 1, start, end)
    )

    cg = cos(global_angle)
    sg = sin(global_angle)
    scale = magnitude / pi
    return {
        "a_n_Am": scale * (cg * i_cc + sg * i_sc),
        "b_n_Am": scale * (cg * i_cs + sg * i_ss),
        "d_n_Am": scale * (sg * i_cc - cg * i_sc),
        "e_n_Am": scale * (sg * i_cs - cg * i_ss),
    }


def _local_component_segment_coefficients(segment, harmonic_order):
    start = segment.start_angle_rad
    end = segment.end_angle_rad
    n = harmonic_order
    magnitude = segment.magnetization_magnitude_Am
    angle = segment.orientation_angle_rad
    integral_cos = (sin(n * end) - sin(n * start)) / n
    integral_sin = (cos(n * start) - cos(n * end)) / n
    radial = magnitude * cos(angle)
    tangential = magnitude * sin(angle)
    scale = 1.0 / pi
    return {
        "a_n_Am": scale * radial * integral_cos,
        "b_n_Am": scale * radial * integral_sin,
        "d_n_Am": scale * tangential * integral_cos,
        "e_n_Am": scale * tangential * integral_sin,
    }


def compute_magnetization_fourier_coefficients(
    segments: Sequence[MagnetizationSegment],
    harmonic_orders: Sequence[int],
    frame="global_vector_fixed",
):
    """Return a_n, b_n, d_n, e_n for the requested spatial harmonics.

    Gaps between segments are treated as zero magnetization. Segments may not
    overlap. Wrap-around segments must be split at 0/2*pi while preserving the
    same global orientation in global_vector_fixed mode.
    """
    if not isinstance(segments, (list, tuple)) or not segments:
        raise ValueError("segments must be a non-empty list or tuple")
    if frame not in ("global_vector_fixed", "local_components_constant"):
        raise ValueError("unsupported frame convention")
    ordered = sorted(segments, key=lambda item: item.start_angle_rad)
    for previous, current in zip(ordered, ordered[1:]):
        if current.start_angle_rad < previous.end_angle_rad - 1e-12:
            raise ValueError("magnetization segments must not overlap")

    orders = list(harmonic_orders)
    if not orders:
        raise ValueError("harmonic_orders must not be empty")
    if any(isinstance(n, bool) or not isinstance(n, int) or n <= 0 for n in orders):
        raise ValueError("harmonic orders must be positive integers")
    if len(set(orders)) != len(orders):
        raise ValueError("harmonic orders must be unique")

    output = {}
    for n in orders:
        total = {"a_n_Am": 0.0, "b_n_Am": 0.0, "d_n_Am": 0.0, "e_n_Am": 0.0}
        for segment in ordered:
            if not isinstance(segment, MagnetizationSegment):
                raise TypeError("segments must contain MagnetizationSegment instances")
            if frame == "global_vector_fixed":
                contribution = _global_fixed_segment_coefficients(segment, n)
            else:
                contribution = _local_component_segment_coefficients(segment, n)
            for key in total:
                total[key] += contribution[key]
        output[n] = total

    return {
        "frame_convention": frame,
        "harmonic_coefficients": output,
        "units": "A/m",
        "segment_count": len(segments),
    }
