import math
import unittest

import numpy as np

from mithalbach.demagnetization import (
    ellipsoid_demagnetizing_factors,
    solve_uniform_ellipsoid_recoil,
)
from mithalbach.material import MU0_H_PER_M, PermanentMagnetMaterial


class EllipsoidDemagnetizationTests(unittest.TestCase):
    def setUp(self):
        self.material = PermanentMagnetMaterial(
            grade="N50 candidate", supplier="Shin-Etsu",
            br_reference_T=1.415, br_min_T=1.39, br_max_T=1.44,
            mu_recoil=1.05, reference_temperature_K=293.15,
            alpha_br_per_K=-0.0012,
            valid_temperature_min_K=293.15, valid_temperature_max_K=413.15,
            hcB_min_A_per_m=939e3, hcJ_min_A_per_m=995e3,
            alpha_hcJ_per_K=-0.0064, source="Shin-Etsu N50 datasheet",
        )

    def test_sphere_has_exact_one_third_factors(self):
        result = ellipsoid_demagnetizing_factors((0.01, 0.01, 0.01))
        np.testing.assert_allclose(result["N"], [1/3]*3, rtol=1e-10, atol=1e-12)
        self.assertAlmostEqual(result["sum_N"], 1.0, places=11)

    def test_triaxial_factors_are_positive_and_sum_to_one(self):
        result = ellipsoid_demagnetizing_factors((0.03, 0.02, 0.01))
        self.assertTrue(all(0.0 < n < 1.0 for n in result["N"]))
        self.assertAlmostEqual(sum(result["N"]), 1.0, places=10)
        self.assertGreater(result["N"][2], result["N"][1])
        self.assertGreater(result["N"][1], result["N"][0])

    def test_axis_permutation_permutates_factors(self):
        a = ellipsoid_demagnetizing_factors((0.03, 0.02, 0.01))["N"]
        b = ellipsoid_demagnetizing_factors((0.01, 0.03, 0.02))["N"]
        np.testing.assert_allclose(b, [a[2], a[0], a[1]], atol=1e-10)

    def test_scale_invariance(self):
        a = ellipsoid_demagnetizing_factors((0.03, 0.02, 0.01))["N"]
        b = ellipsoid_demagnetizing_factors((0.3, 0.2, 0.1))["N"]
        np.testing.assert_allclose(a, b, atol=1e-11)

    def test_prolate_spheroid_matches_independent_closed_form(self):
        major, minor = 0.1, 0.001
        result = ellipsoid_demagnetizing_factors((major, minor, minor))
        eccentricity = math.sqrt(1.0 - (minor / major) ** 2)
        expected_long = (
            (1.0 - eccentricity ** 2) / (2.0 * eccentricity ** 3)
            * (math.log((1.0 + eccentricity) / (1.0 - eccentricity))
               - 2.0 * eccentricity)
        )
        self.assertAlmostEqual(result["N"][0], expected_long, places=10)
        self.assertAlmostEqual(result["N"][1], (1.0 - expected_long) / 2.0, places=10)
        self.assertAlmostEqual(result["N"][2], (1.0 - expected_long) / 2.0, places=10)

    def test_flat_ellipsoid_normal_factor_approaches_one(self):
        result = ellipsoid_demagnetizing_factors((0.01, 0.01, 0.0001))
        self.assertGreater(result["N"][2], 0.98)

    def test_long_ellipsoid_axial_factor_is_small(self):
        result = ellipsoid_demagnetizing_factors((0.1, 0.001, 0.001))
        self.assertLess(result["N"][0], 0.01)

    def test_invalid_axes_and_tolerance_rejected(self):
        for axes in ((0, 1, 1), (1, 1), (1, float("nan"), 1), (101, 1, 0.1)):
            with self.subTest(axes=axes), self.assertRaises(ValueError):
                ellipsoid_demagnetizing_factors(axes)
        with self.assertRaises(ValueError):
            ellipsoid_demagnetizing_factors((1, 1, 1), relative_tolerance=0)

    def test_zero_external_field_solves_self_consistent_recoil(self):
        result = solve_uniform_ellipsoid_recoil(
            self.material, (0.01, 0.01, 0.01),
            principal_axis=2, temperature_K=293.15,
        )
        n = 1/3
        expected_m = (1.415 / MU0_H_PER_M) / (1 + 0.05*n)
        self.assertAlmostEqual(result["M_parallel_A_per_m"], expected_m, places=5)
        self.assertAlmostEqual(result["H_internal_parallel_A_per_m"], -n*expected_m, places=5)
        self.assertAlmostEqual(result["constitutive_residual_T"], 0.0, places=12)

    def test_reverse_external_field_is_included(self):
        result = solve_uniform_ellipsoid_recoil(
            self.material, (0.01, 0.01, 0.01),
            principal_axis=2, external_field_parallel_A_per_m=-100000,
            temperature_K=293.15,
        )
        self.assertLess(result["H_internal_parallel_A_per_m"], -100000)
        self.assertGreater(result["reverse_internal_field_to_HcJ_min_ratio"], 0)
        self.assertIn("NOT_PREDICTED", result["irreversible_demagnetization_assessment"])

    def test_temperature_range_is_enforced(self):
        with self.assertRaises(ValueError):
            solve_uniform_ellipsoid_recoil(
                self.material, (0.01, 0.01, 0.01),
                principal_axis=2, temperature_K=420.0,
            )

    def test_principal_axis_is_validated(self):
        with self.assertRaises(ValueError):
            solve_uniform_ellipsoid_recoil(
                self.material, (0.01, 0.01, 0.01),
                principal_axis=3, temperature_K=293.15,
            )
        with self.assertRaises(ValueError):
            solve_uniform_ellipsoid_recoil(
                self.material, (0.01, 0.01, 0.01),
                principal_axis=1.0, temperature_K=293.15,
            )


if __name__ == "__main__":
    unittest.main()
