import unittest
import numpy as np

from mithalbach.linear_response_quadratic import (
    MU0,
    angle_objective_and_gradient,
    angles_to_coefficients,
    build_maxwell_stress_quadratic_forms,
    combine_response_fields,
)


class LinearResponseQuadraticTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(12345)
        self.magnets = 3
        self.ntheta = 96
        self.theta = (np.arange(self.ntheta) + 0.5) * 2 * np.pi / self.ntheta
        self.br_basis = self.rng.normal(size=(2*self.magnets, self.ntheta))
        self.bt_basis = self.rng.normal(size=(2*self.magnets, self.ntheta))
        self.radius = 0.031
        self.length = 0.02
        self.forms = build_maxwell_stress_quadratic_forms(
            self.br_basis, self.bt_basis, self.theta, self.radius, self.length
        )

    def test_quadratic_torque_and_force_equal_direct_stress_integrals(self):
        angles = np.array([0.21, -0.72, 1.18])
        remanence = np.array([1.2, 0.9, 0.7])
        c = angles_to_coefficients(angles, remanence)
        br, bt = combine_response_fields(c, self.br_basis, self.bt_basis)
        dtheta = 2 * np.pi / self.ntheta
        direct_torque = (
            self.length * self.radius**2 / MU0
            * np.sum(br * bt) * dtheta
        )
        direct_fx = (
            self.length * self.radius / MU0
            * np.sum(
                0.5 * np.cos(self.theta) * (br**2 - bt**2)
                - np.sin(self.theta) * br * bt
            ) * dtheta
        )
        direct_fy = (
            self.length * self.radius / MU0
            * np.sum(
                0.5 * np.sin(self.theta) * (br**2 - bt**2)
                + np.cos(self.theta) * br * bt
            ) * dtheta
        )
        self.assertAlmostEqual(
            c @ self.forms["torque_matrix"] @ c, direct_torque, places=10
        )
        self.assertAlmostEqual(
            c @ self.forms["force_x_matrix"] @ c, direct_fx, places=10
        )
        self.assertAlmostEqual(
            c @ self.forms["force_y_matrix"] @ c, direct_fy, places=10
        )

    def test_analytic_angle_gradient_matches_central_finite_difference(self):
        angles = np.array([0.13, -0.54, 1.03])
        remanence = np.array([1.1, 0.8, 1.3])
        value, gradient = angle_objective_and_gradient(
            angles, self.forms["torque_matrix"], remanence
        )
        step = 1e-6
        numerical = np.zeros_like(angles)
        for j in range(len(angles)):
            plus = angles.copy()
            minus = angles.copy()
            plus[j] += step
            minus[j] -= step
            vp, _ = angle_objective_and_gradient(
                plus, self.forms["torque_matrix"], remanence
            )
            vm, _ = angle_objective_and_gradient(
                minus, self.forms["torque_matrix"], remanence
            )
            numerical[j] = (vp - vm) / (2 * step)
        np.testing.assert_allclose(gradient, numerical, rtol=2e-8, atol=1e-8)
        self.assertTrue(np.isfinite(value))

    def test_quadratic_matrices_are_symmetric(self):
        for key in ("torque_matrix", "force_x_matrix", "force_y_matrix"):
            q = self.forms[key]
            np.testing.assert_allclose(q, q.T, rtol=0, atol=1e-12)

    def test_invalid_shapes_and_nonuniform_angles_are_rejected(self):
        with self.assertRaises(ValueError):
            build_maxwell_stress_quadratic_forms(
                self.br_basis[:-1], self.bt_basis[:-1], self.theta,
                self.radius, self.length
            )
        bad_theta = self.theta.copy()
        bad_theta[10] += 0.01
        with self.assertRaises(ValueError):
            build_maxwell_stress_quadratic_forms(
                self.br_basis, self.bt_basis, bad_theta,
                self.radius, self.length
            )

    def test_angle_coefficients_keep_each_magnet_independent(self):
        angles = np.array([0.0, np.pi/2, np.pi])
        coeff = angles_to_coefficients(angles, np.array([1.0, 2.0, 3.0]))
        np.testing.assert_allclose(
            coeff, np.array([1.0, 0.0, 0.0, 2.0, -3.0, 0.0]), atol=1e-14
        )


if __name__ == "__main__":
    unittest.main()
