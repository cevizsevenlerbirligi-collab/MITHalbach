import json
import math
import unittest
from pathlib import Path

import numpy as np

from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.polar_field_2d import build_polar_material_map


ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = json.loads(
    (ROOT / "data" / "javanmardi_2024_reference_case.json").read_text(
        encoding="utf-8"
    )
)


class Javanmardi2024BenchmarkGeometryTests(unittest.TestCase):
    def test_sector_count_and_material_radii(self):
        sectors, metadata = build_javanmardi_2024_sectors(BENCHMARK, 0.1)
        self.assertEqual(len(sectors), 1 + 1 + 4 + 7 + 10 + 1)
        self.assertEqual(metadata["magnetization_scenario"],
                         "radial_alternating_assumed_not_source_confirmed")
        ids = {item["sector_id"] for item in sectors}
        self.assertIn("shaft", ids)
        self.assertIn("inner_back_iron", ids)
        self.assertIn("outer_back_iron", ids)
        self.assertIn("modulator_tooth_06", ids)
        self.assertIn("inner_pm_03", ids)
        self.assertIn("outer_pm_09", ids)

    def test_radial_polarity_alternates_and_rotor_rotation_moves_both(self):
        base, _ = build_javanmardi_2024_sectors(BENCHMARK, 0.1)
        moved, _ = build_javanmardi_2024_sectors(
            BENCHMARK, 0.1, inner_rotor_angle_rad=0.2
        )
        inner_base = [x for x in base if x["sector_id"].startswith("inner_pm_")]
        inner_moved = [x for x in moved if x["sector_id"].startswith("inner_pm_")]
        self.assertAlmostEqual(
            (inner_base[1]["magnetization_angle_rad"]
             - inner_base[0]["magnetization_angle_rad"]) % (2 * math.pi),
            3 * math.pi / 2,
        )
        self.assertAlmostEqual(
            moved[2]["theta_center_rad"] - base[2]["theta_center_rad"], 0.2
        )
        self.assertAlmostEqual(
            inner_moved[0]["magnetization_angle_rad"]
            - inner_base[0]["magnetization_angle_rad"], 0.2
        )

    def test_reference_geometry_builds_nonoverlapping_material_map(self):
        sectors, _ = build_javanmardi_2024_sectors(BENCHMARK, 0.1)
        material = build_polar_material_map(0.1, 200, 512, sectors)
        self.assertEqual(material["mu_r"].shape, (200, 512))
        self.assertTrue(np.all(np.isfinite(material["mu_r"])))
        self.assertAlmostEqual(float(np.max(material["mu_r"])), 2000.0)
        self.assertAlmostEqual(float(np.max(material["remanence_radial_t"]**2
                                            + material["remanence_tangential_t"]**2)**0.5),
                               1.0, places=12)

    def test_outer_air_boundary_must_exceed_yoke(self):
        with self.assertRaises(ValueError):
            build_javanmardi_2024_sectors(BENCHMARK, 0.05)


if __name__ == "__main__":
    unittest.main()
