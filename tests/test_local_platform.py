from __future__ import annotations

import json
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import numpy as np

from mithalbach.canonical_geometry import canonical_geometry_snapshot
from mithalbach.local_platform import (
    LocalPlatformHTTPServer,
    _load_fixed_json,
    _prune_result_artifacts,
    _write_geometry_snapshot,
    _write_result_atomically,
    serve_local,
    validate_field_payload,
    validate_geometry_payload,
    validate_job_payload,
)
from mithalbach.multimagnet import field as multi_magnet_field
from mithalbach.contracts import HALBACH_CONFIGURATION_CONTRACT_V1


class LocalPlatformPayloadTests(unittest.TestCase):
    def test_geometry_snapshot_is_content_addressed_and_round_trips(self):
        snapshot = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": snapshot["magnets"],
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("mithalbach.local_platform.ROOT", root):
                first = _write_geometry_snapshot(payload, root)
                second = _write_geometry_snapshot(payload, root)
            self.assertEqual(first["geometry_sha256"], second["geometry_sha256"])
            self.assertEqual(first["magnets"], second["magnets"])
            stored = root / f"{first['geometry_sha256']}.json"
            self.assertTrue(stored.is_file())

    def test_accepts_bounded_preflight_request(self):
        request = validate_job_payload({"action": "preflight", "n_r": 4, "n_phi": 16, "n_z": 4})
        self.assertEqual(request, {"action": "preflight", "n_r": 4, "n_phi": 16, "n_z": 4})

    def test_defaults_are_small(self):
        request = validate_job_payload({"action": "evaluate"})
        self.assertEqual((request["n_r"], request["n_phi"], request["n_z"]), (2, 8, 2))

    def test_rejects_unknown_fields_and_operations(self):
        with self.assertRaises(ValueError):
            validate_job_payload({"action": "evaluate", "config_path": "../../secret"})
        with self.assertRaises(ValueError):
            validate_job_payload({"action": "shell", "command": "whoami"})
        with self.assertRaises(ValueError):
            validate_job_payload({"action": ["preflight"]})

    def test_fixed_input_loader_rejects_paths_outside_repository(self):
        with TemporaryDirectory() as directory:
            outside = Path(directory) / "external.json"
            outside.write_text('{"rings": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                _load_fixed_json(outside)

    def test_result_writer_rejects_invalid_job_id(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                _write_result_atomically({"status": "ok"}, "../outside", Path(directory))

    def test_result_artifact_retention_prunes_old_generated_files_only(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "platform-jobs"
            root.mkdir()
            for index in range(3):
                (root / (f"{index:032x}.json")).write_text("{}", encoding="utf-8")
            unrelated = root / "keep-me.txt"
            unrelated.write_text("keep", encoding="utf-8")
            with patch("mithalbach.local_platform.ROOT", Path(directory)), patch(
                "mithalbach.local_platform.MAX_RETAINED_ARTIFACTS", 2
            ):
                _prune_result_artifacts(root, reserve_slot=True)
            generated = [item for item in root.iterdir() if item.suffix == ".json"]
            self.assertEqual(len(generated), 1)
            self.assertTrue(unrelated.exists())

    def test_server_startup_prunes_old_generated_artifacts(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            results = root / "results" / "platform-jobs"
            results.mkdir(parents=True)
            for index in range(3):
                (results / (f"{index:032x}.json")).write_text("{}", encoding="utf-8")
            with patch("mithalbach.local_platform.ROOT", root), patch(
                "mithalbach.local_platform.RESULTS_DIR", results
            ), patch("mithalbach.local_platform.MAX_RETAINED_ARTIFACTS", 2):
                server = LocalPlatformHTTPServer(("127.0.0.1", 0))
                server.server_close()
            self.assertEqual(len(list(results.glob("*.json"))), 2)

    def test_result_writer_creates_atomic_json_artifact(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            target = _write_result_atomically({"status": "ok"}, "a" * 32, root)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"status": "ok"})
            self.assertEqual([item.suffix for item in root.iterdir()], [".json"])

    def test_cli_exposes_local_server_command(self):
        from mithalbach.cli import build_parser
        parsed = build_parser().parse_args(["serve-local"])
        self.assertEqual(parsed.command, "serve-local")
        self.assertEqual(parsed.port, 8765)

    def test_server_rejects_non_loopback_bind_and_privileged_ports(self):
        with self.assertRaises(ValueError):
            LocalPlatformHTTPServer(("0.0.0.0", 8765))
        with self.assertRaises(ValueError):
            serve_local(80)

    def test_rejects_bool_float_and_out_of_range_resolution(self):
        for payload in (
            {"action": "evaluate", "n_r": True},
            {"action": "evaluate", "n_phi": 8.0},
            {"action": "evaluate", "n_z": 99},
            {"action": "evaluate", "n_phi": 1},
            {"action": "evaluate", "n_r": 1},
            {"action": "evaluate", "n_z": 1},
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_job_payload(payload)

    def test_field_payload_is_bounded_and_requires_complete_grid(self):
        request = validate_field_payload({
            "x_range_m": [-0.04, 0.04],
            "y_range_m": [-0.04, 0.04],
            "z_range_m": [-0.01, 0.01],
            "nx": 8,
            "ny": 8,
            "nz": 8,
        })
        self.assertEqual(request["nx"], 8)
        with self.assertRaises(ValueError):
            validate_field_payload({
                "x_range_m": [-0.04, 0.04],
                "y_range_m": [-0.04, 0.04],
                "z_range_m": [-0.01, 0.01],
                "nx": 32,
                "ny": 32,
                "nz": 32,
            })

    def test_field_payload_accepts_validated_user_geometry(self):
        reference = canonical_geometry_snapshot()
        payload = {
            "x_range_m": [-0.01, 0.01],
            "y_range_m": [-0.01, 0.01],
            "z_range_m": [-0.01, 0.01],
            "nx": 2,
            "ny": 2,
            "nz": 2,
            "geometry": {
                "schema_version": 1,
                "coordinate_frame": "global_cartesian",
                "units": {"length": "m", "magnetization": "A/m"},
                "magnets": reference["magnets"],
            },
        }
        request = validate_field_payload(payload)
        self.assertEqual(request["geometry"]["magnet_count"], 16)
        self.assertEqual(request["geometry"]["geometry_id"].startswith("user-"), True)

    def test_field_payload_rejects_invalid_user_geometry(self):
        with self.assertRaises(ValueError):
            validate_field_payload({
                "x_range_m": [-0.01, 0.01],
                "y_range_m": [-0.01, 0.01],
                "z_range_m": [-0.01, 0.01],
                "nx": 2,
                "ny": 2,
                "nz": 2,
                "geometry": {"unsupported": True},
            })

    def test_geometry_contract_round_trip_preserves_canonical_field(self):
        snapshot = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": snapshot["magnets"],
        }
        geometry = validate_geometry_payload(payload)

        self.assertEqual(geometry["magnet_count"], 16)
        self.assertEqual(geometry["ring_count"], 2)
        self.assertEqual(
            [item["magnet_id"] for item in geometry["magnets"]],
            [item["magnet_id"] for item in snapshot["magnets"]],
        )
        self.assertEqual(
            geometry["geometry_sha256"],
            validate_geometry_payload(payload)["geometry_sha256"],
        )
        points = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.025]])
        reference_field = multi_magnet_field(
            points, snapshot["magnets"], solver="analytic"
        )
        round_trip_field = multi_magnet_field(
            points, geometry["magnets"], solver="analytic"
        )
        np.testing.assert_array_equal(round_trip_field, reference_field)

    def test_geometry_contract_rejects_duplicate_ids_and_unsupported_fields(self):
        snapshot = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": snapshot["magnets"],
        }
        duplicate = {
            **payload,
            "magnets": [dict(magnet) for magnet in payload["magnets"]],
        }
        duplicate["magnets"][1]["magnet_id"] = duplicate["magnets"][0]["magnet_id"]
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_geometry_payload(duplicate)
        with self.assertRaisesRegex(ValueError, "unsupported fields"):
            validate_geometry_payload({**payload, "geometry_id": "untrusted"})

    def test_geometry_contract_rejects_overlap_and_out_of_bound_values(self):
        snapshot = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": [dict(magnet) for magnet in snapshot["magnets"]],
        }
        payload["magnets"][1]["center_m"] = list(payload["magnets"][0]["center_m"])
        with self.assertRaisesRegex(ValueError, "overlap"):
            validate_geometry_payload(payload)

        payload["magnets"] = [dict(magnet) for magnet in snapshot["magnets"]]
        payload["magnets"][0]["center_m"] = [1.01, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "exceeds"):
            validate_geometry_payload(payload)

        payload["magnets"][0]["center_m"] = [10**400, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            validate_geometry_payload(payload)

    def test_geometry_contract_bounds_magnet_count_and_binds_identity(self):
        magnet_template = {
            "ring_id": "ring-a",
            "dimensions_m": [0.001, 0.001, 0.001],
            "magnetization_global_Am": [0.0, 0.0, 0.0],
            "rotation_global_from_local": [
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
            ],
        }
        magnets = [
            {
                **magnet_template,
                "magnet_id": f"magnet-{index:02d}",
                "center_m": [index * 0.01, 0.0, 0.0],
            }
            for index in range(64)
        ]
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": magnets,
        }
        geometry = validate_geometry_payload(payload)
        self.assertEqual(geometry["magnet_count"], 64)

        changed_payload = {
            **payload,
            "magnets": [dict(magnet) for magnet in magnets],
        }
        changed_payload["magnets"][0]["center_m"] = [0.0001, 0.0, 0.0]
        self.assertNotEqual(
            geometry["geometry_sha256"],
            validate_geometry_payload(changed_payload)["geometry_sha256"],
        )
        with self.assertRaisesRegex(ValueError, "between 1 and 64"):
            validate_geometry_payload({**payload, "magnets": magnets + [magnets[0]]})


class LocalPlatformHTTPTests(unittest.TestCase):
    def setUp(self):
        self.repo_tmp = TemporaryDirectory()
        self.root_patcher = patch(
            "mithalbach.local_platform.ROOT", Path(self.repo_tmp.name)
        )
        self.root_patcher.start()
        self.results_patcher = patch(
            "mithalbach.local_platform.RESULTS_DIR",
            Path(self.repo_tmp.name) / "results" / "platform-jobs",
        )
        self.results_patcher.start()
        self.geometry_snapshots_patcher = patch(
            "mithalbach.local_platform.GEOMETRY_SNAPSHOTS_DIR",
            Path(self.repo_tmp.name) / "results" / "geometry-snapshots",
        )
        self.geometry_snapshots_patcher.start()
        self.server = LocalPlatformHTTPServer(("127.0.0.1", 0))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.origin = self.base

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.results_patcher.stop()
        self.geometry_snapshots_patcher.stop()
        self.root_patcher.stop()
        self.repo_tmp.cleanup()

    def request(self, path, method="GET", body=None, origin=None, host=None):
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
        headers = {"Host": host or f"127.0.0.1:{self.server.server_port}"}
        if data is not None:
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data))
        if origin is not None:
            headers["Origin"] = origin
        req = Request(self.base + path, data=data, headers=headers, method=method)
        return urlopen(req, timeout=3)

    def test_cmg_operating_state_endpoint_returns_ideal_kinematic_trajectory(self):
        project_root = Path(__file__).resolve().parents[1]
        with patch("mithalbach.local_platform.ROOT", project_root):
            response = self.request(
                "/api/v1/cmg/operating-state?duration_s=2"
                "&inner_rotor_speed_rad_s=10.471975511965978"
                "&modulator_speed_rad_s=0"
            )
        payload = json.loads(response.read())
        self.assertEqual(payload["sample_count"], 101)
        self.assertEqual(
            payload["evidence_status"],
            "IDEAL_KINEMATIC_TRAJECTORY_NOT_FIELD_COUPLED_DYNAMIC",
        )
        first, last = payload["samples"][0], payload["samples"][-1]
        self.assertAlmostEqual(first["time_s"], 0.0)
        self.assertAlmostEqual(last["time_s"], 2.0)
        self.assertAlmostEqual(
            last["rotor_speeds_rad_s"]["inner"]
            / last["rotor_speeds_rad_s"]["outer"],
            -2.5,
        )
        self.assertLess(
            max(abs(item["kinematic_phase_residual_rad"]) for item in payload["samples"]),
            1e-12,
        )
        self.assertEqual(len(payload["trajectory_sha256"]), 64)

    def test_cmg_operating_state_endpoint_rejects_missing_duplicate_and_unbounded_duration(self):
        invalid_paths = (
            "/api/v1/cmg/operating-state",
            "/api/v1/cmg/operating-state?duration_s=2&inner_rotor_speed_rad_s=1",
            "/api/v1/cmg/operating-state?duration_s=61&inner_rotor_speed_rad_s=1&modulator_speed_rad_s=0",
            "/api/v1/cmg/operating-state?duration_s=2&duration_s=3&inner_rotor_speed_rad_s=1&modulator_speed_rad_s=0",
        )
        project_root = Path(__file__).resolve().parents[1]
        with patch("mithalbach.local_platform.ROOT", project_root):
            for path in invalid_paths:
                with self.subTest(path=path), self.assertRaises(HTTPError) as caught:
                    self.request(path)
                self.assertEqual(caught.exception.code, 400)
                caught.exception.close()

    def test_cmg_assembly_endpoint_returns_provenance_tagged_derived_geometry(self):
        project_root = Path(__file__).resolve().parents[1]
        with patch("mithalbach.local_platform.ROOT", project_root):
            response = self.request("/api/v1/cmg/assembly?axial_length_m=0.02")
        payload = json.loads(response.read())
        self.assertEqual(payload["api_version"], "v1")
        self.assertEqual(
            payload["evidence_status"],
            "GEOMETRY_DERIVED_FROM_2D_ASSUMED_MAGNETIZATION_SCENARIO",
        )
        self.assertEqual(len(payload["assembly"]["components"]), 24)
        self.assertEqual(
            payload["assembly"]["axial_length"]["provenance"],
            "EXPLICIT_CALLER_ASSUMPTION_NOT_SPECIFIED_BY_2024_SOURCE",
        )
        self.assertEqual(len(payload["benchmark_sha256"]), 64)
        self.assertEqual(len(payload["assembly_sha256"]), 64)

    def test_cmg_assembly_endpoint_requires_explicit_axial_length_and_rejects_bad_query(self):
        project_root = Path(__file__).resolve().parents[1]
        invalid_paths = (
            "/api/v1/cmg/assembly",
            "/api/v1/cmg/assembly?axial_length_m=NaN",
            "/api/v1/cmg/assembly?axial_length_m=0",
            "/api/v1/cmg/assembly?axial_length_m=0.02&unexpected=1",
            "/api/v1/cmg/assembly?axial_length_m=0.02&axial_length_m=0.03",
        )
        with patch("mithalbach.local_platform.ROOT", project_root):
            for path in invalid_paths:
                with self.subTest(path=path), self.assertRaises(HTTPError) as caught:
                    self.request(path)
                self.assertEqual(caught.exception.code, 400)
                caught.exception.close()

    def test_health_is_loopback_host_checked_and_get_needs_no_origin(self):
        response = self.request("/api/health")
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.read())["status"], "ok")
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")

    def test_contract_and_configuration_endpoints_are_versioned(self):
        contracts = self.request("/api/contracts")
        payload = json.loads(contracts.read())
        self.assertEqual(
            payload["contracts"][0]["contract_id"],
            HALBACH_CONFIGURATION_CONTRACT_V1["contract_id"],
        )
        self.assertEqual(payload["contracts"][0]["contract_version"], "1")

        fixed_config = {
            "schema_version": 2,
            "evidence_status": "PLANNED_PLACEHOLDER",
            "rings": [],
        }
        fixed_regions = {
            "target_region": {"r_min_m": 0.0, "r_max_m": 0.02},
            "leakage_region": {"r_min_m": 0.06, "r_max_m": 0.08},
        }
        with patch(
            "mithalbach.local_platform._load_fixed_json",
            side_effect=[fixed_config, fixed_regions],
        ):
            snapshot_response = self.request("/api/configuration")
        snapshot = json.loads(snapshot_response.read())
        self.assertEqual(snapshot["contract"]["result_schema_version"], "1")
        self.assertEqual(snapshot["contract"]["units"]["length"], "m")
        self.assertIn("rotor_phase_rad", snapshot["contract"]["angle_semantics"])

    def test_system_reference_endpoint_exposes_missing_inputs_without_zero_substitution(self):
        response = self.request("/api/system-reference")
        payload = json.loads(response.read())
        components = {item["component_id"]: item for item in payload["components"]}
        for parameter in components["hawt"]["parameters"]:
            self.assertIsNone(parameter["value"])
            self.assertEqual(parameter["status"], "MISSING_INPUT")

    def test_server_close_stops_idle_worker(self):
        self.assertTrue(self.server.worker.is_alive())
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.assertFalse(self.server.worker.is_alive())

    def test_rejects_host_header_rebinding(self):
        with self.assertRaises(HTTPError) as caught:
            self.request("/api/health", host="attacker.example")
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()

    def test_post_rejects_duplicate_json_keys_and_non_finite_constants(self):
        for raw in (
            b'{"action":"preflight","action":"evaluate"}',
            b'{"action":"preflight","n_r":NaN}',
            b'{"action":"preflight","n_r":Infinity}',
        ):
            with self.subTest(raw=raw), self.assertRaises(HTTPError) as caught:
                self.request("/api/jobs", method="POST", body=raw, origin=self.origin)
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()

    def test_post_rejects_resolution_one_before_queueing(self):
        for payload in (
            {"action": "evaluate", "n_r": 1},
            {"action": "evaluate", "n_z": 1},
        ):
            with self.subTest(payload=payload), self.assertRaises(HTTPError) as caught:
                self.request(
                    "/api/jobs", method="POST",
                    body=payload, origin=self.origin,
                )
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()
            self.assertEqual(len(self.server.jobs), 0)

    def test_geometry_endpoint_returns_canonical_16_magnet_snapshot(self):
        response = self.request("/api/geometry")
        payload = json.loads(response.read())
        self.assertEqual(payload["geometry_id"], "mithalbach-reference-2x8")
        self.assertEqual(payload["ring_count"], 2)
        self.assertEqual(payload["magnet_count"], 16)
        ids = [item["magnet_id"] for item in payload["magnets"]]
        self.assertEqual(len(ids), 16)
        self.assertEqual(len(set(ids)), 16)

    def test_versioned_geometry_reference_and_validation_round_trip(self):
        response = self.request("/api/v1/geometry/reference")
        with response:
            reference = json.loads(response.read())
        self.assertEqual(reference["api_version"], "v1")
        self.assertEqual(reference["schema_version"], 1)
        self.assertEqual(reference["coordinate_frame"], "global_cartesian")
        self.assertEqual(reference["geometry_id"], "mithalbach-reference-2x8")

        payload = {
            "schema_version": reference["schema_version"],
            "coordinate_frame": reference["coordinate_frame"],
            "units": reference["units"],
            "magnets": reference["magnets"],
        }
        response = self.request(
            "/api/v1/geometry/validate", method="POST",
            body=payload, origin=self.origin,
        )
        with response:
            validated = json.loads(response.read())
        self.assertEqual(validated["api_version"], "v1")
        self.assertEqual(validated["magnet_count"], 16)
        self.assertEqual(validated["ring_count"], 2)
        self.assertEqual(validated["evidence_status"], "USER_DEFINED_SIMULATION_CONFIGURATION")
        self.assertRegex(validated["geometry_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(
            [item["magnet_id"] for item in validated["magnets"]],
            [item["magnet_id"] for item in reference["magnets"]],
        )

    def test_geometry_snapshot_save_and_load_round_trip(self):
        reference = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": reference["magnets"],
        }
        response = self.request(
            "/api/v1/geometry/snapshots",
            method="POST",
            body=payload,
            origin=self.origin,
        )
        with response:
            saved = json.loads(response.read())
        self.assertEqual(response.status, 201)
        digest = saved["geometry_sha256"]
        loaded = self.request(
            f"/api/v1/geometry/snapshots/{digest}",
        )
        with loaded:
            restored = json.loads(loaded.read())
        self.assertEqual(restored["geometry_sha256"], digest)
        self.assertEqual(restored["magnets"], saved["magnets"])

    def test_geometry_validation_endpoint_rejects_invalid_input(self):
        reference = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": reference["magnets"],
            "arbitrary_path": "must-not-be-accepted",
        }
        with self.assertRaises(HTTPError) as caught:
            self.request(
                "/api/v1/geometry/validate", method="POST",
                body=payload, origin=self.origin,
            )
        self.assertEqual(caught.exception.code, 400)
        error = json.loads(caught.exception.read())
        self.assertEqual(error["error_code"], "INVALID_GEOMETRY")
        caught.exception.close()

    def test_geometry_validation_requires_local_origin_and_enforces_body_limit(self):
        body = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": canonical_geometry_snapshot()["magnets"],
        }
        with self.assertRaises(HTTPError) as origin_error:
            self.request("/api/v1/geometry/validate", method="POST", body=body)
        self.assertEqual(origin_error.exception.code, 403)
        origin_error.exception.close()

        with self.assertRaises(HTTPError) as size_error:
            self.request(
                "/api/v1/geometry/validate", method="POST",
                body=b"x" * 65537, origin=self.origin,
            )
        self.assertEqual(size_error.exception.code, 413)
        size_error.exception.close()

    def test_spatial_field_endpoint_returns_backend_calculated_components(self):
        request = {
            "x_range_m": [-0.02, 0.02],
            "y_range_m": [-0.02, 0.02],
            "z_range_m": [-0.001, 0.001],
            "nx": 3,
            "ny": 3,
            "nz": 2,
        }
        response = self.request(
            "/api/v1/field/samples", method="POST",
            body=request, origin=self.origin,
        )
        with response:
            payload = json.loads(response.read())
        self.assertEqual(payload["api_version"], "v1")
        self.assertEqual(payload["coordinate_frame"], "global_cartesian")
        self.assertEqual(payload["sample_order"], "y-major,x-middle,z-fastest")
        self.assertEqual(payload["evidence_status"], "SIMULATED_SPATIAL_FIELD")
        self.assertEqual(payload["solver"], "analytic")
        self.assertEqual(payload["grid"]["point_count"], 18)
        self.assertEqual(payload["grid"]["max_point_count"], 4096)
        self.assertEqual(payload["grid"]["x_range_m"], request["x_range_m"])
        self.assertEqual(payload["provenance"]["engine"], "mithalbach.multimagnet.field")
        self.assertEqual(payload["provenance"]["solver"], "analytic")
        self.assertRegex(payload["configuration_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(payload["provenance"]["engine_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(payload["provenance"]["calculation_sha256"], r"^[0-9a-f]{64}$")
        self.assertGreaterEqual(payload["provenance"]["elapsed_ms"], 0)
        self.assertTrue(payload["provenance"]["computed_at_utc"].endswith("Z"))
        self.assertEqual(len(payload["samples"]), 18)
        sample = payload["samples"][0]
        self.assertIn("Bx_T", sample)
        self.assertIn("By_T", sample)
        self.assertIn("Bz_T", sample)
        self.assertIn("B_magnitude_T", sample)
        points = np.array([
            [item["x_m"], item["y_m"], item["z_m"]]
            for item in payload["samples"]
        ])
        direct = multi_magnet_field(
            points, canonical_geometry_snapshot()["magnets"], solver="analytic"
        )
        actual = np.array([
            [item["Bx_T"], item["By_T"], item["Bz_T"]]
            for item in payload["samples"]
        ])
        np.testing.assert_array_equal(actual, direct)
        np.testing.assert_array_equal(
            [item["B_magnitude_T"] for item in payload["samples"]],
            np.linalg.norm(direct, axis=1),
        )

        repeated = self.request(
            "/api/v1/field/samples", method="POST",
            body=request, origin=self.origin,
        )
        with repeated:
            repeated_payload = json.loads(repeated.read())
        self.assertEqual(
            payload["provenance"]["calculation_sha256"],
            repeated_payload["provenance"]["calculation_sha256"],
        )
        self.assertEqual(
            payload["configuration_sha256"],
            repeated_payload["configuration_sha256"],
        )
        changed_request = dict(request)
        changed_request["x_range_m"] = [-0.03, 0.03]
        changed = self.request(
            "/api/v1/field/samples", method="POST",
            body=changed_request, origin=self.origin,
        )
        with changed:
            changed_payload = json.loads(changed.read())
        self.assertEqual(
            payload["configuration_sha256"],
            changed_payload["configuration_sha256"],
        )
        self.assertNotEqual(
            payload["provenance"]["calculation_sha256"],
            changed_payload["provenance"]["calculation_sha256"],
        )

    def test_legacy_spatial_field_route_remains_compatible(self):
        response = self.request(
            "/api/field/samples", method="POST",
            body={
                "x_range_m": [-0.01, 0.01],
                "y_range_m": [-0.01, 0.01],
                "z_range_m": [-0.01, 0.01],
                "nx": 2,
                "ny": 2,
                "nz": 2,
            },
            origin=self.origin,
        )
        with response:
            payload = json.loads(response.read())
        self.assertEqual(payload["api_version"], "v1")
        self.assertEqual(payload["grid"]["point_count"], 8)

    def test_canonical_interaction_analysis_http_route(self):
        response = self.request("/api/v1/interaction/analysis")
        with response:
            payload = json.loads(response.read())
        self.assertEqual(payload["api_version"], "v1")
        self.assertEqual(payload["n_magnets"], 16)
        self.assertEqual(payload["n_pair_records"], 240)
        self.assertEqual(len(payload["individual_magnet_records"]), 16)
        self.assertFalse(payload["torque_supported"])
        self.assertFalse(payload["interaction_energy_supported"])
        self.assertFalse(payload["magnetization_response_supported"])

    def test_versioned_interaction_route_accepts_validated_geometry(self):
        canonical = canonical_geometry_snapshot()
        payload = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": canonical["magnets"],
        }
        response = self.request(
            "/api/v1/interaction/analysis",
            method="POST",
            body=payload,
            origin=self.origin,
        )
        with response:
            result = json.loads(response.read())
        self.assertTrue(result["geometry_id"].startswith("user-"))
        self.assertEqual(result["n_pair_records"], 240)

    def test_inverse_design_http_route_returns_bounded_simulation_result(self):
        ring_specs = [
            {
                "ring_id": "LOWER",
                "count": 8,
                "radius_m": 0.04,
                "z_center_m": -0.012,
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "pattern": "custom",
                "rotor_phase_rad": 0.0,
                "magnetization_pattern_phase_rad": 0.0,
            },
            {
                "ring_id": "UPPER",
                "count": 8,
                "radius_m": 0.04,
                "z_center_m": 0.012,
                "dimensions_m": [0.01, 0.01, 0.01],
                "magnetization_magnitude_Am": 8e5,
                "pattern": "custom",
                "rotor_phase_rad": 0.0,
                "magnetization_pattern_phase_rad": 0.0,
            },
        ]
        payload = {
            "ring_specs": ring_specs,
            "points_m": [[0.0, 0.0, 0.0], [0.020, 0.0, 0.0]],
            "target_B_T": [[0.0, 0.0, 0.01], [0.0, 0.0, 0.0]],
            "initial_angles_rad": list(np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)),
            "method": "coordinate_search",
            "seed": 29,
        }
        response = self.request(
            "/api/v1/inverse-design/solve",
            method="POST",
            body=payload,
            origin=self.origin,
        )
        with response:
            result = json.loads(response.read())
        self.assertEqual(response.status, 202)
        self.assertEqual(result["api_version"], "v1")
        job_id = result["job_id"]
        for _ in range(900):
            polled = self.request(
                f"/api/v1/inverse-design/jobs/{job_id}",
            )
            with polled:
                state = json.loads(polled.read())
            if state["status"] in {"completed", "failed"}:
                break
            time.sleep(0.05)
        self.assertEqual(state["status"], "completed")
        solved = state["result"]
        self.assertEqual(solved["evidence_status"], "SIMULATED_TARGET_FIELD_INVERSE_DESIGN")
        self.assertEqual(len(solved["best_angles_rad"]), 16)
        self.assertIn("objective_metrics", solved)
        self.assertRegex(solved["input_sha256"], r"^[0-9a-f]{64}$")

    def test_versioned_field_route_accepts_validated_user_geometry(self):
        canonical = canonical_geometry_snapshot()
        geometry = {
            "schema_version": 1,
            "coordinate_frame": "global_cartesian",
            "units": {"length": "m", "magnetization": "A/m"},
            "magnets": canonical["magnets"],
        }
        request = {
            "x_range_m": [-0.02, 0.02],
            "y_range_m": [-0.02, 0.02],
            "z_range_m": [-0.01, 0.01],
            "nx": 3,
            "ny": 3,
            "nz": 2,
            "geometry": geometry,
        }
        response = self.request(
            "/api/v1/field/samples",
            method="POST",
            body=request,
            origin=self.origin,
        )
        with response:
            payload = json.loads(response.read())
        validated = validate_geometry_payload(geometry)
        self.assertEqual(payload["geometry_id"], validated["geometry_id"])
        self.assertEqual(payload["geometry_sha256"], validated["geometry_sha256"])
        self.assertEqual(
            payload["configuration_evidence_status"],
            "USER_DEFINED_SIMULATION_CONFIGURATION",
        )
        points = np.array([
            [item["x_m"], item["y_m"], item["z_m"]]
            for item in payload["samples"]
        ])
        direct = multi_magnet_field(
            points, validated["magnets"], solver="analytic"
        )
        actual = np.array([
            [item["Bx_T"], item["By_T"], item["Bz_T"]]
            for item in payload["samples"]
        ])
        np.testing.assert_array_equal(actual, direct)

    def test_versioned_spatial_field_route_rejects_grid_over_limit(self):
        with self.assertRaises(HTTPError) as caught:
            self.request(
                "/api/v1/field/samples", method="POST",
                body={
                    "x_range_m": [-0.01, 0.01],
                    "y_range_m": [-0.01, 0.01],
                    "z_range_m": [-0.01, 0.01],
                    "nx": 32,
                    "ny": 32,
                    "nz": 32,
                },
                origin=self.origin,
            )
        self.assertEqual(caught.exception.code, 400)
        caught.exception.close()

    def test_spatial_field_rejects_points_inside_a_magnet(self):
        with self.assertRaises(HTTPError) as caught:
            self.request(
                "/api/v1/field/samples", method="POST",
                body={
                    "x_range_m": [0.035, 0.045],
                    "y_range_m": [-0.005, 0.005],
                    "z_range_m": [-0.017, -0.007],
                    "nx": 3,
                    "ny": 3,
                    "nz": 3,
                },
                origin=self.origin,
            )
        self.assertEqual(caught.exception.code, 400)
        payload = json.loads(caught.exception.read())
        self.assertEqual(payload["error_code"], "INVALID_FIELD_REQUEST")
        self.assertIn("interior points", payload["error"])
        caught.exception.close()

    def test_post_rejects_non_json_content_type(self):
        request = Request(
            self.base + "/api/jobs",
            data=b'{"action":"preflight"}',
            headers={
                "Host": f"127.0.0.1:{self.server.server_port}",
                "Origin": self.origin,
                "Content-Type": "text/plain",
            },
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 415)
        caught.exception.close()

    def test_failed_job_does_not_disclose_exception_details(self):
        with patch(
            "mithalbach.local_platform.execute_platform_job",
            side_effect=RuntimeError("private path C:\\\\secret\\\\data"),
        ):
            response = self.request(
                "/api/jobs", method="POST",
                body={"action": "preflight"}, origin=self.origin,
            )
            accepted = json.loads(response.read())
            job_id = accepted["job_id"]
            for _ in range(30):
                result = self.request(f"/api/jobs/{job_id}")
                payload = json.loads(result.read())
                if payload["status"] == "failed":
                    break
                time.sleep(0.02)
            self.assertEqual(payload["status"], "failed")
            self.assertEqual(payload["error"], "RuntimeError: job failed")
            self.assertNotIn("secret", json.dumps(payload))

    def test_post_requires_same_origin(self):
        with self.assertRaises(HTTPError) as caught:
            self.request("/api/jobs", method="POST", body={"action": "preflight"})
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()
        with self.assertRaises(HTTPError) as cross_origin:
            self.request("/api/jobs", method="POST", body={"action": "preflight"}, origin="http://attacker.example")
        self.assertEqual(cross_origin.exception.code, 403)
        cross_origin.exception.close()

    def test_rejects_oversized_request_body(self):
        with self.assertRaises(HTTPError) as caught:
            self.request("/api/jobs", method="POST", body={"action": "preflight", "padding": "x" * 9000}, origin=self.origin)
        self.assertEqual(caught.exception.code, 413)
        caught.exception.close()

    def test_job_endpoint_returns_job_and_hides_filesystem_paths(self):
        with patch("mithalbach.local_platform.execute_platform_job", return_value={"evidence_status": "TEST"}):
            response = self.request(
                "/api/jobs", method="POST",
                body={"action": "preflight"}, origin=self.origin,
            )
            accepted = json.loads(response.read())
            self.assertEqual(response.status, 202)
            job_id = accepted["job_id"]
            self.assertRegex(job_id, r"^[0-9a-f]{32}$")
            for _ in range(30):
                result = self.request(f"/api/jobs/{job_id}")
                payload = json.loads(result.read())
                if payload["status"] == "completed":
                    break
                time.sleep(0.02)
            self.assertEqual(payload["status"], "completed", payload)
            self.assertEqual(payload["result"]["evidence_status"], "TEST")
            self.assertNotIn("result_path", payload)
            self.assertNotIn("C:\\", json.dumps(payload))


if __name__ == "__main__":
    unittest.main()
