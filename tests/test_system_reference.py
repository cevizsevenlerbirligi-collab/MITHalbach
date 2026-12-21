from __future__ import annotations

import unittest

from mithalbach.system_reference import reference_system


class SystemReferenceTests(unittest.TestCase):
    def test_reference_chain_is_complete_and_ordered(self):
        system = reference_system()
        ids = [item["component_id"] for item in system["components"]]
        expected = [
            "wind_source", "hawt", "cmg", "pmsg", "rectifier",
            "dc_link", "dc_dc", "mppt", "load",
        ]
        self.assertEqual(ids, expected)
        self.assertEqual(system["schema_version"], "1")

    def test_missing_parameters_remain_explicit(self):
        system = reference_system()
        components = {item["component_id"]: item for item in system["components"]}
        turbine = components["hawt"]
        for parameter in turbine["parameters"]:
            self.assertIsNone(parameter["value"])
            self.assertEqual(parameter["status"], "MISSING_INPUT")
        pmsg = components["pmsg"]
        pole_pairs = next(
            item for item in pmsg["parameters"] if item["name"] == "pole_pairs"
        )
        self.assertIsNone(pole_pairs["value"])

    def test_known_cmg_kinematic_reference_is_preserved(self):
        system = reference_system()
        cmg = next(
            item for item in system["components"] if item["component_id"] == "cmg"
        )
        parameters = {item["name"]: item for item in cmg["parameters"]}
        self.assertEqual(parameters["inner_pole_pairs"]["value"], 2)
        self.assertEqual(parameters["outer_pole_pairs"]["value"], 5)
        self.assertEqual(parameters["modulator_segments"]["value"], 7)
        self.assertEqual(parameters["speed_ratio_inner_over_outer"]["value"], -2.5)


if __name__ == "__main__":
    unittest.main()
