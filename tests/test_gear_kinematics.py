import math
import unittest

from mithalbach.gear_kinematics import (
    kinematic_phase_residual_rad,
    outer_rotor_angle_rad,
    outer_rotor_speed_rad_s,
)


class CoaxialMagneticGearKinematicsTests(unittest.TestCase):
    def test_stationary_modulator_reference_speed_ratio_4_10_poles(self):
        # Four and ten poles correspond to two and five pole pairs.
        inner_speed = 100.0 * 2.0 * math.pi / 60.0
        outer_speed = outer_rotor_speed_rad_s(
            inner_speed, 0.0, 2, 5, 7
        )
        self.assertAlmostEqual(outer_speed, -40.0 * 2.0 * math.pi / 60.0)
        self.assertAlmostEqual(inner_speed / outer_speed, -2.5)

    def test_moving_modulator_speed_is_included(self):
        outer_speed = outer_rotor_speed_rad_s(0.0, 1.0, 2, 5, 7)
        self.assertAlmostEqual(outer_speed, 1.4)

    def test_angle_trajectory_preserves_reference_phase(self):
        theta_o = outer_rotor_angle_rad(
            inner_rotor_angle_rad=0.7,
            modulator_angle_rad=-0.2,
            reference_inner_angle_rad=0.1,
            reference_outer_angle_rad=0.3,
            reference_modulator_angle_rad=0.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        self.assertAlmostEqual(theta_o, -0.22)
        residual = kinematic_phase_residual_rad(
            0.7, theta_o, -0.2,
            reference_inner_angle_rad=0.1,
            reference_outer_angle_rad=0.3,
            reference_modulator_angle_rad=0.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        self.assertAlmostEqual(residual, 0.0, places=12)

    def test_stationary_modulator_phase_constraint(self):
        theta_o = outer_rotor_angle_rad(
            1.25, 0.0,
            reference_inner_angle_rad=0.0,
            reference_outer_angle_rad=0.0,
            reference_modulator_angle_rad=0.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        self.assertAlmostEqual(theta_o, -0.5)
        self.assertAlmostEqual(
            kinematic_phase_residual_rad(
                1.25, theta_o, 0.0,
                reference_inner_angle_rad=0.0,
                reference_outer_angle_rad=0.0,
                reference_modulator_angle_rad=0.0,
                inner_pole_pairs=2,
                outer_pole_pairs=5,
                modulator_tooth_count=7,
            ),
            0.0,
            places=12,
        )

    def test_invalid_pole_pair_counts_and_nonfinite_speeds_are_rejected(self):
        with self.assertRaises(ValueError):
            outer_rotor_speed_rad_s(1.0, 0.0, 0, 5, 7)
        with self.assertRaises(ValueError):
            outer_rotor_speed_rad_s(1.0, 0.0, True, 5, 7)
        with self.assertRaises(ValueError):
            outer_rotor_speed_rad_s(float("nan"), 0.0, 2, 5, 7)


if __name__ == "__main__":
    unittest.main()
