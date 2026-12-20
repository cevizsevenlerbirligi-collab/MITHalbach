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
    dimensions = np.array([0.020, 0.010, 0.005])
    half = dimensions / 2.0
    face_coordinates = [
        np.linspace(-half[index], half[index], 3) for index in range(3)
    ]
    shell_points = []
    for fraction in (0.02, 0.10, 0.25):
        offset = fraction * float(np.max(dimensions))
        for axis in range(3):
            other = [index for index in range(3) if index != axis]
            first, second = np.meshgrid(
                face_coordinates[other[0]], face_coordinates[other[1]], indexing="ij"
            )
            for sign in (-1.0, 1.0):
                face = np.zeros((first.size, 3))
                face[:, axis] = sign * (half[axis] + offset)
                face[:, other[0]] = first.ravel()
                face[:, other[1]] = second.ravel()
                shell_points.append(face)
    points = np.vstack(shell_points)
    mith = np.ones((162, 3), dtype=float) * scale
    mag = np.ones((162, 3), dtype=float) * (scale + 0.01)
    cell_size = dimensions / np.asarray(subdivisions)
    axes = [
        -dimensions[index] / 2.0
        + (np.arange(subdivisions[index]) + 0.5) * cell_size[index]
        for index in range(3)
    ]
    gx, gy, gz = np.meshgrid(*axes, indexing="ij")
    centres = np.column_stack((gx.ravel(), gy.ravel(), gz.ravel()))
    per_cell = [
        {
            "cell_index": index,
            "centre_global_m": centre.tolist(),
            "magnetization_global_A_per_m": [0.0, 0.0, 1.0e6 * scale],
            "H_mithalbach_point_centre_global_A_per_m": [0.0, 0.0, 100.0 + quadrature_order],
            "H_magtense_point_centre_global_A_per_m": [0.0, 0.0, 100.0],
            "H_mithalbach_volume_average_global_A_per_m": [0.0, 0.0, 50.0],
            "H_magtense_volume_average_prescribed_M_global_A_per_m": [0.0, 0.0, 50.0],
        }
        for index, centre in enumerate(centres)
    ]
    return {
        "artifact_schema_version": 3,
        "case": {
            "center_global_m": [0.0, 0.0, 0.0],
            "dimensions_m": [0.020, 0.010, 0.005],
            "subdivisions": list(subdivisions),
            "quadrature_order": quadrature_order,
            "temperature_K": 293.15,
            "external_field_A_per_m": [0.0, 0.0, 0.0],
        },
        "material_fixture": {"grade": "N50 candidate", "Br_reference_T": 1.415},
        "per_cell_comparison": per_cell,
        "receiving_cell_average_comparison": {
            "Newell_vs_MagTense_volume_tensor": {
                "max_abs_block_component_difference": 0.0005 * scale,
                "rms_block_frobenius_difference": 0.001 * scale,
                "rms_MagTense_block_frobenius_norm": 0.1,
                "relative_rms_block_difference": 0.01 * scale,
            },
            "energy_crosscheck": {
                "Newell_demagnetizing_energy_J": 0.101 * scale,
                "MagTense_demagnetizing_energy_J": 0.1,
                "absolute_difference_J": abs(0.101 * scale - 0.1),
                "relative_difference": abs(0.101 * scale - 0.1) / 0.1,
            },
        },
        "fixed_external_observation_grid": {
            "point_count": len(points),
            "offset_shell_index": np.repeat([0, 1, 2], 54).tolist(),
            "offset_fraction_per_point": np.repeat([0.02, 0.10, 0.25], 54).tolist(),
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
        self.assertEqual(report["observation_grid"]["point_count"], 162)
        self.assertTrue(report["observation_grid"]["coordinates_identical"])
        self.assertIn(
            "rms_vector_difference_A_per_m",
            report["field_change_between_artifacts"]["mithalbach_H_global_A_per_m"],
        )
        self.assertEqual(
            report["evidence_status"], "DIAGNOSTIC_ONLY_NO_AUTOMATIC_PASS"
        )
        kernel = report["analytical_kernel_and_energy_agreement"]
        self.assertIn("Newell_vs_MagTense_volume_tensor", kernel["left"])
        self.assertIn("energy_crosscheck", kernel["right"])

    def test_mesh_comparison_reports_fine_child_heterogeneity(self):
        left = _artifact(subdivisions=(4, 2, 1), scale=1.0)
        right = _artifact(subdivisions=(8, 4, 2), scale=1.0)
        for entry in right["per_cell_comparison"]:
            x = entry["centre_global_m"][0]
            entry["magnetization_global_A_per_m"][2] += 1.0e5 * x / 0.01
        report = COMPARATOR.compare_artifacts(left, right, "mesh")
        spread = report["cell_magnetization_comparison"][
            "fine_child_spread_within_coarse_cells"
        ]
        self.assertGreater(
            spread["rms_vector_deviation_from_parent_average_A_per_m"], 0.0
        )
        self.assertGreater(
            spread["max_vector_deviation_from_parent_average_A_per_m"], 0.0
        )

    def test_rejects_unversioned_legacy_artifacts(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left.pop("artifact_schema_version")
        with self.assertRaisesRegex(ValueError, "schema version 3"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_inconsistent_tensor_relative_error_diagnostic(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left["receiving_cell_average_comparison"][
            "Newell_vs_MagTense_volume_tensor"
        ]["relative_rms_block_difference"] = 0.9
        with self.assertRaisesRegex(ValueError, "tensor relative RMS"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_inconsistent_energy_difference_diagnostic(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left["receiving_cell_average_comparison"][
            "energy_crosscheck"
        ]["absolute_difference_J"] = 99.0
        with self.assertRaisesRegex(ValueError, "energy absolute difference"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_quadrature_comparison_reports_point_and_volume_average_cell_fields(self):
        low = _artifact(subdivisions=(4, 2, 1), quadrature_order=48)
        high = _artifact(subdivisions=(4, 2, 1), quadrature_order=64)
        report = COMPARATOR.compare_artifacts(low, high, "quadrature")
        metrics = report["per_cell_field_change_between_artifacts"]
        self.assertGreater(
            metrics["H_mithalbach_point_centre_global_A_per_m"][
                "rms_vector_difference_A_per_m"
            ],
            0.0,
        )
        self.assertEqual(
            metrics["H_magtense_point_centre_global_A_per_m"][
                "rms_vector_difference_A_per_m"
            ],
            0.0,
        )
        self.assertEqual(
            metrics["H_mithalbach_volume_average_global_A_per_m"][
                "rms_vector_difference_A_per_m"
            ],
            0.0,
        )
        self.assertEqual(
            metrics["H_magtense_volume_average_prescribed_M_global_A_per_m"][
                "rms_vector_difference_A_per_m"
            ],
            0.0,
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


    def test_mesh_comparison_aggregates_eight_fine_children_per_coarse_cell(self):
        coarse = _artifact(subdivisions=(4, 2, 1), quadrature_order=16, scale=1.0)
        fine = _artifact(subdivisions=(8, 4, 2), quadrature_order=16, scale=1.0)
        report = COMPARATOR.compare_artifacts(coarse, fine, "mesh")
        comparison = report["cell_magnetization_comparison"]
        self.assertEqual(comparison["fine_children_per_coarse_cell"], 8)
        self.assertEqual(comparison["refinement_ratio_per_axis"], [2, 2, 2])
        self.assertLess(
            comparison["comparison"]["rms_vector_difference_A_per_m"], 1e-8
        )

    def test_mesh_comparison_rejects_non_nested_refinement(self):
        coarse = _artifact(subdivisions=(4, 2, 1), quadrature_order=16)
        non_nested = _artifact(subdivisions=(6, 4, 2), quadrature_order=16)
        with self.assertRaisesRegex(ValueError, "integer multiples"):
            COMPARATOR.compare_artifacts(coarse, non_nested, "mesh")

    def test_quadrature_comparison_checks_cell_magnetization(self):
        low = _artifact(subdivisions=(4, 2, 1), quadrature_order=12, scale=1.0)
        high = _artifact(subdivisions=(4, 2, 1), quadrature_order=24, scale=1.001)
        report = COMPARATOR.compare_artifacts(low, high, "quadrature")
        self.assertGreater(
            report["cell_magnetization_comparison"]["rms_vector_difference_A_per_m"],
            0.0,
        )


    def test_rejects_observation_point_inside_prism(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left_points = left["fixed_external_observation_grid"]["points_global_m"]
        right_points = right["fixed_external_observation_grid"]["points_global_m"]
        left_points[0] = [0.0, 0.0, 0.0]
        right_points[0] = [0.0, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "inside or on the full prism"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_observation_point_count_metadata_mismatch(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left["fixed_external_observation_grid"]["point_count"] = 53
        with self.assertRaisesRegex(ValueError, "point_count"):
            COMPARATOR.compare_artifacts(left, right, "mesh")


    def test_supports_nonzero_global_prism_centre(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        centre = np.array([0.12, -0.03, 0.07])
        for artifact in (left, right):
            artifact["case"]["center_global_m"] = centre.tolist()
            for entry in artifact["per_cell_comparison"]:
                entry["centre_global_m"] = (
                    np.asarray(entry["centre_global_m"]) + centre
                ).tolist()
            grid = artifact["fixed_external_observation_grid"]
            grid["points_global_m"] = (
                np.asarray(grid["points_global_m"]) + centre[None, :]
            ).tolist()
        report = COMPARATOR.compare_artifacts(left, right, "mesh")
        self.assertEqual(
            report["cell_magnetization_comparison"]["fine_children_per_coarse_cell"],
            8,
        )


    def test_reports_external_field_metrics_separately_for_each_offset_shell(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2), scale=1.001)
        report = COMPARATOR.compare_artifacts(left, right, "mesh")
        shells = report["field_change_by_offset_shell"][
            "mithalbach_H_global_A_per_m"
        ]
        self.assertEqual(len(shells), 3)
        self.assertEqual(shells["0"]["offset_fraction_of_maximum_dimension"], 0.02)
        self.assertEqual(shells["1"]["offset_fraction_of_maximum_dimension"], 0.10)
        self.assertEqual(shells["2"]["offset_fraction_of_maximum_dimension"], 0.25)
        self.assertEqual(shells["0"]["point_count"], 54)

    def test_rejects_mismatched_offset_shell_assignments(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        shell_indices = right["fixed_external_observation_grid"]["offset_shell_index"]
        shell_indices[:54] = [1] * 54
        shell_indices[54:108] = [0] * 54
        with self.assertRaisesRegex(ValueError, "different observation offset-shell"):
            COMPARATOR.compare_artifacts(left, right, "mesh")

    def test_rejects_inconsistent_shell_fraction_metadata(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        left["fixed_external_observation_grid"]["offset_fraction_per_point"][0] = 0.03
        with self.assertRaisesRegex(ValueError, "exactly one offset fraction"):
            COMPARATOR.compare_artifacts(left, right, "mesh")


    def test_rejects_coordinates_inconsistent_with_declared_offset_fraction(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        for artifact in (left, right):
            artifact["fixed_external_observation_grid"]["points_global_m"][0][0] += 1e-4
        with self.assertRaisesRegex(ValueError, "do not match their declared offset fraction"):
            COMPARATOR.compare_artifacts(left, right, "mesh")


    def test_rejects_incomplete_or_nonuniform_face_sampling_grid(self):
        left = _artifact()
        right = _artifact(subdivisions=(8, 4, 2))
        for artifact in (left, right):
            artifact["fixed_external_observation_grid"]["points_global_m"][0][1] = -0.004
        with self.assertRaisesRegex(ValueError, "complete uniform Cartesian sampling grid"):
            COMPARATOR.compare_artifacts(left, right, "mesh")


if __name__ == "__main__":
    unittest.main()
