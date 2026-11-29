import unittest

import numpy as np

from mithalbach.errors_in_variables import fit_latent_positions, _whitener


class LatentPositionEivTests(unittest.TestCase):
    def setUp(self):
        self.true_parameters = np.array([0.3, -0.2, 0.7])
        self.points = np.array([
            [0.01, 0.02, 0.10],
            [-0.03, 0.01, 0.12],
            [0.02, -0.04, 0.16],
            [-0.02, -0.03, 0.19],
        ])
        self.gradient = np.array([
            [0.2, -0.1, 0.05],
            [0.1, 0.3, -0.2],
            [-0.15, 0.07, 0.25],
        ])

    def _forward(self, points, parameters):
        points = np.asarray(points, dtype=float)
        if points.ndim == 1:
            points = points.reshape(1, 3)
        return parameters[None, :] + points @ self.gradient.T

    def _design(self, points):
        return np.tile(np.eye(3), (len(points), 1))

    def _covariance(self, count):
        rng = np.random.default_rng(42)
        standard = np.tile([2e-4, 3e-4, 4e-4, 1e-3, 1.5e-3, 2e-3], count)
        factor = rng.normal(size=(6 * count, 6 * count))
        correlation = factor @ factor.T
        scale = np.sqrt(np.diag(correlation))
        correlation /= np.outer(scale, scale)
        return correlation * np.outer(standard, standard)

    def test_exact_linear_manifold_matches_direct_joint_gls_reference(self):
        covariance = self._covariance(len(self.points))
        measured = self._forward(self.points, self.true_parameters)
        observed = np.column_stack((self.points, measured)).reshape(-1)
        rows = 6 * len(self.points)
        parameters = 3
        latent = 3 * len(self.points)
        jacobian = np.zeros((rows, parameters + latent))
        for i in range(len(self.points)):
            row = 6 * i
            column = 3 + 3 * i
            jacobian[row:row + 3, column:column + 3] = np.eye(3)
            jacobian[row + 3:row + 6, :3] = np.eye(3)
            jacobian[row + 3:row + 6, column:column + 3] = self.gradient
        expected_full_covariance = np.linalg.solve(
            jacobian.T @ np.linalg.solve(covariance, jacobian),
            np.eye(parameters + latent),
        )

        result = fit_latent_positions(
            self.points, measured, covariance, self.true_parameters,
            self._forward, self._design, position_step_scale_m=0.1,
        )
        np.testing.assert_allclose(result["parameters"], self.true_parameters, atol=1e-10)
        self.assertLess(result["objective"], 1e-18)
        np.testing.assert_allclose(
            result["parameter_covariance"],
            expected_full_covariance[:3, :3],
            rtol=2e-8, atol=1e-12,
        )
        self.assertEqual(result["jacobian_rank"], parameters + latent)

    def test_joint_position_field_correlations_are_retained(self):
        covariance = self._covariance(len(self.points))
        measured = self._forward(self.points, self.true_parameters)
        observed_points = self.points.copy()
        observed_points[0, 0] += 1e-4
        correlated = fit_latent_positions(
            observed_points, measured, covariance, self.true_parameters,
            self._forward, self._design, position_step_scale_m=0.1,
        )

        independent_covariance = covariance.copy()
        position_indices = np.asarray([
            6 * row + axis
            for row in range(len(self.points)) for axis in range(3)
        ])
        field_indices = position_indices + 3
        independent_covariance = np.zeros_like(covariance)
        independent_covariance[np.ix_(position_indices, position_indices)] = (
            covariance[np.ix_(position_indices, position_indices)]
        )
        independent_covariance[np.ix_(field_indices, field_indices)] = (
            covariance[np.ix_(field_indices, field_indices)]
        )
        independent = fit_latent_positions(
            observed_points, measured, independent_covariance, self.true_parameters,
            self._forward, self._design, position_step_scale_m=0.1,
        )
        observed = np.column_stack((observed_points, measured)).reshape(-1)
        modeled = np.column_stack((
            np.asarray(correlated["latent_points_m"]),
            np.asarray(correlated["predicted_B_T"]),
        )).reshape(-1)
        residual = observed - modeled
        independent_objective = residual @ np.linalg.solve(covariance, residual)
        self.assertAlmostEqual(
            correlated["objective"], independent_objective, places=7,
        )
        self.assertFalse(np.allclose(
            correlated["parameters"], independent["parameters"],
            rtol=1e-10, atol=1e-12,
        ))

    def test_reports_ill_conditioning_instead_of_regularizing(self):
        covariance = np.eye(6 * len(self.points))
        covariance[0, 1] = covariance[1, 0] = 1.0 - 1e-10
        _, condition = _whitener(covariance)
        self.assertGreater(condition, 1e9)

    def test_rejects_singular_joint_covariance(self):
        covariance = self._covariance(len(self.points))
        covariance[-1, :] = covariance[0, :]
        covariance[:, -1] = covariance[:, 0]
        with self.assertRaisesRegex(ValueError, "positive definite"):
            fit_latent_positions(
                self.points, self._forward(self.points, self.true_parameters),
                covariance, self.true_parameters, self._forward, self._design,
                position_step_scale_m=0.1,
            )

    def test_rejects_asymmetric_joint_covariance(self):
        covariance = self._covariance(len(self.points))
        covariance[0, 1] += 1e-8
        with self.assertRaisesRegex(ValueError, "must be symmetric"):
            fit_latent_positions(
                self.points, self._forward(self.points, self.true_parameters),
                covariance, self.true_parameters, self._forward, self._design,
                position_step_scale_m=0.1,
            )

    def test_position_observations_can_identify_latent_positions(self):
        points = np.tile(self.points[:1], (4, 1))
        measured = self._forward(points, self.true_parameters)
        covariance = np.eye(6 * len(points))
        result = fit_latent_positions(
            points, measured, covariance, self.true_parameters,
            self._forward, self._design, position_step_scale_m=0.1,
        )
        self.assertEqual(result["jacobian_rank"], 3 + 3 * len(points))
        self.assertTrue(np.all(np.isfinite(result["parameter_covariance"])))

    def test_rejects_unidentifiable_field_parameters(self):
        covariance = np.eye(6 * len(self.points))
        with self.assertRaisesRegex(ValueError, "locally unidentifiable"):
            fit_latent_positions(
                self.points,
                self._forward(self.points, self.true_parameters),
                covariance,
                self.true_parameters,
                lambda points, parameters: self._forward(points, np.zeros(3)),
                lambda points: np.zeros((3 * len(points), 3)),
                position_step_scale_m=0.1,
            )

    def test_nonconverged_iteration_budget_fails_explicitly(self):
        covariance = self._covariance(len(self.points))
        measured = self._forward(self.points, self.true_parameters)
        with self.assertRaisesRegex(RuntimeError, "did not converge"):
            fit_latent_positions(
                self.points, measured, covariance,
                self.true_parameters + np.array([0.1, -0.08, 0.05]),
                self._forward, self._design, position_step_scale_m=0.1,
                max_iterations=1,
            )


if __name__ == "__main__":
    unittest.main()
