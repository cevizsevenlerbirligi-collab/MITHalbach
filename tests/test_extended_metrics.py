import unittest
import numpy as np

from mithalbach.superposition import compare_two_magnet_measurements
from mithalbach.halbach_metrics import calculate_region_metrics


class SuperpositionTests(unittest.TestCase):
    def test_exact_vector_superposition(self):
        b1 = np.array([[1e-3, 0, 0], [0, 2e-3, 0]], dtype=float)
        b2 = np.array([[0, 1e-3, 0], [0, 0, 3e-3]], dtype=float)
        combined = b1 + b2
        result = compare_two_magnet_measurements(b1, b2, combined)
        self.assertEqual(result["vector_rmse_T"], 0.0)

    def test_nonzero_delta_is_reported(self):
        b1 = np.zeros((2, 3))
        b2 = np.zeros((2, 3))
        combined = np.ones((2, 3)) * 1e-4
        result = compare_two_magnet_measurements(b1, b2, combined)
        self.assertGreater(result["vector_rmse_T"], 0)


class HalbachMetricTests(unittest.TestCase):
    def test_uniform_target_has_zero_relative_inhomogeneity(self):
        target = np.tile([0.0, 0.0, 0.01], (8, 1))
        leakage = np.tile([0.0, 0.0, 0.001], (8, 1))
        result = calculate_region_metrics(target, leakage, 1e-6, 2e-6)
        self.assertAlmostEqual(result["target_relative_magnitude_inhomogeneity_Hrel"], 0.0)
        self.assertAlmostEqual(result["integrated_focus_ratio_eta"], 5.0)

    def test_zero_leakage_ratio_is_undefined_not_infinite(self):
        target = np.tile([0.0, 0.0, 0.01], (2, 1))
        leakage = np.zeros((2, 3))
        result = calculate_region_metrics(target, leakage, 1.0, 1.0)
        self.assertIsNone(result["integrated_focus_ratio_eta"])


if __name__ == "__main__":
    unittest.main()
