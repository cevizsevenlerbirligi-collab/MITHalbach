import unittest

import numpy as np

from mithalbach.linear_fit import (
    covariance_from_whitened_design,
    whiten_linear_system,
)


class LinearFitNumericsTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(20261129)
        self.matrix = rng.normal(size=(18, 3))
        self.truth = np.array([0.3, -1.2, 2.4])
        self.observations = self.matrix @ self.truth + rng.normal(size=18) * 0.01
        factor = rng.normal(size=(18, 18))
        self.correlation = factor @ factor.T
        diagonal = np.sqrt(np.diag(self.correlation))
        self.correlation /= np.outer(diagonal, diagonal)
        scales = np.geomspace(1e-7, 1e2, 18)
        self.covariance = self.correlation * np.outer(scales, scales)

    def test_whitening_matches_direct_covariance_weighted_reference(self):
        whitened_matrix, whitened_values, condition = whiten_linear_system(
            self.matrix, self.observations, self.covariance,
        )
        reference_covariance_times_design = np.linalg.solve(
            self.covariance, self.matrix,
        )
        reference_covariance_times_values = np.linalg.solve(
            self.covariance, self.observations,
        )
        reference_parameter_covariance = np.linalg.inv(
            self.matrix.T @ reference_covariance_times_design,
        )
        reference_parameters = reference_parameter_covariance @ (
            self.matrix.T @ reference_covariance_times_values
        )

        fitted = np.linalg.lstsq(
            whitened_matrix, whitened_values, rcond=None,
        )[0]
        covariance = covariance_from_whitened_design(whitened_matrix)
        np.testing.assert_allclose(fitted, reference_parameters, rtol=2e-8, atol=1e-9)
        np.testing.assert_allclose(
            covariance, reference_parameter_covariance, rtol=2e-8, atol=1e-12,
        )
        self.assertAlmostEqual(condition, np.linalg.cond(self.correlation), delta=1e-10)

    def test_whitening_is_invariant_to_global_covariance_scale(self):
        first_matrix, first_values, _ = whiten_linear_system(
            self.matrix, self.observations, self.covariance,
        )
        second_matrix, second_values, _ = whiten_linear_system(
            self.matrix, self.observations, self.covariance * 1e40,
        )
        first_fit = np.linalg.lstsq(first_matrix, first_values, rcond=None)[0]
        second_fit = np.linalg.lstsq(second_matrix, second_values, rcond=None)[0]
        np.testing.assert_allclose(first_fit, second_fit, rtol=1e-12, atol=1e-12)
        first_covariance = covariance_from_whitened_design(first_matrix)
        second_covariance = covariance_from_whitened_design(second_matrix)
        np.testing.assert_allclose(second_covariance, first_covariance * 1e40, rtol=1e-11)

    def test_rejects_non_symmetric_and_singular_covariance(self):
        asymmetric = self.covariance.copy()
        asymmetric[0, 1] += 1e-5
        with self.assertRaisesRegex(ValueError, "must be symmetric"):
            whiten_linear_system(self.matrix, self.observations, asymmetric)

        singular = np.eye(len(self.observations))
        singular[-1, -1] = 0.0
        with self.assertRaisesRegex(ValueError, "positive diagonal"):
            whiten_linear_system(self.matrix, self.observations, singular)

    def test_rejects_positioned_sigma_diagonal_mismatch(self):
        with self.assertRaisesRegex(ValueError, "diagonal must match"):
            whiten_linear_system(
                self.matrix, self.observations, self.covariance,
                sigma=np.ones(len(self.observations)),
            )

    def test_qr_covariance_matches_direct_reference_without_normal_equations(self):
        matrix = np.array([
            [1.0, 1.0],
            [1.0, 1.0 + 1e-4],
            [1.0, 1.0 - 1e-4],
            [1.0, 1.0 + 2e-4],
        ])
        actual = covariance_from_whitened_design(matrix)
        expected = np.linalg.solve(matrix.T @ matrix, np.eye(2))
        np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=1e-4)
        self.assertTrue(np.all(np.isfinite(actual)))
        self.assertGreaterEqual(np.linalg.eigvalsh(actual).min(), 0.0)


if __name__ == "__main__":
    unittest.main()
