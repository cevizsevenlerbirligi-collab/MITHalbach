"""Optimal-torque MPPT reference for a supplied turbine operating model."""
from __future__ import annotations

import math

from .wind_turbine import swept_area_m2


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def optimal_torque_gain(
    *,
    air_density_kg_m3: float,
    rotor_radius_m: float,
    cp_max: float,
    lambda_opt: float,
) -> float:
    density = _finite("air_density_kg_m3", air_density_kg_m3)
    radius = _finite("rotor_radius_m", rotor_radius_m)
    cp = _finite("cp_max", cp_max)
    lambda_value = _finite("lambda_opt", lambda_opt)
    if density <= 0 or radius <= 0:
        raise ValueError("Density and rotor radius must be positive")
    if cp <= 0 or cp > 16.0 / 27.0:
        raise ValueError("cp_max must be positive and cannot exceed the Betz limit")
    if lambda_value <= 0:
        raise ValueError("lambda_opt must be positive")
    area = swept_area_m2(radius)
    try:
        gain = 0.5 * density * area * cp * radius**3 / lambda_value**3
    except OverflowError as exc:
        raise ValueError("optimal-torque gain is outside the finite numeric range") from exc
    if not math.isfinite(gain):
        raise ValueError("optimal-torque gain is outside the finite numeric range")
    return gain


def optimal_torque_reference(gain_kg_m2: float, rotor_speed_rad_s: float) -> float:
    gain = _finite("gain_kg_m2", gain_kg_m2)
    speed = _finite("rotor_speed_rad_s", rotor_speed_rad_s)
    if gain < 0 or speed < 0:
        raise ValueError("gain and rotor speed must be non-negative")
    reference = gain * speed * speed
    if not math.isfinite(reference):
        raise ValueError("optimal-torque reference is outside the finite numeric range")
    return reference


def mppt_operating_point(
    *,
    air_density_kg_m3: float,
    rotor_radius_m: float,
    cp_max: float,
    lambda_opt: float,
    rotor_speed_rad_s: float,
    actual_generator_torque_Nm: float,
    actual_electrical_power_W: float,
) -> dict:
    gain = optimal_torque_gain(
        air_density_kg_m3=air_density_kg_m3,
        rotor_radius_m=rotor_radius_m,
        cp_max=cp_max,
        lambda_opt=lambda_opt,
    )
    reference = optimal_torque_reference(gain, rotor_speed_rad_s)
    actual_torque = _finite("actual_generator_torque_Nm", actual_generator_torque_Nm)
    actual_power = _finite("actual_electrical_power_W", actual_electrical_power_W)
    torque_error = actual_torque - reference
    if not math.isfinite(torque_error):
        raise ValueError("MPPT torque error is outside the finite numeric range")
    return {
        "evidence_status": "MODEL_REFERENCE_IMPLEMENTED_NOT_MPPT_VALIDATED",
        "method": "optimal_torque_below_rated",
        "reference_torque_Nm": reference,
        "actual_generator_torque_Nm": actual_torque,
        "torque_error_Nm": torque_error,
        "actual_electrical_power_W": actual_power,
        "gain_kg_m2": gain,
        "assumptions": [
            "turbine Cp_max and lambda_opt are supplied/validated",
            "steady air density",
            "below-rated operation",
            "controller adjusts generator loading",
            "no pitch saturation or dynamic tracking validation",
        ],
    }
