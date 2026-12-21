"""Lightweight lumped-parameter thermal-node equations."""
from __future__ import annotations

import math


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def steady_temperature_k(
    *,
    heat_source_w: float,
    thermal_resistance_k_per_w: float,
    ambient_temperature_k: float,
) -> float:
    heat = _finite("heat_source_w", heat_source_w)
    resistance = _finite("thermal_resistance_k_per_w", thermal_resistance_k_per_w)
    ambient = _finite("ambient_temperature_k", ambient_temperature_k)
    if heat < 0:
        raise ValueError("heat_source_w cannot be negative")
    if resistance < 0:
        raise ValueError("thermal_resistance_k_per_w cannot be negative")
    if ambient <= 0:
        raise ValueError("ambient_temperature_k must be positive")
    result = ambient + heat * resistance
    if not math.isfinite(result):
        raise ValueError("steady temperature is outside the finite numeric range")
    return result


def lumped_temperature_step_k(
    *,
    temperature_k: float,
    heat_source_w: float,
    thermal_resistance_k_per_w: float,
    thermal_capacitance_j_per_k: float,
    ambient_temperature_k: float,
    time_step_s: float,
) -> dict:
    temperature = _finite("temperature_k", temperature_k)
    heat = _finite("heat_source_w", heat_source_w)
    resistance = _finite("thermal_resistance_k_per_w", thermal_resistance_k_per_w)
    capacitance = _finite("thermal_capacitance_j_per_k", thermal_capacitance_j_per_k)
    ambient = _finite("ambient_temperature_k", ambient_temperature_k)
    dt = _finite("time_step_s", time_step_s)
    if temperature <= 0 or ambient <= 0 or capacitance <= 0 or dt < 0:
        raise ValueError("Temperature, capacitance and time step must satisfy positive/valid limits")
    if heat < 0 or resistance < 0:
        raise ValueError("Heat source and thermal resistance must be non-negative")
    if resistance == 0:
        raise ValueError(
            "thermal_resistance_k_per_w must be positive for a dynamic step"
        )
    time_constant = resistance * capacitance
    if not math.isfinite(time_constant):
        raise ValueError("Thermal time constant is outside the finite numeric range")
    if dt > 2.0 * time_constant:
        raise ValueError(
            "time_step_s exceeds the explicit Euler stability limit of 2*R_th*C_th"
        )

    cooling_term = (temperature - ambient) / resistance
    derivative_k_per_s = (heat - cooling_term) / capacitance
    next_temperature = temperature + dt * derivative_k_per_s
    if not all(math.isfinite(value) for value in (
        cooling_term, derivative_k_per_s, next_temperature,
    )):
        raise ValueError("Thermal inputs produced a non-finite result")
    if next_temperature <= 0:
        raise ValueError("Requested thermal step produces a nonphysical non-positive temperature")
    steady = steady_temperature_k(
        heat_source_w=heat,
        thermal_resistance_k_per_w=resistance,
        ambient_temperature_k=ambient,
    )
    return {
        "evidence_status": "LINEAR_LUMPED_THERMAL_STEP_NOT_THERMALLY_VALIDATED",
        "method": "explicit Euler of C_th dT/dt = P_loss - (T-Tamb)/R_th",
        "temperature_k": next_temperature,
        "steady_temperature_k": steady,
        "temperature_derivative_k_per_s": derivative_k_per_s,
        "cooling_power_w": cooling_term,
        "assumptions": [
            "single lumped node",
            "linear constant thermal resistance",
            "constant heat source over timestep",
            "no radiation, spatial field or temperature-dependent properties",
        ],
    }
