"""Regression tests for strict mesh/quadrature artifact comparison."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import numpy as np


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "compare_prism_validation_artifacts.py"
)
SPEC = importlib.util.spec_from_file_location("prism_artifact_comparator", SCRIPT_PATH)
COMPARATOR = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(COMPARATOR)


def _artifact(subdivisions=(4, 2, 1), quadrature_order=16, scale=1.0):
    points = np.arange(54 * 3, dtype=float).reshape(54, 3) * 1e-4
    mith = np.ones((54, 3), dtype=float) * scale
    mag = np.ones((54, 3), dtype=float) * (scale + 0.01)
    return {
        "case": {
            "dimensions_m": [0.020, 0.010, 0.005],
            "subdivisions": list(subdivisions),
            "quadrature_order": quadrature_order,
            "temperature_K": 293.15,
            "external_field_A_per_m": [0.0, 0.0, 0.0],
        },
        "material_fixture": {"grade": "N50 candidate", "Br_reference_T": 1.415},
        "fixed_external_observation_grid": {
            "points_global_m": points.tolist(),
            "mithalbach_H_global_A_per_m": mith.tolist(),
            "magtense_H_global_A_per_m": mag.tolist(),
            "difference_H_global_A_per_m": (mith - mag).tolist(),
        },
    }


class PrismArtifactComparatorTests(unittest.TestCase):
    def test_mesh_comparison_requires_same_quadrature_and_grid(self):
        left = _artifact(subdivisions=(4, 2, 1), quadrature_order=16, scale=1.0)
        right = _artifact(subdivisions=(8, 4, 2), quadrature_order=16, scale=1.001)
        report = COMPARATOR.compare_artifacts(left, right, "mesh")
        self.assertEqual(report["observation_grid"]["point_count"], 54)
        self.assertTrue(report["observation_grid"]["coordinates_identical"])
        self.assertIn(
            "rms_vector_difference_A_per_m",
            report["field_change_between_artifacts"]["mithalbach_H_global_A_per_m"],
        )
        self.assertEqual(
            report["evidence_status"], "DIAGNOSTIC_ONLY_NO_AUTOMATIC_PASS"
        )

    def test_quadrature_comparison_requires_same_mesh(self):
        left = _artifact(subdivisions=(4, 2, 1), quadrature_order=12)
        right = _artifact(subdivisions=(4, 2, 1), quadrature_order=24, scale=1.0001)
        report = COMPARATOR.compare_artifacts(left, right, "quadrature")
        self.assertEqual(report["comparison_mode"], "quadrature")

    def test_rejects_different_observation_coordinates(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        right["fixed_external_observation_grid"]["points_global_m"][0][0] += 1e-9
        with self.assertRaisesRegex(ValueError, "same physical observation"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_stored_cross_kernel_difference_inconsistency(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        right["fixed_external_observation_grid"][
            "difference_H_global_A_per_m"
        ][0][0] += 0.5
        with self.assertRaisesRegex(ValueError, "does not match field arrays"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_mesh_comparison_with_changed_quadrature_order(self):
        left = _artifact(quadrature_order=12)
        right = _artifact(subdivisions=(8, 4, 2), quadrature_order=16)
        with self.assertRaisesRegex(ValueError, "identical quadrature"):
            COMPARATOR.compare_artifacts(left, right, "mesh")


if __name__ == "__main__":
    unittest.main()
