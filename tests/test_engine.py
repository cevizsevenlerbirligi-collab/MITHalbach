import tempfile
import unittest
from pathlib import Path
import hashlib
import json
import numpy as np
import csv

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

    def _joint_spec_path(self, fitted):
        from mithalbach.data import load_measurements, select

        selected = select(load_measurements(self.data_path), "A", "validation")
        points = selected["points_m"]
        parameter_key = "moment_Am2" if fitted["model"] == "point_dipole" else "magnetization_Am"
        parameter_names = (
            ("moment_x", "moment_y", "moment_z")
            if fitted["model"] == "point_dipole"
            else ("magnetization_x", "magnetization_y", "magnetization_z")
        )
        parameter_unit = "A m^2" if fitted["model"] == "point_dipole" else "A/m"
        parameter_vector = np.asarray(fitted[parameter_key], dtype=float)
        parameter_covariance = np.asarray(
            fitted["identifiability"]["parameter_covariance"], dtype=float
        )
        state_count = 3 + points.size
        covariance = np.zeros((state_count, state_count), dtype=float)
        covariance[:3, :3] = parameter_covariance
        sigma_position = selected["sigma_position_m"]
        variables = []
        for index, name in enumerate(parameter_names):
            value = float(parameter_vector[index])
            variables.append({
                "id": f"parameter:{name}",
                "role": "model_parameter",
                "unit": parameter_unit,
                "frame": "global",
                "characteristic_scale": max(abs(value), 1e-6),
                "source_id": "fitted_parameters",
                "value": value,
            })
        for point_index, (measurement_id, point) in enumerate(
            zip(selected["measurement_id"], points)
        ):
            start = 3 + point_index * 3
            covariance[start:start + 3, start:start + 3] = np.diag(
                sigma_position[point_index] ** 2
            )
            for axis_index, axis in enumerate(("x", "y", "z")):
                value = float(point[axis_index])
                variables.append({
                    "id": f"position:{measurement_id}:{axis}_m",
                    "role": "observation_position",
                    "unit": "m",
                    "frame": "global",
                    "characteristic_scale": max(abs(value), 1e-6),
                    "source_id": "observation_positions",
                    "value": value,
                })
        covariance[0, 3] = covariance[3, 0] = (
            0.1 * np.sqrt(covariance[0, 0] * covariance[3, 3])
        )
        joint_spec = {
            "schema_version": 1,
            "variables": variables,
            "covariance": covariance.tolist(),
            "sources": [
                {
                    "id": "fitted_parameters",
                    "kind": "calibration_fit",
                    "evidence_status": "SYNTHETIC_TEST_FIXTURE",
                    "record_ref": "test_engine joint uncertainty fixture",
                },
                {
                    "id": "observation_positions",
                    "kind": "probe_position",
                    "evidence_status": "SYNTHETIC_TEST_FIXTURE",
                    "record_ref": "test_engine validation rows",
                },
            ],
            "provenance": {
                "record_id": "test-engine-joint-spec",
                "code_revision": "synthetic-fixture",
            },
        }
        path = self.root / "joint-uncertainty.json"
        path.write_text(json.dumps(joint_spec), encoding="utf-8")
        return path, joint_spec

    def _measurement_covariance_path(self):
        from mithalbach.data import load_measurements, select

        selected = select(load_measurements(self.data_path), "A", "calibration")
        sigma = selected["sigma_B_T"].reshape(-1)
        covariance = np.diag(sigma ** 2)
        covariance[0, 1] = covariance[1, 0] = (
            0.2 * np.sqrt(covariance[0, 0] * covariance[1, 1])
        )
        specification = {
            "schema_version": 1,
            "source_data_sha256": hashlib.sha256(
                self.data_path.read_bytes()
            ).hexdigest(),
            "measurement_ids": selected["measurement_id"],
            "component_order": ["bx_T", "by_T", "bz_T"],
            "measured_B_T": selected["measured_B_T"].tolist(),
            "covariance_T2": covariance.tolist(),
            "source": {
                "id": "field_measurements",
                "kind": "field_measurement_covariance",
                "evidence_status": "SYNTHETIC_TEST_FIXTURE",
                "record_ref": "test_engine calibration covariance fixture",
            },
            "provenance": {
                "record_id": "test-engine-measurement-covariance",
                "code_revision": "synthetic-fixture",
            },
        }
        path = self.root / "measurement-covariance.json"
        path.write_text(json.dumps(specification), encoding="utf-8")
        return path, specification, covariance

    def _eiv_covariance_path(self, data_path, path_name="eiv-covariance.json"):
        from mithalbach.data import load_measurements, select

        selected = select(load_measurements(data_path), "A", "calibration")
        count = len(selected["measurement_id"])
        standard = np.column_stack((
            selected["sigma_position_m"], selected["sigma_B_T"],
        )).reshape(-1)
        covariance = np.diag(standard ** 2)
        covariance[0, 3] = covariance[3, 0] = (
            0.6 * standard[0] * standard[3]
        )
        covariance[2, 11] = covariance[11, 2] = (
            -0.55 * standard[2] * standard[11]
        )
        specification = {
            "schema_version": 1,
            "source_data_sha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
            "measurement_ids": selected["measurement_id"],
            "row_component_order": ["x_m", "y_m", "z_m", "bx_T", "by_T", "bz_T"],
            "observed_positions_m": selected["points_m"].tolist(),
            "observed_B_T": selected["measured_B_T"].tolist(),
            "covariance": covariance.tolist(),
            "source": {
                "id": "joint_observations",
                "kind": "position_and_field_observation_covariance",
                "evidence_status": "SYNTHETIC_TEST_FIXTURE",
                "record_ref": "test_engine EIV covariance fixture",
            },
            "provenance": {
                "record_id": "test-engine-eiv-covariance",
                "code_revision": "synthetic-fixture",
            },
        }
        path = self.root / path_name
        path.write_text(json.dumps(specification), encoding="utf-8")
        return path, specification, covariance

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

    def test_calibration_uses_full_correlated_measurement_covariance(self):
        baseline = calibrate(self.data_path, self.config_path, "A")
        covariance_path, specification, full_covariance = (
            self._measurement_covariance_path()
        )
        fitted = calibrate(
            self.data_path, self.config_path, "A",
            measurement_covariance_path=covariance_path,
        )
        self.assertEqual(
            fitted["measurement_covariance_input"]["method"],
            "full_correlated_generalized_least_squares",
        )
        self.assertEqual(
            fitted["measurement_covariance_input"]["source"],
            specification["source"],
        )
        self.assertEqual(
            fitted["measurement_covariance_input"]["measurement_ids"],
            fitted["fit_measurement_ids"],
        )
        self.assertAlmostEqual(
            fitted["measurement_covariance_input"]["reduced_chi_square"], 0.0,
            places=10,
        )
        self.assertFalse(np.allclose(
            baseline["identifiability"]["parameter_covariance"],
            fitted["identifiability"]["parameter_covariance"],
            rtol=1e-10, atol=0.0,
        ))
        self.assertGreater(np.linalg.eigvalsh(full_covariance).min(), 0.0)
        from mithalbach.dipole import design_matrix
        from mithalbach.data import load_measurements, select
        selected = select(load_measurements(self.data_path), "A", "calibration")
        design = design_matrix(selected["points_m"], np.zeros(3))
        expected_parameter_covariance = np.linalg.inv(
            design.T @ np.linalg.solve(full_covariance, design)
        )
        np.testing.assert_allclose(
            fitted["identifiability"]["parameter_covariance"],
            expected_parameter_covariance,
            rtol=1e-10, atol=0.0,
        )

    def test_prism_calibration_accepts_full_measurement_covariance(self):
        covariance_path, _, _ = self._measurement_covariance_path()
        fitted = calibrate(
            self.data_path, self.config_path, "A", "uniform_prism_exterior",
            measurement_covariance_path=covariance_path,
        )
        self.assertEqual(
            fitted["measurement_covariance_input"]["method"],
            "full_correlated_generalized_least_squares",
        )
        self.assertIn("generalized least-squares", fitted["identifiability"]["covariance_interpretation"])
        from mithalbach.data import load_measurements, select
        from mithalbach.prism_fit import design_matrix
        covariance_path, _, full_covariance = self._measurement_covariance_path()
        fitted = calibrate(
            self.data_path, self.config_path, "A", "uniform_prism_exterior",
            measurement_covariance_path=covariance_path,
        )
        selected = select(load_measurements(self.data_path), "A", "calibration")
        design = design_matrix(
            selected["points_m"], np.zeros(3), np.array([0.01, 0.01, 0.01]),
        )
        expected = np.linalg.solve(
            design.T @ np.linalg.solve(full_covariance, design),
            np.eye(3),
        )
        np.testing.assert_allclose(
            fitted["identifiability"]["parameter_covariance"],
            expected, rtol=1e-10, atol=0.0,
        )

    def test_calibration_covariance_rejects_mismatched_component_marginal(self):
        covariance_path, specification, _ = self._measurement_covariance_path()
        specification["covariance_T2"][0][0] *= 2.0
        covariance_path.write_text(json.dumps(specification), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "must match CSV component standard uncertainties"):
            calibrate(
                self.data_path, self.config_path, "A",
                measurement_covariance_path=covariance_path,
            )

    def test_calibration_covariance_rejects_data_or_row_binding_mismatch(self):
        covariance_path, specification, _ = self._measurement_covariance_path()
        specification["measurement_ids"][0] = "other-measurement"
        covariance_path.write_text(json.dumps(specification), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly match calibration row order"):
            calibrate(
                self.data_path, self.config_path, "A",
                measurement_covariance_path=covariance_path,
            )

    def test_calibration_covariance_rejects_wrong_source_data_hash(self):
        covariance_path, specification, _ = self._measurement_covariance_path()
        specification["source_data_sha256"] = "0" * 64
        covariance_path.write_text(json.dumps(specification), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not match the CSV"):
            calibrate(
                self.data_path, self.config_path, "A",
                measurement_covariance_path=covariance_path,
            )

    def test_calibration_covariance_rejects_non_positive_definite_matrix(self):
        covariance_path, specification, _ = self._measurement_covariance_path()
        first = specification["covariance_T2"][0][0]
        second = specification["covariance_T2"][1][1]
        specification["covariance_T2"][0][1] = 1.1 * np.sqrt(first * second)
        specification["covariance_T2"][1][0] = specification["covariance_T2"][0][1]
        covariance_path.write_text(json.dumps(specification), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "positive definite for GLS"):
            calibrate(
                self.data_path, self.config_path, "A",
                measurement_covariance_path=covariance_path,
            )

    def test_eiv_calibration_recovers_field_after_position_perturbations(self):
        perturbed_data = self.root / "perturbed-positions.csv"
        with self.data_path.open("r", newline="", encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        calibration_index = 0
        for row in rows:
            if row["magnet_id"] != "A" or row["split"] != "calibration":
                continue
            row["x_m"] = str(float(row["x_m"]) + 7e-6 * np.sin(calibration_index + 0.3))
            row["y_m"] = str(float(row["y_m"]) + 6e-6 * np.cos(calibration_index + 0.7))
            row["z_m"] = str(float(row["z_m"]) + 5e-6 * np.sin(0.5 * calibration_index))
            calibration_index += 1
        with perturbed_data.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        covariance_path, specification, _ = self._eiv_covariance_path(
            perturbed_data,
        )

        nominal_fit = calibrate(perturbed_data, self.config_path, "A")
        eiv_fit = calibrate(
            perturbed_data, self.config_path, "A",
            eiv_covariance_path=covariance_path,
        )
        true_moment = np.array([0.15, -0.08, 0.72])
        nominal_error = np.linalg.norm(np.asarray(nominal_fit["moment_Am2"]) - true_moment)
        eiv_error = np.linalg.norm(np.asarray(eiv_fit["moment_Am2"]) - true_moment)
        self.assertLess(eiv_error, nominal_error * 0.1)
        self.assertEqual(
            eiv_fit["errors_in_variables"]["measurement_ids"],
            specification["measurement_ids"],
        )
        self.assertGreater(
            np.linalg.norm(eiv_fit["errors_in_variables"]["position_adjustments_m"]),
            0.0,
        )
        self.assertEqual(
            eiv_fit["calibration_fit_metrics"]["uncertainty_diagnostics"]["status"],
            "NOT_COMPUTED",
        )
        self.assertAlmostEqual(
            eiv_fit["errors_in_variables"]["objective"],
            eiv_fit["errors_in_variables"]["reduced_chi_square"]
            * eiv_fit["errors_in_variables"]["degrees_of_freedom"],
        )

    def test_eiv_calibration_rejects_data_or_sigma_marginal_mismatch(self):
        covariance_path, specification, _ = self._eiv_covariance_path(self.data_path)
        specification["covariance"][0][0] *= 2.0
        covariance_path.write_text(json.dumps(specification), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "position covariance diagonal must match"):
            calibrate(
                self.data_path, self.config_path, "A",
                eiv_covariance_path=covariance_path,
            )

    def test_eiv_calibration_binds_covariance_to_exact_data_and_order(self):
        cases = (
            ("source_data_sha256", "0" * 64, "does not match the CSV"),
            ("measurement_ids", ["reordered"], "exactly match calibration row order"),
            ("row_component_order", ["bx_T"], "row_component_order"),
            ("observed_positions_m", None, "do not match calibration CSV"),
            ("observed_B_T", None, "does not match calibration CSV"),
        )
        for index, (key, value, message) in enumerate(cases):
            with self.subTest(key=key):
                covariance_path, specification, _ = self._eiv_covariance_path(
                    self.data_path, f"eiv-binding-{index}.json",
                )
                if key in {"observed_positions_m", "observed_B_T"}:
                    specification[key][0][0] += 1e-8
                else:
                    specification[key] = value
                covariance_path.write_text(json.dumps(specification), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    calibrate(
                        self.data_path, self.config_path, "A",
                        eiv_covariance_path=covariance_path,
                    )

    def test_prism_eiv_calibration_uses_latent_position_fit(self):
        from mithalbach.data import load_measurements, select
        from mithalbach.prism_analytic import field as prism_field

        prism_data = self.root / "prism-eiv.csv"
        with self.data_path.open("r", newline="", encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        prism_magnetization = np.array([1.5e5, -0.7e5, 6.8e5])
        for row in rows:
            if row["magnet_id"] != "A":
                continue
            point = np.array([[float(row["x_m"]), float(row["y_m"]), float(row["z_m"])]])
            value = prism_field(
                point, np.zeros(3), np.array([0.01, 0.01, 0.01]),
                prism_magnetization,
            )[0]
            row["bx_T"], row["by_T"], row["bz_T"] = map(str, value)
        with prism_data.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        covariance_path, _, _ = self._eiv_covariance_path(
            prism_data, "prism-eiv-covariance.json",
        )

        fitted = calibrate(
            prism_data, self.config_path, "A", "uniform_prism_exterior",
            eiv_covariance_path=covariance_path,
        )
        np.testing.assert_allclose(
            fitted["magnetization_Am"], prism_magnetization,
            rtol=1e-9, atol=1e-4,
        )
        self.assertEqual(
            fitted["errors_in_variables"]["method"],
            "latent_position_generalized_least_squares",
        )

    def test_joint_uncertainty_evaluation_preserves_correlated_covariance(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, joint_spec = self._joint_spec_path(fitted)

        result = evaluate(
            self.data_path, self.params_path, "A", "validation",
            joint_uncertainty_path=spec_path,
        )
        uncertainty = result["prediction_uncertainty"]
        self.assertEqual(
            uncertainty["evidence_status"],
            "JOINT_CORRELATED_LINEARIZED_UNCERTAINTY",
        )
        self.assertEqual(uncertainty["scope"], "frozen_model_parameters_and_held_out_positions")
        self.assertEqual(uncertainty["provenance"], joint_spec["provenance"])
        self.assertIn("fitted_parameters", uncertainty["source_ids"])
        self.assertIn("observation_positions", uncertainty["source_ids"])
        self.assertEqual(len(uncertainty["full_output_covariance_T2"]), 30)
        self.assertEqual(len(uncertainty["full_output_covariance_T2"][0]), 30)
        self.assertEqual(len(uncertainty["joint_spec_sha256"]), 64)

        independent_spec = json.loads(json.dumps(joint_spec))
        independent_spec["covariance"][0][3] = 0.0
        independent_spec["covariance"][3][0] = 0.0
        independent_path = self.root / "independent-uncertainty.json"
        independent_path.write_text(json.dumps(independent_spec), encoding="utf-8")
        independent_result = evaluate(
            self.data_path, self.params_path, "A", "validation",
            joint_uncertainty_path=independent_path,
        )
        self.assertFalse(np.allclose(
            uncertainty["field_covariance_T2"][0],
            independent_result["prediction_uncertainty"]["field_covariance_T2"][0],
            rtol=1e-10, atol=0.0,
        ))
        monte_carlo = evaluate(
            self.data_path, self.params_path, "A", "validation",
            uncertainty_method="monte_carlo", uncertainty_samples=40,
            uncertainty_seed=17, joint_uncertainty_path=spec_path,
        )["prediction_uncertainty"]
        self.assertEqual(
            monte_carlo["evidence_status"],
            "JOINT_CORRELATED_MONTE_CARLO_UNCERTAINTY",
        )
        self.assertEqual(monte_carlo["valid_samples"], 40)
        self.assertEqual(monte_carlo["seed"], 17)

    def test_joint_uncertainty_rejects_changed_fitted_parameter_marginal(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, joint_spec = self._joint_spec_path(fitted)
        joint_spec["covariance"][0][0] *= 1.1
        spec_path.write_text(json.dumps(joint_spec), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "must match the frozen parameter artifact"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                joint_uncertainty_path=spec_path,
            )

    def test_joint_uncertainty_rejects_changed_position_marginal(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, joint_spec = self._joint_spec_path(fitted)
        joint_spec["covariance"][3][3] *= 2.0
        spec_path.write_text(json.dumps(joint_spec), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "must match the selected measurement uncertainties"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                joint_uncertainty_path=spec_path,
            )

    def test_joint_monte_carlo_enforces_sample_limit(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, _ = self._joint_spec_path(fitted)

        with self.assertRaisesRegex(ValueError, "limited to 10000 samples"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                uncertainty_method="monte_carlo", uncertainty_samples=10_001,
                joint_uncertainty_path=spec_path,
            )

    def test_joint_uncertainty_rejects_changed_held_out_measurement_binding(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, joint_spec = self._joint_spec_path(fitted)
        joint_spec["variables"][3]["value"] += 1e-12
        spec_path.write_text(json.dumps(joint_spec), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "does not exactly match the frozen evaluation input"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                joint_uncertainty_path=spec_path,
            )

    def test_joint_uncertainty_rejects_duplicate_json_keys(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path, _ = self._joint_spec_path(fitted)
        content = spec_path.read_text(encoding="utf-8")
        content = content.replace(
            '{"schema_version": 1,',
            '{"schema_version": 1, "schema_version": 1,',
            1,
        )
        spec_path.write_text(content, encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                joint_uncertainty_path=spec_path,
            )

    def test_joint_uncertainty_rejects_oversized_specification(self):
        fitted = calibrate(self.data_path, self.config_path, "A")
        write_json(fitted, self.params_path)
        spec_path = self.root / "oversized-joint-uncertainty.json"
        spec_path.write_bytes(b" " * (4 * 1024 * 1024 + 1))

        with self.assertRaisesRegex(ValueError, "exceeds the 4 MiB input limit"):
            evaluate(
                self.data_path, self.params_path, "A", "validation",
                joint_uncertainty_path=spec_path,
            )

    def test_joint_uncertainty_evaluation_supports_prism_parameters(self):
        fitted = calibrate(
            self.data_path, self.config_path, "A", "uniform_prism_exterior"
        )
        write_json(fitted, self.params_path)
        spec_path, joint_spec = self._joint_spec_path(fitted)

        result = evaluate(
            self.data_path, self.params_path, "A", "validation",
            joint_uncertainty_path=spec_path,
        )
        self.assertEqual(
            result["prediction_uncertainty"]["evidence_status"],
            "JOINT_CORRELATED_LINEARIZED_UNCERTAINTY",
        )
        self.assertEqual(joint_spec["variables"][0]["unit"], "A/m")
        self.assertEqual(joint_spec["variables"][0]["id"], "parameter:magnetization_x")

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
