import math
import unittest

from mithalbach.cmg_operating_state import build_cmg_operating_state


class CmgOperatingStateTests(unittest.TestCase):
    def test_stationary_modulator_speed_and_phase_constraints(self):
        wi = 100.0 * 2.0 * math.pi / 60.0
        state = build_cmg_operating_state(
            time_s=1.25,
            inner_rotor_speed_rad_s=wi,
            modulator_speed_rad_s=0.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        speeds = state["rotor_speeds_rad_s"]
        self.assertAlmostEqual(speeds["outer"], -40.0 * 2.0 * math.pi / 60.0)
        self.assertAlmostEqual(speeds["inner"] / speeds["outer"], -2.5)
        self.assertLess(abs(state["kinematic_phase_residual_rad"]), 1e-12)

    def test_moving_modulator_speed_is_included(self):
        state = build_cmg_operating_state(
            time_s=2.0,
            inner_rotor_speed_rad_s=0.0,
            modulator_speed_rad_s=1.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        self.assertAlmostEqual(state["rotor_speeds_rad_s"]["outer"], 1.4)
        self.assertAlmostEqual(state["rotor_angles_rad"]["outer"], 2.8)
        self.assertLess(abs(state["kinematic_phase_residual_rad"]), 1e-12)

    def test_phase_offsets_are_preserved(self):
        state = build_cmg_operating_state(
            time_s=0.5,
            inner_rotor_speed_rad_s=2.0,
            modulator_speed_rad_s=0.25,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
            reference_inner_angle_rad=0.1,
            reference_outer_angle_rad=-0.2,
            reference_modulator_angle_rad=0.3,
        )
        self.assertAlmostEqual(state["rotor_angles_rad"]["inner"], 1.1)
        self.assertAlmostEqual(state["rotor_angles_rad"]["modulator"], 0.425)
        self.assertLess(abs(state["kinematic_phase_residual_rad"]), 1e-12)

    def test_negative_time_and_nonfinite_inputs_are_rejected(self):
        base = dict(
            inner_rotor_speed_rad_s=1.0,
            modulator_speed_rad_s=0.0,
            inner_pole_pairs=2,
            outer_pole_pairs=5,
            modulator_tooth_count=7,
        )
        for time_s in (-1.0, float("nan"), float("inf"), True):
            with self.subTest(time_s=time_s), self.assertRaises(ValueError):
                build_cmg_operating_state(time_s=time_s, **base)


if __name__ == "__main__":
    unittest.main()
