from __future__ import annotations

import unittest

from mithalbach.mppt import optimal_torque_gain, optimal_torque_reference


class MpptTests(unittest.TestCase):
    def test_optimal_torque_gain_dimension_and_reference(self):
        gain = optimal_torque_gain(
            air_density_kg_m3=1.225,
            rotor_radius_m=2.0,
            cp_max=0.4,
            lambda_opt=8.0,
        )
        self.assertGreater(gain, 0)
        reference = optimal_torque_reference(gain, 5.0)
        self.assertAlmostEqual(reference, gain * 25.0)

    def test_invalid_cp_and_lambda_rejected(self):
        with self.assertRaises(ValueError):
            optimal_torque_gain(
                air_density_kg_m3=1.225,
                rotor_radius_m=2.0,
                cp_max=0.7,
                lambda_opt=8.0,
            )
        with self.assertRaises(ValueError):
            optimal_torque_gain(
                air_density_kg_m3=1.225,
                rotor_radius_m=2.0,
                cp_max=0.4,
                lambda_opt=0.0,
            )

    def test_boolean_and_overflowing_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            optimal_torque_gain(
                air_density_kg_m3=True,
                rotor_radius_m=2.0,
                cp_max=0.4,
                lambda_opt=8.0,
            )
        with self.assertRaisesRegex(ValueError, "outside the finite numeric range"):
            optimal_torque_reference(1e308, 10.0)


if __name__ == "__main__":
    unittest.main()
