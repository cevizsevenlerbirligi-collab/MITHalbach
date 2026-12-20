"""Regression tests for Newell's analytical volume-averaged prism tensor."""
from __future__ import annotations

import unittest
import numpy as np

from mithalbach.newell_demagnetization import (
    build_newell_prism_mesh_tensor,
    newell_prism_block,
)


class NewellPrismTensorTests(unittest.TestCase):
    def test_cube_self_tensor_is_one_third_identity(self):
        block = newell_prism_block((0.0, 0.0, 0.0), (0.01, 0.01, 0.01))
        np.testing.assert_allclose(block, np.eye(3) / 3.0, atol=2e-14, rtol=0)
        self.assertAlmostEqual(float(np.trace(block)), 1.0, places=13)

    def test_non_cubic_self_tensor_has_unit_trace_and_known_axis_order(self):
        block = newell_prism_block((0.0, 0.0, 0.0), (0.020, 0.010, 0.005))
        expected = np.diag([
            0.1431386365192974,
            0.293916657,
            0.5629447068982579,
        ])
        # The middle factor is checked through the trace and symmetry below;
        # its explicit reference is rounded from the analytical evaluation.
        np.testing.assert_allclose(np.diag(block), expected.diagonal(), atol=2e-8, rtol=0)
        self.assertAlmostEqual(float(np.trace(block)), 1.0, places=12)
        np.testing.assert_allclose(block, block.T, atol=1e-14, rtol=0)

    def test_mutual_tensor_is_even_symmetric_and_trace_free(self):
        dimensions = (0.01, 0.01, 0.01)
        displacement = np.asarray([0.01, 0.01, 0.0])
        forward = newell_prism_block(displacement, dimensions)
        reverse = newell_prism_block(-displacement, dimensions)
        np.testing.assert_allclose(forward, reverse, atol=2e-14, rtol=0)
        np.testing.assert_allclose(forward, forward.T, atol=2e-14, rtol=0)
        self.assertAlmostEqual(float(np.trace(forward)), 0.0, places=12)

    def test_far_field_matches_dipole_leading_order(self):
        dimensions = np.asarray([0.01, 0.01, 0.01])
        displacement = np.asarray([2.0, 0.7, -0.3])
        block = newell_prism_block(displacement, dimensions)
        r2 = float(np.dot(displacement, displacement))
        outer = np.outer(displacement, displacement)
        dipole = -np.prod(dimensions) / (4.0*np.pi) * (
            3.0*outer-r2*np.eye(3)
        ) / r2**2.5
        np.testing.assert_allclose(block, dipole, rtol=3e-6, atol=1e-18)

    def test_mesh_tensor_reciprocity_trace_and_positive_semidefinite_energy_operator(self):
        result = build_newell_prism_mesh_tensor(
            (0.020, 0.010, 0.005), (2, 2, 2)
        )
        tensor = result["interaction_tensor"]
        np.testing.assert_allclose(
            tensor, tensor.transpose(1, 0, 3, 2), atol=2e-13, rtol=0
        )
        for i in range(len(tensor)):
            self.assertAlmostEqual(float(np.trace(tensor[i, i])), 1.0, places=12)
        for i in range(len(tensor)):
            for j in range(len(tensor)):
                if i != j:
                    self.assertAlmostEqual(float(np.trace(tensor[i, j])), 0.0, places=11)
        self.assertGreater(result["symmetric_operator_min_eigenvalue"], -2e-12)

    def test_global_rotation_covariance(self):
        angle = 0.41
        rotation = np.asarray([
            [np.cos(angle), -np.sin(angle), 0.0],
            [np.sin(angle), np.cos(angle), 0.0],
            [0.0, 0.0, 1.0],
        ])
        base = build_newell_prism_mesh_tensor(
            (0.012, 0.010, 0.008), (2, 1, 1)
        )
        rotated = build_newell_prism_mesh_tensor(
            (0.012, 0.010, 0.008), (2, 1, 1),
            rotation_global_from_local=rotation,
        )
        expected = np.einsum(
            "ab,ijbc,dc->ijad",
            rotation, base["interaction_tensor"], rotation,
        )
        np.testing.assert_allclose(
            rotated["interaction_tensor"], expected, atol=2e-13, rtol=0
        )

    def test_rejects_invalid_dimensions_and_mesh(self):
        with self.assertRaises(ValueError):
            newell_prism_block((0.0, 0.0, 0.0), (0.01, 0.0, 0.01))
        with self.assertRaises(ValueError):
            build_newell_prism_mesh_tensor((0.01, 0.01, 0.01), (2, 2, 2), max_cells=7)


if __name__ == "__main__":
    unittest.main()
