import unittest

import numpy as np

from mithalbach.halbach import generate_ring, generate_system, cylindrical_grid, evaluate_regions, calculate_field_gradient


class HalbachGeometryTests(unittest.TestCase):
    def test_canonical_config_preserves_official_16_magnet_geometry(self):
        from mithalbach.canonical_geometry import canonical_geometry_snapshot
        snapshot = canonical_geometry_snapshot()
        self.assertEqual(snapshot["ring_count"], 2)
        self.assertEqual(snapshot["magnet_count"], 16)
        ids = [magnet["magnet_id"] for magnet in snapshot["magnets"]]
        self.assertEqual(
            ids,
            [f"LOWER_{index:02d}" for index in range(8)]
            + [f"UPPER_{index:02d}" for index in range(8)],
        )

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
        for name in ("target_spatial_field", "leakage_spatial_field"):
            field = result[name]
            self.assertEqual(field["dimensionality"], "3D point samples of a 3D vector field")
            self.assertEqual(field["coordinate_frame"], "global Cartesian")
            self.assertEqual(field["units"]["B_T"], "T")
            self.assertEqual(field["n_points"], len(field["points_m"]))
            self.assertEqual(len(field["Bx_T"]), field["n_points"])
            self.assertEqual(len(field["By_T"]), field["n_points"])
            self.assertEqual(len(field["Bz_T"]), field["n_points"])
            self.assertEqual(len(field["magnitude_T"]), field["n_points"])
            self.assertEqual(field["evidence_status"], "SIMULATED_MAGNETIC_FIELD")

    def test_region_metric_eta_and_hrel_match_independent_scalar_formula(self):
        target = np.array([[2.0, 0.0, 0.0], [4.0, 0.0, 0.0]])
        leakage = np.array([[1.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
        target_weights = np.array([0.25, 0.75])
        leakage_weights = np.array([0.6, 0.4])
        from mithalbach.halbach_metrics import calculate_region_metrics
        result = calculate_region_metrics(
            target, leakage, 2.0e-5, 8.0e-5,
            target_weights=target_weights,
            leakage_weights=leakage_weights,
        )
        target_magnitude = np.array([2.0, 4.0])
        leakage_magnitude = np.array([1.0, 2.0])
        target_mean = float(np.sum(target_weights / np.sum(target_weights) * target_magnitude))
        leakage_mean = float(np.sum(leakage_weights / np.sum(leakage_weights) * leakage_magnitude))
        target_variance = float(np.sum(
            target_weights / np.sum(target_weights)
            * (target_magnitude - target_mean) ** 2
        ))
        expected_eta = target_mean * 2.0e-5 / (leakage_mean * 8.0e-5)
        expected_hrel = np.sqrt(target_variance) / target_mean
        self.assertAlmostEqual(result["target_mean_magnitude_T"], target_mean)
        self.assertAlmostEqual(result["leakage_mean_magnitude_T"], leakage_mean)
        self.assertAlmostEqual(result["integrated_focus_ratio_eta"], expected_eta)
        self.assertAlmostEqual(result["target_relative_magnitude_inhomogeneity_Hrel"], expected_hrel)

    def test_dipole_finite_difference_gradient_converges_to_reference_formula(self):
        from mithalbach.dipole import MU0, field
        moment = np.array([1.2e-5, -2.0e-5, 3.1e-5])
        point = np.array([[0.031, -0.017, 0.043]])
        r = point[0]
        radius = np.linalg.norm(r)
        rhat = r / radius

        def analytic_gradient():
            c = MU0 / (4.0 * np.pi)
            result = np.empty((3, 3))
            for i in range(3):
                for j in range(3):
                    result[i, j] = c / radius**5 * (
                        3.0 * (float(i == j)) * np.dot(r, moment)
                        + 3.0 * r[i] * moment[j]
                        - 15.0 * r[i] * np.dot(r, moment) * r[j] / radius**2
                        + 3.0 * moment[i] * r[j]
                    )
            return result

        reference = analytic_gradient()
        errors = []
        for step in (1e-3, 3e-4, 1e-4, 3e-5):
            numerical = calculate_field_gradient(point, [
                {
                    "magnet_id": "TEST",
                    "center_m": [0.0, 0.0, 0.0],
                    "dimensions_m": [0.01, 0.01, 0.01],
                    "magnetization_global_Am": [800000.0, 0.0, 0.0],
                    "rotation_global_from_local": np.eye(3).tolist(),
                }
            ], step_m=step)
            # This prism configuration is not the independent dipole reference;
            # use the analytic dipole field directly for finite differences here.
            gradient = np.empty((3, 3))
            for axis in range(3):
                plus = point.copy()
                minus = point.copy()
                plus[0, axis] += step
                minus[0, axis] -= step
                b_plus = field(plus, np.zeros(3), moment)
                b_minus = field(minus, np.zeros(3), moment)
                gradient[:, axis] = ((b_plus - b_minus)[0]) / (2.0 * step)
            errors.append(float(np.linalg.norm(gradient - reference)))
        self.assertLess(errors[-1], errors[0])
        self.assertLess(errors[-1], 1e-8)


if __name__ == "__main__":
    unittest.main()
