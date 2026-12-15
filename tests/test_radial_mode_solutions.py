import unittest
import numpy as np

from mithalbach.radial_mode_solutions import evaluate_radial_mode_basis


class RadialModeSolutionTests(unittest.TestCase):
    def test_particular_solution_satisfies_radial_ode_for_lambda_zero(self):
        r = np.linspace(0.2, 1.7, 25)
        result = evaluate_radial_mode_basis(0.0, 0.7, r, reference_radius_m=0.5)
        self.assertLess(result["particular_ode_relative_residual"], 1e-13)
        np.testing.assert_allclose(result["homogeneous_regular"], 1.0)
        np.testing.assert_allclose(
            result["d_homogeneous_singular_dr"], 1.0 / r
        )

    def test_particular_solution_satisfies_radial_ode_for_nonresonant_modes(self):
        r = np.geomspace(0.01, 0.2, 40)
        for lam in (0.5, 2.0, 3.5, 8.0):
            result = evaluate_radial_mode_basis(
                lam, -1.2, r, reference_radius_m=0.05
            )
            self.assertLess(result["particular_ode_relative_residual"], 1e-13)

    def test_resonant_lambda_one_particular_solution(self):
        r = np.geomspace(0.01, 0.2, 40)
        result = evaluate_radial_mode_basis(
            1.0, 0.8, r, reference_radius_m=0.05
        )
        self.assertLess(result["particular_ode_relative_residual"], 1e-13)
        self.assertAlmostEqual(result["particular"][4], 0.5 * 0.8 * r[4]
                               * np.log(r[4] / 0.05), places=14)

    def test_homogeneous_basis_satisfies_radial_ode(self):
        r = np.geomspace(0.01, 0.2, 40)
        for lam in (0.0, 0.5, 1.0, 2.0, 5.0):
            result = evaluate_radial_mode_basis(lam, 0.0, r)
            for key, derivative_key in (
                ("homogeneous_regular", "d_homogeneous_regular_dr"),
                ("homogeneous_singular", "d_homogeneous_singular_dr"),
            ):
                y = result[key]
                yp = result[derivative_key]
                if lam <= 1e-12:
                    ypp = np.zeros_like(r) if key == "homogeneous_regular" else -1/r**2
                else:
                    ypp = lam * (lam - 1) * y / r**2 if key == "homogeneous_regular" else lam * (lam + 1) * y / r**2
                term_a = ypp
                term_b = yp / r
                term_c = lam**2 * y / r**2
                residual = term_a + term_b - term_c
                scale = np.maximum(
                    1.0, np.abs(term_a) + np.abs(term_b) + np.abs(term_c)
                )
                self.assertLess(float(np.max(np.abs(residual) / scale)), 1e-13)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_radial_mode_basis(-1, 1, np.array([0.1]))
        with self.assertRaises(ValueError):
            evaluate_radial_mode_basis(1, 1, np.array([0.0]))
        with self.assertRaises(ValueError):
            evaluate_radial_mode_basis(1, 1, np.array([0.1]), reference_radius_m=0)


if __name__ == "__main__":
    unittest.main()
