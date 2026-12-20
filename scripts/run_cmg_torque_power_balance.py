"""Derive CMG rotor/modulator torque and power consistency from stress contours.

The inner contour encloses the inner rotor. The outer contour encloses the
inner rotor plus the stationary modulator. Therefore the torque on the outer
rotor is the negative of the outer-contour enclosed torque.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "artifacts" / "cmg_axis_separated_convergence.json"
OUTPUT = ROOT / "artifacts" / "cmg_torque_power_balance.json"

INNER_POLE_PAIRS = 2
OUTER_POLE_PAIRS = 5
OMEGA_OUTER_RAD_S = 1.0  # normalized speed, not a machine operating point
OMEGA_INNER_RAD_S = -(OUTER_POLE_PAIRS / INNER_POLE_PAIRS) * OMEGA_OUTER_RAD_S
OMEGA_MODULATOR_RAD_S = 0.0


def finite(name: str, value: object) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def derive_power_balance(inner_enclosed_torque: float, outer_enclosed_torque: float) -> dict:
    """Map enclosed-contour torques to rotor torques and calculate power residual."""
    tau_inner = finite("inner enclosed torque", inner_enclosed_torque)
    tau_outer = finite("outer enclosed torque", outer_enclosed_torque)

    # Inner contour encloses only the inner rotor.
    torque_inner_rotor = tau_inner
    # Outer contour encloses the inner rotor and modulator; its exterior
    # reaction is the torque on the outer rotor.
    torque_outer_rotor = -tau_outer
    # Difference between nested contours isolates the modulator reaction.
    torque_modulator = tau_outer - tau_inner

    action_reaction_sum = (
        torque_inner_rotor + torque_modulator + torque_outer_rotor
    )
    power_inner = torque_inner_rotor * OMEGA_INNER_RAD_S
    power_outer = torque_outer_rotor * OMEGA_OUTER_RAD_S
    power_modulator = torque_modulator * OMEGA_MODULATOR_RAD_S
    power_residual = power_inner + power_outer + power_modulator
    power_scale = max(abs(power_inner), abs(power_outer), 1e-30)

    ratio = (
        None if torque_outer_rotor == 0.0
        else abs(torque_inner_rotor / torque_outer_rotor)
    )
    ideal_ratio = INNER_POLE_PAIRS / OUTER_POLE_PAIRS

    return {
        "enclosed_contour_torques_Nm": {
            "inner_airgap": tau_inner,
            "outer_airgap": tau_outer,
        },
        "rotor_and_modulator_torques_Nm": {
            "inner_rotor": torque_inner_rotor,
            "outer_rotor": torque_outer_rotor,
            "stationary_modulator_reaction": torque_modulator,
        },
        "torque_action_reaction_identity_residual_Nm": action_reaction_sum,
        "kinematics": {
            "inner_pole_pairs": INNER_POLE_PAIRS,
            "outer_pole_pairs": OUTER_POLE_PAIRS,
            "modulator_speed_rad_s": OMEGA_MODULATOR_RAD_S,
            "inner_speed_rad_s": OMEGA_INNER_RAD_S,
            "outer_speed_rad_s": OMEGA_OUTER_RAD_S,
            "speed_ratio_inner_over_outer": OMEGA_INNER_RAD_S / OMEGA_OUTER_RAD_S,
        },
        "mechanical_power_W_at_normalized_speeds": {
            "inner_rotor": power_inner,
            "outer_rotor": power_outer,
            "stationary_modulator": power_modulator,
            "net": power_residual,
        },
        "normalized_power_balance_residual": abs(power_residual) / power_scale,
        "absolute_rotor_torque_ratio": ratio,
        "ideal_kinematic_torque_ratio": ideal_ratio,
        "relative_torque_ratio_deviation": (
            None if ratio is None else abs(ratio - ideal_ratio) / ideal_ratio
        ),
        "interpretation": (
            "Power residual is a numerical/model-consistency diagnostic, not a loss "
            "or efficiency estimate. The torque identity is algebraic because the "
            "modulator torque is obtained by subtracting nested contour integrals."
        ),
    }


def main() -> None:
    if not INPUT.exists():
        raise FileNotFoundError(
            f"Required reviewed-input artifact is missing: {INPUT.relative_to(ROOT)}"
        )
    source = json.loads(INPUT.read_text(encoding="utf-8"))
    results = source.get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("axis convergence artifact has no results list")

    derived = []
    for item in results:
        if item.get("converged") is not True:
            raise ValueError(f"{item.get('label')} is not a converged PCG result")
        if not math.isfinite(float(item.get("pcg_relative_residual", math.nan))):
            raise ValueError(f"{item.get('label')} has a non-finite PCG residual")
        gaps = item["gap_torque"]
        inner = gaps["inner"]["mean_signed_torque_Nm"]
        outer = gaps["outer"]["mean_signed_torque_Nm"]
        derived.append({
            "source_label": item["label"],
            "mesh": {
                "radial_cells": item["radial_cells"],
                "angular_cells": item["angular_cells"],
            },
            "pcg_relative_residual": item["pcg_relative_residual"],
            **derive_power_balance(inner, outer),
        })

    report = {
        "schema_version": 1,
        "study": "CMG nested Maxwell-stress torque and kinematic power consistency",
        "input_artifact": str(INPUT.relative_to(ROOT)),
        "input_sha256": source.get("input_sha256"),
        "model_scope": source.get("model_scope"),
        "evidence_status": "DERIVED_FROM_AXIS_CONVERGENCE_ARTIFACT",
        "results": derived,
        "warning": (
            "The phase and radial-alternating magnetization remain diagnostic assumptions. "
            "Normalized speeds are used only to test the stationary-modulator kinematic "
            "power relation. This does not establish real-machine efficiency, losses, "
            "or experimentally validated torque."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "results": [
            {
                "label": item["source_label"],
                "inner_rotor_torque_Nm": item["rotor_and_modulator_torques_Nm"]["inner_rotor"],
                "outer_rotor_torque_Nm": item["rotor_and_modulator_torques_Nm"]["outer_rotor"],
                "modulator_reaction_Nm": item["rotor_and_modulator_torques_Nm"]["stationary_modulator_reaction"],
                "inner_power_W": item["mechanical_power_W_at_normalized_speeds"]["inner_rotor"],
                "outer_power_W": item["mechanical_power_W_at_normalized_speeds"]["outer_rotor"],
                "power_balance_residual": item["normalized_power_balance_residual"],
                "torque_ratio": item["absolute_rotor_torque_ratio"],
                "ideal_ratio_deviation": item["relative_torque_ratio_deviation"],
            }
            for item in derived
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
