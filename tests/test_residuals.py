import unittest

import numpy as np

from mithalbach.residuals import analyze


class ResidualAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["p1", "p2", "p3", "p4"]
        self.points = np.array([
            [0.01, 0.0, 0.0],
            [0.02, 0.0, 0.0],
            [0.03, 0.0, 0.0],
            [0.04, 0.0, 0.0],
        ])
        self.predicted = np.zeros((4, 3))
        self.measured = np.array([
            [1e-6, 0.0, 0.0],
            [2e-6, 0.0, 0.0],
            [3e-6, 0.0, 0.0],
            [4e-6, 0.0, 0.0],
        ])

    def test_residual_sign_and_measurement_ids_are_preserved(self):
        result = analyze(self.ids, self.points, self.measured, self.predicted)
        self.assertEqual(result["residual_sign_convention"], "measured_B_T - predicted_B_T")
        self.assertEqual([row["measurement_id"] for row in result["records"]], self.ids)
        np.testing.assert_allclose(
            result["records"][0]["residual_measured_minus_predicted_T"],
            self.measured[0],
        )

    def test_perfect_prediction_has_zero_residual(self):
        result = analyze(self.ids, self.points, self.measured, self.measured)
        self.assertEqual(result["summary_metrics"]["vector_rmse_T"], 0.0)
        self.assertTrue(all(row["residual_norm_T"] == 0.0 for row in result["records"]))

    def test_standardized_residuals_are_computed(self):
        sigma = np.ones((4, 3)) * 1e-6
        result = analyze(
            self.ids, self.points, self.measured, self.predicted, sigma_B_T=sigma
        )
        np.testing.assert_allclose(
            result["records"][1]["standardized_residual"], [2.0, 0.0, 0.0]
        )
        self.assertIn("uncertainty_diagnostics", result["summary_metrics"])

    def test_distance_bins_use_explicit_edges_and_report_outside_points(self):
        result = analyze(
            self.ids, self.points, self.measured, self.predicted,
            center_m=np.zeros(3), distance_bin_edges_m=[0.0, 0.025, 0.035],
        )
        analysis = result["distance_analysis"]
        self.assertEqual(analysis["n_points_in_bins"], 3)
        self.assertEqual(analysis["n_points_outside_bins"], 1)
        self.assertEqual([item["n_points"] for item in analysis["bins"]], [2, 1])

    def test_distance_bins_require_center(self):
        with self.assertRaises(ValueError):
            analyze(
                self.ids, self.points, self.measured, self.predicted,
                distance_bin_edges_m=[0.0, 0.1],
            )

    def test_empty_bin_is_retained(self):
        result = analyze(
            self.ids, self.points, self.measured, self.predicted,
            center_m=np.zeros(3), distance_bin_edges_m=[0.0, 0.005, 0.015, 0.05],
        )
        self.assertEqual(result["distance_analysis"]["bins"][0]["n_points"], 0)

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            analyze(["x", "x"], self.points[:2], self.measured[:2], self.predicted[:2])

    def test_invalid_uncertainty_rejected(self):
        sigma = np.ones((4, 3))
        sigma[0, 0] = 0.0
        with self.assertRaises(ValueError):
            analyze(self.ids, self.points, self.measured, self.predicted, sigma_B_T=sigma)

    def test_nonmonotonic_bins_rejected(self):
        with self.assertRaises(ValueError):
            analyze(
                self.ids, self.points, self.measured, self.predicted,
                center_m=np.zeros(3), distance_bin_edges_m=[0.0, 0.03, 0.02],
            )


    def test_spatial_bins_preserve_measurement_ids_and_bounds(self):
        result = analyze(
            self.ids, self.points, self.measured, self.predicted,
            spatial_bin_edges_m=[
                [0.0, 0.025, 0.05],
                [-0.01, 0.01],
                [-0.01, 0.01],
            ],
        )
        spatial = result["spatial_analysis"]
        self.assertEqual(spatial["n_points_in_grid"], 4)
        self.assertEqual(len(spatial["occupied_cells"]), 2)
        self.assertEqual(
            spatial["occupied_cells"][0]["measurement_ids"], ["p1", "p2"]
        )

    def test_spatial_bins_count_outside_points(self):
        result = analyze(
            self.ids, self.points, self.measured, self.predicted,
            spatial_bin_edges_m=[
                [0.015, 0.035],
                [-0.01, 0.01],
                [-0.01, 0.01],
            ],
        )
        self.assertEqual(result["spatial_analysis"]["n_points_in_grid"], 2)
        self.assertEqual(result["spatial_analysis"]["n_points_outside_grid"], 2)

    def test_spatial_bins_require_three_valid_axes(self):
        with self.assertRaises(ValueError):
            analyze(
                self.ids, self.points, self.measured, self.predicted,
                spatial_bin_edges_m=[[0.0, 1.0], [0.0, 1.0]],
            )

    def test_shape_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            analyze(self.ids, self.points, self.measured[:3], self.predicted)


if __name__ == "__main__":
    unittest.main()
