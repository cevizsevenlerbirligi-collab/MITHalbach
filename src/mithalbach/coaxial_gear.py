"""Kinematics and published harmonic-torque interface for coaxial magnetic gears.

This module does not solve the magnetic field or calculate harmonic amplitudes.
Those coefficients must come from a field model or a validated FEM result.
"""
from dataclasses import dataclass
from math import copysign, isfinite, pi, sin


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
class CoaxialGearTopology:
    """Two-rotor coaxial magnetic gear with a stationary modulator."""

    inner_pole_pairs: int
    outer_pole_pairs: int
    modulator_segments: int | None = None

    def __post_init__(self):
        for name, value in (
            ("inner_pole_pairs", self.inner_pole_pairs),
            ("outer_pole_pairs", self.outer_pole_pairs),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        expected = self.inner_pole_pairs + self.outer_pole_pairs
        if self.modulator_segments is None:
            object.__setattr__(self, "modulator_segments", expected)
        elif (
            isinstance(self.modulator_segments, bool)
            or not isinstance(self.modulator_segments, int)
            or self.modulator_segments != expected
        ):
            raise ValueError("modulator_segments must equal inner_pole_pairs + outer_pole_pairs")

    @property
    def signed_inner_over_outer_speed_ratio(self):
        """Ideal synchronous ratio omega_inner / omega_outer."""
        return -self.outer_pole_pairs / self.inner_pole_pairs

    @property
    def ideal_inner_over_outer_torque_ratio(self):
        """Ideal torque-magnitude ratio T_inner / T_outer."""
        return self.inner_pole_pairs / self.outer_pole_pairs

    def output_over_input_speed_ratio(self, input_rotor):
        """Return signed output/input speed ratio; the rotors counter-rotate."""
        if input_rotor == "inner":
            return -self.inner_pole_pairs / self.outer_pole_pairs
        if input_rotor == "outer":
            return -self.outer_pole_pairs / self.inner_pole_pairs
        raise ValueError("input_rotor must be 'inner' or 'outer'")

    def output_rotor(self, input_rotor):
        if input_rotor == "inner":
            return "outer"
        if input_rotor == "outer":
            return "inner"
        raise ValueError("input_rotor must be 'inner' or 'outer'")

    def phase_rad(self, inner_angle_rad, outer_angle_rad):
        """Synchronous interaction phase p_i*theta_i + p_o*theta_o."""
        theta_i = _finite("inner_angle_rad", inner_angle_rad)
        theta_o = _finite("outer_angle_rad", outer_angle_rad)
        return self.inner_pole_pairs * theta_i + self.outer_pole_pairs * theta_o

    def phase_rate_rad_s(self, inner_speed_rad_s, outer_speed_rad_s):
        omega_i = _finite("inner_speed_rad_s", inner_speed_rad_s)
        omega_o = _finite("outer_speed_rad_s", outer_speed_rad_s)
        return self.inner_pole_pairs * omega_i + self.outer_pole_pairs * omega_o


@dataclass(frozen=True)
class GearOperatingPoint:
    input_rotor: str
    output_rotor: str
    input_speed_rpm: float
    output_speed_rpm: float
    input_torque_magnitude_nm: float
    output_torque_magnitude_nm: float
    output_torque_signed_nm: float
    efficiency: float
    input_power_w: float
    output_power_w: float
    loss_power_w: float
    synchronous_phase_rate_rad_s: float
    power_balance_residual_w: float


def evaluate_gear_operating_point(topology, input_rotor, input_speed_rpm,
                                  input_torque_nm, efficiency=1.0):
    """Map a low-speed input point through an ideal-ratio gear with lumped eta.

    Input torque is supplied as a non-negative magnitude. Output speed is signed
    and counter-rotating. Output torque magnitude follows power balance:
    T_out = eta*T_in/abs(speed_ratio). No torque-capacity or field calculation
    is performed here.
    """
    if not isinstance(topology, CoaxialGearTopology):
        raise TypeError("topology must be a CoaxialGearTopology")
    speed_in = _finite("input_speed_rpm", input_speed_rpm)
    torque_in = _finite("input_torque_nm", input_torque_nm)
    eta = _finite("efficiency", efficiency)
    if speed_in == 0:
        raise ValueError("input_speed_rpm must be non-zero for a power operating point")
    if torque_in < 0:
        raise ValueError("input_torque_nm must be a non-negative magnitude")
    if not 0 < eta <= 1:
        raise ValueError("efficiency must be in (0, 1]")

    output_rotor = topology.output_rotor(input_rotor)
    ratio = topology.output_over_input_speed_ratio(input_rotor)
    speed_out = ratio * speed_in
    omega_in = speed_in * 2 * pi / 60
    omega_out = speed_out * 2 * pi / 60
    power_in = torque_in * abs(omega_in)
    power_out = eta * power_in
    torque_out = power_out / abs(omega_out)
    torque_out_signed = copysign(torque_out, omega_out)

    if input_rotor == "inner":
        omega_inner, omega_outer = omega_in, omega_out
    else:
        omega_inner, omega_outer = omega_out, omega_in
    phase_rate = topology.phase_rate_rad_s(omega_inner, omega_outer)
    loss_power = power_in - power_out
    residual = power_in - power_out - loss_power

    return GearOperatingPoint(
        input_rotor=input_rotor,
        output_rotor=output_rotor,
        input_speed_rpm=speed_in,
        output_speed_rpm=speed_out,
        input_torque_magnitude_nm=torque_in,
        output_torque_magnitude_nm=torque_out,
        output_torque_signed_nm=torque_out_signed,
        efficiency=eta,
        input_power_w=power_in,
        output_power_w=power_out,
        loss_power_w=loss_power,
        synchronous_phase_rate_rad_s=phase_rate,
        power_balance_residual_w=residual,
    )


def evaluate_harmonic_torques(topology, inner_angle_rad, outer_angle_rad,
                              inner_harmonic_amplitudes_nm,
                              outer_harmonic_amplitudes_nm):
    """Evaluate the odd-order torque harmonics in Tzouganakis et al. (2024).

    Coefficient arrays contain the amplitudes for q = 1, 3, 5, ... in Nm.
    They must be produced by an analytical field solver or FEM. This function
    only evaluates the published torque waveform once those amplitudes exist.
    """
    if not isinstance(topology, CoaxialGearTopology):
        raise TypeError("topology must be a CoaxialGearTopology")
    inner = [_finite("inner harmonic amplitude", x) for x in inner_harmonic_amplitudes_nm]
    outer = [_finite("outer harmonic amplitude", x) for x in outer_harmonic_amplitudes_nm]
    if not inner or len(inner) != len(outer):
        raise ValueError("inner and outer harmonic arrays must be non-empty and equal length")

    base_phase = topology.phase_rad(inner_angle_rad, outer_angle_rad)
    inner_terms, outer_terms, orders = [], [], []
    for index, (xi_inner, xi_outer) in enumerate(zip(inner, outer)):
        order = 2 * index + 1
        phase = order * base_phase
        orders.append(order)
        inner_terms.append(xi_inner * sin(phase))
        outer_terms.append(xi_outer * sin(phase))

    return {
        "base_phase_rad": base_phase,
        "odd_harmonic_orders": orders,
        "inner_torque_terms_nm": inner_terms,
        "outer_torque_terms_nm": outer_terms,
        "inner_torque_source_convention_nm": sum(inner_terms),
        "outer_torque_source_convention_nm": sum(outer_terms),
        "coefficient_source_required": True,
        "model_scope": "harmonic torque waveform only; no field coefficients are solved here",
    }
