"""Regression tests for Newell's analytical volume-averaged prism tensor."""
from __future__ import annotations

import unittest
import numpy as np

from mithalbach.newell_demagnetization import (
    _far_field_switch_distance,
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

    def test_full_64_cell_mesh_preserves_reciprocity_trace_and_energy_sign(self):
        result = build_newell_prism_mesh_tensor(
            (0.020, 0.010, 0.005), (4, 4, 4)
        )
        self.assertEqual(result["interaction_tensor"].shape, (64, 64, 3, 3))
        self.assertLess(result["max_abs_reciprocity_defect"], 2e-12)
        self.assertLess(result["max_abs_self_tensor_symmetry_defect"], 2e-12)
        self.assertAlmostEqual(result["self_tensor_trace_min"], 1.0, delta=2e-12)
        self.assertAlmostEqual(result["self_tensor_trace_max"], 1.0, delta=2e-12)
        self.assertGreaterEqual(
            result["symmetric_operator_min_eigenvalue"], -2e-12
        )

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
        with self.assertRaises(ValueError):
            build_newell_prism_mesh_tensor(
                (0.01, 0.01, 0.01), (1, 1, 1), max_cells=65
            )



try:
    import mpmath as mp
except ImportError:  # optional high-precision verification extra
    mp = None


def _mp_atan_ratio(numerator, denominator):
    if denominator == 0:
        if numerator == 0:
            return mp.mpf("0")
        return mp.sign(numerator) * mp.pi / 2
    return mp.atan(numerator / denominator)


def _mp_newell_f(x, y, z):
    x, y, z = map(mp.mpf, (x, y, z))
    x2, y2, z2 = x*x, y*y, z*z
    radius = mp.sqrt(x2+y2+z2)
    t1 = (
        mp.mpf("0.5")*y*(z2-x2)*mp.asinh(y/mp.sqrt(x2+z2))
        if y and z2 != x2 else mp.mpf("0")
    )
    t2 = (
        mp.mpf("0.5")*z*(y2-x2)*mp.asinh(z/mp.sqrt(x2+y2))
        if z and y2 != x2 else mp.mpf("0")
    )
    t3 = -x*y*z*_mp_atan_ratio(y*z, x*radius) if x*y*z else mp.mpf("0")
    return t1+t2+t3+(2*x2-y2-z2)*radius/6


def _mp_newell_g(x, y, z):
    x, y, z = map(mp.mpf, (x, y, z))
    x2, y2, z2 = x*x, y*y, z*z
    radius = mp.sqrt(x2+y2+z2)
    t1 = x*y*z*mp.asinh(z/mp.sqrt(x2+y2)) if x*y*z else mp.mpf("0")
    t2 = (
        (y/6)*(3*z2-y2)*mp.asinh(x/mp.sqrt(y2+z2))
        if x and y and 3*z2 != y2 else mp.mpf("0")
    )
    t3 = (
        (x/6)*(3*z2-x2)*mp.asinh(y/mp.sqrt(x2+z2))
        if x and y and 3*z2 != x2 else mp.mpf("0")
    )
    t4 = -(z**3/6)*_mp_atan_ratio(x*y, z*radius) if z else mp.mpf("0")
    t5 = -(z*y2/2)*_mp_atan_ratio(x*z, y*radius) if z and y else mp.mpf("0")
    t6 = -(z*x2/2)*_mp_atan_ratio(y*z, x*radius) if z and x else mp.mpf("0")
    return t1+t2+t3+t4+t5+t6-x*y*radius/3


def _mp_newell_block(displacement, dimensions, dps=70):
    with mp.workdps(dps):
        x, y, z = map(mp.mpf, displacement)
        a, b, c = map(mp.mpf, dimensions)
        weights = (1, -2, 1)
        offsets = (-1, 0, 1)

        def difference(function, X, Y, Z, dims):
            da, db, dc = dims
            total = mp.mpf("0")
            for wi, oi in zip(weights, offsets):
                for wj, oj in zip(weights, offsets):
                    for wk, ok in zip(weights, offsets):
                        total += (
                            wi*wj*wk
                            * function(X+oi*da, Y+oj*db, Z+ok*dc)
                        )
            return -total/(4*mp.pi*da*db*dc)

        nxx = difference(_mp_newell_f, x, y, z, (a,b,c))
        nyy = difference(_mp_newell_f, y, x, z, (b,a,c))
        nzz = difference(_mp_newell_f, z, y, x, (c,b,a))
        nxy = difference(_mp_newell_g, x, y, z, (a,b,c))
        nxz = difference(_mp_newell_g, x, z, y, (a,c,b))
        nyz = difference(_mp_newell_g, y, z, x, (b,c,a))
        return np.asarray([
            [float(nxx), float(nxy), float(nxz)],
            [float(nxy), float(nyy), float(nyz)],
            [float(nxz), float(nyz), float(nzz)],
        ])


@unittest.skipIf(mp is None, "install the optional verification extra for mpmath")
class NewellHighPrecisionTests(unittest.TestCase):
    def test_far_field_switch_is_accurate_for_multiple_aspect_ratios(self):
        direction = np.asarray([1.0, 0.3, 0.1])
        direction /= np.linalg.norm(direction)
        for dimensions in (
            (0.010, 0.010, 0.010),
            (0.010, 0.012, 0.008),
            (0.020, 0.005, 0.0025),
            (0.020, 0.002, 0.002),
            (0.020, 0.020, 0.002),
        ):
            switch = _far_field_switch_distance(dimensions)
            for scale in (0.9, 1.1):
                displacement = direction * (switch * scale)
                actual = newell_prism_block(displacement, dimensions)
                reference = _mp_newell_block(displacement, dimensions)
                relative_error = (
                    np.max(np.abs(actual-reference))
                    / np.max(np.abs(reference))
                )
                with self.subTest(dimensions=dimensions, scale=scale):
                    self.assertLess(relative_error, 2e-5)

    def test_double_precision_kernel_matches_70_digit_reference(self):
        cases = [
            ((0.7, 0.4, 0.2), (1.0, 1.0, 1.0)),
            ((1.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
            ((1.0, 1.0, 0.0), (1.0, 1.0, 1.0)),
            ((0.0, 0.0, 0.0), (0.02, 0.01, 0.005)),
            ((0.003, -0.002, 0.001), (0.01, 0.012, 0.008)),
        ]
        for displacement, dimensions in cases:
            with self.subTest(displacement=displacement, dimensions=dimensions):
                actual = newell_prism_block(displacement, dimensions)
                reference = _mp_newell_block(displacement, dimensions)
                np.testing.assert_allclose(
                    actual, reference, rtol=2e-12, atol=3e-14
                )

if __name__ == "__main__":
    unittest.main()
