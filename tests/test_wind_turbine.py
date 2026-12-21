from __future__ import annotations

import math
import unittest

from mithalbach.wind_turbine import (
    BETZ_LIMIT_CP,
    evaluate_wind_operating_point,
    swept_area_m2,
    tip_speed_ratio,
    wind_power_w,
)


class WindOperatingPointTests(unittest.TestCase):
    def test_wind_power_and_tip_speed_ratio(self):
        area = swept_area_m2(2.0)
        self.assertAlmostEqual(area, math.pi * 4.0)
        power = wind_power_w(1.225, 2.0, 10.0)
        self.assertAlmostEqual(power, 0.5 * 1.225 * area * 1000.0)
        self.assertAlmostEqual(tip_speed_ratio(2.0, 5.0, 10.0), 1.0)

    def test_missing_cp_model_is_explicit(self):
        result = evaluate_wind_operating_point(
            air_density_kg_m3=1.225,
            rotor_radius_m=2.0,
            wind_speed_m_s=10.0,
            rotor_speed_rad_s=5.0,
        )
        self.assertEqual(result["cp_model_status"], "NOT_PROVIDED")
        self.assertIsNone(result["cp"])
        self.assertIsNone(result["aerodynamic_power_W"])
        self.assertIsNone(result["aerodynamic_torque_Nm"])

    def test_user_supplied_cp_table_is_used_without_fabrication(self):
        table = {
            "source": "DOCUMENTED_TEST_TABLE",
            "lambda": [0.0, 4.0, 8.0],
            "cp": [0.0, 0.35, 0.25],
        }
        result = evaluate_wind_operating_point(
            air_density_kg_m3=1.225,
            rotor_radius_m=2.0,
            wind_speed_m_s=10.0,
            rotor_speed_rad_s=5.0,
            cp_lambda_table=table,
        )
        self.assertAlmostEqual(result["cp"], 0.0875)
        self.assertGreater(result["aerodynamic_power_W"], 0)
        self.assertGreater(result["aerodynamic_torque_Nm"], 0)
        self.assertLessEqual(result["cp"], BETZ_LIMIT_CP)

    def test_cp_table_does_not_extrapolate_outside_supported_tip_speed_ratio(self):
        table = {
            "source": "DOCUMENTED_TEST_TABLE",
            "lambda": [2.0, 8.0],
            "cp": [0.2, 0.3],
        }
        for rotor_speed in (5.0, 50.0):
            with self.subTest(rotor_speed=rotor_speed), self.assertRaisesRegex(
                ValueError, "outside the supplied Cp table range"
            ):
                evaluate_wind_operating_point(
                    air_density_kg_m3=1.225,
                    rotor_radius_m=2.0,
                    wind_speed_m_s=10.0,
                    rotor_speed_rad_s=rotor_speed,
                    cp_lambda_table=table,
                )

    def test_zero_rotor_speed_does_not_fabricate_aerodynamic_torque(self):
        result = evaluate_wind_operating_point(
            air_density_kg_m3=1.225,
            rotor_radius_m=2.0,
            wind_speed_m_s=10.0,
            rotor_speed_rad_s=0.0,
            cp_lambda_table={
                "source": "DOCUMENTED_TEST_TABLE",
                "lambda": [0.0, 8.0],
                "cp": [0.0, 0.3],
            },
        )
        self.assertEqual(result["aerodynamic_power_W"], 0.0)
        self.assertIsNone(result["aerodynamic_torque_Nm"])
        self.assertEqual(
            result["aerodynamic_torque_status"],
            "UNDEFINED_AT_ZERO_ROTOR_SPEED",
        )

    def test_zero_wind_and_zero_speed_edge_cases(self):
        result = evaluate_wind_operating_point(
            air_density_kg_m3=1.225,
            rotor_radius_m=2.0,
            wind_speed_m_s=0.0,
            rotor_speed_rad_s=0.0,
            cp_lambda_table={
                "source": "DOCUMENTED_TEST_TABLE",
                "lambda": [0.0, 8.0],
                "cp": [0.0, 0.3],
            },
        )
        self.assertEqual(result["tip_speed_ratio"], None)
        self.assertEqual(result["wind_power_available_W"], 0.0)
        self.assertEqual(result["aerodynamic_power_W"], 0.0)
        self.assertIsNone(result["aerodynamic_torque_Nm"])
        self.assertEqual(
            result["aerodynamic_torque_status"],
            "UNDEFINED_AT_ZERO_WIND_SPEED",
        )

    def test_boolean_physical_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "finite number"):
            swept_area_m2(True)


if __name__ == "__main__":
    unittest.main()
