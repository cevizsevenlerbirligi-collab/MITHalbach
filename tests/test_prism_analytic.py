import unittest

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.prism import field as quadrature_field
from mithalbach.prism_analytic import field as analytic_field, geometry_tensor


class AnalyticPrismTests(unittest.TestCase):
    def setUp(self):
        self.dims = np.array([0.010, 0.012, 0.008])
        self.center = np.array([0.003, -0.002, 0.004])
        self.m = np.array([1.1e5, -2.2e5, 7.5e5])
        self.points = self.center + np.array([
            [0.021, 0.031, 0.043],
            [0.0, 0.0, 0.020],
            [0.031, -0.022, 0.014],
        ])

    def test_closed_form_matches_surface_quadrature(self):
        exact = analytic_field(self.points, self.center, self.dims, self.m)
        numerical = quadrature_field(self.points, self.center, self.dims, self.m, order=96)
        np.testing.assert_allclose(exact, numerical, rtol=2e-8, atol=5e-12)

    def test_geometry_tensor_is_symmetric_and_trace_free(self):
        q = geometry_tensor(np.array([0.023, 0.027, 0.041]), self.dims)
        np.testing.assert_allclose(q, q.T, rtol=0, atol=1e-12)
        self.assertAlmostEqual(float(np.trace(q)), 0.0, places=11)

    def test_field_is_linear_in_magnetization(self):
        a = analytic_field(self.points, self.center, self.dims, self.m)
        b = analytic_field(self.points, self.center, self.dims, 2.5 * self.m)
        np.testing.assert_allclose(b, 2.5 * a, rtol=1e-13, atol=1e-15)

    def test_batched_field_matches_scalar_geometry_tensor_reference(self):
        angle = 0.37
        rotation = np.array([
            [np.cos(angle), -np.sin(angle), 0],
            [np.sin(angle), np.cos(angle), 0],
            [0, 0, 1],
        ])
        points = np.vstack((
            self.points,
            self.center + np.array([
                [0.018, -0.024, 0.039],
                [-0.032, 0.017, 0.025],
                [0.026, 0.041, -0.019],
            ]),
        ))
        local_magnetization = rotation.T @ self.m
        reference = np.array([
            (MU0 / (4.0 * np.pi))
            * (rotation @ geometry_tensor((point - self.center) @ rotation, self.dims)
               @ local_magnetization)
            for point in points
        ])
        actual = analytic_field(
            points, self.center, self.dims, self.m,
            rotation_global_from_local=rotation,
        )
        np.testing.assert_allclose(actual, reference, rtol=2e-14, atol=2e-15)

    def test_rotation_covariance(self):
        angle = 0.37
        rotation = np.array([
            [np.cos(angle), -np.sin(angle), 0],
            [np.sin(angle), np.cos(angle), 0],
            [0, 0, 1],
        ])
        base = analytic_field(self.points, self.center, self.dims, self.m)
        rotated = analytic_field(
            self.points @ rotation.T, self.center @ rotation.T, self.dims,
            self.m @ rotation.T, rotation_global_from_local=rotation,
        )
        np.testing.assert_allclose(rotated, base @ rotation.T, rtol=1e-11, atol=1e-13)

    def test_interior_point_rejected(self):
        with self.assertRaises(ValueError):
            analytic_field(np.zeros((1, 3)), np.zeros(3), self.dims, self.m)

    def test_true_surface_point_rejected(self):
        with self.assertRaises(ValueError):
            geometry_tensor(np.array([self.dims[0] / 2, 0.0, 0.0]), self.dims)

    def test_face_plane_outside_finite_face_is_accepted(self):
        point = np.array([self.dims[0] / 2, 0.020, 0.018])
        tensor = geometry_tensor(point, self.dims)
        self.assertTrue(np.all(np.isfinite(tensor)))


if __name__ == "__main__":
    unittest.main()
