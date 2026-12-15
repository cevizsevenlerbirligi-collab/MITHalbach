import unittest
import numpy as np

from mithalbach.sturm_liouville_modes import solve_periodic_sturm_liouville_modes


class PeriodicSturmLiouvilleTests(unittest.TestCase):
    def test_uniform_permeability_recovers_discrete_fourier_eigenvalues(self):
        n = 128
        result = solve_periodic_sturm_liouville_modes(np.full(n, 2000.0))
        dtheta = 2 * np.pi / n
        expected_lambda1 = 2 * np.sin(np.pi / n) / dtheta
        self.assertAlmostEqual(result["lambda"][1], expected_lambda1, places=10)
        self.assertAlmostEqual(result["lambda"][2], expected_lambda1, places=10)
        self.assertLess(abs(result["lambda"][0]), 1e-10)
        self.assertLess(result["orthogonality_error"], 1e-10)
        self.assertLess(result["relative_eigen_residual"], 1e-10)

    def test_piecewise_modulator_permeability_has_weighted_orthonormal_modes(self):
        n = 128
        mu = np.ones(n)
        tooth_count = 7
        theta = (np.arange(n) + 0.5) * 2 * np.pi / n
        pitch = 2 * np.pi / tooth_count
        mask = np.zeros(n, dtype=bool)
        for j in range(tooth_count):
            center = j * pitch
            delta = (theta - center + np.pi) % (2 * np.pi) - np.pi
            mask |= np.abs(delta) <= 0.45 * pitch / 2
        mu[mask] = 2000.0
        result = solve_periodic_sturm_liouville_modes(mu, number_of_modes=32)
        self.assertTrue(np.all(np.diff(result["lambda"]) >= -1e-12))
        self.assertGreater(result["lambda"][1], 0)
        self.assertLess(result["orthogonality_error"], 1e-10)
        self.assertLess(result["relative_eigen_residual"], 1e-10)

    def test_uniform_scaling_of_permeability_does_not_change_eigenvalues(self):
        mu = np.ones(64)
        mu[::4] = 50.0
        a = solve_periodic_sturm_liouville_modes(mu, number_of_modes=20)
        b = solve_periodic_sturm_liouville_modes(17.0 * mu, number_of_modes=20)
        np.testing.assert_allclose(a["lambda"], b["lambda"], rtol=1e-11, atol=1e-11)

    def test_invalid_permeability_and_mode_count_are_rejected(self):
        with self.assertRaises(ValueError):
            solve_periodic_sturm_liouville_modes(np.array([1.0, 2.0]))
        with self.assertRaises(ValueError):
            solve_periodic_sturm_liouville_modes(np.zeros(16))
        with self.assertRaises(ValueError):
            solve_periodic_sturm_liouville_modes(np.ones(16), number_of_modes=17)


if __name__ == "__main__":
    unittest.main()
