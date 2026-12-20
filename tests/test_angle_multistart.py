import unittest

import numpy as np

from mithalbach.angle_multistart import optimize_field_match_angles_multistart
from mithalbach.multimagnet import field


class MagnetAngleMultistartTests(unittest.TestCase):
    def setUp(self):
        self.magnets = [
            {
                "magnet_id": "A",
                "center_m": [-0.015, 0.0, 0.0],
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_global_Am": [6e5, 2e5, 1e5],
            },
            {
                "magnet_id": "B",
                "center_m": [0.015, 0.0, 0.0],
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_global_Am": [-3e5, 5e5, -1e5],
            },
        ]
        self.points = np.array([
            [0.0, 0.0, 0.03],
            [0.01, 0.012, 0.025],
            [-0.012, 0.008, 0.04],
        ])
        target_magnets = [dict(item) for item in self.magnets]
        for magnet, angle_delta in zip(target_magnets, (0.3, -0.2)):
            m = np.asarray(magnet["magnetization_global_Am"], dtype=float)
            angle = np.arctan2(m[1], m[0]) + angle_delta
            magnitude = np.linalg.norm(m[:2])
            magnet["magnetization_global_Am"] = [
                magnitude * np.cos(angle),
                magnitude * np.sin(angle),
                m[2],
            ]
        self.target = field(self.points, target_magnets)

    def test_multistart_is_deterministic_and_selects_best_run(self):
        kwargs = {
            "n_starts": 4,
            "max_iterations": 100,
            "initial_step_rad": 0.2,
        }
        first = optimize_field_match_angles_multistart(
            self.points, self.magnets, self.target, **kwargs
        )
        second = optimize_field_match_angles_multistart(
            self.points, self.magnets, self.target, **kwargs
        )
        self.assertEqual(first["best_start_index"], second["best_start_index"])
        self.assertAlmostEqual(
            first["final_objective_T2"], second["final_objective_T2"], places=20
        )
        self.assertEqual(first["n_starts"], 4)

        numpy_integer = optimize_field_match_angles_multistart(
            self.points, self.magnets, self.target,
            n_starts=np.int64(2),
            max_iterations=20,
        )
        self.assertEqual(numpy_integer["n_starts"], 2)
        self.assertAlmostEqual(
            first["final_objective_T2"],
            min(run["final_objective_T2"] for run in first["runs"]),
            places=20,
        )
        self.assertTrue(all(
            run["final_objective_T2"] <= run["initial_objective_T2"]
            for run in first["runs"]
        ))

    def test_invalid_start_count_rejected(self):
        with self.assertRaises(ValueError):
            optimize_field_match_angles_multistart(
                self.points, self.magnets, self.target, n_starts=0
            )
        with self.assertRaises(ValueError):
            optimize_field_match_angles_multistart(
                self.points, self.magnets, self.target, n_starts=True
            )


if __name__ == "__main__":
    unittest.main()
