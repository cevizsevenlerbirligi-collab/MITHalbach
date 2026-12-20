import unittest

import numpy as np

from mithalbach.angle_optimization import optimize_field_match_angles
from mithalbach.multimagnet import field


class MagnetAngleOptimizationTests(unittest.TestCase):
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

    def test_optimizer_reduces_objective_monotonically(self):
        result = optimize_field_match_angles(
            self.points,
            self.magnets,
            self.target,
            weights=self.weights,
            max_iterations=250,
            gradient_tolerance_T2_per_rad=1e-14,
            initial_step_rad=0.2,
        )
        history = np.asarray(result["objective_history_T2"])
        self.assertLess(result["final_objective_T2"], result["initial_objective_T2"])
        self.assertTrue(np.all(np.diff(history) <= 0.0))
        self.assertEqual(len(history), result["iterations"] + 1)
        self.assertEqual(set(result["angle_offsets_rad"]), {"G1", "G2"})
        self.assertTrue(all(-np.pi <= value < np.pi for value in result["angle_offsets_rad"].values()))

    def test_optimizer_preserves_each_magnetization_magnitude_and_axial_component(self):
        result = optimize_field_match_angles(
            self.points, self.magnets, self.target,
            max_iterations=20,
        )
        for original, optimized in zip(self.magnets, result["optimized_magnets"]):
            rotation = np.asarray(original["rotation_global_from_local"])
            initial_local = rotation.T @ np.asarray(original["magnetization_global_Am"])
            final_local = rotation.T @ np.asarray(optimized["magnetization_global_Am"])
            self.assertAlmostEqual(
                np.linalg.norm(initial_local[:2]),
                np.linalg.norm(final_local[:2]),
                delta=1e-9,
            )
            self.assertAlmostEqual(initial_local[2], final_local[2], delta=1e-9)

    def test_optimizer_rejects_invalid_controls(self):
        with self.assertRaises(ValueError):
            optimize_field_match_angles(
                self.points, self.magnets, self.target, max_iterations=True
            )
        with self.assertRaises(ValueError):
            optimize_field_match_angles(
                self.points, self.magnets, self.target, armijo_c1=1.0
            )
        with self.assertRaises(ValueError):
            optimize_field_match_angles(
                self.points, self.magnets, self.target,
                minimum_step_rad=0.5, initial_step_rad=0.25,
            )
        with self.assertRaisesRegex(ValueError, "gradient_tolerance"):
            optimize_field_match_angles(
                self.points, self.magnets, self.target,
                gradient_tolerance_T2_per_rad="not-a-number",
            )
        with self.assertRaisesRegex(ValueError, "backtracking_factor"):
            optimize_field_match_angles(
                self.points, self.magnets, self.target,
                backtracking_factor=None,
            )


if __name__ == "__main__":
    unittest.main()
