import unittest

import numpy as np

from mithalbach.uncertainty import propagate


class PredictionUncertaintyTests(unittest.TestCase):
    def test_parameter_covariance_for_linear_predictor(self):
        points = np.array([[1.0, 2.0, 3.0], [-1.0, 0.5, 2.0]])
        params = np.array([2.0, -1.0])
        matrix = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])

        def predictor(x, p):
            return np.tile(matrix @ p, (len(x), 1))

        covariance = np.array([[0.04, 0.01], [0.01, 0.09]])
        result = propagate(
            predictor, params, points, parameter_covariance=covariance
        )
        expected = matrix @ covariance @ matrix.T
        np.testing.assert_allclose(
            np.asarray(result["field_covariance_T2"])[0], expected,
            rtol=2e-8, atol=1e-12,
        )

    def test_position_covariance_propagation(self):
        points = np.array([[0.2, -0.1, 0.3]])
        params = np.array([2.5])

        def predictor(x, p):
            return p[0] * x

        covariance = np.diag([1e-6, 4e-6, 9e-6])
        result = propagate(
            predictor, params, points,
            position_covariance_m2=covariance, position_step_scale_m=0.3,
        )
        expected = params[0] ** 2 * covariance
        np.testing.assert_allclose(
            np.asarray(result["field_covariance_T2"])[0], expected,
            rtol=2e-8, atol=1e-12,
        )

    def test_independent_covariance_sources_add(self):
        points = np.array([[0.2, 0.1, 0.3]])
        params = np.array([2.0])

        def predictor(x, p):
            return p[0] * x

        cp = np.array([[0.04]])
        cx = np.eye(3) * 1e-6
        cm = np.eye(3) * 2e-8
        result = propagate(
            predictor, params, points, parameter_covariance=cp,
            position_covariance_m2=cx, measurement_covariance_T2=cm,
        )
        expected = np.outer(points[0], points[0]) * cp[0, 0] + 4.0 * cx + cm
        np.testing.assert_allclose(
            np.asarray(result["field_covariance_T2"])[0], expected,
            rtol=2e-8, atol=1e-12,
        )

    def test_two_sigma_interval_is_twice_one_sigma(self):
        points = np.array([[1.0, 0.0, 0.0]])

        def predictor(x, p):
            return np.tile(p, (len(x), 1))

        result = propagate(
            predictor, np.array([1e-3, 2e-3, 3e-3]), points,
            parameter_covariance=np.diag([1e-8, 4e-8, 9e-8]),
        )
        one = np.asarray(result["interval_1sigma_T"]["upper"]) - np.asarray(
            result["interval_1sigma_T"]["lower"]
        )
        two = np.asarray(result["interval_2sigma_T"]["upper"]) - np.asarray(
            result["interval_2sigma_T"]["lower"]
        )
        np.testing.assert_allclose(two, 2.0 * one)

    def test_covariance_must_be_positive_semidefinite(self):
        def predictor(x, p):
            return np.tile(p, (len(x), 1))

        with self.assertRaises(ValueError):
            propagate(
                predictor, np.ones(3), np.ones((1, 3)),
                parameter_covariance=np.diag([1.0, 1.0, -0.1]),
            )

    def test_covariance_shape_must_match_parameter_vector(self):
        def predictor(x, p):
            return np.tile(p, (len(x), 1))

        with self.assertRaises(ValueError):
            propagate(
                predictor, np.ones(3), np.ones((1, 3)),
                parameter_covariance=np.eye(2),
            )


    def test_monte_carlo_is_seed_reproducible_with_correlated_position_covariance(self):
        from mithalbach.uncertainty import propagate_monte_carlo
        points = np.array([[0.1, 0.2, 0.3]])

        def predictor(x, p):
            return p[0] * x

        covariance = np.array([
            [1e-6, 2e-7, 0.0],
            [2e-7, 2e-6, 1e-7],
            [0.0, 1e-7, 3e-6],
        ])
        kwargs = dict(
            predictor=predictor, parameters=np.array([2.0]), points_m=points,
            parameter_covariance=np.array([[0.04]]),
            position_covariance_m2=covariance,
            sample_count=100, seed=31,
        )
        first = propagate_monte_carlo(**kwargs)
        second = propagate_monte_carlo(**kwargs)
        self.assertEqual(first["field_mean_T"], second["field_mean_T"])
        self.assertEqual(first["field_covariance_T2"], second["field_covariance_T2"])
        self.assertEqual(first["valid_samples"], 100)

    def test_monte_carlo_counts_invalid_samples(self):
        from mithalbach.uncertainty import propagate_monte_carlo

        def predictor(x, p):
            if p[0] < 0:
                raise ValueError("synthetic invalid state")
            return np.tile(p, (len(x), 1))

        result = propagate_monte_carlo(
            predictor, np.array([0.0]), np.ones((1, 3)),
            parameter_covariance=np.array([[1.0]]),
            sample_count=100, seed=5, minimum_valid_fraction=0.95,
        )
        self.assertGreater(result["invalid_samples"], 0)
        self.assertEqual(
            result["valid_samples"] + result["invalid_samples"], 100
        )
        self.assertEqual(
            result["evidence_status"], "INSUFFICIENT_VALID_MONTE_CARLO_SAMPLES"
        )

    def test_monte_carlo_requires_covariance_source(self):
        from mithalbach.uncertainty import propagate_monte_carlo

        def predictor(x, p):
            return np.tile(p, (len(x), 1))

        with self.assertRaises(ValueError):
            propagate_monte_carlo(
                predictor, np.ones(3), np.ones((1, 3)), sample_count=10
            )

    def test_missing_all_covariance_sources_rejected(self):
        def predictor(x, p):
            return np.tile(p, (len(x), 1))

        with self.assertRaises(ValueError):
            propagate(predictor, np.ones(3), np.ones((1, 3)))

    def test_broadcasts_single_position_covariance(self):
        def predictor(x, p):
            return p[0] * x

        result = propagate(
            predictor, np.array([1.0]), np.ones((2, 3)),
            position_covariance_m2=np.eye(3) * 1e-6,
        )
        self.assertEqual(len(result["field_covariance_T2"]), 2)


if __name__ == "__main__":
    unittest.main()
