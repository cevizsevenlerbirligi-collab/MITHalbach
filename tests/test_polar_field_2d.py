import math
import unittest

import numpy as np

from mithalbach.polar_field_2d import (
    build_polar_material_map,
    _harmonic_face_reluctivity,
    maxwell_stress_force,
    maxwell_stress_torque,
    maxwell_stress_torque_angle_gradients,
    prepare_polar_operator,
    solve_polar_vector_potential,
)


class PolarVectorPotentialTests(unittest.TestCase):
    def test_exact_axisymmetric_tangential_remanence_ring(self):
        # Manufactured exact solution: a uniformly azimuthally magnetized
        # annulus has Btheta=Br0 inside the annulus and zero field outside.
        nr, nt = 128, 32
        rmax = 0.128
        dr = rmax / nr
        r = (np.arange(nr) + 0.5) * dr
        a, b, br0 = 0.032, 0.064, 0.2
        mu = np.ones((nr, nt))
        brm = np.zeros_like(mu)
        btm = np.zeros_like(mu)
        btm[(r >= a) & (r < b), :] = br0

        result = solve_polar_vector_potential(mu, brm, btm, rmax)
        exact_az = br0 * (b - np.clip(r, a, b))
        np.testing.assert_allclose(
            result["A_z_Wb_per_m"][:, 0], exact_az, rtol=2e-8, atol=2e-10
        )
        np.testing.assert_allclose(
            result["A_z_Wb_per_m"], np.repeat(exact_az[:, None], nt, axis=1),
            rtol=2e-8, atol=2e-10
        )
        self.assertLess(result["relative_residual"], 1e-9)
        self.assertTrue(result["converged"])

    def test_zero_remanence_gives_zero_potential_and_field(self):
        shape = (24, 32)
        result = solve_polar_vector_potential(
            np.ones(shape), np.zeros(shape), np.zeros(shape), 0.12
        )
        self.assertEqual(result["iterations"], 0)
        self.assertEqual(float(np.max(np.abs(result["A_z_Wb_per_m"]))), 0.0)
        self.assertEqual(float(np.max(result["B_magnitude_T"])), 0.0)

    def test_individual_magnet_angle_and_rotation_covariance(self):
        nr, nt, rmax = 64, 128, 0.08
        delta = 2 * math.pi * 8 / nt
        sector = {
            "r_inner_m": 0.02,
            "r_outer_m": 0.04,
            "theta_center_rad": 0.0,
            "angular_width_rad": math.pi / 3,
            "mu_r": 1.05,
            "remanence_t": 0.8,
            "magnetization_angle_rad": 0.37,
        }
        base = build_polar_material_map(rmax, nr, nt, [sector])
        rotated_sector = dict(sector)
        rotated_sector["theta_center_rad"] += delta
        rotated_sector["magnetization_angle_rad"] += delta
        rotated = build_polar_material_map(rmax, nr, nt, [rotated_sector])

        base_solution = solve_polar_vector_potential(
            base["mu_r"], base["remanence_radial_t"],
            base["remanence_tangential_t"], rmax,
        )
        rotated_solution = solve_polar_vector_potential(
            rotated["mu_r"], rotated["remanence_radial_t"],
            rotated["remanence_tangential_t"], rmax,
        )
        np.testing.assert_allclose(
            rotated_solution["A_z_Wb_per_m"],
            np.roll(base_solution["A_z_Wb_per_m"], 8, axis=1),
            rtol=2e-7, atol=2e-10,
        )
        np.testing.assert_allclose(
            rotated_solution["B_r_T"],
            np.roll(base_solution["B_r_T"], 8, axis=1),
            rtol=2e-6, atol=2e-8,
        )
        np.testing.assert_allclose(
            rotated_solution["B_theta_T"],
            np.roll(base_solution["B_theta_T"], 8, axis=1),
            rtol=2e-6, atol=2e-8,
        )

    def test_sector_builder_rejects_overlap_and_bad_outer_boundary(self):
        base = {
            "r_inner_m": 0.02, "r_outer_m": 0.04,
            "theta_center_rad": 0.0, "angular_width_rad": math.pi,
            "mu_r": 1.0, "remanence_t": 0.5,
            "magnetization_angle_rad": 0.0,
        }
        with self.assertRaises(ValueError):
            build_polar_material_map(0.08, 32, 64, [base, dict(base)])
        invalid = dict(base)
        invalid["r_outer_m"] = 0.08
        with self.assertRaises(ValueError):
            build_polar_material_map(0.08, 32, 64, [invalid])

    def test_maxwell_stress_torque_requires_airgap_contour(self):
        nr, nt, rmax = 64, 64, 0.08
        sector = {
            "r_inner_m": 0.02, "r_outer_m": 0.04,
            "theta_center_rad": 0.0, "angular_width_rad": math.pi / 2,
            "mu_r": 1.05, "remanence_t": 0.8,
            "magnetization_angle_rad": 0.0,
        }
        material = build_polar_material_map(rmax, nr, nt, [sector])
        solution = solve_polar_vector_potential(
            material["mu_r"], material["remanence_radial_t"],
            material["remanence_tangential_t"], rmax,
        )
        result = maxwell_stress_torque(solution, 0.05, 0.02)
        self.assertTrue(math.isfinite(result["torque_z_Nm"]))
        with self.assertRaises(ValueError):
            maxwell_stress_torque(solution, 0.03, 0.02)

    def test_maxwell_stress_force_is_finite_and_rotation_covariant(self):
        nr, nt, rmax = 64, 128, 0.08
        delta = 2 * math.pi * 8 / nt
        sector = {
            "r_inner_m": 0.02,
            "r_outer_m": 0.04,
            "theta_center_rad": 0.0,
            "angular_width_rad": math.pi / 3,
            "mu_r": 1.05,
            "remanence_t": 0.8,
            "magnetization_angle_rad": 0.37,
        }
        base = build_polar_material_map(rmax, nr, nt, [sector])
        moved_sector = dict(sector)
        moved_sector["theta_center_rad"] += delta
        moved_sector["magnetization_angle_rad"] += delta
        moved = build_polar_material_map(rmax, nr, nt, [moved_sector])
        base_solution = solve_polar_vector_potential(
            base["mu_r"], base["remanence_radial_t"],
            base["remanence_tangential_t"], rmax,
        )
        moved_solution = solve_polar_vector_potential(
            moved["mu_r"], moved["remanence_radial_t"],
            moved["remanence_tangential_t"], rmax,
        )
        base_force = maxwell_stress_force(base_solution, 0.05, 0.02)
        moved_force = maxwell_stress_force(moved_solution, 0.05, 0.02)
        c, sn = math.cos(delta), math.sin(delta)
        expected_x = c * base_force["force_x_N"] - sn * base_force["force_y_N"]
        expected_y = sn * base_force["force_x_N"] + c * base_force["force_y_N"]
        self.assertTrue(math.isfinite(base_force["force_magnitude_N"]))
        self.assertAlmostEqual(moved_force["force_x_N"], expected_x, places=7)
        self.assertAlmostEqual(moved_force["force_y_N"], expected_y, places=7)

    def test_sector_ids_and_cell_masks_are_stable_and_unique(self):
        sectors = [
            {
                "sector_id": "rotor_A",
                "r_inner_m": 0.02,
                "r_outer_m": 0.04,
                "theta_center_rad": 0.0,
                "angular_width_rad": math.pi / 3,
                "mu_r": 1.05,
                "remanence_t": 0.8,
                "magnetization_angle_rad": 0.2,
            },
        ]
        material = build_polar_material_map(0.08, 64, 128, sectors)
        self.assertEqual(material["sector_ids"], ["rotor_A"])
        mask = material["sector_masks"]["rotor_A"]
        self.assertEqual(mask.shape, material["mu_r"].shape)
        self.assertGreater(np.count_nonzero(mask), 0)
        duplicate = [dict(sectors[0]), dict(sectors[0])]
        with self.assertRaisesRegex(ValueError, "duplicate sector_id"):
            build_polar_material_map(0.08, 64, 128, duplicate)

    def test_exact_sector_angle_torque_gradient_matches_finite_difference(self):
        nr, nt, rmax = 64, 128, 0.08
        sectors = [
            {
                "sector_id": "inner",
                "r_inner_m": 0.012,
                "r_outer_m": 0.022,
                "theta_center_rad": 0.0,
                "angular_width_rad": math.pi / 2,
                "mu_r": 1.05,
                "remanence_t": 0.8,
                "magnetization_angle_rad": 0.17,
            },
            {
                "sector_id": "outer",
                "r_inner_m": 0.040,
                "r_outer_m": 0.050,
                "theta_center_rad": math.pi / 2,
                "angular_width_rad": math.pi / 2,
                "mu_r": 1.05,
                "remanence_t": 0.8,
                "magnetization_angle_rad": 1.13,
            },
        ]
        material = build_polar_material_map(rmax, nr, nt, sectors)
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            rmax,
        )
        radius, length = 0.030, 0.020
        sensitivity = maxwell_stress_torque_angle_gradients(
            material, solution, radius, length
        )
        step = 1e-4
        plus_sectors = [dict(item) for item in sectors]
        minus_sectors = [dict(item) for item in sectors]
        plus_sectors[0]["magnetization_angle_rad"] += step
        minus_sectors[0]["magnetization_angle_rad"] -= step
        plus_map = build_polar_material_map(rmax, nr, nt, plus_sectors)
        minus_map = build_polar_material_map(rmax, nr, nt, minus_sectors)
        plus_solution = solve_polar_vector_potential(
            plus_map["mu_r"], plus_map["remanence_radial_t"],
            plus_map["remanence_tangential_t"], rmax,
        )
        minus_solution = solve_polar_vector_potential(
            minus_map["mu_r"], minus_map["remanence_radial_t"],
            minus_map["remanence_tangential_t"], rmax,
        )
        plus_torque = maxwell_stress_torque(
            plus_solution, radius, length
        )["torque_z_Nm"]
        minus_torque = maxwell_stress_torque(
            minus_solution, radius, length
        )["torque_z_Nm"]
        finite_difference = (plus_torque - minus_torque) / (2.0 * step)
        self.assertEqual(
            set(sensitivity["torque_angle_gradients_Nm_per_rad"]),
            {"inner", "outer"},
        )
        self.assertAlmostEqual(
            sensitivity["torque_angle_gradients_Nm_per_rad"]["inner"],
            finite_difference,
            delta=max(1e-10, abs(finite_difference) * 2e-5),
        )
        self.assertEqual(
            sensitivity["evidence_status"],
            "EXACT_FOR_DISCRETIZED_LINEAR_FIXED_PERMEABILITY_MODEL",
        )
        wrong_grid_solution = dict(solution)
        wrong_grid_solution["r_max_m"] = rmax + 1e-3
        with self.assertRaisesRegex(ValueError, "radial domain"):
            maxwell_stress_torque_angle_gradients(
                material, wrong_grid_solution, radius, length
            )
        non_boolean_masks = dict(material)
        non_boolean_masks["sector_masks"] = {
            key: value.astype(float)
            for key, value in material["sector_masks"].items()
        }
        with self.assertRaisesRegex(ValueError, "boolean array"):
            maxwell_stress_torque_angle_gradients(
                non_boolean_masks, solution, radius, length
            )
        overlapping_masks = dict(material)
        overlapping_masks["sector_masks"] = {
            "first": material["sector_masks"]["inner"],
            "second": material["sector_masks"]["inner"],
        }
        with self.assertRaisesRegex(ValueError, "must not overlap"):
            maxwell_stress_torque_angle_gradients(
                overlapping_masks, solution, radius, length
            )

    def test_face_coefficient_uses_harmonic_mean_of_reluctivity(self):
        mu_left = np.array([1.0, 2000.0, 50.0])
        mu_right = np.array([2000.0, 1.0, 50.0])
        face_nu = _harmonic_face_reluctivity(mu_left, mu_right)
        expected = np.array([2.0 / 2001.0, 2.0 / 2001.0, 1.0 / 50.0])
        np.testing.assert_allclose(face_nu, expected, rtol=0, atol=1e-15)
        self.assertLess(face_nu[0], 0.001)
        self.assertGreater(0.5 * (1 / mu_left[0] + 1 / mu_right[0]), 0.5)

    def test_face_reluctivity_average_is_independent_of_array_axis(self):
        mu = np.array([[1.0, 2000.0, 1.0, 2000.0]])
        nu_face = _harmonic_face_reluctivity(mu, np.roll(mu, -1, axis=1))
        np.testing.assert_allclose(nu_face, np.full_like(mu, 2.0 / 2001.0))

    def test_prepared_operator_reuse_matches_fresh_operator_solve(self):
        shape = (32, 64)
        mu = np.ones(shape)
        mu[8:16, 10:25] = 1.05
        brm = np.zeros(shape)
        btm = np.zeros(shape)
        brm[8:16, 10:25] = 0.6
        operator = prepare_polar_operator(mu, 0.08)
        fresh = solve_polar_vector_potential(mu, brm, btm, 0.08)
        reused = solve_polar_vector_potential(
            mu, brm, btm, 0.08, prepared_operator=operator
        )
        np.testing.assert_allclose(
            reused["A_z_Wb_per_m"], fresh["A_z_Wb_per_m"],
            rtol=1e-12, atol=1e-14,
        )
        self.assertLess(reused["relative_residual"], 1e-9)
        with self.assertRaises(ValueError):
            solve_polar_vector_potential(
                np.ones(shape), brm, btm, 0.08,
                prepared_operator=operator,
            )

    def test_invalid_material_inputs_are_rejected(self):
        shape = (16, 16)
        with self.assertRaises(ValueError):
            solve_polar_vector_potential(
                np.zeros(shape), np.zeros(shape), np.zeros(shape), 0.1
            )
        with self.assertRaises(ValueError):
            solve_polar_vector_potential(
                np.ones(shape), np.zeros(shape), np.zeros(shape), 0.1,
                relative_tolerance=1.0,
            )


if __name__ == "__main__":
    unittest.main()
