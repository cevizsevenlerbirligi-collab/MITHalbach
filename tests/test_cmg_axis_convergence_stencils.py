"""Regression tests for the CMG Maxwell-stress radial stencil preflight."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "scripts" / "run_cmg_axis_separated_convergence.py"
SPEC = importlib.util.spec_from_file_location("cmg_axis_convergence_runner", RUNNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load CMG convergence runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class CmgAngularBoundaryAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case = __import__("json").loads(RUNNER.CASE_PATH.read_text(encoding="utf-8"))
        cls.sectors, _ = RUNNER.build_javanmardi_2024_sectors(
            case,
            RUNNER.R_MAX_M,
            inner_rotor_angle_rad=RUNNER.PHASE_SCENARIO_RAD["inner"],
            outer_rotor_angle_rad=RUNNER.PHASE_SCENARIO_RAD["outer"],
            modulator_phase_rad=RUNNER.PHASE_SCENARIO_RAD["modulator"],
        )

    def test_all_sector_edges_align_on_declared_angular_meshes(self):
        for nt in (1400, 2800):
            with self.subTest(nt=nt):
                residuals = RUNNER.angular_boundary_alignment_residuals(
                    self.sectors, nt
                )
                self.assertTrue(residuals)
                self.assertLessEqual(max(residuals.values()), 1e-10)

    def test_previous_power_of_two_meshes_do_not_claim_exact_alignment(self):
        for nt in (512, 1024, 2048):
            with self.subTest(nt=nt):
                residuals = RUNNER.angular_boundary_alignment_residuals(
                    self.sectors, nt
                )
                self.assertGreater(max(residuals.values()), 0.1)


class CmgAirGradientStencilTests(unittest.TestCase):
    def test_all_declared_contours_have_air_only_gradient_stencils_on_all_meshes(self):
        radial_interfaces = (0.015, 0.025, 0.029, 0.030, 0.035, 0.036, 0.040, 0.050)
        radial_layers = (
            (0.000, 0.015, 2000.0),
            (0.015, 0.025, 2000.0),
            (0.025, 0.029, 1.0),
            (0.029, 0.030, 1.0),
            (0.030, 0.035, 2000.0),
            (0.035, 0.036, 1.0),
            (0.036, 0.040, 1.0),
            (0.040, 0.050, 2000.0),
        )
        for nr, nt in ((400, 1400), (800, 1400), (400, 2800)):
            with self.subTest(nr=nr, nt=nt):
                dr = RUNNER.R_MAX_M / nr
                for interface in radial_interfaces:
                    q = interface / dr
                    self.assertLessEqual(abs(q - round(q)), 1e-10)
                r = (np.arange(nr, dtype=float) + 0.5) * dr
                mu = np.ones((nr, nt), dtype=float)
                for lower, upper, permeability in radial_layers:
                    mu[(r >= lower) & (r < upper), :] = permeability
                brm = np.zeros_like(mu)
                btm = np.zeros_like(mu)
                # The PM recoil permeability is 1, so remanence checks must
                # independently detect accidental stencil contact with PM rows.
                brm[(r >= 0.025) & (r < 0.029), :] = 1.0
                brm[(r >= 0.036) & (r < 0.040), :] = 1.0
                material = {
                    "r_centers_m": r,
                    "mu_r": mu,
                    "remanence_radial_t": brm,
                    "remanence_tangential_t": btm,
                }
                for radii in RUNNER.CONTOURS_M.values():
                    for radius in radii:
                        indices = RUNNER.air_gradient_stencil_indices(material, radius)
                        self.assertGreaterEqual(len(indices), 3)

    def test_rejects_non_air_cell_in_gradient_stencil(self):
        material = self._simple_air_material()
        material["mu_r"][0, :] = 2000.0
        with self.assertRaisesRegex(AssertionError, "is not air"):
            RUNNER.air_gradient_stencil_indices(material, 0.25)

    def test_rejects_remanence_in_gradient_stencil(self):
        material = self._simple_air_material()
        material["remanence_radial_t"][3, 0] = 0.1
        with self.assertRaisesRegex(AssertionError, "contains remanence"):
            RUNNER.air_gradient_stencil_indices(material, 0.25)

    def test_rejects_contour_outside_cell_centres(self):
        material = self._simple_air_material()
        with self.assertRaisesRegex(AssertionError, "outside radial cell centres"):
            RUNNER.air_gradient_stencil_indices(material, 0.05)

    @staticmethod
    def _simple_air_material():
        shape = (6, 8)
        return {
            "r_centers_m": np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6]),
            "mu_r": np.ones(shape, dtype=float),
            "remanence_radial_t": np.zeros(shape, dtype=float),
            "remanence_tangential_t": np.zeros(shape, dtype=float),
        }


if __name__ == "__main__":
    unittest.main()
