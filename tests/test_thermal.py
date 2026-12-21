from __future__ import annotations

import unittest

from mithalbach.thermal import lumped_temperature_step_k, steady_temperature_k


class ThermalTests(unittest.TestCase):
    def test_steady_temperature_energy_balance(self):
        temperature = steady_temperature_k(
            heat_source_w=100.0,
            thermal_resistance_k_per_w=0.5,
            ambient_temperature_k=293.15,
        )
        self.assertAlmostEqual(temperature, 343.15)

    def test_lumped_step_approaches_steady_state(self):
        result = lumped_temperature_step_k(
            temperature_k=293.15,
            heat_source_w=100.0,
            thermal_resistance_k_per_w=0.5,
            thermal_capacitance_j_per_k=100.0,
            ambient_temperature_k=293.15,
            time_step_s=1.0,
        )
        self.assertAlmostEqual(result["cooling_power_w"], 0.0)
        self.assertAlmostEqual(result["temperature_derivative_k_per_s"], 1.0)
        self.assertAlmostEqual(result["temperature_k"], 294.15)
        self.assertAlmostEqual(result["steady_temperature_k"], 343.15)

    def test_invalid_thermal_inputs_rejected(self):
        with self.assertRaises(ValueError):
            steady_temperature_k(
                heat_source_w=-1.0,
                thermal_resistance_k_per_w=0.5,
                ambient_temperature_k=293.15,
            )
        with self.assertRaises(ValueError):
            lumped_temperature_step_k(
                temperature_k=293.15,
                heat_source_w=100.0,
                thermal_resistance_k_per_w=0.5,
                thermal_capacitance_j_per_k=0.0,
                ambient_temperature_k=293.15,
                time_step_s=1.0,
            )

    def test_boolean_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            steady_temperature_k(
                heat_source_w=True,
                thermal_resistance_k_per_w=0.1,
                ambient_temperature_k=293.15,
            )

    def test_explicit_step_rejects_zero_resistance_and_unstable_time_step(self):
        shared = {
            "temperature_k": 300.0,
            "heat_source_w": 100.0,
            "thermal_capacitance_j_per_k": 100.0,
            "ambient_temperature_k": 293.15,
        }
        with self.assertRaisesRegex(ValueError, "must be positive for a dynamic step"):
            lumped_temperature_step_k(
                **shared,
                thermal_resistance_k_per_w=0.0,
                time_step_s=1.0,
            )
        with self.assertRaisesRegex(ValueError, "explicit Euler stability limit"):
            lumped_temperature_step_k(
                **shared,
                thermal_resistance_k_per_w=0.5,
                time_step_s=100.1,
            )


if __name__ == "__main__":
    unittest.main()
