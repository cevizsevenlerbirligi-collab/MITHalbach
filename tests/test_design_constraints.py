import unittest

from mithalbach.design_constraints import validate_halbach_design, _oriented_box_radial_bounds
import numpy as np
from itertools import product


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

    def test_rotated_obb_projection_bounds_contain_all_corners(self):
        angle_y = 0.63
        angle_z = -0.41
        rotation_y = np.array([
            [np.cos(angle_y), 0.0, np.sin(angle_y)],
            [0.0, 1.0, 0.0],
            [-np.sin(angle_y), 0.0, np.cos(angle_y)],
        ])
        rotation_z = np.array([
            [np.cos(angle_z), -np.sin(angle_z), 0.0],
            [np.sin(angle_z), np.cos(angle_z), 0.0],
            [0.0, 0.0, 1.0],
        ])
        rotation = rotation_z @ rotation_y
        center = np.array([0.031, -0.017, 0.043])
        dimensions = np.array([0.021, 0.006, 0.013])
        magnet = {
            "center_m": center,
            "dimensions_m": dimensions,
            "rotation_global_from_local": rotation,
        }
        radial_min, radial_max, z_min, z_max = _oriented_box_radial_bounds(magnet)
        half = dimensions / 2.0
        signs = np.asarray(list(product((-1.0, 1.0), repeat=3)))
        corners = (signs * half) @ rotation.T + center
        corner_radii = np.linalg.norm(corners[:, :2], axis=1)
        self.assertLessEqual(radial_min, float(np.min(corner_radii)) + 1e-12)
        self.assertGreaterEqual(radial_max, float(np.max(corner_radii)) - 1e-12)
        z_extent = float(np.sum(np.abs(rotation[2, :]) * half))
        self.assertAlmostEqual(z_min, center[2] - z_extent)
        self.assertAlmostEqual(z_max, center[2] + z_extent)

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

    def test_continuous_target_region_overlap_rejected_even_if_samples_miss(self):
        target = {
            "r_min_m": 0.03, "r_max_m": 0.05,
            "z_min_m": 0.02, "z_max_m": 0.04,
        }
        with self.assertRaisesRegex(ValueError, "Continuous conservative clearance"):
            validate_halbach_design(
                [self.ring], target, self.leakage,
                target_resolution=(2, 4, 2), leakage_resolution=(2, 8, 2),
            )

    def test_continuous_leakage_region_overlap_rejected(self):
        leakage = {
            "r_min_m": 0.03, "r_max_m": 0.05,
            "z_min_m": 0.02, "z_max_m": 0.04,
        }
        with self.assertRaisesRegex(ValueError, "Continuous conservative clearance"):
            validate_halbach_design(
                [self.ring], self.target, leakage,
                target_resolution=(2, 8, 2), leakage_resolution=(2, 4, 2),
            )

    def test_radial_overlap_but_axial_separation_passes(self):
        leakage = {
            "r_min_m": 0.03, "r_max_m": 0.05,
            "z_min_m": 0.05, "z_max_m": 0.06,
        }
        result = validate_halbach_design(
            [self.ring], self.target, leakage,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        self.assertTrue(result["hard_gates"]["leakage_continuous_conservative_clearance"])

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
