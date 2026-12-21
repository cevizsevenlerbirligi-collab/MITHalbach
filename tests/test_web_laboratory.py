from __future__ import annotations

import copy
from email.message import Message
from io import BytesIO
import math
import unittest

import numpy as np

from mithalbach.multimagnet import field
from mithalbach.web_laboratory import (
    MAX_FIELD_AXIS_POINTS,
    MAX_REQUEST_BYTES,
    MAX_RESPONSE_BYTES,
    RequestBodyError,
    calculate_field,
    encode_json_response,
    evaluate_halbach,
    read_json_request,
    validate_field_request,
    validate_halbach_request,
)


def field_request() -> dict:
    return {
        "schema_version": "1",
        "magnets": [
            {
                "magnet_id": "M1",
                "center_m": [0.0, 0.0, 0.0],
                "dimensions_m": [0.01, 0.012, 0.008],
                "geometry_angle_rad": 0.0,
                "magnetization_magnitude_Am": 8e5,
                "magnetization_angle_rad": 0.0,
            },
        ],
        "grid": {
            "x_min_m": -0.015,
            "x_max_m": 0.015,
            "y_min_m": -0.015,
            "y_max_m": 0.015,
            "z_m": 0.02,
            "n_x": 5,
            "n_y": 5,
        },
    }


def halbach_request(count: int = 4) -> dict:
    return {
        "schema_version": "1",
        "ring": {
            "ring_id": "RING",
            "count": count,
            "radius_m": 0.04,
            "z_center_m": 0.0,
            "dimensions_m": [0.01, 0.01, 0.01],
            "magnetization_magnitude_Am": 8e5,
            "rotor_phase_rad": 0.0,
            "magnetization_angles_rad": [
                2.0 * math.pi * index / count for index in range(count)
            ],
        },
        "objective_weights": {
            "focus": 1.0,
            "homogeneity": 0.2,
            "direction": 0.1,
        },
        "optimization": {"max_sweeps": 1},
    }


class PublicFieldContractTests(unittest.TestCase):
    def test_json_body_parser_enforces_framing_and_size_limits(self):
        headers = Message()
        headers["Content-Length"] = "2"
        self.assertEqual(read_json_request(BytesIO(b"{}"), headers), {})

        chunked = Message()
        chunked["Transfer-Encoding"] = "chunked"
        with self.assertRaises(RequestBodyError) as caught:
            read_json_request(BytesIO(b"0\r\n\r\n"), chunked)
        self.assertEqual(caught.exception.status, 400)

        oversized = Message()
        oversized["Content-Length"] = str(MAX_REQUEST_BYTES + 1)
        with self.assertRaises(RequestBodyError) as caught:
            read_json_request(BytesIO(b""), oversized)
        self.assertEqual(caught.exception.status, 413)

        with self.assertRaisesRegex(ValueError, "response size limit"):
            encode_json_response({"large": "x" * MAX_RESPONSE_BYTES})

    def test_field_samples_match_the_canonical_engine(self):
        request = field_request()
        result = calculate_field(request)
        grid = result["grid"]
        points = np.array([
            [x, y, grid["z_m"]]
            for y in grid["y_m"]
            for x in grid["x_m"]
        ])
        magnet = request["magnets"][0]
        angle = magnet["magnetization_angle_rad"]
        expected = field(points, [{
            "magnet_id": magnet["magnet_id"],
            "center_m": magnet["center_m"],
            "dimensions_m": magnet["dimensions_m"],
            "rotation_global_from_local": [
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
            ],
            "magnetization_global_Am": [
                magnet["magnetization_magnitude_Am"] * math.cos(angle),
                magnet["magnetization_magnitude_Am"] * math.sin(angle),
                0.0,
            ],
        }]).reshape(5, 5, 3)
        np.testing.assert_allclose(grid["field_B_T"], expected, rtol=0, atol=0)
        self.assertEqual(result["units"]["magnetic_flux_density"], "T")
        self.assertEqual(result["evidence_status"], "ANALYTIC_MODEL_OUTPUT_NOT_EXPERIMENTALLY_VALIDATED")
        self.assertEqual(len(result["input_sha256"]), 64)

    def test_rejects_ambiguous_magnet_and_grid_inputs(self):
        cases = []
        extra_field = field_request()
        extra_field["filesystem_path"] = "not-allowed"
        cases.append(extra_field)
        duplicate_id = field_request()
        duplicate_id["magnets"].append(copy.deepcopy(duplicate_id["magnets"][0]))
        cases.append(duplicate_id)
        oversized_grid = field_request()
        oversized_grid["grid"]["n_x"] = MAX_FIELD_AXIS_POINTS + 1
        cases.append(oversized_grid)
        bool_value = field_request()
        bool_value["grid"]["n_x"] = True
        cases.append(bool_value)
        for payload in cases:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_field_request(payload)

    def test_sampling_plane_cannot_intersect_magnet_surface_or_volume(self):
        request = field_request()
        request["grid"]["z_m"] = 0.0
        with self.assertRaisesRegex(ValueError, "intersects a magnet"):
            calculate_field(request)

    def test_rotated_prism_uses_the_canonical_local_geometry_frame(self):
        request = field_request()
        request["magnets"][0]["geometry_angle_rad"] = math.pi / 4
        result = calculate_field(request)
        self.assertEqual(
            result["input"]["magnets"][0]["geometry_angle_rad"], math.pi / 4
        )
        self.assertTrue(np.all(np.isfinite(result["grid"]["field_B_T"])))


class PublicHalbachContractTests(unittest.TestCase):
    def test_baseline_and_bounded_optimizer_use_canonical_halbach_model(self):
        request = halbach_request()
        normalized = validate_halbach_request(request)
        result = evaluate_halbach(request)
        self.assertEqual(result["baseline"]["magnetization_angles_rad"], normalized["ring"]["magnetization_angles_rad"])
        self.assertEqual(result["reproducibility"]["target_resolution"], [2, 8, 2])
        self.assertLessEqual(result["reproducibility"]["evaluations"], 1 + 2 * 4)
        self.assertEqual(
            set(result["comparison"]),
            {
                "integrated_focus_ratio_eta",
                "target_relative_magnitude_inhomogeneity_Hrel",
                "target_mean_direction_deviation_deg",
            },
        )
        self.assertIn("global-optimum", result["optimized"]["warning"])
        for name, row in result["comparison"].items():
            self.assertEqual(row["baseline"], result["baseline"]["metrics"][name])
            self.assertEqual(row["optimized"], result["optimized"]["metrics"][name])
        self.assertEqual(
            result["evidence_status"],
            "SIMULATED_HALBACH_LOCAL_SEARCH_NOT_EXPERIMENTALLY_VALIDATED",
        )

    def test_optimization_cost_and_schema_are_bounded(self):
        request = halbach_request(count=7)
        with self.assertRaisesRegex(ValueError, "ring.count"):
            validate_halbach_request(request)
        request = halbach_request()
        request["optimization"]["max_sweeps"] = 2
        with self.assertRaisesRegex(ValueError, "max_sweeps"):
            validate_halbach_request(request)
        request = halbach_request()
        request["objective_weights"] = {"focus": 0.0, "homogeneity": 0.0, "direction": 0.0}
        with self.assertRaisesRegex(ValueError, "At least one objective weight"):
            validate_halbach_request(request)


if __name__ == "__main__":
    unittest.main()
