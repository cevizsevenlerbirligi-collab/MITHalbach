import unittest

import numpy as np

from mithalbach.solver_crosscheck import crosscheck_prism_solvers


class PrismSolverCrosscheckTests(unittest.TestCase):
    def setUp(self):
        self.dimensions = np.array([0.010, 0.012, 0.008])
        self.center = np.array([0.003, -0.002, 0.004])
        self.magnetization = np.array([1.1e5, -2.2e5, 7.5e5])
        self.points = self.center + np.array([
            [0.021, 0.031, 0.043],
            [0.0, 0.0, 0.020],
            [0.031, -0.022, 0.014],
        ])

    def test_three_solver_crosscheck_reports_separate_gates(self):
        result = crosscheck_prism_solvers(
            self.points, self.center, self.dimensions, self.magnetization,
            surface_orders=(8, 16, 24), volume_orders=(8, 12, 20),
            relative_tolerance=1e-5,
        )
        self.assertEqual(result["evidence_status"], "NUMERICAL_SOLVER_CROSSCHECK")
        self.assertEqual(len(result["surface_quadrature"]), 3)
        self.assertEqual(len(result["volume_quadrature"]), 3)
        self.assertTrue(result["surface_final_order_gate"]["passed"])
        self.assertTrue(result["volume_final_order_gate"]["passed"])
        self.assertIn("uniform-magnetization", result["interpretation"])

    def test_near_surface_points_are_evaluated_consistently(self):
        point = self.center + np.array([[0.005 + 1e-5, 0.0, 0.0]])
        result = crosscheck_prism_solvers(
            point, self.center, self.dimensions, self.magnetization,
            surface_orders=(12, 24, 40), volume_orders=(12, 20, 32),
            relative_tolerance=1.0,
        )
        self.assertEqual(len(result["surface_quadrature"]), 3)
        self.assertTrue(np.isfinite(result["volume_quadrature"][-1]["max_relative_vector_error"]))


    def test_rotated_prism_crosscheck(self):
        angle = 0.37
        rotation = np.array([
            [np.cos(angle), -np.sin(angle), 0.0],
            [np.sin(angle), np.cos(angle), 0.0],
            [0.0, 0.0, 1.0],
        ])
        local_points = np.array([[0.018, 0.021, 0.033], [-0.024, 0.019, 0.027]])
        points = self.center + local_points @ rotation.T
        result = crosscheck_prism_solvers(
            points, self.center, self.dimensions, self.magnetization,
            rotation_global_from_local=rotation,
            surface_orders=(8, 16, 24), volume_orders=(8, 12, 20),
            relative_tolerance=1e-5,
        )
        self.assertTrue(result["surface_final_order_gate"]["passed"])
        self.assertTrue(result["volume_final_order_gate"]["passed"])

    def test_high_aspect_ratio_crosscheck_remains_finite(self):
        dimensions = np.array([0.020, 0.002, 0.001])
        points = np.array([[0.0, 0.0, 0.010], [0.025, 0.003, 0.004]])
        result = crosscheck_prism_solvers(
            points, np.zeros(3), dimensions, self.magnetization,
            surface_orders=(8, 16), volume_orders=(8, 12),
            relative_tolerance=1.0,
        )
        self.assertTrue(np.all(np.isfinite(
            result["surface_quadrature"][-1]["per_point_vector_error_T"]
        )))
        self.assertTrue(np.all(np.isfinite(
            result["volume_quadrature"][-1]["per_point_vector_error_T"]
        )))

    def test_invalid_orders_and_tolerance_rejected(self):
        with self.assertRaises(ValueError):
            crosscheck_prism_solvers(
                self.points, self.center, self.dimensions, self.magnetization,
                surface_orders=(12, 8),
            )
        with self.assertRaises(ValueError):
            crosscheck_prism_solvers(
                self.points, self.center, self.dimensions, self.magnetization,
                relative_tolerance=-1,
            )


if __name__ == "__main__":
    unittest.main()
