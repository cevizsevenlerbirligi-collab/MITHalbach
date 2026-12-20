import unittest

import numpy as np

from mithalbach.multimagnet import field, field_angle_gradients, field_contributions, validate_system
from mithalbach.prism_analytic import field as single_prism_field


class MultiMagnetTests(unittest.TestCase):
    def setUp(self):
        self.magnet_a = {
            "magnet_id": "A",
            "center_m": [-0.012, 0.0, 0.0],
            "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_global_Am": [0.0, 0.0, 8e5],
        }
        self.magnet_b = {
            "magnet_id": "B",
            "center_m": [0.012, 0.0, 0.0],
            "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_global_Am": [0.0, 0.0, -8e5],
        }
        self.points = np.array([[0.0, 0.0, 0.025], [0.0, 0.015, 0.02]])

    def test_single_magnet_matches_existing_prism_solver(self):
        expected = single_prism_field(
            self.points, self.magnet_a["center_m"], self.magnet_a["dimensions_m"],
            self.magnet_a["magnetization_global_Am"],
        )
        actual = field(self.points, [self.magnet_a])
        np.testing.assert_allclose(actual, expected, rtol=1e-13, atol=1e-15)

    def test_two_magnet_field_is_vector_sum_of_individual_fields(self):
        a = field(self.points, [self.magnet_a])
        b = field(self.points, [self.magnet_b])
        combined = field(self.points, [self.magnet_a, self.magnet_b])
        np.testing.assert_allclose(combined, a + b, rtol=1e-13, atol=1e-15)

    def test_contributions_preserve_magnet_identity(self):
        result = field_contributions(self.points, [self.magnet_a, self.magnet_b])
        self.assertEqual(set(result["contributions_B_T"]), {"A", "B"})
        np.testing.assert_allclose(
            result["total_B_T"],
            result["contributions_B_T"]["A"] + result["contributions_B_T"]["B"],
        )

    def test_volume_integral_solver_available(self):
        analytic = field(self.points, [self.magnet_a, self.magnet_b], solver="analytic")
        volume = field(
            self.points, [self.magnet_a, self.magnet_b],
            solver="volume_integral", order=16,
        )
        np.testing.assert_allclose(volume, analytic, rtol=2e-8, atol=1e-12)

    def test_overlapping_magnets_rejected(self):
        overlap = dict(self.magnet_b)
        overlap["center_m"] = [-0.008, 0.0, 0.0]
        with self.assertRaises(ValueError):
            validate_system([self.magnet_a, overlap])

    def test_face_touching_magnets_allowed(self):
        touching = dict(self.magnet_b)
        touching["center_m"] = [-0.002, 0.0, 0.0]
        # A and B are adjacent along x and share one face.
        result = validate_system([self.magnet_a, touching])
        self.assertEqual(len(result), 2)

    def test_duplicate_ids_rejected(self):
        duplicate = dict(self.magnet_b)
        duplicate["magnet_id"] = "A"
        with self.assertRaises(ValueError):
            validate_system([self.magnet_a, duplicate])

    def test_exact_angle_gradient_matches_central_finite_difference(self):
        def rotation_z(angle):
            return np.array([
                [np.cos(angle), -np.sin(angle), 0.0],
                [np.sin(angle), np.cos(angle), 0.0],
                [0.0, 0.0, 1.0],
            ])

        magnets = []
        for magnet_id, center, frame_angle, local_m in (
            ("G1", [-0.020, 0.0, 0.0], 0.31, [6e5, 2e5, 1e5]),
            ("G2", [0.020, 0.0, 0.0], -0.43, [-3e5, 5e5, -1e5]),
        ):
            rotation = rotation_z(frame_angle)
            magnets.append({
                "magnet_id": magnet_id,
                "center_m": center,
                "dimensions_m": [0.010, 0.012, 0.008],
                "magnetization_global_Am": (rotation @ np.asarray(local_m)).tolist(),
                "rotation_global_from_local": rotation.tolist(),
            })
        points = np.array([
            [0.0, 0.0, 0.030],
            [0.012, 0.018, 0.024],
            [-0.014, 0.009, 0.041],
        ])
        step = 1e-5
        for solver in ("analytic", "surface_quadrature", "volume_integral"):
            result = field_angle_gradients(points, magnets, solver=solver, order=8)
            for target in magnets:
                plus = [dict(item) for item in magnets]
                minus = [dict(item) for item in magnets]
                index = next(i for i, item in enumerate(magnets) if item["magnet_id"] == target["magnet_id"])
                rotation = np.asarray(target["rotation_global_from_local"])
                local_m = rotation.T @ np.asarray(target["magnetization_global_Am"])
                magnitude = np.linalg.norm(local_m[:2])
                angle = np.arctan2(local_m[1], local_m[0])
                plus_local = np.array([
                    magnitude * np.cos(angle + step),
                    magnitude * np.sin(angle + step),
                    local_m[2],
                ])
                minus_local = np.array([
                    magnitude * np.cos(angle - step),
                    magnitude * np.sin(angle - step),
                    local_m[2],
                ])
                plus[index]["magnetization_global_Am"] = (rotation @ plus_local).tolist()
                minus[index]["magnetization_global_Am"] = (rotation @ minus_local).tolist()
                finite_difference = (
                    field(points, plus, solver=solver, order=8)
                    - field(points, minus, solver=solver, order=8)
                ) / (2.0 * step)
                np.testing.assert_allclose(
                    result["dB_dtheta_T_per_rad"][target["magnet_id"]],
                    finite_difference, rtol=3e-6, atol=2e-10,
                    err_msg=f"solver={solver}, magnet={target['magnet_id']}",
                )

    def test_angle_gradient_rejects_zero_transverse_magnetization(self):
        with self.assertRaisesRegex(ValueError, "no transverse magnetization"):
            field_angle_gradients(self.points, [self.magnet_a])

    def test_invalid_solver_rejected(self):
        with self.assertRaises(ValueError):
            field(self.points, [self.magnet_a], solver="unknown")


if __name__ == "__main__":
    unittest.main()
