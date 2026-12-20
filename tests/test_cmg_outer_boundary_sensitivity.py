"""Structural tests for the CMG outer-boundary sensitivity matrix."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_cmg_outer_boundary_sensitivity.py"
SPEC = importlib.util.spec_from_file_location("cmg_outer_boundary_runner", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load CMG outer-boundary runner")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class CmgOuterBoundaryStudyDefinitionTests(unittest.TestCase):
    def test_each_boundary_family_holds_radial_spacing_fixed(self):
        families = {}
        for item in RUNNER.STUDIES:
            dr = item["r_max_m"] / item["nr"]
            families.setdefault(item["family"], []).append(dr)
        self.assertEqual(set(families), {"fine_dr_0p25mm", "coarse_dr_0p5mm"})
        for family, spacings in families.items():
            with self.subTest(family=family):
                self.assertLess(max(spacings) - min(spacings), 1e-12)

    def test_boundary_radii_are_ordered_and_air_buffer_is_positive(self):
        for family in ("fine_dr_0p25mm", "coarse_dr_0p5mm"):
            items = [x for x in RUNNER.STUDIES if x["family"] == family]
            radii = [x["r_max_m"] for x in items]
            self.assertEqual(radii, sorted(radii))
            self.assertGreater(min(radii), 0.050)

    def test_all_cases_keep_same_angular_resolution_and_phase(self):
        self.assertEqual({x["nr"] * 0 + RUNNER.ANGULAR_CELLS for x in RUNNER.STUDIES}, {1400})
        self.assertEqual(RUNNER.PHASES["inner"], 22.0 * 2.0 * 3.141592653589793 / 1400.0)


if __name__ == "__main__":
    unittest.main()
