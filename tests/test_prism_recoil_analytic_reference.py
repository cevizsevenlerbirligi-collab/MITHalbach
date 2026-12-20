"""Independent closed-form checks for one-cell rectangular-prism recoil.

These tests validate the cell-centred solver against the exact point-centre
demagnetization tensor for a uniformly magnetized rectangular prism. They do
not validate multi-cell mesh convergence or the external field kernel.
"""
from __future__ import annotations

import math
import unittest

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.material import PermanentMagnetMaterial
from mithalbach.prism_demagnetization import solve_prism_recoil_cells


def centre_demagnetizing_factors(dimensions_m):
    """Exact diagonal point-demagnetization factors at a prism centre."""
    a, b, c = np.asarray(dimensions_m, dtype=float)
    radius = math.sqrt(a*a + b*b + c*c)
    return np.asarray([
        (2.0 / math.pi) * math.atan((b*c) / (a*radius)),
        (2.0 / math.pi) * math.atan((a*c) / (b*radius)),
        (2.0 / math.pi) * math.atan((a*b) / (c*radius)),
    ])


class OneCellAnalyticRecoilReferenceTests(unittest.TestCase):
    def setUp(self):
        self.material = PermanentMagnetMaterial(
            grade="N50 candidate",
            supplier="Shin-Etsu",
            br_reference_T=1.415,
            br_min_T=1.39,
            br_max_T=1.44,
            mu_recoil=1.05,
            reference_temperature_K=293.15,
            alpha_br_per_K=-0.0012,
            valid_temperature_min_K=293.15,
            valid_temperature_max_K=413.15,
            hcB_min_A_per_m=939e3,
            hcJ_min_A_per_m=995e3,
            alpha_hcJ_per_K=-0.0064,
            source="Shin-Etsu N50 datasheet; provisional midpoint fixture",
        )

    def _closed_form(self, dimensions, easy_local, external_global, rotation):
        factors = centre_demagnetizing_factors(dimensions)
        easy_local = np.asarray(easy_local, dtype=float)
        easy_local /= np.linalg.norm(easy_local)
        easy_global = rotation @ easy_local
        effective_factor = float(np.dot(factors, easy_local**2))
        h_external_parallel = float(
            np.dot(np.asarray(external_global, dtype=float), easy_global)
        )
        susceptibility = self.material.mu_recoil - 1.0
        br = self.material.br_at_temperature(293.15)
        magnetization = (
            br / MU0 + susceptibility * h_external_parallel
        ) / (1.0 + susceptibility * effective_factor)
        h_internal_parallel = h_external_parallel - effective_factor * magnetization
        return factors, effective_factor, magnetization, h_internal_parallel

    def test_centre_factors_sum_to_unity_under_axis_permutations(self):
        dimensions = (0.020, 0.010, 0.005)
        for permuted in (
            dimensions,
            (dimensions[0], dimensions[2], dimensions[1]),
            (dimensions[1], dimensions[0], dimensions[2]),
            (dimensions[1], dimensions[2], dimensions[0]),
            (dimensions[2], dimensions[0], dimensions[1]),
            (dimensions[2], dimensions[1], dimensions[0]),
        ):
            factors = centre_demagnetizing_factors(permuted)
            self.assertTrue(np.all(factors > 0.0))
            self.assertAlmostEqual(float(np.sum(factors)), 1.0, places=14)

    def test_one_cell_recoil_matches_closed_form_with_parallel_and_transverse_external_field(self):
        dimensions = (0.020, 0.010, 0.005)
        angle = 0.41
        rotation = np.asarray([
            [math.cos(angle), 0.0, math.sin(angle)],
            [0.0, 1.0, 0.0],
            [-math.sin(angle), 0.0, math.cos(angle)],
        ])
        easy_local = np.asarray([1.0, 2.0, 3.0])
        easy_local /= np.linalg.norm(easy_local)
        easy_global = rotation @ easy_local
        # Contains both parallel and transverse components relative to the
        # easy axis. Only the parallel component enters this scalar model.
        external = 180_000.0 * easy_global + np.asarray([25_000.0, -40_000.0, 12_000.0])
        factors, effective_factor, expected_m, expected_h = self._closed_form(
            dimensions, easy_local, external, rotation
        )
        result = solve_prism_recoil_cells(
            self.material,
            (0.0, 0.0, 0.0),
            dimensions,
            easy_axis_local=easy_local,
            rotation_global_from_local=rotation,
            external_field_global_A_per_m=external,
            temperature_K=293.15,
            subdivisions=(1, 1, 1),
            quadrature_order=32,
            tolerance=1e-8,
        )
        actual_m = result["cell_magnetization_parallel_A_per_m"][0]
        actual_h = result["cell_H_internal_parallel_A_per_m"][0]
        self.assertAlmostEqual(actual_m, expected_m, delta=expected_m * 3e-4)
        self.assertAlmostEqual(actual_h, expected_h, delta=max(1.0, abs(expected_h)) * 3e-4)
        self.assertAlmostEqual(
            result["linear_system_diagnostic"][
                "analytic_axis_projected_self_factor_expected_A_per_m_per_A_per_m"
            ],
            -effective_factor,
            places=12,
        )
        self.assertAlmostEqual(float(np.sum(factors)), 1.0, places=14)
        energy = result["linear_system_diagnostic"]["demagnetizing_energy_J"]
        energy_density = result["linear_system_diagnostic"][
            "demagnetizing_energy_density_J_per_m3"
        ]
        self.assertTrue(math.isfinite(energy))
        self.assertTrue(math.isfinite(energy_density))
        self.assertGreater(energy, 0.0)
        self.assertGreater(energy_density, 0.0)

    def test_reversing_parallel_external_field_changes_recoil_by_closed_form(self):
        dimensions = (0.020, 0.010, 0.005)
        easy_local = np.asarray([0.0, 0.0, 1.0])
        rotation = np.eye(3)
        for applied in (150_000.0, -150_000.0):
            external = np.asarray([0.0, 0.0, applied])
            _, _, expected_m, expected_h = self._closed_form(
                dimensions, easy_local, external, rotation
            )
            result = solve_prism_recoil_cells(
                self.material,
                (0.0, 0.0, 0.0),
                dimensions,
                easy_axis_local=easy_local,
                external_field_global_A_per_m=external,
                temperature_K=293.15,
                subdivisions=(1, 1, 1),
                quadrature_order=32,
                tolerance=1e-8,
            )
            self.assertAlmostEqual(
                result["cell_magnetization_parallel_A_per_m"][0],
                expected_m,
                delta=expected_m * 3e-4,
            )
            self.assertAlmostEqual(
                result["cell_H_internal_parallel_A_per_m"][0],
                expected_h,
                delta=max(1.0, abs(expected_h)) * 3e-4,
            )


if __name__ == "__main__":
    unittest.main()
