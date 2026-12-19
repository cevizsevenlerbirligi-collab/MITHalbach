import unittest

import numpy as np

from mithalbach.halbach import generate_ring, generate_system, cylindrical_grid, evaluate_regions, calculate_field_gradient


class HalbachGeometryTests(unittest.TestCase):
    def test_ring_has_expected_count_and_radial_positions(self):
        magnets = generate_ring(
            "R", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            magnetization_angles_rad=np.zeros(8),
        )
        self.assertEqual(len(magnets), 8)
        np.testing.assert_allclose(
            np.linalg.norm([m["center_m"][:2] for m in magnets], axis=1),
            np.full(8, 0.04),
        )

    def test_prescribed_magnetization_magnitude_is_preserved_for_every_angle(self):
        magnitude = 8.0e5
        angles = np.linspace(-np.pi, np.pi, 17, endpoint=False)
        magnets = generate_ring(
            "M", len(angles), 0.04, 0.0, [0.01, 0.01, 0.01], magnitude,
            magnetization_angles_rad=angles,
        )
        vectors = np.asarray([item["magnetization_global_Am"] for item in magnets])
        np.testing.assert_allclose(
            np.linalg.norm(vectors, axis=1),
            np.full(len(angles), magnitude),
            rtol=1e-13,
            atol=1e-9,
        )

    def test_custom_angles_are_preserved(self):
        angles = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)
        magnets = generate_ring(
            "R", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            magnetization_angles_rad=angles,
        )
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in magnets], angles
        )

    def test_ideal_dipole_halbach_pattern_uses_phi_relative_angle(self):
        magnets = generate_ring(
            "H", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            pattern="ideal_dipole_halbach", phase_rad=0.31,
        )
        expected = [m["azimuth_rad"] for m in magnets]
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in magnets],
            expected,
        )


    def test_generate_two_coaxial_rings(self):
        system = generate_system([
            {
                "ring_id": "LOW", "count": 8, "radius_m": 0.04,
                "z_center_m": -0.012, "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "magnetization_angles_rad": np.zeros(8),
            },
            {
                "ring_id": "HIGH", "count": 8, "radius_m": 0.04,
                "z_center_m": 0.012, "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "magnetization_angles_rad": np.zeros(8),
            },
        ])
        self.assertEqual(len(system), 16)
        self.assertEqual(len({item["magnet_id"] for item in system}), 16)

    def test_invalid_angle_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_ring(
                "R", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
                magnetization_angles_rad=[0.0, 1.0],
            )

    def test_cylindrical_grid_weights_sum_to_exact_volume(self):
        points, weights, volume = cylindrical_grid(
            0.01, 0.03, -0.02, 0.02, n_r=5, n_phi=24, n_z=4
        )
        expected = np.pi * (0.03**2 - 0.01**2) * 0.04
        self.assertEqual(points.shape, (5 * 24 * 4, 3))
        self.assertAlmostEqual(float(np.sum(weights)), expected, places=14)
        self.assertAlmostEqual(volume, expected, places=14)

    def test_cylindrical_grid_rejects_invalid_bounds(self):
        with self.assertRaises(ValueError):
            cylindrical_grid(0.03, 0.01, -0.01, 0.01)


    def test_field_gradient_has_expected_tensor_shape(self):
        magnets = generate_ring(
            "R", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            magnetization_angles_rad=np.zeros(8),
        )
        gradient = calculate_field_gradient(
            np.array([[0.0, 0.0, 0.015], [0.0, 0.005, 0.015]]),
            magnets, step_m=1e-4,
        )
        self.assertEqual(gradient.shape, (2, 3, 3))
        self.assertTrue(np.all(np.isfinite(gradient)))

    def test_region_metrics_evaluate_ring_system(self):
        magnets = generate_ring(
            "R", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            magnetization_angles_rad=np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False),
        )
        result = evaluate_regions(
            magnets,
            {"r_min_m": 0.0, "r_max_m": 0.02, "z_min_m": -0.004, "z_max_m": 0.004},
            {"r_min_m": 0.06, "r_max_m": 0.08, "z_min_m": -0.004, "z_max_m": 0.004},
            solver="analytic", target_resolution=(3, 12, 3),
            leakage_resolution=(3, 12, 3), gradient_step_m=1e-4,
        )
        self.assertEqual(result["evidence_status"], "SIMULATED_HALBACH_METRICS")
        self.assertGreater(result["metrics"]["target_mean_magnitude_T"], 0)
        self.assertGreater(result["metrics"]["integrated_focus_ratio_eta"], 0)
        self.assertGreater(result["target_gradient_metrics"]["mean_frobenius_norm_T_per_m"], 0)


if __name__ == "__main__":
    unittest.main()
