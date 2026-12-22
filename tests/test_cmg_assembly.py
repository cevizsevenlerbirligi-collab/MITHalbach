import json
import math
import unittest
from pathlib import Path

from mithalbach.cmg_assembly import build_cmg_3d_assembly


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = json.loads(
    (ROOT / "data" / "javanmardi_2024_reference_case.json").read_text(
        encoding="utf-8"
    )
)


class CmgAssemblyGeometryTests(unittest.TestCase):
    def test_assembly_extrudes_every_solver_sector_and_preserves_magnets(self):
        assembly = build_cmg_3d_assembly(BENCHMARK, axial_length_m=0.02)
        components = assembly["components"]
        self.assertEqual(len(components), 24)
        self.assertEqual(
            sum(item["component_type"] == "permanent_magnet" for item in components),
            14,
        )
        self.assertEqual(
            sum(item["component_type"] == "modulator_tooth" for item in components),
            7,
        )
        for component in components:
            geometry = component["geometry"]
            self.assertAlmostEqual(geometry["z_max_m"] - geometry["z_min_m"], 0.02)
            self.assertGreater(geometry["r_outer_m"], geometry["r_inner_m"])
        magnets = [
            item for item in components
            if item["component_type"] == "permanent_magnet"
        ]
        for magnet in magnets:
            vector = magnet["material"]["magnetization_unit_vector_xy"]
            self.assertAlmostEqual(math.hypot(vector[0], vector[1]), 1.0)
            self.assertEqual(vector[2], 0.0)

    def test_rotor_back_iron_and_shaft_belong_to_the_correct_kinematic_groups(self):
        assembly = build_cmg_3d_assembly(BENCHMARK, axial_length_m=0.02)
        groups = {
            item["component_id"]: item["kinematic_group"]
            for item in assembly["components"]
        }
        self.assertEqual(groups["shaft"], "inner_rotor")
        self.assertEqual(groups["inner_back_iron"], "inner_rotor")
        self.assertEqual(groups["outer_back_iron"], "outer_rotor")
        self.assertEqual(groups["modulator_tooth_00"], "stationary_modulator")

    def test_axial_length_is_explicitly_assumed_not_source_data(self):
        assembly = build_cmg_3d_assembly(BENCHMARK, axial_length_m=0.025)
        self.assertEqual(
            assembly["axial_length"]["provenance"],
            "EXPLICIT_CALLER_ASSUMPTION_NOT_SPECIFIED_BY_2024_SOURCE",
        )
        self.assertFalse(assembly["model_scope"]["3d_electromagnetic_solution"])

    def test_rotor_angles_propagate_to_geometry_and_magnetization(self):
        assembly = build_cmg_3d_assembly(
            BENCHMARK, axial_length_m=0.02, inner_rotor_angle_rad=0.2
        )
        magnet = next(
            item for item in assembly["components"]
            if item["component_id"] == "inner_pm_00"
        )
        self.assertAlmostEqual(magnet["geometry"]["theta_center_rad"], 0.2)
        self.assertAlmostEqual(
            magnet["material"]["magnetization_angle_global_rad"], 0.2
        )

    def test_invalid_axial_length_is_rejected(self):
        for value in (0.0, -0.01, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_cmg_3d_assembly(BENCHMARK, axial_length_m=value)


if __name__ == "__main__":
    unittest.main()
