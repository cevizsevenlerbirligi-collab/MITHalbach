"""Unit tests for the MagTense comparison harness plumbing.

These tests use a tiny fake MagTense API. They validate argument mapping,
vector bookkeeping and JSON-safe report values, not MagTense itself.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.newell_demagnetization import (
    build_newell_prism_mesh_tensor,
    newell_prism_block,
)


SCRIPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "validate_prism_recoil_against_magtense.py"
)
SPEC = importlib.util.spec_from_file_location(
    "mithalbach_magtense_validation_harness", SCRIPT_PATH
)
HARNESS = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HARNESS)


class FakeTiles:
    last_instance = None
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.M = None
        FakeTiles.last_instance = self
        FakeTiles.instances.append(self)


def _centre_demag_factors(dimensions):
    a, b, c = np.asarray(dimensions, dtype=float)
    total = np.sqrt(a*a + b*b + c*c)
    return np.asarray([
        (2.0 / np.pi) * np.arctan((b*c) / (a*total)),
        (2.0 / np.pi) * np.arctan((a*c) / (b*total)),
        (2.0 / np.pi) * np.arctan((a*b) / (c*total)),
    ])


def fake_get_demag_tensor(tiles, points, obs_size=None):
    points = np.asarray(points, dtype=float)
    FakeTiles.last_obs_size = None if obs_size is None else np.asarray(obs_size, dtype=float)
    offsets = np.asarray(tiles.kwargs["offset"], dtype=float).reshape(-1, 3)
    sizes = np.asarray(tiles.kwargs["size"], dtype=float).reshape(-1, 3)
    if obs_size is None:
        raise AssertionError("volume-average reference requires explicit obs_size")
    obs_size = np.asarray(obs_size, dtype=float)
    if obs_size.shape != points.shape:
        raise AssertionError("obs_size must provide one receiving-cell size per point")
    tensor = np.zeros((len(offsets), len(points), 3, 3), dtype=float)
    for source_index, source_centre in enumerate(offsets):
        for point_index, point in enumerate(points):
            if np.allclose(point, source_centre, rtol=0, atol=1e-12):
                tensor[source_index, point_index] = -newell_prism_block(
                    (0.0, 0.0, 0.0), sizes[source_index]
                )
            else:
                tensor[source_index, point_index] = -0.05 * np.eye(3)
    return tensor


def fake_get_h_field(tiles, points):
    points = np.asarray(points, dtype=float)
    magnetization = np.asarray(tiles.M, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3:
        raise AssertionError("test fake expects an (N, 3) target-point array")
    if len(points) != len(magnetization):
        # The fixed external observation grid is intentionally independent
        # of tile count. This fake returns a zero external field there.
        return np.zeros((len(points), 3), dtype=float)
    dimensions = np.asarray(tiles.kwargs["size"], dtype=float)
    if dimensions.ndim == 2:
        dimensions = dimensions[0]
    factors = _centre_demag_factors(dimensions)
    return -magnetization * factors[None, :]


class MagTenseHarnessTests(unittest.TestCase):
    def setUp(self):
        FakeTiles.last_instance = None
        FakeTiles.instances = []
        FakeTiles.last_obs_size = None
        magtense = types.ModuleType("magtense")
        magstatics = types.ModuleType("magtense.magstatics")
        magstatics.Tiles = FakeTiles
        magstatics.get_H_field = fake_get_h_field
        magstatics.get_demag_tensor = fake_get_demag_tensor
        magtense.magstatics = magstatics
        self.modules = patch.dict(
            sys.modules,
            {"magtense": magtense, "magtense.magstatics": magstatics},
        )
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_one_cell_cube_reconstructs_vector_field_and_analytic_self_check(self):
        magnetization_scalar = 1.1e6
        magnetization = np.array([0.0, 0.0, magnetization_scalar])
        external = np.array([120.0, -75.0, 40.0])
        h_internal = -magnetization / 3.0 + external
        b_internal = MU0 * (h_internal + magnetization)
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": [0.01, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar],
            "cell_B_internal_global_T": [b_internal.tolist()],
            "iterations": 3,
            "max_constitutive_residual_A_per_m": 1e-8,
            "linear_system_diagnostic": {
                "direct_solution_max_abs_M_difference_A_per_m": 0.0,
                "demagnetizing_energy_J": 1.0,
                "energy_interpretation": "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_TEST_FIXTURE",
            },
            "interaction_method": "NEWELL_1993_ANALYTICAL_VOLUME_AVERAGED_WITH_FAR_FIELD_ASYMPTOTIC",
            "evidence_status": "SIMULATED_VOLUME_AVERAGED_PRISM_RECOIL",
            "final_relative_constitutive_residual": 1e-10,
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            report = HARNESS.compare_case(
                (0.01, 0.01, 0.01),
                (1, 1, 1),
                16,
                293.15,
                tuple(external),
            )

        self.assertEqual(len(FakeTiles.instances), 2)
        self.assertEqual(FakeTiles.instances[0].kwargs["tile_type"], 2)
        self.assertEqual(FakeTiles.instances[1].kwargs["tile_type"], 8)
        np.testing.assert_allclose(
            FakeTiles.last_obs_size,
            np.asarray([[0.01, 0.01, 0.01]]),
            rtol=0,
            atol=0,
        )
        self.assertEqual(
            report["mithalbach_solver"]["interaction_method"],
            "NEWELL_1993_ANALYTICAL_VOLUME_AVERAGED_WITH_FAR_FIELD_ASYMPTOTIC",
        )
        self.assertEqual(
            report["mithalbach_solver"]["evidence_status"],
            "SIMULATED_VOLUME_AVERAGED_PRISM_RECOIL",
        )
        self.assertEqual(
            report["reference_implementation"]["api"],
            "magtense.magstatics.Tiles + get_demag_tensor(obs_size=...) + explicit tensor-vector contraction",
        )
        self.assertIn(
            "Newell_vs_MagTense_volume_tensor",
            report["receiving_cell_average_comparison"],
        )
        energy_check = report["receiving_cell_average_comparison"][
            "energy_crosscheck"
        ]
        self.assertGreater(energy_check["MagTense_demagnetizing_energy_J"], 0.0)
        self.assertTrue(np.isfinite(energy_check["relative_difference"]))
        np.testing.assert_allclose(
            np.asarray(FakeTiles.instances[0].M), magnetization[None, :]
        )
        np.testing.assert_allclose(
            np.asarray(FakeTiles.instances[1].M), magnetization[None, :]
        )
        # The q=16 surface-charge quadrature has a known finite point-field
        # truncation error of about 1.02e-6 A/m for this 1.1 MA/m cube fixture.
        # Keep the pointwise tolerance above that independently evaluated
        # quadrature error; the separate volume-average tensor check stays tight.
        np.testing.assert_allclose(
            report["per_cell_comparison"][0]["H_mithalbach_global_A_per_m"],
            report["per_cell_comparison"][0]["H_magtense_global_A_per_m"],
            rtol=0,
            atol=2e-6,
        )
        self.assertLess(
            report["field_comparison"]["rms_vector_difference_A_per_m"], 2e-6
        )
        self.assertLess(
            report["analytic_self_demagnetization_check"][
                "mithalbach_volume_average_absolute_error_A_per_m"
            ],
            1e-7,
        )
        self.assertLess(
            report["analytic_self_demagnetization_check"][
                "magtense_point_centre_absolute_error_A_per_m"
            ],
            1e-7,
        )
        self.assertEqual(
            report["evidence_status"],
            "INDEPENDENT_ANALYTICAL_KERNEL_DIAGNOSTIC",
        )
        self.assertEqual(report["artifact_schema_version"], 3)
        self.assertEqual(
            report["field_comparison"]["observable"],
            "POINTWISE_CELL_CENTRE_DEMAGNETIZING_FIELD; POINT_TO_POINT",
        )
        self.assertEqual(
            report["volume_average_field_comparison"]["observable"],
            "RECEIVER_CELL_VOLUME_AVERAGED_DEMAGNETIZING_FIELD; SAME_PRESCRIBED_CELL_MAGNETIZATION",
        )
        average_solution = report["receiving_cell_average_comparison"][
            "independent_volume_averaged_recoil_solution"
        ]
        self.assertTrue(average_solution["converged"])
        self.assertLess(average_solution["relative_constitutive_residual"], 1e-9)
        self.assertEqual(
            average_solution["method"],
            "MagTense analytical tile_type=8 receiver-volume tensor + MITHalbach scalar linear recoil law",
        )
        runtime = report["runtime_provenance"]
        for key in (
            "python_version",
            "python_implementation",
            "platform",
            "numpy_version",
            "mithalbach_engine_distribution_version",
            "magtense_distribution_version",
        ):
            self.assertTrue(runtime[key])
        self.assertEqual(
            report["linear_system_diagnostic"][
                "direct_solution_max_abs_M_difference_A_per_m"
            ],
            0.0,
        )

    def test_one_cell_non_cubic_prism_uses_exact_centre_demag_factors(self):
        dimensions = (0.020, 0.010, 0.005)
        factors = _centre_demag_factors(dimensions)
        self.assertAlmostEqual(float(np.sum(factors)), 1.0, places=14)
        magnetization_scalar = 1.1e6
        magnetization = np.array([0.0, 0.0, magnetization_scalar])
        external = np.array([120.0, -75.0, 40.0])
        volume_factors = np.diag(newell_prism_block(
            (0.0, 0.0, 0.0), dimensions
        ))
        h_internal = np.array([
            0.0, 0.0, -volume_factors[2] * magnetization_scalar
        ]) + external
        b_internal = MU0 * (h_internal + magnetization)
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": list(dimensions),
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar],
            "cell_B_internal_global_T": [b_internal.tolist()],
            "iterations": 3,
            "max_constitutive_residual_A_per_m": 1e-8,
            "linear_system_diagnostic": {
                "direct_solution_max_abs_M_difference_A_per_m": 0.0,
                "demagnetizing_energy_J": 1.0,
                "energy_interpretation": "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_TEST_FIXTURE",
            },
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            report = HARNESS.compare_case(
                dimensions, (1, 1, 1), 16, 293.15, tuple(external)
            )
        check = report["analytic_self_demagnetization_check"]
        np.testing.assert_allclose(
            check["point_centre_demagnetizing_factors_local_xyz"], factors,
            rtol=0, atol=1e-14,
        )
        self.assertLess(
            check["mithalbach_volume_average_absolute_error_A_per_m"], 1e-7
        )
        self.assertLess(
            check["magtense_point_centre_absolute_error_A_per_m"], 1e-7
        )
        self.assertLess(
            check["magtense_volume_average_absolute_error_A_per_m"], 1e-7
        )
        self.assertLess(
            report["volume_average_field_comparison"]["rms_vector_difference_A_per_m"],
            1e-7,
        )
        self.assertGreater(
            report["receiving_cell_average_comparison"][
                "rms_point_vs_volume_average_difference_A_per_m"
            ],
            0.0,
        )

    def test_one_cell_source_decomposition_reconstructs_both_total_fields(self):
        magnetization_scalar = 1.1e6
        magnetization = np.array([0.0, 0.0, magnetization_scalar])
        external = np.array([120.0, -75.0, 40.0])
        h_demag = -magnetization / 3.0
        b_internal = MU0 * (h_demag + external + magnetization)
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": [0.01, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar],
            "cell_B_internal_global_T": [b_internal.tolist()],
            "iterations": 3,
            "max_constitutive_residual_A_per_m": 1e-8,
            "linear_system_diagnostic": {
                "direct_solution_max_abs_M_difference_A_per_m": 0.0,
                "demagnetizing_energy_J": 1.0,
                "energy_interpretation": "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_TEST_FIXTURE",
            },
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            with patch.object(
                HARNESS, "prism_field",
                return_value=(MU0 * (h_demag + magnetization)).reshape(1, 3),
            ):
                report = HARNESS.compare_case(
                    (0.01, 0.01, 0.01), (1, 1, 1), 16, 293.15,
                    tuple(external), decompose_sources=True,
                )
        decomposition = report["source_decomposition"]
        self.assertIsNotNone(decomposition)
        self.assertLess(
            decomposition["mithalbach_source_sum_max_abs_residual_A_per_m"],
            1e-7,
        )
        self.assertLess(
            decomposition["magtense_source_sum_max_abs_residual_A_per_m"],
            1e-7,
        )
        self.assertLess(
            decomposition["source_field_difference_max_abs_component_A_per_m"],
            1e-7,
        )

    def test_two_cell_source_decomposition_reconstructs_and_matches_each_source(self):
        magnetization_scalar = 1.1e6
        magnetization = np.array([[0.0, 0.0, magnetization_scalar]] * 2)
        centres = np.array([[-0.0025, 0.0, 0.0], [0.0025, 0.0, 0.0]])
        cell_dimensions = np.array([0.005, 0.01, 0.01])
        external = np.array([25.0, -10.0, 40.0])
        self_factor = _centre_demag_factors(cell_dimensions)[2]

        def source_h(points, source_centre, source_m):
            points = np.asarray(points, dtype=float)
            values = np.zeros((len(points), 3), dtype=float)
            for index, point in enumerate(points):
                if np.allclose(point, source_centre, rtol=0, atol=1e-12):
                    values[index] = -self_factor * source_m
                else:
                    values[index] = -0.05 * source_m
            return values

        def fake_prism_field(points, centre, dimensions, source_m, **kwargs):
            h_values = source_h(points, centre, source_m)
            # Match prism.field semantics: B includes +mu0*M inside its source.
            dimensions = np.asarray(dimensions, dtype=float)
            if dimensions.shape != (3,):
                raise AssertionError("MITHalbach prism kernel must receive one 3-vector")
            inside = np.all(
                np.abs((np.asarray(points) - centre)) < dimensions[None, :] / 2,
                axis=1,
            )
            h_values[inside] += source_m
            return MU0 * h_values

        def fake_multi_tile_h_field(tiles, points):
            points = np.asarray(points, dtype=float)
            offsets = np.asarray(tiles.kwargs["offset"], dtype=float).reshape(-1, 3)
            sizes = np.asarray(tiles.kwargs["size"], dtype=float).reshape(-1, 3)
            vectors = np.asarray(tiles.M, dtype=float).reshape(-1, 3)
            if sizes.shape != (len(offsets), 3):
                raise AssertionError("MagTense tile sizes must have shape (n_tiles, 3)")
            total = np.zeros((len(points), 3), dtype=float)
            for centre, _size, vector in zip(offsets, sizes, vectors):
                total += source_h(points, centre, vector)
            return total

        newell_mesh = build_newell_prism_mesh_tensor(
            (0.01, 0.01, 0.01), (2, 1, 1)
        )
        h_demag_average = -np.einsum(
            "ijab,jb->ia",
            newell_mesh["interaction_tensor"],
            magnetization,
            optimize=True,
        )
        b_internal = MU0 * (
            h_demag_average + external[None, :] + magnetization
        )
        solver_result = {
            "cell_centres_global_m": centres.tolist(),
            "cell_dimensions_m": cell_dimensions.tolist(),
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar] * 2,
            "cell_B_internal_global_T": b_internal.tolist(),
            "iterations": 4,
            "max_constitutive_residual_A_per_m": 1e-8,
            "linear_system_diagnostic": {
                "direct_solution_max_abs_M_difference_A_per_m": 0.0,
                "demagnetizing_energy_J": 1.0,
                "energy_interpretation": "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_TEST_FIXTURE",
            },
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            with patch.object(HARNESS, "prism_field", side_effect=fake_prism_field):
                # The fake module API supports N source tiles evaluated at
                # an independently sized set of target points.
                sys.modules["magtense.magstatics"].get_H_field = fake_multi_tile_h_field
                report = HARNESS.compare_case(
                    (0.01, 0.01, 0.01), (2, 1, 1), 16, 293.15,
                    tuple(external), decompose_sources=True,
                )

        decomposition = report["source_decomposition"]
        self.assertEqual(len(decomposition["per_target_source_contributions"]), 2)
        self.assertLess(
            decomposition["mithalbach_source_sum_max_abs_residual_A_per_m"],
            1e-7,
        )
        self.assertLess(
            decomposition["magtense_source_sum_max_abs_residual_A_per_m"],
            1e-7,
        )
        self.assertLess(
            decomposition["source_field_difference_max_abs_component_A_per_m"],
            1e-7,
        )
        for target in decomposition["per_target_source_contributions"]:
            self.assertEqual(len(target["sources"]), 2)

    def test_rejects_solver_output_with_wrong_cell_count_before_magtense_call(self):
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": [0.005, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [1.0e6],
            "cell_B_internal_global_T": [[0.0, 0.0, 1.0]],
            "iterations": 1,
            "max_constitutive_residual_A_per_m": 0.0,
            "linear_system_diagnostic": {},
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            with self.assertRaisesRegex(RuntimeError, "finite"):
                HARNESS.compare_case(
                    (0.01, 0.01, 0.01), (2, 1, 1), 16, 293.15,
                    (0.0, 0.0, 0.0),
                )
        self.assertIsNone(FakeTiles.last_instance)

    def test_rejects_solver_cell_dimensions_inconsistent_with_requested_mesh(self):
        solver_result = {
            "cell_centres_global_m": [[-0.0025, 0.0, 0.0], [0.0025, 0.0, 0.0]],
            "cell_dimensions_m": [0.01, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [1.0e6, 1.0e6],
            "cell_B_internal_global_T": [[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]],
            "iterations": 1,
            "max_constitutive_residual_A_per_m": 0.0,
            "linear_system_diagnostic": {},
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            with self.assertRaisesRegex(RuntimeError, "do not match"):
                HARNESS.compare_case(
                    (0.01, 0.01, 0.01), (2, 1, 1), 16, 293.15,
                    (0.0, 0.0, 0.0),
                )
        self.assertIsNone(FakeTiles.last_instance)

    def test_zero_reference_field_uses_json_safe_null_relative_error(self):
        magnetization_scalar = 1.0e6
        magnetization = np.array([0.0, 0.0, magnetization_scalar])
        b_internal = MU0 * magnetization
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": [0.01, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar],
            "cell_B_internal_global_T": [b_internal.tolist()],
            "iterations": 2,
            "max_constitutive_residual_A_per_m": 0.0,
            "linear_system_diagnostic": {"demagnetizing_energy_J": 1.0},
        }
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            report = HARNESS.compare_case(
                (0.01, 0.01, 0.01),
                (1, 1, 1),
                16,
                293.15,
                (0.0, 0.0, magnetization_scalar / 3.0),
            )
        self.assertIsNone(
            report["field_comparison"]["relative_rms_vector_difference"]
        )


    def test_fixed_external_observation_grid_is_independent_of_mesh(self):
        centre = np.array([0.12, -0.03, 0.07])
        dimensions = np.array([0.020, 0.010, 0.005])
        points = HARNESS._fixed_external_observation_points(centre, dimensions)
        self.assertEqual(points.shape, (162, 3))
        self.assertTrue(np.all(np.isfinite(points)))
        half = dimensions / 2.0
        # Every point lies outside the complete physical prism, not merely
        # outside a particular cell-centred mesh.
        self.assertTrue(
            np.all(np.any(np.abs(points - centre[None, :]) > half[None, :], axis=1))
        )
        repeated = HARNESS._fixed_external_observation_points(centre, dimensions)
        np.testing.assert_array_equal(points, repeated)

    def test_compare_case_reports_fixed_external_grid_field_comparison(self):
        magnetization_scalar = 1.1e6
        magnetization = np.array([0.0, 0.0, magnetization_scalar])
        h_internal = -magnetization / 3.0
        b_internal = MU0 * (h_internal + magnetization)
        solver_result = {
            "cell_centres_global_m": [[0.0, 0.0, 0.0]],
            "cell_dimensions_m": [0.01, 0.01, 0.01],
            "easy_axis_global": [0.0, 0.0, 1.0],
            "cell_magnetization_parallel_A_per_m": [magnetization_scalar],
            "cell_B_internal_global_T": [b_internal.tolist()],
            "iterations": 3,
            "max_constitutive_residual_A_per_m": 1e-8,
            "linear_system_diagnostic": {
                "direct_solution_max_abs_M_difference_A_per_m": 0.0,
                "demagnetizing_energy_J": 1.0,
                "energy_interpretation": "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_TEST_FIXTURE",
            },
        }

        def fake_field_for_both_domains(tiles, points):
            points = np.asarray(points, dtype=float)
            if len(points) == 1:
                return fake_get_h_field(tiles, points)
            return np.zeros((len(points), 3), dtype=float)

        sys.modules["magtense.magstatics"].get_H_field = fake_field_for_both_domains
        with patch.object(
            HARNESS, "solve_prism_recoil_cells", return_value=solver_result
        ):
            with patch.object(
                HARNESS,
                "prism_field",
                side_effect=lambda points, *_args, **_kwargs: np.zeros(
                    (len(points), 3), dtype=float
                ),
            ):
                report = HARNESS.compare_case(
                    (0.01, 0.01, 0.01),
                    (1, 1, 1),
                    16,
                    293.15,
                    (0.0, 0.0, 0.0),
                )

        external = report["fixed_external_observation_grid"]
        self.assertEqual(external["point_count"], 162)
        self.assertEqual(len(external["points_global_m"]), 162)
        self.assertLess(
            external["rms_vector_difference_A_per_m"], 1e-12
        )
        self.assertLess(
            external["max_abs_component_difference_A_per_m"], 1e-12
        )


if __name__ == "__main__":
    unittest.main()
