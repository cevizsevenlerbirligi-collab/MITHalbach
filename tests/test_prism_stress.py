"""Stress tests for scale, aspect ratio, and exterior-boundary behavior.

These tests check numerical/software properties of the uniform-magnetization
model. They are not experimental validation of a real magnet.
"""
import unittest

import numpy as np

from mithalbach.dipole import field as dipole_field
from mithalbach.prism import field as quadrature_field
from mithalbach.prism_analytic import field as analytic_field, geometry_tensor


class PrismStressTests(unittest.TestCase):
    def test_surface_edge_and_corner_observations_are_rejected(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        half = dims / 2.0
        edge = np.array([half[0], half[1], 0.0])
        corner = half.copy()
        for point in (edge, corner):
            with self.subTest(point=point):
                with self.assertRaises(ValueError):
                    geometry_tensor(point, dims)

    def test_far_field_convergence_has_measured_relative_errors(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        moment = magnetization * np.prod(dims)
        relative_errors = []
        for distance in (0.5, 1.0, 2.0):
            point = np.array([[0.0, 0.0, distance]])
            prism = analytic_field(point, np.zeros(3), dims, magnetization)
            dipole = dipole_field(point, np.zeros(3), moment)
            relative_errors.append(
                float(np.linalg.norm(prism - dipole) / np.linalg.norm(dipole))
            )
        self.assertTrue(
            all(outer > inner for outer, inner in zip(relative_errors[:-1], relative_errors[1:])),
            relative_errors,
        )

    def test_exterior_field_divergence_and_curl_approach_zero(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        center = np.array([0.0, 0.0, 0.0])
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        point = np.array([0.025, -0.018, 0.032])
        step = 2.0e-5

        jacobian = np.empty((3, 3), dtype=float)
        for axis in range(3):
            plus = point.copy()
            minus = point.copy()
            plus[axis] += step
            minus[axis] -= step
            b_plus = analytic_field(plus[None, :], center, dims, magnetization)[0]
            b_minus = analytic_field(minus[None, :], center, dims, magnetization)[0]
            jacobian[:, axis] = (b_plus - b_minus) / (2.0 * step)

        divergence = float(np.trace(jacobian))
        curl = np.array([
            jacobian[2, 1] - jacobian[1, 2],
            jacobian[0, 2] - jacobian[2, 0],
            jacobian[1, 0] - jacobian[0, 1],
        ])
        self.assertLess(abs(divergence), 2.0e-7)
        np.testing.assert_array_less(np.abs(curl), np.array([2.0e-7] * 3))

    def test_exterior_field_divergence_and_curl_step_convergence(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        center = np.zeros(3)
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        point = np.array([0.025, -0.018, 0.032])

        records = []
        for step in (1.0e-3, 3.0e-4, 1.0e-4, 3.0e-5, 1.0e-5, 3.0e-6, 1.0e-6):
            jacobian = np.empty((3, 3), dtype=float)
            for axis in range(3):
                plus = point.copy()
                minus = point.copy()
                plus[axis] += step
                minus[axis] -= step
                b_plus = analytic_field(plus[None, :], center, dims, magnetization)[0]
                b_minus = analytic_field(minus[None, :], center, dims, magnetization)[0]
                jacobian[:, axis] = (b_plus - b_minus) / (2.0 * step)
            divergence = abs(float(np.trace(jacobian)))
            curl = float(np.linalg.norm([
                jacobian[2, 1] - jacobian[1, 2],
                jacobian[0, 2] - jacobian[2, 0],
                jacobian[1, 0] - jacobian[0, 1],
            ]))
            records.append((step, divergence, curl))

        for (_, previous_divergence, previous_curl), (_, divergence, curl) in zip(records, records[1:]):
            self.assertLess(divergence, previous_divergence)
            self.assertLess(curl, previous_curl)
        self.assertLess(records[-1][1], 2.0e-10)
        self.assertLess(records[-1][2], 1.0e-10)

    def test_high_aspect_ratio_prism_returns_finite_exterior_field(self):
        dims = np.array([1.0e-4, 1.0e-4, 1.0e-2])
        magnetization = np.array([1.0e5, -2.0e5, 7.0e5])
        points = np.array([
            [0.0, 0.0, 6.0e-3],
            [8.0e-4, -2.0e-4, 6.0e-3],
            [0.0, 0.0, 6.0e-3 + 1.0e-8],
        ])
        result = analytic_field(points, np.zeros(3), dims, magnetization)
        self.assertTrue(np.all(np.isfinite(result)))

    def test_near_face_exterior_points_are_finite(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        eps = 1.0e-7
        points = np.array([
            [dims[0] / 2 + eps, 0.0, 0.0],
            [0.0, dims[1] / 2 + eps, 0.0],
            [0.0, 0.0, dims[2] / 2 + eps],
        ])
        magnetization = np.array([1.0e5, 2.0e5, 6.0e5])
        result = analytic_field(points, np.zeros(3), dims, magnetization)
        self.assertTrue(np.all(np.isfinite(result)))

    def test_geometric_scale_covariance(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        point = np.array([[1.7e-2, -2.1e-2, 2.8e-2]])
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        reference = analytic_field(point, np.zeros(3), dims, magnetization)
        for scale in (1.0e-3, 1.0e-6):
            scaled = analytic_field(
                point * scale, np.zeros(3), dims * scale, magnetization
            )
            np.testing.assert_allclose(scaled, reference, rtol=2e-9, atol=2e-14)

    def test_far_field_converges_to_dipole_for_prism_model(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        point = np.array([[0.0, 0.0, 2.0]])
        prism = analytic_field(point, np.zeros(3), dims, magnetization)
        dipole = dipole_field(point, np.zeros(3), magnetization * np.prod(dims))
        relative_error = np.linalg.norm(prism - dipole) / np.linalg.norm(dipole)
        self.assertLess(relative_error, 2.0e-5)

    def test_centered_prism_field_is_even_under_point_inversion(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        magnetization = np.array([1.0e5, -2.0e5, 6.0e5])
        point = np.array([[2.1e-2, -1.7e-2, 3.0e-2]])
        positive = analytic_field(point, np.zeros(3), dims, magnetization)
        negative = analytic_field(-point, np.zeros(3), dims, magnetization)
        np.testing.assert_allclose(negative, positive, rtol=2e-11, atol=2e-13)

    def test_zero_magnetization_gives_zero_field(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        point = np.array([[2.1e-2, -1.7e-2, 3.0e-2]])
        result = analytic_field(point, np.zeros(3), dims, np.zeros(3))
        np.testing.assert_array_equal(result, np.zeros((1, 3)))

    def test_quadrature_convergence_is_reported_for_nearby_exterior_point(self):
        dims = np.array([1.0e-2, 1.2e-2, 8.0e-3])
        point = np.array([[dims[0] / 2 + 1.0e-4, 0.0, 0.0]])
        magnetization = np.array([1.0e5, 2.0e5, 6.0e5])
        report = quadrature_field(
            point, np.zeros(3), dims, magnetization, order=48
        )
        self.assertEqual(report.shape, (1, 3))
        self.assertTrue(np.all(np.isfinite(report)))

    def test_geometry_tensor_remains_symmetric_and_trace_free_at_aspect_ratio(self):
        dims = np.array([1.0e-4, 1.0e-4, 1.0e-2])
        point = np.array([8.0e-4, -2.0e-4, 6.0e-3])
        q = geometry_tensor(point, dims)
        np.testing.assert_allclose(q, q.T, rtol=0, atol=2e-10)
        self.assertAlmostEqual(float(np.trace(q)), 0.0, delta=2e-10)

    def test_nonfinite_and_nonpositive_dimensions_are_rejected(self):
        point = np.array([[0.02, 0.01, 0.03]])
        magnetization = np.array([0.0, 0.0, 1.0e5])
        for dims in (
            np.array([0.01, 0.01, 0.0]),
            np.array([0.01, np.nan, 0.01]),
        ):
            with self.assertRaises(ValueError):
                analytic_field(point, np.zeros(3), dims, magnetization)


if __name__ == "__main__":
    unittest.main()
