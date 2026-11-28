import tempfile
import unittest
from pathlib import Path
import json
import numpy as np

from mithalbach.dipole import field, fit_moment
from mithalbach.metrics import calculate
from mithalbach.workflow import calibrate, compare_models, evaluate, transfer, write_json


class DipoleTests(unittest.TestCase):
    def test_field_axis_formula(self):
        moment = np.array([0.0, 0.0, 1.0])
        point = np.array([[0.0, 0.0, 0.1]])
        actual = field(point, np.zeros(3), moment)[0, 2]
        expected = 2e-7 * 1.0 / (0.1 ** 3)
        self.assertAlmostEqual(actual, expected, places=12)

    def test_fit_recovers_moment_from_spatially_diverse_points(self):
        rng = np.random.default_rng(41)
        points = rng.normal(size=(40, 3)) * 0.08
        points += np.array([0.0, 0.0, 0.18])
        center = np.zeros(3)
        moment = np.array([0.31, -0.22, 0.87])
        measured = field(points, center, moment)
        fit = fit_moment(points, measured, center)
        np.testing.assert_allclose(fit["moment_Am2"], moment, rtol=1e-10, atol=1e-10)
        self.assertEqual(fit["rank"], 3)

    def test_singular_center_rejected(self):
        with self.assertRaises(ValueError):
            field(np.zeros((1, 3)), np.zeros(3), np.ones(3))


class MetricsTests(unittest.TestCase):
    def test_perfect_prediction_zero_error(self):
        values = np.array([[1e-3, 2e-3, 3e-3], [2e-3, 1e-3, 4e-3]])
        result = calculate(values, values.copy())
        self.assertEqual(result["vector_rmse_T"], 0.0)
        self.assertEqual(result["max_abs_component_error_T"], 0.0)

    def test_uncertainty_metrics_present(self):
        measured = np.ones((4, 3)) * 1e-3
        predicted = measured + 5e-6
        sigma = np.ones((4, 3)) * 1e-5
        result = calculate(measured, predicted, sigma)
        self.assertIn("reduced_chi_square", result["uncertainty_diagnostics"])
        self.assertAlmostEqual(result["uncertainty_diagnostics"]["coverage_1sigma"], 1.0)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_path = self.root / "measurements.csv"
        self.config_path = self.root / "magnets.json"
        self.params_path = self.root / "fit.json"
        self.validation_path = self.root / "validation.json"
        self.transfer_path = self.root / "transfer.json"

        rng = np.random.default_rng(7)
        m_a = np.array([0.15, -0.08, 0.72])
        m_b = np.array([0.15, -0.08, 0.72])
        center = np.zeros(3)
        rows = ["measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T,sigma_bx_T,sigma_by_T,sigma_bz_T,sigma_x_m,sigma_y_m,sigma_z_m"]
        for magnet_id, moment in (("A", m_a), ("B", m_b)):
            for i in range(30):
                point = rng.normal(size=3) * 0.06 + np.array([0.0, 0.0, 0.16])
                split = "calibration" if magnet_id == "A" and i < 20 else (
                    "validation" if magnet_id == "A" else "test")
                b = field(point.reshape(1, 3), center, moment)[0]
                rows.append(",".join([f"{magnet_id}-{i}", magnet_id, split] +
                                     [f"{v:.12g}" for v in point] +
                                     [f"{v:.12g}" for v in b] + ["1e-9"] * 3 + ["1e-5"] * 3))
        self.data_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        config = {"magnets": {
            "A": {"center_m": [0, 0, 0], "volume_m3": 1e-6, "dimensions_m": [0.01, 0.01, 0.01], "moment_direction_global": [0.15, -0.08, 0.72]},
            "B": {"center_m": [0, 0, 0], "volume_m3": 1e-6, "dimensions_m": [0.01, 0.01, 0.01], "moment_direction_global": [0.15, -0.08, 0.72]}
        }}
        self.config_path.write_text(json.dumps(config), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_calibration_validation_and_transfer_are_separate(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        self.assertEqual(fitted["evidence_status"], "FITTED")
        self.assertIsNotNone(fitted["identifiability"]["parameter_covariance"])
        self.assertEqual(len(fitted["fit_measurement_ids"]), 20)

        validation = evaluate(
            self.data_path, self.params_path, "A", "validation",
            distance_bin_edges_m=[0.0, 0.1, 0.5],
            spatial_bin_edges_m=[[-1.0, 1.0], [-1.0, 1.0], [-1.0, 1.0]],
        )
        self.assertEqual(len(validation["residual_analysis"]["records"]), 10)
        self.assertIsNotNone(validation["residual_analysis"]["distance_analysis"])
        self.assertEqual(validation["residual_analysis"]["spatial_analysis"]["n_points_in_grid"], 10)
        self.assertEqual(validation["prediction_uncertainty"]["evidence_status"], "LINEARIZED_PREDICTION_UNCERTAINTY")
        monte_carlo = evaluate(
            self.data_path, self.params_path, "A", "validation",
            uncertainty_method="monte_carlo", uncertainty_samples=50, uncertainty_seed=11,
        )
        self.assertEqual(
            monte_carlo["prediction_uncertainty"]["evidence_status"],
            "MONTE_CARLO_PREDICTION_UNCERTAINTY",
        )
        self.assertEqual(monte_carlo["prediction_uncertainty"]["seed"], 11)
        self.assertFalse(validation["refitting_performed"])
        self.assertLess(validation["metrics"]["vector_rmse_T"], 1e-12)

        transferred = transfer(self.data_path, self.params_path, self.config_path, "B", "strict")
        self.assertFalse(transferred["refitting_performed"])
        self.assertEqual(transferred["prediction_uncertainty"]["evidence_status"], "LINEARIZED_PREDICTION_UNCERTAINTY")
        transferred_mc = transfer(
            self.data_path, self.params_path, self.config_path, "B", "strict",
            uncertainty_method="monte_carlo", uncertainty_samples=20, uncertainty_seed=12,
        )
        self.assertEqual(
            transferred_mc["prediction_uncertainty"]["evidence_status"],
            "MONTE_CARLO_PREDICTION_UNCERTAINTY",
        )
        self.assertEqual(transferred_mc["prediction_uncertainty"]["seed"], 12)
        self.assertLess(transferred["metrics"]["vector_rmse_T"], 1e-12)


    def test_frozen_dipole_and_prism_models_compared_on_same_validation_rows(self):
        dipole_fit = calibrate(self.data_path, self.config_path, "A", "point_dipole")
        prism_fit = calibrate(self.data_path, self.config_path, "A", "uniform_prism_exterior")
        dipole_path = self.root / "dipole.json"
        prism_path = self.root / "prism.json"
        write_json(dipole_fit, dipole_path)
        write_json(prism_fit, prism_path)

        result = compare_models(
            self.data_path, dipole_path, prism_path, "A", "validation"
        )
        self.assertFalse(result["refitting_performed"])
        self.assertEqual(result["n_measurements"], 10)
        self.assertEqual(result["model_a"]["name"], "point_dipole")
        self.assertEqual(result["model_b"]["name"], "uniform_prism_exterior")
        self.assertEqual(
            result["information_criteria"]["status"],
            "COMPUTED_UNDER_INDEPENDENT_GAUSSIAN_COMPONENT_ASSUMPTION",
        )

    def test_evaluation_refuses_calibration_split(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        with self.assertRaises(ValueError):
            evaluate(self.data_path, self.params_path, "A", "calibration")

    def test_evaluation_rejects_parameters_from_a_different_magnet(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        with self.assertRaisesRegex(ValueError, "calibrated_magnet_id"):
            evaluate(self.data_path, self.params_path, "B", "test")

    def test_evaluation_rejects_overlap_with_calibration_measurement_ids(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        fitted["fit_measurement_ids"].append("A-20")
        write_json(fitted, self.params_path)
        with self.assertRaisesRegex(ValueError, "overlaps calibration"):
            evaluate(self.data_path, self.params_path, "A", "validation")


if __name__ == "__main__":
    unittest.main()
