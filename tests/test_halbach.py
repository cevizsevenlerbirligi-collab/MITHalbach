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
            pattern="ideal_dipole_halbach", rotor_phase_rad=0.31,
        )
        expected = [2.0 * np.pi * i / 8 for i in range(8)]
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in magnets],
            expected,
        )



    def test_rotor_phase_rotates_complete_ring_but_not_local_magnetization_angles(self):
        base = generate_ring(
            "H", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            pattern="ideal_dipole_halbach", rotor_phase_rad=0.0,
            magnetization_pattern_phase_rad=0.17,
        )
        phase = 0.31
        rotated = generate_ring(
            "H", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            pattern="ideal_dipole_halbach", rotor_phase_rad=phase,
            magnetization_pattern_phase_rad=0.17,
        )
        rotation = np.array([
            [np.cos(phase), -np.sin(phase), 0.0],
            [np.sin(phase), np.cos(phase), 0.0],
            [0.0, 0.0, 1.0],
        ])
        base_centers = np.asarray([m["center_m"] for m in base])
        rotated_centers = np.asarray([m["center_m"] for m in rotated])
        base_m = np.asarray([m["magnetization_global_Am"] for m in base])
        rotated_m = np.asarray([m["magnetization_global_Am"] for m in rotated])
        np.testing.assert_allclose(rotated_centers, base_centers @ rotation.T, atol=1e-14)
        np.testing.assert_allclose(rotated_m, base_m @ rotation.T, atol=1e-8)
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in rotated],
            [m["magnetization_angle_from_radial_rad"] for m in base],
        )

    def test_pattern_phase_changes_magnetization_without_moving_centers(self):
        base = generate_ring(
            "H", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            pattern="ideal_dipole_halbach", magnetization_pattern_phase_rad=0.0,
        )
        phase = 0.23
        shifted = generate_ring(
            "H", 8, 0.04, 0.0, [0.01, 0.01, 0.01], 8e5,
            pattern="ideal_dipole_halbach", magnetization_pattern_phase_rad=phase,
        )
        np.testing.assert_allclose(
            [m["center_m"] for m in shifted], [m["center_m"] for m in base], atol=1e-14
        )
        np.testing.assert_allclose(
            np.asarray([m["magnetization_angle_from_radial_rad"] for m in shifted]),
            np.asarray([m["magnetization_angle_from_radial_rad"] for m in base]) + phase,
        )

    def test_legacy_phase_field_is_rejected(self):
        ring = {
            "ring_id": "R", "count": 4, "radius_m": 0.04,
            "z_center_m": 0.0, "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_magnitude_Am": 8e5, "pattern": "ideal_dipole_halbach",
            "phase_rad": 0.2,
        }
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            generate_system([ring])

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
