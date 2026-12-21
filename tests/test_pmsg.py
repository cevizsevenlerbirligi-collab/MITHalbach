from __future__ import annotations

import unittest

from mithalbach.pmsg import (
    electrical_speed_rad_s,
    pmsg_dq_operating_point,
    pmsg_em_voltage_peak_v,
    pmsg_torque_nm,
)


class PmsgModelTests(unittest.TestCase):
    def test_electrical_speed_and_em_voltage(self):
        omega_e = electrical_speed_rad_s(4, 10.0)
        self.assertAlmostEqual(omega_e, 40.0)
        self.assertAlmostEqual(pmsg_em_voltage_peak_v(4, 0.2, 10.0), 8.0)

    def test_surface_pmsm_zero_d_axis_torque(self):
        torque = pmsg_torque_nm(
            pole_pairs=4,
            flux_linkage_wb=0.2,
            i_d_a=0.0,
            i_q_a=10.0,
            l_d_h=0.01,
            l_q_h=0.01,
        )
        self.assertAlmostEqual(torque, 1.5 * 4 * 0.2 * 10.0)

    def test_dq_operating_point_is_dimensionally_consistent(self):
        result = pmsg_dq_operating_point(
            pole_pairs=4,
            flux_linkage_wb=0.2,
            rotor_speed_rad_s=10.0,
            i_d_a=0.0,
            i_q_a=10.0,
            l_d_h=0.01,
            l_q_h=0.01,
            r_s_ohm=0.1,
        )
        self.assertAlmostEqual(result["omega_e_rad_s"], 40.0)
        self.assertAlmostEqual(result["v_d_v"], -4.0)
        self.assertAlmostEqual(result["v_q_v"], 1.0 + 8.0)
        self.assertGreater(result["electromagnetic_torque_Nm"], 0)
        self.assertGreater(result["copper_loss_W"], 0)

    def test_dq_power_balance_includes_reluctance_torque_and_copper_loss(self):
        result = pmsg_dq_operating_point(
            pole_pairs=4,
            flux_linkage_wb=0.2,
            rotor_speed_rad_s=10.0,
            i_d_a=-3.0,
            i_q_a=7.0,
            l_d_h=0.015,
            l_q_h=0.010,
            r_s_ohm=0.12,
        )
        expected_torque = 1.5 * 4 * (
            0.2 * 7.0 + (0.015 - 0.010) * -3.0 * 7.0
        )
        expected_mechanical_power = expected_torque * 10.0
        self.assertAlmostEqual(
            result["electromagnetic_torque_Nm"], expected_torque
        )
        self.assertAlmostEqual(
            result["converted_mechanical_power_W"], expected_mechanical_power
        )
        self.assertAlmostEqual(
            result["electrical_power_W"],
            expected_mechanical_power + result["copper_loss_W"],
        )
        self.assertAlmostEqual(
            result["steady_state_power_balance_residual_W"], 0.0, places=12
        )

    def test_negative_speed_rejected(self):
        with self.assertRaises(ValueError):
            electrical_speed_rad_s(4, -1.0)

    def test_boolean_and_overflowing_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            electrical_speed_rad_s(4, True)
        with self.assertRaisesRegex(ValueError, "outside the finite numeric range"):
            electrical_speed_rad_s(10**308, 10.0)


if __name__ == "__main__":
    unittest.main()
