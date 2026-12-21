"""Resource-light horizontal-axis wind turbine operating-point equations."""
from __future__ import annotations

import math

import numpy as np


BETZ_LIMIT_CP = 16.0 / 27.0


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def swept_area_m2(radius_m: float) -> float:
    radius = _finite("radius_m", radius_m)
    if radius <= 0:
        raise ValueError("radius_m must be positive")
    return math.pi * radius * radius


def wind_power_w(air_density_kg_m3: float, radius_m: float, wind_speed_m_s: float) -> float:
    density = _finite("air_density_kg_m3", air_density_kg_m3)
    speed = _finite("wind_speed_m_s", wind_speed_m_s)
    if density <= 0:
        raise ValueError("air_density_kg_m3 must be positive")
    if speed < 0:
        raise ValueError("wind_speed_m_s cannot be negative")
    area = swept_area_m2(radius_m)
    power = 0.5 * density * area * speed**3
    if not math.isfinite(power):
        raise ValueError("wind power is outside the finite numeric range")
    return power


def tip_speed_ratio(radius_m: float, rotor_speed_rad_s: float, wind_speed_m_s: float) -> float | None:
    radius = _finite("radius_m", radius_m)
    speed = _finite("rotor_speed_rad_s", rotor_speed_rad_s)
    wind = _finite("wind_speed_m_s", wind_speed_m_s)
    if radius <= 0:
        raise ValueError("radius_m must be positive")
    if speed < 0:
        raise ValueError("rotor_speed_rad_s cannot be negative")
    if wind < 0:
        raise ValueError("wind_speed_m_s cannot be negative")
    if wind == 0:
        return None
    ratio = radius * speed / wind
    if not math.isfinite(ratio):
        raise ValueError("tip-speed ratio is outside the finite numeric range")
    return ratio


def validate_cp_lambda_table(table: dict) -> tuple[np.ndarray, np.ndarray]:
    if not isinstance(table, dict):
        raise ValueError("cp_lambda_table must be a JSON object")
    source = table.get("source")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("cp_lambda_table requires a documented source")
    lambdas = np.asarray(table.get("lambda"), dtype=float)
    cp = np.asarray(table.get("cp"), dtype=float)
    if lambdas.ndim != 1 or cp.ndim != 1 or lambdas.shape != cp.shape or len(lambdas) < 2:
        raise ValueError("cp_lambda_table requires matching lambda/cp one-dimensional arrays")
    if not np.all(np.isfinite(lambdas)) or not np.all(np.isfinite(cp)):
        raise ValueError("cp_lambda_table values must be finite")
    if np.any(lambdas < 0) or np.any(cp < 0) or np.any(cp > 1):
        raise ValueError("lambda must be non-negative and cp must lie in [0,1]")
    if len(np.unique(lambdas)) != len(lambdas):
        raise ValueError("cp_lambda_table lambda values must be unique")
    order = np.argsort(lambdas)
    lambdas = lambdas[order]
    cp = cp[order]
    if np.max(cp) > BETZ_LIMIT_CP + 1e-12:
        raise ValueError(
            f"cp_lambda_table exceeds Betz limit {BETZ_LIMIT_CP:.6f}; "
            "do not replace measured/validated data with this table"
        )
    return lambdas, cp


def evaluate_wind_operating_point(
    *,
    air_density_kg_m3: float,
    rotor_radius_m: float,
    wind_speed_m_s: float,
    rotor_speed_rad_s: float,
    cp_lambda_table: dict | None = None,
) -> dict:
    density = _finite("air_density_kg_m3", air_density_kg_m3)
    radius = _finite("rotor_radius_m", rotor_radius_m)
    wind = _finite("wind_speed_m_s", wind_speed_m_s)
    omega = _finite("rotor_speed_rad_s", rotor_speed_rad_s)
    if density <= 0:
        raise ValueError("air_density_kg_m3 must be positive")
    if radius <= 0:
        raise ValueError("rotor_radius_m must be positive")
    if wind < 0:
        raise ValueError("wind_speed_m_s cannot be negative")
    if omega < 0:
        raise ValueError("rotor_speed_rad_s cannot be negative")

    area = swept_area_m2(radius)
    available = wind_power_w(density, radius, wind)
    lambda_value = tip_speed_ratio(radius, omega, wind)

    cp_value = None
    cp_status = "NOT_PROVIDED"
    cp_source = None
    extracted = None
    torque = None
    torque_status = "NOT_PROVIDED"
    if cp_lambda_table is not None:
        lambdas, cp_values = validate_cp_lambda_table(cp_lambda_table)
        cp_status = "IMPLEMENTED_FROM_USER_SUPPLIED_TABLE"
        cp_source = cp_lambda_table["source"]
        if lambda_value is not None:
            if lambda_value < lambdas[0] or lambda_value > lambdas[-1]:
                raise ValueError(
                    f"tip-speed ratio {lambda_value:g} is outside the supplied "
                    f"Cp table range [{lambdas[0]:g}, {lambdas[-1]:g}]"
                )
            cp_value = float(np.interp(lambda_value, lambdas, cp_values))
            extracted = 0.5 * density * area * wind**3 * cp_value
            if omega > 0:
                torque = extracted / omega
                torque_status = "DERIVED_FROM_POWER_AT_NONZERO_ROTOR_SPEED"
            else:
                torque_status = "UNDEFINED_AT_ZERO_ROTOR_SPEED"
        else:
            extracted = 0.0
            torque_status = "UNDEFINED_AT_ZERO_WIND_SPEED"
    return {
        "evidence_status": "ANALYTICAL_WIND_POWER;_CP_MODEL_STATUS_SEPARATE",
        "units": {
            "air_density": "kg/m^3",
            "radius": "m",
            "swept_area": "m^2",
            "wind_speed": "m/s",
            "rotor_speed": "rad/s",
            "tip_speed_ratio": "1",
            "power": "W",
            "torque": "N*m",
        },
        "air_density_kg_m3": density,
        "rotor_radius_m": radius,
        "swept_area_m2": area,
        "wind_speed_m_s": wind,
        "rotor_speed_rad_s": omega,
        "tip_speed_ratio": lambda_value,
        "wind_power_available_W": available,
        "betz_limit_cp": BETZ_LIMIT_CP,
        "cp_model_status": cp_status,
        "cp_source": cp_source,
        "cp": cp_value,
        "aerodynamic_power_W": extracted,
        "aerodynamic_torque_Nm": torque,
        "aerodynamic_torque_status": torque_status,
        "limits": {
            "wind_zero": wind == 0,
            "rotor_zero": omega == 0,
            "cp_not_supplied": cp_lambda_table is None,
        },
    }
