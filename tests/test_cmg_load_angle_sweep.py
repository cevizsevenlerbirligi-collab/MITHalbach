"""Structural tests for the CMG aligned load-angle screening sweep."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_cmg_load_angle_sweep.py"
SPEC = importlib.util.spec_from_file_location("cmg_load_angle_runner", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load CMG load-angle runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class CmgLoadAngleSweepDefinitionTests(unittest.TestCase):
    def test_sampled_load_angle_covers_one_uniform_period(self):
        phase_cells = [
            RUNNER.BASE_INNER_PHASE_CELL + i * RUNNER.INNER_PHASE_STEP_CELLS
            for i in range(RUNNER.SAMPLE_COUNT)
        ]
        self.assertLess(max(phase_cells), RUNNER.ANGULAR_CELLS // 2)
        theta = np.asarray(phase_cells) * 2.0 * np.pi / RUNNER.ANGULAR_CELLS
        delta = np.mod(2.0 * theta, 2.0 * np.pi)
        gaps = np.diff(np.concatenate((np.sort(delta), [np.sort(delta)[0] + 2.0 * np.pi])))
        self.assertTrue(np.allclose(gaps, 2.0 * np.pi / RUNNER.SAMPLE_COUNT, atol=1e-12))

    def test_all_swept_sector_edges_remain_cell_face_aligned(self):
        case = json.loads(RUNNER.CASE_PATH.read_text(encoding="utf-8"))
        for i in range(RUNNER.SAMPLE_COUNT):
            phase_cell = RUNNER.BASE_INNER_PHASE_CELL + i * RUNNER.INNER_PHASE_STEP_CELLS
            angle = phase_cell * 2.0 * np.pi / RUNNER.ANGULAR_CELLS
            sectors, _ = RUNNER.AXIS.build_javanmardi_2024_sectors(
                case,
                RUNNER.R_MAX_M,
                inner_rotor_angle_rad=angle,
                outer_rotor_angle_rad=0.0,
                modulator_phase_rad=0.0,
            )
            residuals = RUNNER.AXIS.angular_boundary_alignment_residuals(
                sectors, RUNNER.ANGULAR_CELLS
            )
            self.assertLessEqual(max(residuals.values()), 1e-10)

    def test_phase_sweep_is_explicitly_screening_resolution(self):
        self.assertEqual(RUNNER.SAMPLE_COUNT, 14)
        self.assertEqual(RUNNER.ANGULAR_CELLS, 1400)
        self.assertEqual(RUNNER.INNER_PHASE_STEP_CELLS, 50)


if __name__ == "__main__":
    unittest.main()
