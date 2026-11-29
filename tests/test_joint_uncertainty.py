import copy
import unittest

import numpy as np

from mithalbach.joint_uncertainty import (
    propagate_joint,
    propagate_joint_monte_carlo,
    validate_joint_spec,
)


def make_spec():
    return {
        "schema_version": 1,
        "variables": [
            {"id": "x", "role": "probe_x", "value": 1.0, "unit": "m",
             "frame": "global", "characteristic_scale": 1.0, "source_id": "probe"},
            {"id": "y", "role": "probe_y", "value": 2.0, "unit": "m",
             "frame": "global", "characteristic_scale": 1.0, "source_id": "probe"},
        ],
        "sources": [
            {"id": "probe", "kind": "probe_position", "evidence_status": "synthetic",
             "record_ref": "unit-test-fixture"},
        ],
        "covariance": [[0.04, 0.03], [0.03, 0.09]],
        "provenance": {"record_id": "unit-test", "code_revision": "test"},
    }


class JointUncertaintyTests(unittest.TestCase):
    def test_validates_ordered_full_covariance_and_provenance(self):
        result = validate_joint_spec(make_spec())
        self.assertEqual(result["variable_ids"], ["x", "y"])
        self.assertAlmostEqual(result["covariance"][0, 1], 0.03)

    def test_rejects_non_positive_semidefinite_joint_covariance(self):
        spec = make_spec()
        spec["covariance"] = [[1.0, 2.0], [2.0, 1.0]]
        with self.assertRaisesRegex(ValueError, "positive semidefinite"):
            validate_joint_spec(spec)

    def test_rejects_asymmetry_hidden_by_unrelated_large_variance(self):
        spec = make_spec()
        spec["covariance"] = [[1.0e12, 0.1], [0.2, 1.0]]
        with self.assertRaisesRegex(ValueError, "symmetric"):
            validate_joint_spec(spec)

    def test_rejects_negative_variance_hidden_by_unrelated_large_variance(self):
        spec = make_spec()
        spec["covariance"] = [[1.0e12, 0.0], [0.0, -0.25]]
        with self.assertRaisesRegex(ValueError, "diagonal cannot be negative"):
            validate_joint_spec(spec)

    def test_rejects_zero_variance_cross_covariance_at_mixed_scales(self):
        spec = make_spec()
        spec["covariance"] = [[1.0e12, 1.0e-4], [1.0e-4, 0.0]]
        with self.assertRaisesRegex(ValueError, "zero-variance"):
            validate_joint_spec(spec)

    def test_rejects_unknown_source_and_duplicate_variable(self):
        spec = make_spec()
        spec["variables"][0]["source_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown source"):
            validate_joint_spec(spec)
        spec = make_spec()
        spec["variables"][1]["id"] = "x"
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_joint_spec(spec)

    def test_rejects_non_numeric_variable_and_covariance_as_value_errors(self):
        spec = make_spec()
        spec["variables"][0]["value"] = None
        with self.assertRaisesRegex(ValueError, "must be numeric"):
            validate_joint_spec(spec)
        spec = make_spec()
        spec["covariance"] = [["invalid", 0.0], [0.0, 1.0]]
        with self.assertRaisesRegex(ValueError, "numeric matrix"):
            validate_joint_spec(spec)

    def test_linearized_propagation_preserves_cross_covariance(self):
        spec = make_spec()
        predictor = lambda state: np.array([[state[0] + state[1], state[0] - state[1], 2 * state[0]]])
        result = propagate_joint(predictor, spec)
        expected = np.array([
            [0.04 + 0.09 + 2 * 0.03, 0.04 - 0.09, 2 * (0.04 + 0.03)],
            [0.04 - 0.09, 0.04 + 0.09 - 2 * 0.03, 2 * (0.04 - 0.03)],
            [2 * (0.04 + 0.03), 2 * (0.04 - 0.03), 4 * 0.04],
        ])
        np.testing.assert_allclose(result["field_covariance_T2"][0], expected, rtol=1e-8, atol=1e-10)
        self.assertEqual(result["evidence_status"], "JOINT_CORRELATED_LINEARIZED_UNCERTAINTY")

    def test_nonlinear_jacobian_propagation_matches_independent_reference(self):
        spec = make_spec()

        def predictor(state):
            x, y = state
            return np.array([
                [x * x, x * y, y * y],
                [x + 2.0 * y, x * x - y, 3.0 * x * y],
            ])

        jacobian = np.array([
            [2.0, 0.0],
            [2.0, 1.0],
            [0.0, 4.0],
            [1.0, 2.0],
            [2.0, -1.0],
            [6.0, 3.0],
        ])
        input_covariance = np.asarray(spec["covariance"])
        expected_full = jacobian @ input_covariance @ jacobian.T
        result = propagate_joint(predictor, spec)
        np.testing.assert_allclose(
            result["full_output_covariance_T2"], expected_full,
            rtol=2e-8, atol=2e-9,
        )
        self.assertNotEqual(
            result["full_output_covariance_T2"][0][3], 0.0,
        )

    def test_monte_carlo_is_seed_reproducible_and_keeps_cross_point_covariance(self):
        spec = make_spec()
        predictor = lambda state: np.array([
            [state[0] + state[1], state[0] - state[1], 2 * state[0]],
            [2 * state[0] + state[1], state[0], state[1]],
        ])
        a = propagate_joint_monte_carlo(predictor, spec, sample_count=5000, seed=7)
        b = propagate_joint_monte_carlo(predictor, spec, sample_count=5000, seed=7)
        self.assertEqual(a["field_mean_T"], b["field_mean_T"])
        self.assertEqual(a["valid_samples"], 5000)
        self.assertEqual(len(a["full_output_covariance_T2"]), 6)
        self.assertEqual(a["evidence_status"], "JOINT_CORRELATED_MONTE_CARLO_UNCERTAINTY")

    def test_requires_valid_sample_fraction(self):
        with self.assertRaises(ValueError):
            propagate_joint_monte_carlo(lambda state: np.ones((1, 3)), make_spec(),
                                        sample_count=10, minimum_valid_fraction=0.0)


if __name__ == "__main__":
    unittest.main()
