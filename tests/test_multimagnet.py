import unittest

import numpy as np

from mithalbach.multimagnet import field, field_contributions, validate_system
from mithalbach.prism_analytic import field as single_prism_field


class MultiMagnetTests(unittest.TestCase):
    def setUp(self):
        self.magnet_a = {
            "magnet_id": "A",
            "center_m": [-0.012, 0.0, 0.0],
            "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_global_Am": [0.0, 0.0, 8e5],
        }
        self.magnet_b = {
            "magnet_id": "B",
            "center_m": [0.012, 0.0, 0.0],
            "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_global_Am": [0.0, 0.0, -8e5],
        }
        self.points = np.array([[0.0, 0.0, 0.025], [0.0, 0.015, 0.02]])

    def test_single_magnet_matches_existing_prism_solver(self):
        expected = single_prism_field(
            self.points, self.magnet_a["center_m"], self.magnet_a["dimensions_m"],
            self.magnet_a["magnetization_global_Am"],
        )
        actual = field(self.points, [self.magnet_a])
        np.testing.assert_allclose(actual, expected, rtol=1e-13, atol=1e-15)

    def test_two_magnet_field_is_vector_sum_of_individual_fields(self):
        a = field(self.points, [self.magnet_a])
        b = field(self.points, [self.magnet_b])
        combined = field(self.points, [self.magnet_a, self.magnet_b])
        np.testing.assert_allclose(combined, a + b, rtol=1e-13, atol=1e-15)

    def test_contributions_preserve_magnet_identity(self):
        result = field_contributions(self.points, [self.magnet_a, self.magnet_b])
        self.assertEqual(set(result["contributions_B_T"]), {"A", "B"})
        np.testing.assert_allclose(
            result["total_B_T"],
            result["contributions_B_T"]["A"] + result["contributions_B_T"]["B"],
        )

    def test_volume_integral_solver_available(self):
        analytic = field(self.points, [self.magnet_a, self.magnet_b], solver="analytic")
        volume = field(
            self.points, [self.magnet_a, self.magnet_b],
            solver="volume_integral", order=16,
        )
        np.testing.assert_allclose(volume, analytic, rtol=2e-8, atol=1e-12)

    def test_overlapping_magnets_rejected(self):
        overlap = dict(self.magnet_b)
        overlap["center_m"] = [-0.008, 0.0, 0.0]
        with self.assertRaises(ValueError):
            validate_system([self.magnet_a, overlap])

    def test_face_touching_magnets_allowed(self):
        touching = dict(self.magnet_b)
        touching["center_m"] = [-0.002, 0.0, 0.0]
        # A and B are adjacent along x and share one face.
        result = validate_system([self.magnet_a, touching])
        self.assertEqual(len(result), 2)

    def test_duplicate_ids_rejected(self):
        duplicate = dict(self.magnet_b)
        duplicate["magnet_id"] = "A"
        with self.assertRaises(ValueError):
            validate_system([self.magnet_a, duplicate])

    def test_invalid_solver_rejected(self):
        with self.assertRaises(ValueError):
            field(self.points, [self.magnet_a], solver="unknown")


if __name__ == "__main__":
    unittest.main()
