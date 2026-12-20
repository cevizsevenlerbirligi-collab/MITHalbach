import math
import unittest

import numpy as np

from mithalbach.torque_metrics import periodic_torque_metrics


class PeriodicTorqueMetricsTests(unittest.TestCase):
    def test_constant_torque_has_zero_ripple(self):
        angles = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
        result = periodic_torque_metrics(angles, np.full_like(angles, 12.5))
        self.assertAlmostEqual(result['mean_torque_Nm'], 12.5, places=13)
        self.assertAlmostEqual(result['peak_to_peak_ripple_Nm'], 0.0, places=13)
        self.assertAlmostEqual(result['rms_ripple_Nm'], 0.0, places=13)
        self.assertAlmostEqual(result['normalized_peak_to_peak_ripple'], 0.0, places=13)

    def test_periodic_sinusoid_metrics_are_resolution_consistent(self):
        angles = np.linspace(0.0, 2.0 * math.pi, 512, endpoint=False)
        torque = 10.0 + 2.0 * np.cos(angles)
        result = periodic_torque_metrics(angles, torque)
        self.assertAlmostEqual(result['mean_torque_Nm'], 10.0, places=12)
        self.assertAlmostEqual(result['peak_to_peak_ripple_Nm'], 4.0, places=12)
        self.assertAlmostEqual(result['rms_ripple_Nm'], math.sqrt(2.0), delta=2e-4)
        self.assertAlmostEqual(result['normalized_peak_to_peak_ripple'], 0.4, places=12)

    def test_unordered_and_unwrapped_angles_are_normalized(self):
        angles = np.array([4.0 * math.pi, 3.0 * math.pi / 2, math.pi, math.pi / 2])
        torque = np.array([5.0, 3.0, 1.0, 3.0])
        result = periodic_torque_metrics(angles, torque)
        self.assertAlmostEqual(result['mean_torque_Nm'], 3.0, places=12)
        self.assertAlmostEqual(result['peak_to_peak_ripple_Nm'], 4.0, places=12)

    def test_zero_mean_reports_undefined_normalized_ripple(self):
        angles = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        torque = np.cos(angles)
        result = periodic_torque_metrics(angles, torque)
        self.assertIsNone(result['normalized_peak_to_peak_ripple'])

    def test_normalized_ripple_threshold_is_scale_invariant(self):
        angles = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        torque = 1e-20 * (2.0 + np.cos(angles))
        result = periodic_torque_metrics(angles, torque)
        self.assertAlmostEqual(
            result["normalized_peak_to_peak_ripple"], 1.0, places=12
        )

    def test_invalid_samples_and_duplicate_periodic_angles_rejected(self):
        with self.assertRaises(ValueError):
            periodic_torque_metrics([0.0, 1.0, 1.0], [1.0, 2.0, 3.0])
        with self.assertRaises(ValueError):
            periodic_torque_metrics([0.0, 1.0], [1.0, 2.0])
        with self.assertRaises(ValueError):
            periodic_torque_metrics([0.0, 1.0, 2.0], [1.0, float('nan'), 3.0])
        with self.assertRaises(ValueError):
            periodic_torque_metrics([0.0, 1.0, 2.0], [1.0, 2.0, 3.0], period_rad=True)


if __name__ == '__main__':
    unittest.main()