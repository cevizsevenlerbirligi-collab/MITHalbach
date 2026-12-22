"""Fourier coefficients for piecewise magnetized 2D PM-ring segments.

Two frame conventions are supported:
- local_components_constant: orientation_angle_rad is measured from the local
  radial direction; M_r and M_theta are constant within each segment. This
  matches the piecewise local-component assumption used by analytical CMG models.
- global_vector_fixed: orientation_angle_rad is the fixed global vector angle;
  local radial/tangential projections vary across the segment. Convert a prism's
  local angle to global angle by adding its center azimuth before calling.
"""
from dataclasses import dataclass
from math import atan, atan2, cos, hypot, isfinite, pi, sin, sqrt
from typing import Sequence


TAU = 2.0 * pi


def _finite(name, value):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric, not boolean")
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
        orientation = _finite("orientation_angle_rad", self.orientation_angle_rad)
        magnitude = _finite("magnetization_magnitude_Am", self.magnetization_magnitude_Am)
        if start < 0 or end > TAU or end <= start:
            raise ValueError("segment angles must satisfy 0 <= start < end <= 2*pi")
        if magnitude < 0:
            raise ValueError("magnetization magnitude must be non-negative")
        object.__setattr__(self, "start_angle_rad", start)
        object.__setattr__(self, "end_angle_rad", end)
        object.__setattr__(self, "orientation_angle_rad", orientation)
        object.__setattr__(self, "magnetization_magnitude_Am", magnitude)
        object.__setattr__(self, "segment_id", str(self.segment_id))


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
    global_angle = segment.orientation_angle_rad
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
    radial = magnitude * cos(angle)
    tangential = magnitude * sin(angle)
    scale = 1.0 / pi
    if n == 0:
        return {
            "a_n_Am": scale * radial * (end - start),
            "b_n_Am": 0.0,
            "d_n_Am": scale * tangential * (end - start),
            "e_n_Am": 0.0,
        }
    integral_cos = (sin(n * end) - sin(n * start)) / n
    integral_sin = (cos(n * start) - cos(n * end)) / n
    return {
        "a_n_Am": scale * radial * integral_cos,
        "b_n_Am": scale * radial * integral_sin,
        "d_n_Am": scale * tangential * integral_cos,
        "e_n_Am": scale * tangential * integral_sin,
    }


def rotate_magnetization_segments(segments, mechanical_angle_rad, frame="global_vector_fixed"):
    """Rotate segment positions and, when appropriate, their global vectors.

    For a fixed global magnetization vector, physical rotor rotation adds the
    same angle to the vector orientation. For local_components_constant, the
    magnetization angle is rotor-local and therefore remains unchanged.
    """
    delta = _finite("mechanical_angle_rad", mechanical_angle_rad)
    if frame not in ("global_vector_fixed", "local_components_constant"):
        raise ValueError("unsupported frame convention")
    if not isinstance(segments, (list, tuple)):
        raise ValueError("segments must be a list or tuple")
    rotated = []
    for segment in segments:
        if not isinstance(segment, MagnetizationSegment):
            raise TypeError("segments must contain MagnetizationSegment instances")
        start = (segment.start_angle_rad + delta) % TAU
        end_unwrapped = start + (segment.end_angle_rad - segment.start_angle_rad)
        orientation = segment.orientation_angle_rad + (
            delta if frame == "global_vector_fixed" else 0.0
        )
        if end_unwrapped <= TAU:
            rotated.append(MagnetizationSegment(
                start, end_unwrapped, orientation,
                segment.magnetization_magnitude_Am, segment.segment_id
            ))
        else:
            rotated.append(MagnetizationSegment(
                start, TAU, orientation,
                segment.magnetization_magnitude_Am, segment.segment_id
            ))
            rotated.append(MagnetizationSegment(
                0.0, end_unwrapped - TAU, orientation,
                segment.magnetization_magnitude_Am, segment.segment_id
            ))
    return sorted(rotated, key=lambda item: item.start_angle_rad)


def ring_magnets_to_segments(magnets):
    """Approximate generated 3D ring prisms as 2D angular PM segments.

    The angular footprint is taken at each prism centre radius using the
    tangent-plane width: half_span = atan(tangential_width/(2*radius)).
    This is a centre-radius 2D projection, not an exact projection of all
    rectangular-prism corners. The global magnetization vector is preserved.
    """
    if not isinstance(magnets, (list, tuple)) or not magnets:
        raise ValueError("magnets must be a non-empty list or tuple")
    segments = []
    for index, magnet in enumerate(magnets):
        try:
            center = magnet["center_m"]
            dimensions = magnet["dimensions_m"]
            vector = magnet["magnetization_global_Am"]
            x = _finite("center_x_m", center[0])
            y = _finite("center_y_m", center[1])
            radius = hypot(x, y)
            tangential_width = _finite("tangential_width_m", dimensions[1])
            mx = _finite("magnetization_x_Am", vector[0])
            my = _finite("magnetization_y_Am", vector[1])
            mz = _finite("magnetization_z_Am", vector[2])
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError(
                "magnet record must contain center_m, dimensions_m and magnetization_global_Am"
            ) from exc
        if radius <= 0 or tangential_width <= 0:
            raise ValueError("magnet radius and tangential width must be positive")
        if abs(mz) > 1e-9:
            raise ValueError("2D Fourier projection does not support axial magnetization")
        magnitude = sqrt(mx * mx + my * my)
        if magnitude <= 0:
            raise ValueError("magnetization vector magnitude must be positive")
        center_angle = atan2(y, x) % TAU
        global_angle = atan2(my, mx)
        half_span = atan(tangential_width / (2 * radius))
        start = center_angle - half_span
        end = center_angle + half_span
        segment_id = str(magnet.get("magnet_id", index))

        if start < 0:
            segments.append(MagnetizationSegment(
                0.0, end, global_angle, magnitude, segment_id
            ))
            segments.append(MagnetizationSegment(
                start + TAU, TAU, global_angle, magnitude, segment_id
            ))
        elif end > TAU:
            segments.append(MagnetizationSegment(
                start, TAU, global_angle, magnitude, segment_id
            ))
            segments.append(MagnetizationSegment(
                0.0, end - TAU, global_angle, magnitude, segment_id
            ))
        else:
            segments.append(MagnetizationSegment(
                start, end, global_angle, magnitude, segment_id
            ))
    return sorted(segments, key=lambda item: item.start_angle_rad)


def compute_magnetization_fourier_coefficients(
    segments: Sequence[MagnetizationSegment],
    harmonic_orders: Sequence[int],
    frame="global_vector_fixed",
):
    """Return a_n, b_n, d_n, e_n for the requested spatial harmonics.

    Gaps between segments are treated as zero magnetization. Segments may not
    overlap. Wrap-around segments must be split at 0/2*pi. In global_vector_fixed mode,
    use the same global orientation_angle_rad for both pieces.
    """
    if not isinstance(segments, (list, tuple)) or not segments:
        raise ValueError("segments must be a non-empty list or tuple")
    if frame not in ("global_vector_fixed", "local_components_constant"):
        raise ValueError("unsupported frame convention")
    if any(not isinstance(item, MagnetizationSegment) for item in segments):
        raise TypeError("segments must contain MagnetizationSegment instances")
    ordered = sorted(segments, key=lambda item: item.start_angle_rad)
    for previous, current in zip(ordered, ordered[1:]):
        if current.start_angle_rad < previous.end_angle_rad - 1e-12:
            raise ValueError("magnetization segments must not overlap")

    orders = list(harmonic_orders)
    if not orders:
        raise ValueError("harmonic_orders must not be empty")
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in orders):
        raise ValueError("harmonic orders must be non-negative integers (include 0 for DC)")
    if len(set(orders)) != len(orders):
        raise ValueError("harmonic orders must be unique")

    output = {}
    for n in orders:
        total = {"a_n_Am": 0.0, "b_n_Am": 0.0, "d_n_Am": 0.0, "e_n_Am": 0.0}
        for segment in ordered:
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



def evaluate_magnetization_fourier(coefficients, theta_rad):
    """Evaluate truncated Fourier series for local polar M_r and M_theta.

    Coefficients follow f(theta)=a0/2 + sum_{n>=1}(a_n cos(n theta)+b_n sin(n theta)).
    Returns arrays in A/m. This reconstructs the magnetization representation,
    not the magnetic field.
    """
    import numpy as np

    if not isinstance(coefficients, dict) or "harmonic_coefficients" not in coefficients:
        raise ValueError("coefficients must be a Fourier result dictionary")
    theta = np.asarray(theta_rad, dtype=float)
    if not np.all(np.isfinite(theta)):
        raise ValueError("theta_rad must contain finite values")
    harmonics = coefficients["harmonic_coefficients"]
    if not harmonics:
        raise ValueError("harmonic coefficients must not be empty")
    mr = np.zeros_like(theta, dtype=float)
    mt = np.zeros_like(theta, dtype=float)
    if 0 in harmonics:
        mr += 0.5 * float(harmonics[0]["a_n_Am"])
        mt += 0.5 * float(harmonics[0]["d_n_Am"])
    for order, values in harmonics.items():
        if order == 0:
            continue
        n = int(order)
        mr += float(values["a_n_Am"]) * np.cos(n * theta)
        mr += float(values["b_n_Am"]) * np.sin(n * theta)
        mt += float(values["d_n_Am"]) * np.cos(n * theta)
        mt += float(values["e_n_Am"]) * np.sin(n * theta)
    return mr, mt
