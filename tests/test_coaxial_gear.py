import math
import unittest

from mithalbach.coaxial_gear import (
    CoaxialGearTopology,
    evaluate_gear_operating_point,
    evaluate_harmonic_torques,
)


class CoaxialGearKinematicsTests(unittest.TestCase):
    def test_modulator_count_and_signed_speed_ratio(self):
        topology = CoaxialGearTopology(4, 10)
        self.assertEqual(topology.modulator_segments, 14)
        self.assertAlmostEqual(topology.signed_inner_over_outer_speed_ratio, -2.5)
        self.assertAlmostEqual(topology.output_over_input_speed_ratio("outer"), -2.5)
        self.assertAlmostEqual(topology.output_over_input_speed_ratio("inner"), -0.4)

    def test_2026_four_two_six_reference_ratio(self):
        topology = CoaxialGearTopology(4, 2, 6)
        self.assertAlmostEqual(topology.output_over_input_speed_ratio("inner"), -2.0)

    def test_existing_candidate_speed_increase_conventions(self):
        candidates = [
            (CoaxialGearTopology(3, 14, 17), -14 / 3),
            (CoaxialGearTopology(4, 23, 27), -23 / 4),
        ]
        for topology, expected in candidates:
            self.assertAlmostEqual(
                topology.output_over_input_speed_ratio("outer"), expected
            )

    def test_modulator_count_must_match_pole_pairs(self):
        with self.assertRaises(ValueError):
            CoaxialGearTopology(4, 10, 13)

    def test_outer_input_speed_increase_and_power_balance(self):
        topology = CoaxialGearTopology(4, 10)
        result = evaluate_gear_operating_point(
            topology, "outer", input_speed_rpm=40.0,
            input_torque_nm=10.0, efficiency=0.95
        )
        self.assertEqual(result.output_rotor, "inner")
        self.assertAlmostEqual(result.output_speed_rpm, -100.0)
        self.assertAlmostEqual(result.output_torque_magnitude_nm, 3.8)
        self.assertAlmostEqual(result.input_power_w, 10 * 40 * 2 * math.pi / 60)
        self.assertAlmostEqual(result.output_power_w, 0.95 * result.input_power_w)
        self.assertAlmostEqual(result.loss_power_w, 0.05 * result.input_power_w)
        self.assertAlmostEqual(result.synchronous_phase_rate_rad_s, 0.0, places=12)
        self.assertAlmostEqual(result.power_balance_residual_w, 0.0, places=12)
        self.assertLess(result.output_torque_signed_nm, 0.0)

    def test_2024_fundamental_torque_ratio_matches_ideal_topology(self):
        topology = CoaxialGearTopology(4, 10)
        inner_fundamental_nm = 381.89
        outer_fundamental_nm = 952.95
        source_ratio = inner_fundamental_nm / outer_fundamental_nm
        self.assertLess(
            abs(source_ratio - topology.ideal_inner_over_outer_torque_ratio),
            0.001,
        )

    def test_invalid_operating_points_are_rejected(self):
        topology = CoaxialGearTopology(3, 14)
        with self.assertRaises(ValueError):
            evaluate_gear_operating_point(topology, "outer", 0.0, 1.0, 0.95)
        with self.assertRaises(ValueError):
            evaluate_gear_operating_point(topology, "outer", 10.0, -1.0, 0.95)
        with self.assertRaises(ValueError):
            evaluate_gear_operating_point(topology, "outer", 10.0, 1.0, 1.01)

    def test_published_harmonic_torque_waveform(self):
        topology = CoaxialGearTopology(4, 10)
        result = evaluate_harmonic_torques(
            topology,
            inner_angle_rad=0.0,
            outer_angle_rad=math.pi / 20,
            inner_harmonic_amplitudes_nm=[381.89, 1.09, 0.001],
            outer_harmonic_amplitudes_nm=[952.95, 2.88, 0.002],
        )
        self.assertEqual(result["odd_harmonic_orders"], [1, 3, 5])
        self.assertAlmostEqual(result["inner_torque_source_convention_nm"], 380.801)
        self.assertAlmostEqual(result["outer_torque_source_convention_nm"], 950.072)


if __name__ == "__main__":
    unittest.main()
