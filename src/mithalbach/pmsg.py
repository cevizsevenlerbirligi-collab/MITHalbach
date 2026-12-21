"""Linear permanent-magnet synchronous generator equations.

Sign convention:
- rotor electrical speed is positive for positive mechanical rotor speed
- iq positive produces positive torque under the implemented 1.5*p*psi_f*iq term
- stator equations use the conventional synchronous dq convention
- dq currents and voltages are peak-valued phase-equivalent quantities
"""
from __future__ import annotations

import math


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def electrical_speed_rad_s(pole_pairs: int, rotor_speed_rad_s: float) -> float:
    if isinstance(pole_pairs, bool) or not isinstance(pole_pairs, int) or pole_pairs < 1:
        raise ValueError("pole_pairs must be a positive integer")
    omega = _finite("rotor_speed_rad_s", rotor_speed_rad_s)
    if omega < 0:
        raise ValueError("rotor_speed_rad_s cannot be negative")
    result = float(pole_pairs) * omega
    if not math.isfinite(result):
        raise ValueError("electrical speed is outside the finite numeric range")
    return result


def pmsg_em_voltage_peak_v(
    pole_pairs: int,
    flux_linkage_wb: float,
    rotor_speed_rad_s: float,
) -> float:
    flux = _finite("flux_linkage_wb", flux_linkage_wb)
    if flux < 0:
        raise ValueError("flux_linkage_wb cannot be negative")
    omega_e = electrical_speed_rad_s(pole_pairs, rotor_speed_rad_s)
    result = omega_e * flux
    if not math.isfinite(result):
        raise ValueError("back EMF is outside the finite numeric range")
    return result


def pmsg_torque_nm(
    pole_pairs: int,
    flux_linkage_wb: float,
    i_d_a: float,
    i_q_a: float,
    l_d_h: float,
    l_q_h: float,
) -> float:
    pairs = pole_pairs
    if isinstance(pairs, bool) or not isinstance(pairs, int) or pairs < 1:
        raise ValueError("pole_pairs must be a positive integer")
    psi = _finite("flux_linkage_wb", flux_linkage_wb)
    i_d = _finite("i_d_a", i_d_a)
    i_q = _finite("i_q_a", i_q_a)
    l_d = _finite("l_d_h", l_d_h)
    l_q = _finite("l_q_h", l_q_h)
    if psi < 0 or l_d < 0 or l_q < 0:
        raise ValueError("flux_linkage and inductances must be non-negative")
    result = 1.5 * pairs * (psi * i_q + (l_d - l_q) * i_d * i_q)
    if not math.isfinite(result):
        raise ValueError("electromagnetic torque is outside the finite numeric range")
    return result


def pmsg_dq_operating_point(
    *,
    pole_pairs: int,
    flux_linkage_wb: float,
    rotor_speed_rad_s: float,
    i_d_a: float,
    i_q_a: float,
    l_d_h: float,
    l_q_h: float,
    r_s_ohm: float,
) -> dict:
    rotor_speed = _finite("rotor_speed_rad_s", rotor_speed_rad_s)
    omega_e = electrical_speed_rad_s(pole_pairs, rotor_speed_rad_s)
    i_d = _finite("i_d_a", i_d_a)
    i_q = _finite("i_q_a", i_q_a)
    l_d = _finite("l_d_h", l_d_h)
    l_q = _finite("l_q_h", l_q_h)
    r_s = _finite("r_s_ohm", r_s_ohm)
    psi = _finite("flux_linkage_wb", flux_linkage_wb)
    if r_s < 0 or l_d < 0 or l_q < 0 or psi < 0:
        raise ValueError("Resistance, inductances and flux linkage must be non-negative")

    # Steady-state convention for constant dq currents:
    # v_d = R_s i_d - omega_e L_q i_q
    # v_q = R_s i_q + omega_e (L_d i_d + psi_f)
    v_d = r_s * i_d - omega_e * l_q * i_q
    v_q = r_s * i_q + omega_e * (l_d * i_d + psi)
    torque = pmsg_torque_nm(
        pole_pairs, psi, i_d, i_q, l_d, l_q
    )
    copper_loss = 1.5 * r_s * (i_d * i_d + i_q * i_q)
    electrical_power = 1.5 * (v_d * i_d + v_q * i_q)
    converted_mechanical_power = rotor_speed * torque
    power_balance_residual = (
        electrical_power - converted_mechanical_power - copper_loss
    )
    if not all(math.isfinite(value) for value in (
        v_d, v_q, torque, copper_loss, electrical_power,
        converted_mechanical_power, power_balance_residual,
    )):
        raise ValueError("PMSG inputs produced a non-finite result")
    return {
        "evidence_status": "LINEAR_DQ_MODEL_IMPLEMENTED_NOT_GENERATOR_VALIDATED",
        "sign_convention": "positive iq and positive psi produce positive torque",
        "units": {
            "omega_e": "rad/s electrical",
            "voltage": "V",
            "current": "A",
            "torque": "N*m",
            "power": "W",
        },
        "pole_pairs": pole_pairs,
        "omega_e_rad_s": omega_e,
        "v_d_v": v_d,
        "v_q_v": v_q,
        "electromagnetic_torque_Nm": torque,
        "copper_loss_W": copper_loss,
        "electrical_power_W": electrical_power,
        "converted_mechanical_power_W": converted_mechanical_power,
        "steady_state_power_balance_residual_W": power_balance_residual,
        "dq_current_convention": "peak-valued balanced three-phase currents",
        "assumptions": [
            "linear dq axes",
            "sinusoidal flux linkage",
            "constant rotor speed",
            "steady-state current variables",
            "three-phase power uses the 3/2 dq scaling",
            "no iron, eddy-current, thermal or converter losses",
        ],
    }
