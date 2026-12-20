"""Unit tests for nested Maxwell-stress torque sign and power mapping."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_cmg_torque_power_balance.py"
SPEC = importlib.util.spec_from_file_location("cmg_power_balance_runner", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load CMG torque/power balance runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class NestedContourTorquePowerTests(unittest.TestCase):
    def test_nested_contour_sign_mapping_and_stationary_modulator(self):
        result = RUNNER.derive_power_balance(-15.0, 37.5)
        torques = result["rotor_and_modulator_torques_Nm"]
        self.assertAlmostEqual(torques["inner_rotor"], -15.0)
        self.assertAlmostEqual(torques["outer_rotor"], -37.5)
        self.assertAlmostEqual(torques["stationary_modulator_reaction"], 52.5)
        self.assertAlmostEqual(result["torque_action_reaction_identity_residual_Nm"], 0.0)
        powers = result["mechanical_power_W_at_normalized_speeds"]
        self.assertAlmostEqual(powers["inner_rotor"], 37.5)
        self.assertAlmostEqual(powers["outer_rotor"], -37.5)
        self.assertAlmostEqual(powers["net"], 0.0)
        self.assertAlmostEqual(result["absolute_rotor_torque_ratio"], 0.4)

    def test_power_residual_tracks_deviation_from_ideal_gear_ratio(self):
        result = RUNNER.derive_power_balance(-15.0, 37.0)
        self.assertGreater(result["normalized_power_balance_residual"], 0.0)
        self.assertAlmostEqual(
            result["normalized_power_balance_residual"],
            result["relative_torque_ratio_deviation"],
            places=12,
        )

    def test_rejects_non_finite_contour_torque(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            RUNNER.derive_power_balance(float("nan"), 10.0)


if __name__ == "__main__":
    unittest.main()
