import csv
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from mithalbach.prism_analytic import field
from mithalbach.prism_fit import design_matrix, fit_magnetization
from mithalbach.workflow import calibrate, evaluate, transfer, write_json


class PrismFitTests(unittest.TestCase):
    def setUp(self):
        self.dimensions = np.array([0.010, 0.012, 0.008])
        self.center = np.array([0.001, -0.002, 0.003])
        self.magnetization = np.array([1.2e5, -2.1e5, 7.4e5])
        offsets = np.array([
            [0.021, 0.031, 0.043],
            [-0.024, 0.019, 0.037],
            [0.028, -0.026, 0.018],
            [0.0, 0.0, 0.025],
            [0.018, 0.0, -0.022],
            [-0.019, 0.0, -0.017],
            [0.0, 0.024, -0.019],
            [0.0, -0.023, 0.021],
        ])
        self.points = self.center + offsets
        self.measured = field(self.points, self.center, self.dimensions,
                              self.magnetization)

    def test_design_matrix_reconstructs_forward_model(self):
        matrix = design_matrix(self.points, self.center, self.dimensions)
        predicted = (matrix @ self.magnetization).reshape(-1, 3)
        np.testing.assert_allclose(predicted, self.measured, rtol=1e-12, atol=1e-15)

    def test_recovers_magnetization_from_synthetic_exact_data(self):
        fit = fit_magnetization(self.points, self.measured, self.center,
                                self.dimensions)
        np.testing.assert_allclose(fit["magnetization_Am"], self.magnetization,
                                   rtol=1e-10, atol=1e-7)
        self.assertEqual(fit["rank"], 3)
        self.assertIsNone(fit["magnetization_covariance_A2m2"])

    def test_weighted_fit_returns_conditional_covariance(self):
        sigma = np.full_like(self.measured, 2e-6)
        fit = fit_magnetization(self.points, self.measured, self.center,
                                self.dimensions, sigma)
        self.assertTrue(fit["weighted"])
        covariance = np.asarray(fit["magnetization_covariance_A2m2"])
        self.assertEqual(covariance.shape, (3, 3))
        self.assertTrue(np.all(np.linalg.eigvalsh(covariance) > 0))

    def test_workflow_calibration_validation_and_no_refit_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config_path = root / "magnets.json"
            data_path = root / "measurements.csv"
            params_path = root / "params.json"
            config = {
                "magnets": {
                    "A": {
                        "center_m": self.center.tolist(),
                        "volume_m3": float(np.prod(self.dimensions)),
                        "dimensions_m": self.dimensions.tolist(),
                        "moment_direction_global": (self.magnetization /
                                                    np.linalg.norm(self.magnetization)).tolist(),
                    },
                    "B": {
                        "center_m": self.center.tolist(),
                        "volume_m3": float(np.prod(self.dimensions)),
                        "dimensions_m": self.dimensions.tolist(),
                        "moment_direction_global": (self.magnetization /
                                                    np.linalg.norm(self.magnetization)).tolist(),
                    },
                }
            }
            config_path.write_text(json.dumps(config), encoding="utf-8")
            validation_points = self.points[:2] + np.array([0.003, 0.002, -0.001])
            validation_fields = field(validation_points, self.center,
                                      self.dimensions, self.magnetization)
            rows = []
            for split, points, fields in (
                ("calibration", self.points[:6], self.measured[:6]),
                ("validation", validation_points, validation_fields),
            ):
                for index, (point, vector) in enumerate(zip(points, fields)):
                    rows.append({
                        "measurement_id": f"{split}-{index}",
                        "magnet_id": "A",
                        "split": split,
                        "x_m": point[0], "y_m": point[1], "z_m": point[2],
                        "bx_T": vector[0], "by_T": vector[1], "bz_T": vector[2],
                        "sigma_bx_T": 2e-6, "sigma_by_T": 2e-6, "sigma_bz_T": 2e-6,
                    })
            # B test observations are generated independently with the same synthetic specimen properties.
            b_points = self.points[6:]
            b_fields = field(b_points, self.center, self.dimensions, self.magnetization)
            for index, (point, vector) in enumerate(zip(b_points, b_fields)):
                rows.append({
                    "measurement_id": f"B-test-{index}", "magnet_id": "B", "split": "test",
                    "x_m": point[0], "y_m": point[1], "z_m": point[2],
                    "bx_T": vector[0], "by_T": vector[1], "bz_T": vector[2],
                    "sigma_bx_T": 2e-6, "sigma_by_T": 2e-6, "sigma_bz_T": 2e-6,
                })
            with data_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

            params = calibrate(data_path, config_path, "A",
                               model="uniform_prism_exterior")
            self.assertEqual(params["model"], "uniform_prism_exterior")
            self.assertEqual(params["parameter_state"], "FROZEN_AFTER_CALIBRATION")
            write_json(params, params_path)

            validation = evaluate(data_path, params_path, "A", "validation")
            self.assertFalse(validation["refitting_performed"])
            self.assertLess(validation["metrics"]["vector_rmse_T"], 1e-12)

            result = transfer(data_path, params_path, config_path, "B",
                              mode="shared", split="test")
            self.assertFalse(result["refitting_performed"])
            self.assertEqual(result["model"], "uniform_prism_exterior")
            self.assertLess(result["metrics"]["vector_rmse_T"], 1e-12)


if __name__ == "__main__":
    unittest.main()
