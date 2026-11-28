import unittest

import numpy as np

from mithalbach.model_comparison import compare


class ModelComparisonTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["v1", "v2", "v3"]
        self.measured = np.array([
            [1.0e-3, 2.0e-3, 3.0e-3],
            [2.0e-3, 1.0e-3, 4.0e-3],
            [3.0e-3, 2.0e-3, 1.0e-3],
        ])
        self.pred_a = self.measured + 1e-5
        self.pred_b = self.measured + 2e-6

    def test_paired_comparison_identifies_lower_error_model(self):
        result = compare(
            self.ids, self.measured, self.pred_a, self.pred_b,
            model_a="dipole", model_b="prism", split="validation",
        )
        self.assertLess(result["paired_difference"]["vector_rmse_b_minus_a_T"], 0)
        self.assertEqual(result["paired_difference"]["n_measurements_where_b_error_is_lower"], 3)
        self.assertEqual(result["selection_status"], "DESCRIPTIVE_ONLY")

    def test_information_criteria_require_supplied_uncertainty(self):
        result = compare(self.ids, self.measured, self.pred_a, self.pred_b)
        self.assertEqual(result["information_criteria"]["status"], "NOT_COMPUTED")

    def test_information_criteria_are_computed_with_sigma(self):
        sigma = np.ones_like(self.measured) * 1e-5
        result = compare(
            self.ids, self.measured, self.pred_a, self.pred_b,
            sigma_B_T=sigma, parameter_count_a=3, parameter_count_b=3,
        )
        self.assertIn("AIC", result["information_criteria"]["model_a"])
        self.assertIn("BIC", result["information_criteria"]["model_b"])

    def test_calibration_split_is_forbidden(self):
        with self.assertRaises(ValueError):
            compare(self.ids, self.measured, self.pred_a, self.pred_b, split="calibration")

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            compare(["x", "x"], self.measured[:2], self.pred_a[:2], self.pred_b[:2])

    def test_mismatched_prediction_shape_rejected(self):
        with self.assertRaises(ValueError):
            compare(self.ids, self.measured, self.pred_a, self.pred_b[:2])

    def test_invalid_uncertainty_rejected(self):
        sigma = np.ones_like(self.measured)
        sigma[0, 0] = 0.0
        with self.assertRaises(ValueError):
            compare(self.ids, self.measured, self.pred_a, self.pred_b, sigma_B_T=sigma)

    def test_identical_models_have_zero_paired_difference(self):
        result = compare(self.ids, self.measured, self.pred_a, self.pred_a)
        self.assertEqual(result["paired_difference"]["vector_rmse_b_minus_a_T"], 0.0)
        self.assertEqual(result["paired_difference"]["n_tied_measurements"], 3)


if __name__ == "__main__":
    unittest.main()
