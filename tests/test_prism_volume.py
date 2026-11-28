import unittest

import numpy as np

from mithalbach.dipole import field as dipole_field
from mithalbach.prism_analytic import field as analytic_field
from mithalbach.prism_volume import field as volume_field, convergence_report


class VolumePrismSolverTests(unittest.TestCase):
    def setUp(self):
        self.dimensions = np.array([0.010, 0.012, 0.008])
        self.center = np.array([0.003, -0.002, 0.004])
        self.magnetization = np.array([1.1e5, -2.2e5, 7.5e5])
        self.points = self.center + np.array([
            [0.021, 0.031, 0.043],
            [0.0, 0.0, 0.020],
            [0.031, -0.022, 0.014],
        ])

    def test_volume_integral_matches_closed_form_at_exterior_points(self):
        analytic = analytic_field(
            self.points, self.center, self.dimensions, self.magnetization
        )
        volume = volume_field(
            self.points, self.center, self.dimensions, self.magnetization, order=20
        )
        np.testing.assert_allclose(volume, analytic, rtol=2e-8, atol=5e-12)

    def test_far_field_matches_point_dipole_limit(self):
        point = np.array([[0.0, 0.0, 2.0]])
        volume = volume_field(
            point, np.zeros(3), self.dimensions, self.magnetization, order=12
        )
        dipole = dipole_field(
            point, np.zeros(3), self.magnetization * np.prod(self.dimensions)
        )
        np.testing.assert_allclose(volume, dipole, rtol=2e-5, atol=1e-12)

    def test_rotation_covariance(self):
        angle = 0.29
        rotation = np.array([
            [np.cos(angle), -np.sin(angle), 0.0],
            [np.sin(angle), np.cos(angle), 0.0],
            [0.0, 0.0, 1.0],
        ])
        base = volume_field(
            self.points, self.center, self.dimensions, self.magnetization, order=12
        )
        rotated = volume_field(
            self.points @ rotation.T, self.center @ rotation.T,
            self.dimensions, self.magnetization @ rotation.T,
            rotation_global_from_local=rotation, order=12,
        )
        np.testing.assert_allclose(rotated, base @ rotation.T, rtol=2e-10, atol=1e-13)

    def test_interior_and_surface_points_rejected(self):
        with self.assertRaises(ValueError):
            volume_field(np.zeros((1, 3)), np.zeros(3), self.dimensions,
                         self.magnetization)
        with self.assertRaises(ValueError):
            volume_field(
                np.array([[self.dimensions[0] / 2, 0.0, 0.0]]),
                np.zeros(3), self.dimensions, self.magnetization,
            )

    def test_convergence_report(self):
        report = convergence_report(
            self.points, self.center, self.dimensions, self.magnetization,
            orders=(8, 12, 16),
        )
        self.assertEqual(report["orders"], [8, 12, 16])
        self.assertEqual(len(report["comparisons"]), 2)
        self.assertTrue(all(
            np.isfinite(item["rms_vector_change_T"])
            for item in report["comparisons"]
        ))

    def test_invalid_order_rejected(self):
        with self.assertRaises(ValueError):
            volume_field(self.points, self.center, self.dimensions,
                         self.magnetization, order=2)


if __name__ == "__main__":
    unittest.main()
