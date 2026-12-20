"""Tests for the receiver-volume-averaged vector prism interaction tensor."""
from __future__ import annotations

import unittest
import numpy as np

from mithalbach.volume_averaged_demagnetization import (
    build_volume_averaged_prism_tensor,
)


class VolumeAveragedPrismTensorTests(unittest.TestCase):
    def test_one_cell_cube_self_tensor_isotropic_and_trace_one(self):
        result = build_volume_averaged_prism_tensor(
            (0.01, 0.01, 0.01), (1, 1, 1),
            receiver_quadrature_order=4,
            source_surface_quadrature_order=16,
        )
        tensor = result["interaction_tensor"][0, 0]
        np.testing.assert_allclose(tensor, np.eye(3) / 3.0, atol=2e-3, rtol=0)
        self.assertAlmostEqual(float(np.trace(tensor)), 1.0, delta=2e-3)
        self.assertLess(result["max_abs_self_tensor_symmetry_defect"], 1e-10)

    def test_non_cubic_one_cell_self_tensor_is_symmetric_and_trace_one(self):
        result = build_volume_averaged_prism_tensor(
            (0.020, 0.010, 0.005), (1, 1, 1),
            receiver_quadrature_order=5,
            source_surface_quadrature_order=20,
        )
        tensor = result["interaction_tensor"][0, 0]
        np.testing.assert_allclose(tensor, tensor.T, atol=1e-10, rtol=0)
        self.assertAlmostEqual(float(np.trace(tensor)), 1.0, delta=3e-3)
        self.assertTrue(np.all(np.linalg.eigvalsh(tensor) > 0.0))

    def test_two_cell_operator_obeys_volume_weighted_reciprocity(self):
        result = build_volume_averaged_prism_tensor(
            (0.010, 0.010, 0.010), (2, 1, 1),
            receiver_quadrature_order=4,
            source_surface_quadrature_order=16,
        )
        tensor = result["interaction_tensor"]
        np.testing.assert_allclose(
            tensor[0, 1], tensor[1, 0].T, atol=2e-3, rtol=0
        )
        self.assertLess(result["max_abs_reciprocity_defect"], 2e-3)
        for index in range(2):
            self.assertAlmostEqual(
                float(np.trace(tensor[index, index])), 1.0, delta=3e-3
            )

    def test_rotation_covariance_of_full_tensor(self):
        angle = 0.37
        rotation = np.asarray([
            [np.cos(angle), 0.0, np.sin(angle)],
            [0.0, 1.0, 0.0],
            [-np.sin(angle), 0.0, np.cos(angle)],
        ])
        base = build_volume_averaged_prism_tensor(
            (0.012, 0.010, 0.008), (2, 1, 1),
            receiver_quadrature_order=3,
            source_surface_quadrature_order=12,
        )
        rotated = build_volume_averaged_prism_tensor(
            (0.012, 0.010, 0.008), (2, 1, 1),
            rotation_global_from_local=rotation,
            receiver_quadrature_order=3,
            source_surface_quadrature_order=12,
        )
        expected = np.einsum(
            "ab,ijbc,cd->ijad",
            rotation,
            base["interaction_tensor"],
            rotation.T,
        )
        np.testing.assert_allclose(
            rotated["interaction_tensor"], expected, atol=2e-3, rtol=0
        )

    def test_invalid_mesh_and_quadrature_are_rejected(self):
        with self.assertRaises(ValueError):
            build_volume_averaged_prism_tensor((1, 1, 1), (0, 1, 1))
        with self.assertRaises(ValueError):
            build_volume_averaged_prism_tensor(
                (1, 1, 1), (1, 1, 1), receiver_quadrature_order=1
            )
        with self.assertRaises(ValueError):
            build_volume_averaged_prism_tensor(
                (1, 1, 1), (5, 5, 5)
            )


if __name__ == "__main__":
    unittest.main()
