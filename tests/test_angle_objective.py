import unittest

import numpy as np

from mithalbach.angle_objective import field_match_objective_and_gradient
from mithalbach.multimagnet import field


class MagnetAngleObjectiveTests(unittest.TestCase):
    def setUp(self):
        def rotation_z(angle):
            return np.array([
                [np.cos(angle), -np.sin(angle), 0.0],
                [np.sin(angle), np.cos(angle), 0.0],
                [0.0, 0.0, 1.0],
            ])

        self.magnets = []
        for magnet_id, center, frame_angle, local_m in (
            ("G1", [-0.020, 0.0, 0.0], 0.31, [6e5, 2e5, 1e5]),
            ("G2", [0.020, 0.0, 0.0], -0.43, [-3e5, 5e5, -1e5]),
        ):
            rotation = rotation_z(frame_angle)
            self.magnets.append({
                "magnet_id": magnet_id,
                "center_m": center,
                "dimensions_m": [0.010, 0.012, 0.008],
                "magnetization_global_Am": (rotation @ np.asarray(local_m)).tolist(),
                "rotation_global_from_local": rotation.tolist(),
            })
        self.points = np.array([
            [0.0, 0.0, 0.030],
            [0.012, 0.018, 0.024],
            [-0.014, 0.009, 0.041],
        ])
        target_magnets = self._perturbed(0.25, -0.18)
        self.target = field(self.points, target_magnets)
        self.weights = np.array([1.0, 2.0, 3.0])

    def _perturbed(self, first_delta, second_delta):
        result = [dict(item) for item in self.magnets]
        for index, delta in enumerate((first_delta, second_delta)):
            rotation = np.asarray(result[index]["rotation_global_from_local"])
            local_m = rotation.T @ np.asarray(result[index]["magnetization_global_Am"])
            magnitude = np.linalg.norm(local_m[:2])
            angle = np.arctan2(local_m[1], local_m[0]) + delta
            local_new = np.array([
                magnitude * np.cos(angle),
                magnitude * np.sin(angle),
                local_m[2],
            ])
            result[index]["magnetization_global_Am"] = (rotation @ local_new).tolist()
        return result

    def test_exact_objective_gradient_matches_finite_difference(self):
        result = field_match_objective_and_gradient(
            self.points, self.magnets, self.target, weights=self.weights
        )
        step = 1e-5
        for index, magnet_id in enumerate(("G1", "G2")):
            delta_plus = [step, 0.0] if index == 0 else [0.0, step]
            delta_minus = [-step, 0.0] if index == 0 else [0.0, -step]
            plus = self._perturbed(*delta_plus)
            minus = self._perturbed(*delta_minus)
            j_plus = field_match_objective_and_gradient(
                self.points, plus, self.target, weights=self.weights
            )["objective_T2"]
            j_minus = field_match_objective_and_gradient(
                self.points, minus, self.target, weights=self.weights
            )["objective_T2"]
            finite_difference = (j_plus - j_minus) / (2.0 * step)
            self.assertAlmostEqual(
                result["gradient_T2_per_rad"][magnet_id],
                finite_difference,
                delta=max(1e-12, abs(finite_difference) * 2e-5),
            )

    def test_periodic_angle_regularization_gradient(self):
        base = field_match_objective_and_gradient(
            self.points, self.magnets, self.target, weights=self.weights
        )
        reference = {}
        for magnet in self.magnets:
            rotation = np.asarray(magnet["rotation_global_from_local"])
            local_m = rotation.T @ np.asarray(magnet["magnetization_global_Am"])
            reference[magnet["magnet_id"]] = np.arctan2(
                local_m[1], local_m[0]
            ) - 0.1
        result = field_match_objective_and_gradient(
            self.points, self.magnets, self.target,
            weights=self.weights,
            angle_regularization_T2_per_rad2=0.02,
            reference_angles_rad=reference,
        )
        self.assertGreater(result["angle_regularization_objective_T2"], 0.0)
        self.assertEqual(set(result["reference_angle_differences_rad"]), {"G1", "G2"})
        step = 1e-5
        for index, magnet_id in enumerate(("G1", "G2")):
            delta_plus = [step, 0.0] if index == 0 else [0.0, step]
            delta_minus = [-step, 0.0] if index == 0 else [0.0, -step]
            j_plus = field_match_objective_and_gradient(
                self.points, self._perturbed(*delta_plus), self.target,
                weights=self.weights,
                angle_regularization_T2_per_rad2=0.02,
                reference_angles_rad=reference,
            )["objective_T2"]
            j_minus = field_match_objective_and_gradient(
                self.points, self._perturbed(*delta_minus), self.target,
                weights=self.weights,
                angle_regularization_T2_per_rad2=0.02,
                reference_angles_rad=reference,
            )["objective_T2"]
            finite_difference = (j_plus - j_minus) / (2.0 * step)
            self.assertAlmostEqual(
                result["gradient_T2_per_rad"][magnet_id],
                finite_difference,
                delta=max(1e-12, abs(finite_difference) * 2e-5),
            )

    def test_extreme_finite_weights_normalize_without_overflow(self):
        result = field_match_objective_and_gradient(
            self.points, self.magnets, self.target,
            weights=[1e308, 1e308, 1e308],
        )
        np.testing.assert_allclose(
            result["normalized_weights"],
            np.full(3, 1.0 / 3.0),
            rtol=1e-15,
            atol=0.0,
        )
        self.assertTrue(np.isfinite(result["objective_T2"]))

    def test_boolean_weights_rejected(self):
        with self.assertRaisesRegex(ValueError, "real numeric"):
            field_match_objective_and_gradient(
                self.points, self.magnets, self.target,
                weights=[True, False, True],
            )

    def test_invalid_target_and_weights_rejected(self):
        with self.assertRaises(ValueError):
            field_match_objective_and_gradient(
                self.points, self.magnets, self.target[:2]
            )
        with self.assertRaises(ValueError):
            field_match_objective_and_gradient(
                self.points, self.magnets, self.target, weights=[1.0, -1.0, 2.0]
            )
        with self.assertRaises(ValueError):
            field_match_objective_and_gradient(
                self.points, self.magnets, self.target,
                angle_regularization_T2_per_rad2=0.1,
            )


if __name__ == "__main__":
    unittest.main()
