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

from mithalbach.local_platform import (
    LocalPlatformHTTPServer,
    _load_fixed_json,
    _prune_result_artifacts,
    _write_result_atomically,
    serve_local,
    validate_job_payload,
)


class LocalPlatformPayloadTests(unittest.TestCase):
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
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_job_payload(payload)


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

    def test_health_is_loopback_host_checked_and_get_needs_no_origin(self):
        response = self.request("/api/health")
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.read())["status"], "ok")
        self.assertEqual(response.headers.get("Cache-Control"), "no-store")
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")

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

    def test_post_rejects_duplicate_json_keys_and_non_finite_constants(self):
        for raw in (
            b'{"action":"preflight","action":"evaluate"}',
            b'{"action":"preflight","n_r":NaN}',
            b'{"action":"preflight","n_r":Infinity}',
        ):
            with self.subTest(raw=raw), self.assertRaises(HTTPError) as caught:
                self.request("/api/jobs", method="POST", body=raw, origin=self.origin)
            self.assertEqual(caught.exception.code, 400)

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
        with self.assertRaises(HTTPError) as cross_origin:
            self.request("/api/jobs", method="POST", body={"action": "preflight"}, origin="http://attacker.example")
        self.assertEqual(cross_origin.exception.code, 403)

    def test_rejects_oversized_request_body(self):
        with self.assertRaises(HTTPError) as caught:
            self.request("/api/jobs", method="POST", body={"action": "preflight", "padding": "x" * 9000}, origin=self.origin)
        self.assertEqual(caught.exception.code, 413)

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
