import unittest

import numpy as np

from mithalbach.halbach import generate_ring
from mithalbach.optimization import (optimize_angles, multi_start_optimize, pareto_front,
                                     robustness_analysis, optimize_robust_angles,
                                     differential_evolution_optimize, compare_design_metrics,
                                     verify_resolution_stability)


class HalbachOptimizationTests(unittest.TestCase):
    def setUp(self):
        self.ring_specs = [{
            "ring_id": "R", "count": 4, "radius_m": 0.04,
            "z_center_m": 0.0, "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_magnitude_Am": 8e5, "rotor_phase_rad": 0.0, "magnetization_pattern_phase_rad": 0.0,
        }]
        self.angles = np.linspace(0.0, 2.0 * np.pi, 4, endpoint=False)
        self.target = {
            "r_min_m": 0.0, "r_max_m": 0.02,
            "z_min_m": -0.004, "z_max_m": 0.004,
        }
        self.leakage = {
            "r_min_m": 0.06, "r_max_m": 0.08,
            "z_min_m": -0.004, "z_max_m": 0.004,
        }



    def test_resolution_stability_verifies_both_designs(self):
        result = verify_resolution_stability(
            self.ring_specs, self.angles, self.angles,
            self.target, self.leakage,
            resolution_ladder=[(2, 8, 2), (3, 12, 3)],
            relative_tolerance=0.05,
        )
        self.assertEqual(result["evidence_status"], "SIMULATED_RESOLUTION_STABILITY_CHECK")
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(len(result["adjacent_resolution_changes"]), 1)
        self.assertIn("integrated_focus_ratio_eta",
                      result["adjacent_resolution_changes"][0]["candidate"])

    def test_resolution_ladder_must_increase_all_axes(self):
        with self.assertRaises(ValueError):
            verify_resolution_stability(
                self.ring_specs, self.angles, self.angles,
                self.target, self.leakage,
                resolution_ladder=[(2, 8, 2), (3, 8, 3)],
            )

    def test_matched_baseline_comparison_is_neutral_for_identical_angles(self):
        result = compare_design_metrics(
            self.ring_specs, self.angles, self.angles,
            self.target, self.leakage,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        self.assertEqual(result["evidence_status"], "SIMULATED_DESIGN_COMPARISON")
        self.assertEqual(result["comparison_basis"].split(", ")[0], "same magnet geometry")
        for metric in result["metric_comparisons"].values():
            if metric["improved"] is not None:
                self.assertFalse(metric["improved"])
                self.assertAlmostEqual(metric["absolute_change"], 0.0, places=12)

    def test_baseline_comparison_rejects_mismatched_angle_vectors(self):
        with self.assertRaises(ValueError):
            compare_design_metrics(
                self.ring_specs, self.angles, self.angles[:-1],
                self.target, self.leakage,
            )

    def test_pareto_front_filters_dominated_candidate(self):
        candidates = [
            {"integrated_focus_ratio_eta": 3.0, "target_relative_magnitude_inhomogeneity_Hrel": 0.1, "target_mean_direction_deviation_deg": 5.0},
            {"integrated_focus_ratio_eta": 2.0, "target_relative_magnitude_inhomogeneity_Hrel": 0.2, "target_mean_direction_deviation_deg": 8.0},
            {"integrated_focus_ratio_eta": 4.0, "target_relative_magnitude_inhomogeneity_Hrel": 0.2, "target_mean_direction_deviation_deg": 4.0},
        ]
        self.assertEqual(pareto_front(candidates), [0, 2])

    def test_coordinate_search_returns_reproducible_trace(self):
        result = optimize_angles(
            self.ring_specs, self.angles, self.target, self.leakage,
            objective_weights={"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
            max_sweeps=1, initial_step_rad=0.1, minimum_step_rad=0.05,
        )
        self.assertEqual(result["evidence_status"], "SIMULATED_ANGLE_OPTIMIZATION")
        self.assertEqual(len(result["best_angles_rad"]), 4)
        self.assertEqual(result["best_magnetization_angles_from_radial_rad"], result["best_angles_rad"])
        self.assertGreater(result["evaluations"], 1)

    def test_robustness_analysis_is_seed_reproducible(self):
        kwargs = dict(
            ring_specs=self.ring_specs, angles_rad=self.angles,
            target_region=self.target, leakage_region=self.leakage,
            sample_count=4, seed=17, angle_sigma_rad=0.01, orientation_sigma_rad=0.005,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        first = robustness_analysis(**kwargs)
        second = robustness_analysis(**kwargs)
        self.assertEqual(first["metric_distributions"], second["metric_distributions"])
        self.assertEqual(first["valid_samples"] + first["invalid_samples"], 4)


    def test_seeded_multi_start_search_is_reproducible(self):
        kwargs = dict(
            ring_specs=self.ring_specs, initial_angles_rad=self.angles,
            target_region=self.target, leakage_region=self.leakage,
            objective_weights={"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            n_starts=2, seed=23, initial_perturbation_sigma_rad=0.2,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
            max_sweeps=1, initial_step_rad=0.1, minimum_step_rad=0.05,
        )
        first = multi_start_optimize(**kwargs)
        second = multi_start_optimize(**kwargs)
        self.assertEqual(first["best_angles_rad"], second["best_angles_rad"])
        self.assertEqual(first["successful_starts"], 2)
        self.assertEqual(first["seed"], 23)


    def test_correlated_position_tolerance_covariance(self):
        covariance = [
            [1e-8, 2e-9, 0.0],
            [2e-9, 2e-8, 1e-9],
            [0.0, 1e-9, 3e-8],
        ]
        result = robustness_analysis(
            self.ring_specs, self.angles, self.target, self.leakage,
            sample_count=3, seed=29, position_covariance_m2=covariance,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        np.testing.assert_allclose(result["position_covariance_m2"], covariance)
        self.assertEqual(result["valid_samples"] + result["invalid_samples"], 3)


    def test_joint_cross_magnet_tolerance_covariance(self):
        dimension = 11 * 4
        covariance = np.diag([
            1e-8, 1e-8, 1e-8,
            1e-6, 1e-6, 1e-6,
            1e-6, 1e-6, 1e-6,
            1e-6, 1e-4,
        ] * 4)
        covariance[0, 11] = covariance[11, 0] = 0.5e-8
        result = robustness_analysis(
            self.ring_specs, self.angles, self.target, self.leakage,
            sample_count=4, seed=43, joint_tolerance_covariance=covariance,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        self.assertEqual(result["joint_tolerance_covariance_dimension"], dimension)
        self.assertEqual(result["valid_samples"] + result["invalid_samples"], 4)

    def test_joint_covariance_rejects_invalid_shape_and_mixed_tolerances(self):
        with self.assertRaises(ValueError):
            robustness_analysis(
                self.ring_specs, self.angles, self.target, self.leakage,
                sample_count=2, joint_tolerance_covariance=np.eye(3),
            )
        with self.assertRaises(ValueError):
            robustness_analysis(
                self.ring_specs, self.angles, self.target, self.leakage,
                sample_count=2, angle_sigma_rad=0.01,
                joint_tolerance_covariance=np.eye(44),
            )

    def test_invalid_position_tolerance_covariance_rejected(self):
        with self.assertRaises(ValueError):
            robustness_analysis(
                self.ring_specs, self.angles, self.target, self.leakage,
                sample_count=2,
                position_covariance_m2=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -0.1]],
            )


    def test_robust_optimizer_uses_lower_tail_objective_reproducibly(self):
        options = {
            "sample_count": 20, "seed": 31, "angle_sigma_rad": 0.01,
            "position_sigma_m": 1e-5, "target_resolution": [2, 8, 2],
            "leakage_resolution": [2, 8, 2],
        }
        kwargs = dict(
            ring_specs=self.ring_specs, initial_angles_rad=self.angles,
            target_region=self.target, leakage_region=self.leakage,
            objective_weights={"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            robustness_options=options, initial_step_rad=0.1,
            minimum_step_rad=0.1, max_sweeps=1,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        first = optimize_robust_angles(**kwargs)
        second = optimize_robust_angles(**kwargs)
        self.assertEqual(first["evidence_status"], "SIMULATED_ROBUST_ANGLE_OPTIMIZATION")
        self.assertEqual(first["best_angles_rad"], second["best_angles_rad"])
        self.assertEqual(first["best_score"], second["best_score"])
        self.assertEqual(first["robustness_analysis"]["requested_samples"], 20)
        self.assertGreaterEqual(first["robustness_analysis"]["valid_samples"], 19)

    def test_robust_optimizer_requires_minimum_sample_count(self):
        with self.assertRaises(ValueError):
            optimize_robust_angles(
                self.ring_specs, self.angles, self.target, self.leakage,
                {"focus": 1.0},
                {"sample_count": 10, "seed": 1},
            )


    def test_differential_evolution_is_seed_reproducible(self):
        kwargs = dict(
            ring_specs=self.ring_specs, initial_angles_rad=self.angles,
            target_region=self.target, leakage_region=self.leakage,
            objective_weights={"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            population_size=8, generations=1, seed=41,
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        first = differential_evolution_optimize(**kwargs)
        second = differential_evolution_optimize(**kwargs)
        self.assertEqual(first["evidence_status"], "SIMULATED_DIFFERENTIAL_EVOLUTION_OPTIMIZATION")
        self.assertEqual(first["best_angles_rad"], second["best_angles_rad"])
        self.assertEqual(first["best_score"], second["best_score"])
        self.assertEqual(first["evaluations"], 16)
        self.assertEqual(len(first["trace"]), 2)

    def test_invalid_tolerance_rejected(self):
        with self.assertRaises(ValueError):
            robustness_analysis(
                self.ring_specs, self.angles, self.target, self.leakage,
                sample_count=2, angle_sigma_rad=-0.1,
            )


if __name__ == "__main__":
    unittest.main()
