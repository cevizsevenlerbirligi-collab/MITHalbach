import unittest

import numpy as np

from mithalbach.multimagnet import field as multi_magnet_field
from mithalbach.simulation_engine import evaluate_field


class SimulationEngineTests(unittest.TestCase):
    def setUp(self):
        self.magnets = [
            {
                "magnet_id": "A",
                "center_m": [-0.012, 0.0, 0.0],
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_global_Am": [0.0, 0.0, 8e5],
            },
            {
                "magnet_id": "B",
                "center_m": [0.012, 0.0, 0.0],
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_global_Am": [0.0, 0.0, -8e5],
            },
        ]
        self.points = np.array([
            [0.0, 0.0, 0.025],
            [0.0, 0.015, 0.020],
        ])

    def test_components_and_magnitude_match_existing_engine(self):
        result = evaluate_field(self.points, self.magnets)
        vector = multi_magnet_field(self.points, self.magnets, solver="analytic")

        np.testing.assert_array_equal(result["points_m"], self.points)
        np.testing.assert_allclose(result["Bx_T"], vector[:, 0], rtol=0.0, atol=0.0)
        np.testing.assert_allclose(result["By_T"], vector[:, 1], rtol=0.0, atol=0.0)
        np.testing.assert_allclose(result["Bz_T"], vector[:, 2], rtol=0.0, atol=0.0)
        np.testing.assert_allclose(
            result["B_magnitude_T"],
            np.linalg.norm(vector, axis=1),
            rtol=1e-15,
            atol=1e-15,
        )
        self.assertEqual(result["coordinate_frame"], "global_cartesian")
        self.assertEqual(result["units"], {"position": "m", "field": "T"})

    def test_invalid_points_are_rejected(self):
        for points in (
            np.array([]),
            np.array([[0.0, 0.0, np.nan]]),
            np.array([[0.0, 0.0]]),
        ):
            with self.subTest(points=points):
                with self.assertRaises(ValueError):
                    evaluate_field(points, self.magnets)

    def test_invalid_solver_is_rejected_by_authoritative_engine(self):
        with self.assertRaises(ValueError):
            evaluate_field(self.points, self.magnets, solver="unknown")


if __name__ == "__main__":
    unittest.main()
