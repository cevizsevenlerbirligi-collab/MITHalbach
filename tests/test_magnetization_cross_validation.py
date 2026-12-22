import json
import math
import unittest
from pathlib import Path

import numpy as np

from mithalbach.gear_benchmarks import build_javanmardi_2024_sectors
from mithalbach.magnetization_fourier import (
    MagnetizationSegment,
    compute_magnetization_fourier_coefficients,
    evaluate_magnetization_fourier,
    rotate_magnetization_segments,
)
from mithalbach.magnetization_cross_validation import (
    compare_sector_and_fourier_magnetization,
)

ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "data" / "javanmardi_2024_reference_case.json").read_text())


class MagnetizationCrossValidationTests(unittest.TestCase):
    def test_source_case_has_four_inner_and_ten_outer_pm_magnets(self):
        sectors, metadata = build_javanmardi_2024_sectors(CASE, 0.1)
        inner = [s for s in sectors if s["sector_id"].startswith("inner_pm_")]
        outer = [s for s in sectors if s["sector_id"].startswith("outer_pm_")]
        self.assertEqual(len(inner), 4)
        self.assertEqual(len(outer), 10)
        self.assertEqual(
            [item["sector_id"] for item in inner],
            [f"inner_pm_{index:02d}" for index in range(4)],
        )
        self.assertEqual(
            [item["sector_id"] for item in outer],
            [f"outer_pm_{index:02d}" for index in range(10)],
        )
        self.assertEqual(metadata["magnetization_scenario"],
                         "piecewise_global_vector_radial_at_magnet_centres_assumed_not_source_confirmed")
        for group in (inner, outer):
            for index, magnet in enumerate(group):
                expected = magnet["theta_center_rad"] + (math.pi if index % 2 else 0.0)
                self.assertAlmostEqual(
                    math.cos(magnet["magnetization_angle_rad"] - expected), 1.0,
                    places=12,
                )
                self.assertAlmostEqual(magnet["remanence_t"], 1.0, places=12)

    def test_reference_case_can_represent_true_local_radial_magnetization(self):
        sectors, metadata = build_javanmardi_2024_sectors(
            CASE, 0.1, magnetization_pattern="radial_local_components"
        )
        magnets = [s for s in sectors if s["sector_id"].startswith(("inner_pm_", "outer_pm_"))]
        self.assertEqual(len(magnets), 14)
        self.assertTrue(all(
            s["magnetization_frame"] == "local_polar_components_constant"
            for s in magnets
        ))
        self.assertTrue(all(
            s["magnetization_angle_rad"] in (0.0, math.pi)
            for s in magnets
        ))
        self.assertEqual(
            metadata["magnetization_scenario"],
            "radial_local_polar_components_assumed_not_source_confirmed",
        )

    def test_sector_fourier_comparison_supports_local_radial_pattern(self):
        result = compare_sector_and_fourier_magnetization(
            CASE, outer_radius_m=0.1, radial_cells=64,
            angular_cells=256, maximum_harmonic_order=32,
            magnetization_pattern="radial_local_components",
            solve_fields=False,
        )
        self.assertEqual(
            result["rings"]["inner_pm"]["coefficient_frame"],
            "local_components_constant",
        )
        self.assertEqual(
            result["rings"]["outer_pm"]["coefficient_frame"],
            "local_components_constant",
        )
        self.assertIn("magnetization_error", result)

    def test_global_vector_and_local_radial_frames_are_not_interchangeable(self):
        width = math.pi / 3
        center = 0.7
        global_segment = MagnetizationSegment(
            center - width / 2, center + width / 2, center, 1.0, "M"
        )
        local_segment = MagnetizationSegment(
            center - width / 2, center + width / 2, 0.0, 1.0, "M"
        )
        theta = np.array([center - width / 2, center, center + width / 2])
        global_coeff = compute_magnetization_fourier_coefficients(
            [global_segment], range(0, 80), frame="global_vector_fixed"
        )
        local_coeff = compute_magnetization_fourier_coefficients(
            [local_segment], range(0, 80), frame="local_components_constant"
        )
        gmr, gmt = evaluate_magnetization_fourier(global_coeff, theta)
        lmr, lmt = evaluate_magnetization_fourier(local_coeff, theta)
        self.assertAlmostEqual(gmr[1], 1.0, delta=0.02)
        self.assertAlmostEqual(gmt[1], 0.0, delta=0.02)
        self.assertAlmostEqual(lmr[1], 1.0, delta=0.02)
        self.assertAlmostEqual(lmt[1], 0.0, delta=0.02)
        self.assertGreater(abs(gmr[0] - lmr[0]), 0.05)
        self.assertGreater(abs(gmt[0] - lmt[0]), 0.1)

    def test_fourier_dc_and_first_harmonic_normalization(self):
        full_circle = MagnetizationSegment(0.0, 2 * math.pi, 0.0, 2.0, "uniform")
        global_coeff = compute_magnetization_fourier_coefficients(
            [full_circle], range(0, 5), frame="global_vector_fixed"
        )["harmonic_coefficients"]
        self.assertAlmostEqual(global_coeff[0]["a_n_Am"], 0.0, places=12)
        self.assertAlmostEqual(global_coeff[1]["a_n_Am"], 2.0, places=12)
        self.assertAlmostEqual(global_coeff[1]["e_n_Am"], -2.0, places=12)
        local_coeff = compute_magnetization_fourier_coefficients(
            [full_circle], range(0, 5), frame="local_components_constant"
        )["harmonic_coefficients"]
        self.assertAlmostEqual(local_coeff[0]["a_n_Am"], 4.0, places=12)
        for order in range(1, 5):
            self.assertAlmostEqual(local_coeff[order]["a_n_Am"], 0.0, places=12)

    def test_inner_and_outer_rotor_phase_updates_are_explicit(self):
        base, _ = build_javanmardi_2024_sectors(CASE, 0.1)
        moved, _ = build_javanmardi_2024_sectors(
            CASE, 0.1, inner_rotor_angle_rad=0.13,
            outer_rotor_angle_rad=-0.21,
        )
        base_by_id = {s["sector_id"]: s for s in base}
        moved_by_id = {s["sector_id"]: s for s in moved}
        for prefix, delta in (("inner_pm_", 0.13), ("outer_pm_", -0.21)):
            for sid, original in base_by_id.items():
                if sid.startswith(prefix):
                    changed = moved_by_id[sid]
                    self.assertAlmostEqual(
                        changed["theta_center_rad"] - original["theta_center_rad"],
                        delta,
                    )
                    self.assertAlmostEqual(
                        changed["magnetization_angle_rad"] - original["magnetization_angle_rad"],
                        delta,
                    )

    def test_invalid_magnetization_pattern_is_rejected(self):
        with self.assertRaises(ValueError):
            build_javanmardi_2024_sectors(
                CASE, 0.1, magnetization_pattern="invented_pattern"
            )

    def test_global_vector_rotation_is_rigid_and_local_components_are_invariant(self):
        segment = MagnetizationSegment(0.2, 0.8, 0.5, 1e6, "M0")
        delta = 0.37
        global_rotated = rotate_magnetization_segments(
            [segment], delta, frame="global_vector_fixed"
        )
        local_rotated = rotate_magnetization_segments(
            [segment], delta, frame="local_components_constant"
        )
        self.assertAlmostEqual(
            global_rotated[0].orientation_angle_rad, 0.5 + delta
        )
        self.assertAlmostEqual(
            local_rotated[0].orientation_angle_rad, 0.5
        )

    def test_analytic_fourier_coefficients_match_independent_dense_quadrature(self):
        segments = [
            MagnetizationSegment(0.17, 0.93, 0.61, 1.0, "A"),
            MagnetizationSegment(2.1, 2.82, 2.4, 0.8, "B"),
            MagnetizationSegment(4.3, 5.1, -0.2, 1.2, "C"),
        ]
        count = 131072
        theta = np.linspace(0.0, 2 * math.pi, count, endpoint=False)
        mr = np.zeros(count)
        mt = np.zeros(count)
        for segment in segments:
            center = 0.5 * (segment.start_angle_rad + segment.end_angle_rad)
            delta = (theta - center + math.pi) % (2 * math.pi) - math.pi
            mask = np.abs(delta) <= 0.5 * (segment.end_angle_rad - segment.start_angle_rad)
            mr[mask] = segment.magnetization_magnitude_Am * np.cos(
                segment.orientation_angle_rad - theta[mask]
            )
            mt[mask] = segment.magnetization_magnitude_Am * np.sin(
                segment.orientation_angle_rad - theta[mask]
            )
        analytic = compute_magnetization_fourier_coefficients(
            segments, range(0, 17), frame="global_vector_fixed"
        )["harmonic_coefficients"]
        for order in range(17):
            if order == 0:
                numerical = {
                    "a_n_Am": 2.0 * float(np.mean(mr)),
                    "b_n_Am": 0.0,
                    "d_n_Am": 2.0 * float(np.mean(mt)),
                    "e_n_Am": 0.0,
                }
            else:
                numerical = {
                    "a_n_Am": 2.0 * float(np.mean(mr * np.cos(order * theta))),
                    "b_n_Am": 2.0 * float(np.mean(mr * np.sin(order * theta))),
                    "d_n_Am": 2.0 * float(np.mean(mt * np.cos(order * theta))),
                    "e_n_Am": 2.0 * float(np.mean(mt * np.sin(order * theta))),
                }
            for key in numerical:
                self.assertAlmostEqual(
                    analytic[order][key], numerical[key], delta=5e-4
                )

    def test_fourier_truncation_converges_in_l2_for_piecewise_magnetization(self):
        segments = [
            MagnetizationSegment(0.0, 0.8, 0.0, 1.0, "A"),
            MagnetizationSegment(1.4, 2.2, math.pi, 1.0, "B"),
            MagnetizationSegment(3.0, 3.8, math.pi, 1.0, "C"),
            MagnetizationSegment(4.4, 5.2, 0.0, 1.0, "D"),
        ]
        theta = np.linspace(0.0, 2 * math.pi, 8192, endpoint=False)
        exact_mr = np.zeros_like(theta)
        exact_mt = np.zeros_like(theta)
        for segment in segments:
            delta = (theta - 0.5 * (segment.start_angle_rad + segment.end_angle_rad) + math.pi) % (2 * math.pi) - math.pi
            mask = np.abs(delta) <= 0.5 * (segment.end_angle_rad - segment.start_angle_rad)
            exact_mr[mask] = np.cos(segment.orientation_angle_rad - theta[mask])
            exact_mt[mask] = np.sin(segment.orientation_angle_rad - theta[mask])
        errors = {}
        for order in (8, 16, 32, 64, 128):
            coeff = compute_magnetization_fourier_coefficients(
                segments, range(order + 1), frame="global_vector_fixed"
            )
            mr, mt = evaluate_magnetization_fourier(coeff, theta)
            errors[order] = math.sqrt(
                np.mean((mr - exact_mr) ** 2 + (mt - exact_mt) ** 2)
            )
        self.assertLess(errors[128], errors[32])
        self.assertLess(errors[64], errors[16])

    def test_sector_and_fourier_field_cross_comparison_uses_same_solver(self):
        result = compare_sector_and_fourier_magnetization(
            CASE, outer_radius_m=0.1, radial_cells=200,
            angular_cells=128, maximum_harmonic_order=32,
            solve_fields=True, relative_tolerance=1e-7,
        )
        self.assertEqual(result["rings"]["inner_pm"]["magnet_count"], 4)
        self.assertEqual(result["rings"]["outer_pm"]["magnet_count"], 10)
        self.assertIsNotNone(result["field_solver_comparison"])
        self.assertTrue(result["field_solver_comparison"]["inner_solution"]["converged"])
        self.assertTrue(result["field_solver_comparison"]["fourier_solution"]["converged"])
        self.assertLess(
            result["field_solver_comparison"]["inner_solution"]["relative_residual"],
            1e-7,
        )
        self.assertLess(
            result["field_solver_comparison"]["fourier_solution"]["relative_residual"],
            1e-7,
        )
        self.assertIn("inner_airgap", result["field_solver_comparison"]["airgap_metrics"])
        for gap in ("inner_airgap", "outer_airgap"):
            metrics = result["field_solver_comparison"]["airgap_metrics"][gap]
            self.assertLess(metrics["B_magnitude_T"]["relative_rms"], 0.07)
            self.assertLess(metrics["B_theta_T"]["relative_rms"], 0.12)
        self.assertFalse(result["evidence_scope"]["experimental_validation"])
        self.assertIn("same", result["evidence_scope"]["field_comparison"])


if __name__ == "__main__":
    unittest.main()
