import unittest

import numpy as np

from mithalbach.inverse_design import (
    solve_target_field,
    target_field_objective,
    validate_target_field_payload,
)


class TargetFieldInverseDesignTests(unittest.TestCase):
    def setUp(self):
        self.ring_specs = [
            {
                "ring_id": "LOWER",
                "count": 8,
                "radius_m": 0.04,
                "z_center_m": -0.012,
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "pattern": "custom",
                "rotor_phase_rad": 0.0,
                "magnetization_pattern_phase_rad": 0.0,
            },
            {
                "ring_id": "UPPER",
                "count": 8,
                "radius_m": 0.04,
                "z_center_m": 0.012,
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "pattern": "custom",
                "rotor_phase_rad": 0.0,
                "magnetization_pattern_phase_rad": 0.0,
            },
        ]
        self.points = np.array([
            [0.0, 0.0, 0.0],
            [0.020, 0.0, 0.0],
        ])
        self.initial = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)

    def test_payload_requires_vector_target_and_16_angles(self):
        payload = {
            "ring_specs": self.ring_specs,
            "points_m": self.points.tolist(),
            "target_B_T": [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
            "initial_angles_rad": self.initial.tolist(),
            "method": "coordinate_search",
            "seed": 17,
        }
        normalized = validate_target_field_payload(payload)
        self.assertEqual(normalized["initial_angles_rad"].shape, (16,))
        with self.assertRaises(ValueError):
            invalid = dict(payload)
            invalid["target_B_T"] = [[0.0, 0.0, 0.0]]
            validate_target_field_payload(invalid)

    def test_objective_returns_real_residual_metrics(self):
        target = np.zeros((2, 3), dtype=float)
        metrics = target_field_objective(
            self.ring_specs,
            self.initial,
            self.points,
            target,
        )
        self.assertEqual(metrics["n_points"], 2)
        self.assertGreaterEqual(metrics["vector_rmse_T"], 0.0)
        self.assertEqual(len(metrics["predicted_B_T"]), 2)
        self.assertEqual(len(metrics["residual_B_T"]), 2)

    def test_coordinate_search_is_reproducible_and_maps_all_angles(self):
        payload = {
            "ring_specs": self.ring_specs,
            "points_m": self.points.tolist(),
            "target_B_T": [[0.0, 0.0, 0.01], [0.0, 0.0, 0.0]],
            "initial_angles_rad": self.initial.tolist(),
            "method": "coordinate_search",
            "seed": 29,
        }
        first = solve_target_field(payload)
        second = solve_target_field(payload)
        self.assertEqual(first["evidence_status"], "SIMULATED_TARGET_FIELD_INVERSE_DESIGN")
        self.assertEqual(first["best_angles_rad"], second["best_angles_rad"])
        self.assertEqual(len(first["best_angles_rad"]), 16)
        self.assertGreater(first["evaluations"], 1)
        self.assertIn("objective_metrics", first)

    def test_differential_evolution_is_seed_reproducible(self):
        payload = {
            "ring_specs": self.ring_specs,
            "points_m": self.points.tolist(),
            "target_B_T": [[0.0, 0.0, 0.01], [0.0, 0.0, 0.0]],
            "initial_angles_rad": self.initial.tolist(),
            "method": "differential_evolution",
            "seed": 41,
        }
        first = solve_target_field(payload)
        second = solve_target_field(payload)
        self.assertEqual(first["best_angles_rad"], second["best_angles_rad"])
        self.assertEqual(first["seed"], 41)
        self.assertEqual(len(first["trace"]), 6)


if __name__ == "__main__":
    unittest.main()
