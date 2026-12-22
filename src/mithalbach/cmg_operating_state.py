"""Ideal synchronous CMG operating-state trajectory.

This module calculates rotor positions and speeds from the selected modulation
harmonic constraint. It is not a field-coupled dynamic model and does not
predict torque, stability, slip, losses, or pull-out limits.
"""
from __future__ import annotations

import math

from .gear_kinematics import (
    kinematic_phase_residual_rad,
    outer_rotor_angle_rad,
    outer_rotor_speed_rad_s,
)


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite numeric")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be finite numeric") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite numeric")
    return result


def build_cmg_operating_state(
    *,
    time_s: float,
    inner_rotor_speed_rad_s: float,
    modulator_speed_rad_s: float,
    inner_pole_pairs: int,
    outer_pole_pairs: int,
    modulator_tooth_count: int,
    reference_inner_angle_rad: float = 0.0,
    reference_outer_angle_rad: float = 0.0,
    reference_modulator_angle_rad: float = 0.0,
) -> dict:
    """Calculate one ideal synchronous state using the modulation relation."""
    t = _finite("time_s", time_s)
    wi = _finite("inner_rotor_speed_rad_s", inner_rotor_speed_rad_s)
    ws = _finite("modulator_speed_rad_s", modulator_speed_rad_s)
    theta_i0 = _finite("reference_inner_angle_rad", reference_inner_angle_rad)
    theta_o0 = _finite("reference_outer_angle_rad", reference_outer_angle_rad)
    theta_s0 = _finite("reference_modulator_angle_rad", reference_modulator_angle_rad)
    if t < 0.0:
        raise ValueError("time_s must be non-negative")

    theta_i = theta_i0 + wi * t
    theta_s = theta_s0 + ws * t
    wo = outer_rotor_speed_rad_s(
        wi, ws, inner_pole_pairs, outer_pole_pairs, modulator_tooth_count
    )
    theta_o = outer_rotor_angle_rad(
        theta_i, theta_s,
        reference_inner_angle_rad=theta_i0,
        reference_outer_angle_rad=theta_o0,
        reference_modulator_angle_rad=theta_s0,
        inner_pole_pairs=inner_pole_pairs,
        outer_pole_pairs=outer_pole_pairs,
        modulator_tooth_count=modulator_tooth_count,
    )
    residual = kinematic_phase_residual_rad(
        theta_i, theta_o, theta_s,
        reference_inner_angle_rad=theta_i0,
        reference_outer_angle_rad=theta_o0,
        reference_modulator_angle_rad=theta_s0,
        inner_pole_pairs=inner_pole_pairs,
        outer_pole_pairs=outer_pole_pairs,
        modulator_tooth_count=modulator_tooth_count,
    )
    return {
        "time_s": t,
        "rotor_angles_rad": {
            "inner": theta_i,
            "outer": theta_o,
            "modulator": theta_s,
        },
        "rotor_speeds_rad_s": {
            "inner": wi,
            "outer": wo,
            "modulator": ws,
        },
        "kinematic_phase_residual_rad": residual,
        "topology": {
            "inner_pole_pairs": inner_pole_pairs,
            "outer_pole_pairs": outer_pole_pairs,
            "modulator_tooth_count": modulator_tooth_count,
        },
        "evidence_status": "IDEAL_KINEMATIC_STATE_NOT_FIELD_COUPLED_DYNAMIC",
        "excluded_physics": [
            "electromagnetic torque and pull-out limit",
            "field-coupled transient dynamics and slip",
            "friction and mechanical losses",
            "inertia and torsional compliance",
        ],
    }
