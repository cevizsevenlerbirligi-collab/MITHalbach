import unittest

from mithalbach.design_constraints import validate_halbach_design


class DesignConstraintTests(unittest.TestCase):
    def setUp(self):
        self.ring = {
            "ring_id": "R", "count": 8, "radius_m": 0.04,
            "z_center_m": 0.03, "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_magnitude_Am": 1.15,
            "pattern": "ideal_dipole_halbach",
        }
        self.target = {"r_min_m": 0.0, "r_max_m": 0.01, "z_min_m": -0.005, "z_max_m": 0.005}
        self.leakage = {"r_min_m": 0.07, "r_max_m": 0.08, "z_min_m": -0.005, "z_max_m": 0.005}

    def test_valid_design_passes_preflight(self):
        result = validate_halbach_design(
            [self.ring], self.target, self.leakage,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        self.assertEqual(result["evidence_status"], "VIRTUAL_DESIGN_PREFLIGHT_PASSED")
        self.assertEqual(result["magnet_count"], 8)
        self.assertTrue(all(result["hard_gates"].values()))

    def test_overlapping_target_and_leakage_regions_rejected(self):
        overlapping = dict(self.leakage, r_min_m=0.005, r_max_m=0.02)
        with self.assertRaisesRegex(ValueError, "regions overlap"):
            validate_halbach_design([self.ring], self.target, overlapping)

    def test_duplicate_ring_ids_rejected(self):
        duplicate = dict(self.ring, count=8, z_center_m=0.06)
        with self.assertRaisesRegex(ValueError, "ring_id values must be unique"):
            validate_halbach_design([self.ring, duplicate], self.target, self.leakage)

    def test_quadrature_inside_magnet_rejected(self):
        ring = dict(self.ring, radius_m=0.01, z_center_m=0.0)
        target = {"r_min_m": 0.0, "r_max_m": 0.015, "z_min_m": -0.01, "z_max_m": 0.01}
        with self.assertRaises(ValueError):
            validate_halbach_design(
                [ring], target, self.leakage,
                target_resolution=(3, 12, 3), leakage_resolution=(2, 8, 2),
            )


if __name__ == "__main__":
    unittest.main()
