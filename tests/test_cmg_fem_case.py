import json
import re
import unittest
from pathlib import Path

from mithalbach.cmg_fem_case import (
    build_cmg_2d_geo,
    build_cmg_2d_getdp,
    build_cmg_2d_sample_points,
)

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads(
    (ROOT / "data" / "javanmardi_2024_reference_case.json").read_text(
        encoding="utf-8"
    )
)


class CmgIndependentFemCaseTests(unittest.TestCase):
    def test_geo_contains_all_fourteen_pm_magnets_and_seven_modulator_teeth(self):
        geo = build_cmg_2d_geo(CASE)
        for index in range(4):
            self.assertIn(f'Physical Surface("InnerPM{index:02d}"', geo)
        for index in range(10):
            self.assertIn(f'Physical Surface("OuterPM{index:02d}"', geo)
        for index in range(7):
            self.assertIn(f'Physical Surface("ModulatorTooth{index:02d}"', geo)
        self.assertIn('Physical Surface("InnerPMSlots", 220)', geo)
        self.assertIn('Physical Surface("ModulatorSlots", 320)', geo)
        self.assertIn('Physical Surface("OuterPMSlots", 420)', geo)
        self.assertIn('Physical Curve("OuterBoundary", 9000)', geo)
        self.assertNotIn("Closest", geo)
        self.assertIn("Circle(", geo)
        self.assertIn("Mesh 2;", geo)

    def test_geo_uses_shared_curves_for_a_conformal_polar_mesh(self):
        geo = build_cmg_2d_geo(CASE)
        self.assertGreater(geo.count("Plane Surface("), 300)
        self.assertEqual(geo.count("Curve Loop("), geo.count("Plane Surface("))
        self.assertIn("Physical Curve", geo)
        self.assertNotIn("Closest", geo)

    def test_getdp_global_fixed_and_local_radial_sources_are_distinct(self):
        global_model = build_cmg_2d_getdp(
            CASE, magnetization_pattern="piecewise_global_vector"
        )
        radial_model = build_cmg_2d_getdp(
            CASE, magnetization_pattern="radial_local_components"
        )
        self.assertIn("Type Form1P", global_model)
        self.assertIn("BF_PerpendicularEdge", global_model)
        self.assertIn("hc[InnerPM00] = Vector[", global_model)
        self.assertIn("hc[OuterPM09] = Vector[", global_model)
        self.assertIn("X[] / Sqrt[X[]^2 + Y[]^2]", radial_model)
        self.assertIn("Y[] / Sqrt[X[]^2 + Y[]^2]", radial_model)
        self.assertIn("InnerPMSlots", global_model)
        self.assertIn("ModulatorSlots", global_model)
        self.assertIn("OuterPMSlots", global_model)
        self.assertIn("InnerPMSlots = Region[220];", global_model)
        self.assertIn("ModulatorSlots = Region[320];", global_model)
        self.assertIn("OuterPMSlots = Region[420];", global_model)
        self.assertNotIn("Region[{ 220, 221", global_model)
        self.assertNotIn("Region[{ 320, 321", global_model)
        self.assertNotIn("Region[{ 420, 421", global_model)

    def test_airgap_sample_points_have_exact_physical_radii(self):
        ids, points = build_cmg_2d_sample_points(CASE, samples_per_gap=24)
        self.assertEqual(len(ids), 48)
        self.assertEqual(len(points), 48)
        for index in range(24):
            self.assertAlmostEqual(
                points[index][0] ** 2 + points[index][1] ** 2,
                0.0295 ** 2,
                places=12,
            )
            self.assertAlmostEqual(
                points[24 + index][0] ** 2 + points[24 + index][1] ** 2,
                0.0355 ** 2,
                places=12,
            )
            self.assertEqual(points[index][2], 0.0)

    def test_invalid_magnetization_pattern_and_mesh_sizes_are_rejected(self):
        with self.assertRaises(ValueError):
            build_cmg_2d_getdp(CASE, magnetization_pattern="unverified")
        with self.assertRaises(ValueError):
            build_cmg_2d_geo(CASE, fine_mesh_size_m=0.004, coarse_mesh_size_m=0.001)


if __name__ == "__main__":
    unittest.main()
