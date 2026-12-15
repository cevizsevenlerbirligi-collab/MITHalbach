import math
import unittest

import numpy as np

from mithalbach.linear_response_quadratic import MU0, angles_to_coefficients
from mithalbach.linear_response_basis import (
    build_airgap_quadratic_forms,
    compose_response_fields,
    generate_magnet_response_basis,
    verify_response_superposition,
)


class LinearResponseBasisTests(unittest.TestCase):
    def setUp(self):
        self.r_max = 0.08
        self.nr = 48
        self.nt = 64
        self.magnets = [
            {
                "r_inner_m": 0.02,
                "r_outer_m": 0.04,
                "theta_center_rad": 0.0,
                "angular_width_rad": math.pi / 2,
                "mu_r": 1.05,
                "remanence_t": 1.21,
                "magnetization_angle_rad": 0.2,
            },
            {
                "r_inner_m": 0.02,
                "r_outer_m": 0.04,
                "theta_center_rad": math.pi,
                "angular_width_rad": math.pi / 2,
                "mu_r": 1.05,
                "remanence_t": 1.21,
                "magnetization_angle_rad": -0.4,
            },
        ]

    def test_basis_has_two_unit_responses_per_magnet(self):
        basis = generate_magnet_response_basis(
            self.r_max, self.nr, self.nt, self.magnets
        )
        self.assertEqual(basis["magnet_count"], 2)
        self.assertEqual(len(basis["basis"]), 4)
        self.assertEqual(
            [(item["magnet_index"], item["axis"]) for item in basis["basis"]],
            [(0, "x"), (0, "y"), (1, "x"), (1, "y")],
        )
        self.assertTrue(basis["operator_reuse"])

    def test_seeded_random_angles_and_remanence_match_direct_pde_solution(self):
        basis = generate_magnet_response_basis(
            self.r_max, self.nr, self.nt, self.magnets
        )
        rng = np.random.default_rng(20261215)
        for trial in range(3):
            remanence = rng.uniform(0.65, 1.45, size=2)
            angles = rng.uniform(-math.pi, math.pi, size=2)
            with self.subTest(trial=trial):
                check = verify_response_superposition(
                    basis,
                    self.r_max,
                    self.nr,
                    self.nt,
                    self.magnets,
                    remanence,
                    angles,
                )
                self.assertTrue(check["passed"], check)
                self.assertLess(check["maximum_relative_l2_error"], 5e-7)

    def test_composed_fields_are_linear_and_angle_specific(self):
        basis = generate_magnet_response_basis(
            self.r_max, self.nr, self.nt, self.magnets
        )
        first = compose_response_fields(basis, [1.21, 1.21], [0.0, 0.0])
        second = compose_response_fields(
            basis, [1.21, 1.21], [math.pi / 2, -math.pi / 2]
        )
        self.assertFalse(np.allclose(first["A_z_Wb_per_m"], second["A_z_Wb_per_m"]))
        self.assertTrue(np.all(np.isfinite(first["B_magnitude_T"])))

    def test_physical_basis_quadratic_torque_and_forces_match_direct_stress(self):
        basis = generate_magnet_response_basis(
            self.r_max, self.nr, self.nt, self.magnets
        )
        radius = 0.05
        length = 0.02
        forms = build_airgap_quadratic_forms(basis, radius, length)
        remanence = np.array([1.21, 1.21])
        angles = np.array([0.73, -1.14])
        coefficients = angles_to_coefficients(angles, remanence)
        composed = compose_response_fields(basis, remanence, angles)
        r = np.asarray(basis["r_centers_m"])
        theta = np.asarray(basis["theta_centers_rad"])
        br = np.array([
            np.interp(radius, r, composed["B_r_T"][:, j])
            for j in range(len(theta))
        ])
        bt = np.array([
            np.interp(radius, r, composed["B_theta_T"][:, j])
            for j in range(len(theta))
        ])
        dtheta = 2 * math.pi / len(theta)
        direct_torque = length * radius**2 / MU0 * np.sum(br * bt) * dtheta
        direct_fx = length * radius / MU0 * np.sum(
            0.5 * np.cos(theta) * (br**2 - bt**2)
            - np.sin(theta) * br * bt
        ) * dtheta
        direct_fy = length * radius / MU0 * np.sum(
            0.5 * np.sin(theta) * (br**2 - bt**2)
            + np.cos(theta) * br * bt
        ) * dtheta
        self.assertAlmostEqual(
            coefficients @ forms["torque_matrix"] @ coefficients,
            direct_torque, places=8,
        )
        self.assertAlmostEqual(
            coefficients @ forms["force_x_matrix"] @ coefficients,
            direct_fx, places=8,
        )
        self.assertAlmostEqual(
            coefficients @ forms["force_y_matrix"] @ coefficients,
            direct_fy, places=8,
        )

    def test_basis_memory_limit_fails_before_solving(self):
        with self.assertRaises(MemoryError):
            generate_magnet_response_basis(
                self.r_max, self.nr, self.nt, self.magnets,
                max_basis_memory_bytes=1,
            )

    def test_invalid_angle_vector_is_rejected(self):
        basis = generate_magnet_response_basis(
            self.r_max, self.nr, self.nt, self.magnets
        )
        with self.assertRaises(ValueError):
            compose_response_fields(basis, [1.21], [0.0])


if __name__ == "__main__":
    unittest.main()
