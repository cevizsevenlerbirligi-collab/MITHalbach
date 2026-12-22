"""Ideal kinematic relations for a coaxial magnetic gear.

For the selected modulation harmonic, the signed speed relation is
    p_i * omega_i + p_o * omega_o = N_s * omega_s
where p_i and p_o are rotor pole-pair counts and N_s is the modulator
segment/tooth count. This is a kinematic constraint only: it does not
predict torque, losses, pull-out limits, or efficiency.
"""
from __future__ import annotations

import math


def _positive_integer(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def outer_rotor_speed_rad_s(
    inner_rotor_speed_rad_s: float,
    modulator_speed_rad_s: float,
    inner_pole_pairs: int,
    outer_pole_pairs: int,
    modulator_tooth_count: int,
) -> float:
    """Return outer-rotor speed from the ideal modulation-harmonic relation."""
    pi = _positive_integer("inner_pole_pairs", inner_pole_pairs)
    po = _positive_integer("outer_pole_pairs", outer_pole_pairs)
    ns = _positive_integer("modulator_tooth_count", modulator_tooth_count)
    wi = _finite("inner_rotor_speed_rad_s", inner_rotor_speed_rad_s)
    ws = _finite("modulator_speed_rad_s", modulator_speed_rad_s)
    return (ns * ws - pi * wi) / po


def outer_rotor_angle_rad(
    inner_rotor_angle_rad: float,
    modulator_angle_rad: float,
    *,
    reference_inner_angle_rad: float,
    reference_outer_angle_rad: float,
    reference_modulator_angle_rad: float,
    inner_pole_pairs: int,
    outer_pole_pairs: int,
    modulator_tooth_count: int,
) -> float:
    """Return the outer angle while preserving the reference kinematic phase."""
    pi = _positive_integer("inner_pole_pairs", inner_pole_pairs)
    po = _positive_integer("outer_pole_pairs", outer_pole_pairs)
    ns = _positive_integer("modulator_tooth_count", modulator_tooth_count)
    theta_i = _finite("inner_rotor_angle_rad", inner_rotor_angle_rad)
    theta_s = _finite("modulator_angle_rad", modulator_angle_rad)
    theta_i0 = _finite("reference_inner_angle_rad", reference_inner_angle_rad)
    theta_o0 = _finite("reference_outer_angle_rad", reference_outer_angle_rad)
    theta_s0 = _finite("reference_modulator_angle_rad", reference_modulator_angle_rad)
    return theta_o0 + (
        ns * (theta_s - theta_s0) - pi * (theta_i - theta_i0)
    ) / po


def kinematic_phase_residual_rad(
    inner_rotor_angle_rad: float,
    outer_rotor_angle_rad: float,
    modulator_angle_rad: float,
    *,
    reference_inner_angle_rad: float,
    reference_outer_angle_rad: float,
    reference_modulator_angle_rad: float,
    inner_pole_pairs: int,
    outer_pole_pairs: int,
    modulator_tooth_count: int,
) -> float:
    """Return signed phase-constraint residual; zero is ideal kinematic closure."""
    pi = _positive_integer("inner_pole_pairs", inner_pole_pairs)
    po = _positive_integer("outer_pole_pairs", outer_pole_pairs)
    ns = _positive_integer("modulator_tooth_count", modulator_tooth_count)
    theta_i = _finite("inner_rotor_angle_rad", inner_rotor_angle_rad)
    theta_o = _finite("outer_rotor_angle_rad", outer_rotor_angle_rad)
    theta_s = _finite("modulator_angle_rad", modulator_angle_rad)
    theta_i0 = _finite("reference_inner_angle_rad", reference_inner_angle_rad)
    theta_o0 = _finite("reference_outer_angle_rad", reference_outer_angle_rad)
    theta_s0 = _finite("reference_modulator_angle_rad", reference_modulator_angle_rad)
    return (
        pi * (theta_i - theta_i0)
        + po * (theta_o - theta_o0)
        - ns * (theta_s - theta_s0)
    )
