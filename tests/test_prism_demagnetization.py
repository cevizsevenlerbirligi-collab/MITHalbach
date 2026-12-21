import math
import unittest

import numpy as np

from mithalbach.demagnetization import solve_uniform_ellipsoid_recoil
from mithalbach.material import MU0_H_PER_M, PermanentMagnetMaterial
from mithalbach.prism_demagnetization import solve_prism_recoil_cells
from mithalbach.newell_demagnetization import newell_prism_block


class PrismRecoilTests(unittest.TestCase):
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

    def test_one_cell_cube_matches_exact_center_demag_factor_one_third(self):
        result = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.01, 0.01),
            temperature_K=293.15, subdivisions=(1, 1, 1),
            quadrature_order=16, tolerance=1e-8,
        )
        expected_m = (1.415 / MU0_H_PER_M) / (1 + 0.05 / 3)
        self.assertAlmostEqual(result["cell_magnetization_parallel_A_per_m"][0],
                               expected_m, delta=expected_m*2e-5)
        self.assertLess(result["max_constitutive_residual_A_per_m"], 0.1)

    def test_one_cell_non_cubic_prism_matches_exact_volume_average_recoil_solution(self):
        for dimensions in ((0.020, 0.010, 0.005), (0.005, 0.010, 0.020)):
            nz = float(newell_prism_block(
                (0.0, 0.0, 0.0), dimensions
            )[2, 2])
            result = solve_prism_recoil_cells(
                self.material, (0, 0, 0), dimensions,
                temperature_K=293.15, subdivisions=(1, 1, 1),
                quadrature_order=24, tolerance=1e-8,
            )
            expected_m = (1.415 / MU0_H_PER_M) / (1 + 0.05*nz)
            self.assertAlmostEqual(
                result["cell_magnetization_parallel_A_per_m"][0],
                expected_m, delta=expected_m*2e-4,
            )
            self.assertLess(result["max_constitutive_residual_A_per_m"], 0.1)

    def test_non_cubic_prism_self_factor_projects_onto_arbitrary_easy_axis(self):
        dimensions = (0.020, 0.010, 0.005)
        a, b, c = dimensions
        factors = np.diag(newell_prism_block(
            (0.0, 0.0, 0.0), dimensions
        ))
        easy_axis = np.asarray([1.0, 1.0, 1.0]) / math.sqrt(3.0)
        effective_factor = float(np.dot(factors, easy_axis**2))
        result = solve_prism_recoil_cells(
            self.material, (0, 0, 0), dimensions,
            easy_axis_local=easy_axis,
            temperature_K=293.15, subdivisions=(1, 1, 1),
            quadrature_order=32, tolerance=1e-8,
        )
        expected_m = (1.415 / MU0_H_PER_M) / (
            1.0 + 0.05 * effective_factor
        )
        self.assertAlmostEqual(
            result["cell_magnetization_parallel_A_per_m"][0],
            expected_m, delta=expected_m * 2e-4,
        )
        self.assertLess(
            result["linear_system_diagnostic"][
                "max_abs_diagonal_self_factor_error"
            ],
            1e-6,
        )

    def test_constitutive_solution_is_independent_of_point_diagnostic_quadrature(self):
        low_order = solve_prism_recoil_cells(
            self.material,
            (0.0, 0.0, 0.0),
            (0.020, 0.010, 0.005),
            subdivisions=(2, 2, 2),
            temperature_K=293.15,
            quadrature_order=8,
        )
        high_order = solve_prism_recoil_cells(
            self.material,
            (0.0, 0.0, 0.0),
            (0.020, 0.010, 0.005),
            subdivisions=(2, 2, 2),
            temperature_K=293.15,
            quadrature_order=24,
        )
        np.testing.assert_allclose(
            low_order["cell_magnetization_parallel_A_per_m"],
            high_order["cell_magnetization_parallel_A_per_m"],
            rtol=0,
            atol=1e-8,
        )
        np.testing.assert_allclose(
            low_order["cell_B_internal_global_T"],
            high_order["cell_B_internal_global_T"],
            rtol=0,
            atol=1e-12,
        )
        self.assertEqual(
            low_order["quadrature_order_scope"],
            "POINT_FIELD_DIAGNOSTIC_ONLY; NOT_USED_BY_NEWELL_CONSTITUTIVE_OPERATOR",
        )
        self.assertEqual(
            high_order["interaction_method"],
            "NEWELL_1993_ANALYTICAL_VOLUME_AVERAGED_WITH_FAR_FIELD_ASYMPTOTIC",
        )

    def test_two_by_two_cube_cells_preserve_cubic_symmetry(self):
        result = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.01, 0.01),
            temperature_K=293.15, subdivisions=(2, 2, 2),
            quadrature_order=10, tolerance=1e-7,
        )
        values = np.asarray(result["cell_magnetization_parallel_A_per_m"])
        self.assertLess(float(np.ptp(values)), float(np.mean(values))*1e-5)

    def test_rotation_covariance(self):
        angle = 0.37
        rotation = np.array([
            [math.cos(angle), 0, math.sin(angle)],
            [0, 1, 0],
            [-math.sin(angle), 0, math.cos(angle)],
        ])
        base = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.012, 0.008),
            temperature_K=293.15, subdivisions=(2, 2, 2),
            quadrature_order=8,
        )
        rotated = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.012, 0.008),
            temperature_K=293.15, subdivisions=(2, 2, 2),
            quadrature_order=8, rotation_global_from_local=rotation,
        )
        np.testing.assert_allclose(
            rotated["cell_magnetization_parallel_A_per_m"],
            base["cell_magnetization_parallel_A_per_m"], rtol=2e-6,
        )
        np.testing.assert_allclose(
            np.asarray(rotated["cell_centres_global_m"]),
            np.asarray(base["cell_centres_global_m"]) @ rotation.T,
            atol=1e-14,
        )

    def test_reverse_external_field_reduces_magnetization(self):
        base = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01,)*3,
            temperature_K=293.15, subdivisions=(1, 1, 1),
        )
        reverse = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01,)*3,
            temperature_K=293.15, subdivisions=(1, 1, 1),
            external_field_global_A_per_m=(0, 0, -100000),
        )
        self.assertLess(reverse["magnetization_min_A_per_m"],
                        base["magnetization_min_A_per_m"])
        self.assertGreater(reverse["reverse_internal_field_to_HcJ_min_ratio"], 0)

    def test_cell_count_limit_and_bad_inputs(self):
        with self.assertRaisesRegex(ValueError, "exceeds max_cells"):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, subdivisions=(10, 10, 10),
            )
        with self.assertRaises(ValueError):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, subdivisions=(2, 0, 2),
            )
        with self.assertRaisesRegex(ValueError, "hard cap of 64"):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, subdivisions=(2, 2, 2), max_cells=1000,
            )
        with self.assertRaises(ValueError):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, easy_axis_local=(0, 0, 0),
            )

    def test_iterative_recoil_matches_direct_discrete_linear_system(self):
        result = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.012, 0.008),
            temperature_K=293.15, subdivisions=(2, 2, 2),
            quadrature_order=10, tolerance=1e-9, relaxation=0.35,
        )
        diagnostic = result["linear_system_diagnostic"]
        self.assertLess(
            diagnostic["direct_solution_max_abs_M_difference_A_per_m"],
            0.1,
        )
        self.assertLess(
            diagnostic["direct_solution_max_abs_system_residual_A_per_m"],
            1e-6,
        )
        self.assertTrue(math.isfinite(diagnostic["system_condition_number_2"]))
        self.assertGreaterEqual(
            diagnostic["unrelaxed_fixed_point_spectral_radius"], 0.0
        )
        self.assertTrue(math.isfinite(
            diagnostic["relaxed_iteration_spectral_radius"]
        ))
        self.assertLess(
            diagnostic["max_abs_reciprocity_defect"], 1e-8
        )
        self.assertGreaterEqual(
            diagnostic["full_vector_operator_min_eigenvalue"], -2e-12
        )
        self.assertGreater(
            diagnostic["demagnetizing_energy_J"], 0.0
        )
        self.assertLess(
            diagnostic["energy_formulation_absolute_difference_J"],
            diagnostic["demagnetizing_energy_J"] * 1e-10,
        )
        self.assertTrue(math.isfinite(
            diagnostic["point_vs_volume_average_relative_rms"]
        ))
        self.assertGreaterEqual(
            diagnostic["point_vs_volume_average_relative_rms"], 0.0
        )
        self.assertLess(
            diagnostic["max_abs_diagonal_self_factor_error"], 5e-4
        )

    def test_convergence_uses_constitutive_residual_not_relaxed_update(self):
        # A tiny relaxation can make the numerical step arbitrarily small
        # without satisfying the material recoil equation.
        with self.assertRaisesRegex(RuntimeError, "relative constitutive residual"):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, subdivisions=(1, 1, 1),
                max_iterations=1, relaxation=1e-12, tolerance=1e-8,
            )

    def test_reported_constitutive_residual_meets_requested_tolerance(self):
        tolerance = 1e-9
        result = solve_prism_recoil_cells(
            self.material, (0, 0, 0), (0.01, 0.012, 0.008),
            temperature_K=293.15, subdivisions=(2, 2, 2),
            quadrature_order=10, tolerance=tolerance, relaxation=0.2,
        )
        self.assertLessEqual(
            result["final_relative_constitutive_residual"], tolerance
        )
        self.assertLessEqual(
            result["final_relative_constitutive_residual"],
            result["relative_constitutive_residual_history"][-1] + 1e-15,
        )
        field_consistency = result["linear_system_diagnostic"]
        self.assertLessEqual(
            field_consistency[
                "interaction_matrix_vs_tensor_contraction_relative_residual"
            ],
            tolerance,
        )
        self.assertLess(
            field_consistency[
                "interaction_matrix_vs_tensor_contraction_max_abs_residual_A_per_m"
            ],
            1e-5,
        )

    def test_nonconvergence_is_explicit(self):
        with self.assertRaisesRegex(RuntimeError, "did not converge"):
            solve_prism_recoil_cells(
                self.material, (0, 0, 0), (0.01,)*3,
                temperature_K=293.15, subdivisions=(2, 2, 2),
                max_iterations=1, relaxation=0.01, tolerance=1e-14,
            )


if __name__ == "__main__":
    unittest.main()
