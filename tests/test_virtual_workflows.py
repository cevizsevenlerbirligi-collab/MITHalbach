import json
import tempfile
import unittest
from pathlib import Path

from mithalbach.workflow import (
    evaluate_array_config, evaluate_halbach_config, optimize_halbach_config,
)


class VirtualWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.points_path = self.root / "points.csv"
        self.points_path.write_text(
            "x_m,y_m,z_m\n0.0,0.0,0.02\n0.0,0.015,0.02\n",
            encoding="utf-8",
        )
        self.regions_path = self.root / "regions.json"
        self.regions_path.write_text(json.dumps({
            "target_region": {
                "r_min_m": 0.0, "r_max_m": 0.02,
                "z_min_m": -0.004, "z_max_m": 0.004,
            },
            "leakage_region": {
                "r_min_m": 0.06, "r_max_m": 0.08,
                "z_min_m": -0.004, "z_max_m": 0.004,
            },
        }), encoding="utf-8")
        self.ring = {
            "ring_id": "R", "count": 4, "radius_m": 0.04,
            "z_center_m": 0.0, "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_magnitude_Am": 8e5,
            "pattern": "ideal_dipole_halbach", "rotor_phase_rad": 0.0, "magnetization_pattern_phase_rad": 0.0,
        }

    def tearDown(self):
        self.temp.cleanup()

    def _write_json(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path


    def test_repository_example_array_and_halbach_configs_load(self):
        repository = Path(__file__).resolve().parents[1]
        array_result = evaluate_array_config(
            repository / "config" / "arrays.example.json",
            repository / "data" / "templates" / "points_template.csv",
        )
        self.assertEqual(array_result["magnet_ids"], ["M1", "M2"])
        halbach_result = evaluate_halbach_config(
            repository / "config" / "halbach.example.json",
            repository / "config" / "regions.example.json",
            target_resolution=(2, 8, 2), leakage_resolution=(2, 8, 2),
        )
        self.assertEqual(len(halbach_result["magnet_ids"]), 16)
        self.assertEqual(halbach_result["configuration_evidence_status"], "PLANNED_PLACEHOLDER")

    def test_array_field_workflow(self):
        config = self._write_json("array.json", {
            "magnets": [
                {
                    "magnet_id": "A", "center_m": [-0.012, 0, 0],
                    "dimensions_m": [0.01, 0.01, 0.01],
                    "magnetization_global_Am": [0, 0, 8e5],
                },
                {
                    "magnet_id": "B", "center_m": [0.012, 0, 0],
                    "dimensions_m": [0.01, 0.01, 0.01],
                    "magnetization_global_Am": [0, 0, -8e5],
                },
            ]
        })
        result = evaluate_array_config(config, self.points_path)
        self.assertEqual(result["evidence_status"], "SIMULATED_MULTI_MAGNET_FIELD")
        self.assertEqual(len(result["total_B_T"]), 2)
        self.assertEqual(set(result["contributions_B_T"]), {"A", "B"})

    def test_halbach_evaluation_workflow(self):
        config = self._write_json("halbach.json", {"schema_version": 2, "rings": [self.ring]})
        result = evaluate_halbach_config(
            config, self.regions_path, target_resolution=(2, 8, 2),
            leakage_resolution=(2, 8, 2), gradient_step_m=1e-4,
        )
        self.assertEqual(result["evidence_status"], "SIMULATED_HALBACH_METRICS")
        self.assertEqual(result["design_preflight"]["evidence_status"], "VIRTUAL_DESIGN_PREFLIGHT_PASSED")
        self.assertIsNotNone(result["target_gradient_metrics"])
        self.assertEqual(
            len(result["target_gradient_samples"]),
            result["target_region"]["n_points"],
        )



    def test_halbach_differential_evolution_workflow(self):
        config = self._write_json("de-optimization.json", {
            "schema_version": 2,
            "rings": [self.ring],
            "objective_weights": {"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            "verification": {"resolution_ladder": [[2, 8, 2], [3, 12, 3]], "relative_tolerance": 0.05},
            "optimizer": {
                "method": "differential_evolution", "population_size": 8,
                "generations": 1, "seed": 13,
                "target_resolution": [2, 8, 2],
                "leakage_resolution": [2, 8, 2],
            },
        })
        result = optimize_halbach_config(config, self.regions_path)
        self.assertEqual(result["evidence_status"], "SIMULATED_DIFFERENTIAL_EVOLUTION_OPTIMIZATION")
        self.assertEqual(result["design_preflight"]["evidence_status"], "VIRTUAL_DESIGN_PREFLIGHT_PASSED")
        self.assertEqual(result["population_size"], 8)
        self.assertEqual(result["baseline_design_comparison"]["evidence_status"], "SIMULATED_DESIGN_COMPARISON")
        self.assertEqual(result["resolution_verification"]["evidence_status"], "SIMULATED_RESOLUTION_STABILITY_CHECK")
        self.assertEqual(len(result["optimized_angles_by_ring"]["R"]), 4)
        self.assertEqual(result["optimized_magnetization_angles_from_radial_rad_by_ring"], result["optimized_angles_by_ring"])
        self.assertIn("local frame", result["optimized_angle_coordinate_definition"])

    def test_halbach_robust_optimization_workflow(self):
        config = self._write_json("robust-optimization.json", {
            "schema_version": 2,
            "rings": [self.ring],
            "objective_weights": {"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            "optimizer": {
                "robust_objective": True, "minimum_valid_fraction": 0.95,
                "initial_step_rad": 0.1, "minimum_step_rad": 0.1,
                "max_sweeps": 1, "target_resolution": [2, 8, 2],
                "leakage_resolution": [2, 8, 2],
            },
            "robustness": {
                "sample_count": 20, "seed": 17, "angle_sigma_rad": 0.01,
                "target_resolution": [2, 8, 2],
                "leakage_resolution": [2, 8, 2],
            },
        })
        result = optimize_halbach_config(config, self.regions_path)
        self.assertEqual(result["evidence_status"], "SIMULATED_ROBUST_ANGLE_OPTIMIZATION")
        self.assertEqual(result["robustness_analysis"]["requested_samples"], 20)
        self.assertEqual(result["robustness_analysis"]["valid_samples"], 20)
        self.assertEqual(len(result["optimized_angles_by_ring"]["R"]), 4)

    def test_halbach_optimization_workflow_with_robustness(self):
        config = self._write_json("optimization.json", {
            "schema_version": 2,
            "rings": [self.ring],
            "objective_weights": {"focus": 1.0, "homogeneity": 0.2, "direction": 0.1},
            "optimizer": {
                "initial_step_rad": 0.1, "minimum_step_rad": 0.05,
                "max_sweeps": 1, "target_resolution": [2, 8, 2],
                "leakage_resolution": [2, 8, 2],
            },
            "robustness": {
                "sample_count": 2, "seed": 7, "angle_sigma_rad": 0.01,
                "target_resolution": [2, 8, 2],
                "leakage_resolution": [2, 8, 2],
            },
        })
        result = optimize_halbach_config(config, self.regions_path)
        self.assertEqual(result["evidence_status"], "SIMULATED_ANGLE_OPTIMIZATION")
        self.assertEqual(result["robustness_analysis"]["requested_samples"], 2)
        self.assertEqual(len(result["optimized_angles_by_ring"]["R"]), 4)
        self.assertEqual(result["solver"], "analytic")


if __name__ == "__main__":
    unittest.main()
