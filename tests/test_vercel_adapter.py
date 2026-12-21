from __future__ import annotations

import http.client
from io import BytesIO
import json
import threading
import unittest
from http.server import HTTPServer

from api.health import handler as HealthHandler
from api.v1.preview import (
    MAX_RESPONSE_BYTES,
    PREVIEW_PATH,
    build_preview_payload,
    encode_preview_payload,
    handler as PreviewHandler,
)
from mithalbach.local_platform import execute_platform_job
from mithalbach.vercel_http import rejected_request_body_status


class VercelAdapterTests(unittest.TestCase):
    def test_preview_uses_the_local_engine_and_declares_evidence_boundary(self):
        payload = build_preview_payload()
        local_result = execute_platform_job({"action": "evaluate"})

        self.assertEqual(payload["result"], local_result)
        self.assertEqual(payload["schema_version"], "1")
        self.assertEqual(payload["reproducibility"]["solver"], "analytic")
        self.assertEqual(
            payload["evidence_status"],
            "ILLUSTRATIVE_MODEL_OUTPUT_NOT_EXPERIMENTAL_VALIDATION",
        )
        self.assertLessEqual(len(encode_preview_payload(payload)), MAX_RESPONSE_BYTES)

    def test_preview_serialization_rejects_nonfinite_values_and_large_payloads(self):
        with self.assertRaises(ValueError):
            encode_preview_payload({"invalid": float("nan")})
        with self.assertRaisesRegex(ValueError, "size limit"):
            encode_preview_payload({"large": "x" * MAX_RESPONSE_BYTES})

    def test_request_body_guard_rejects_oversize_and_ambiguous_headers(self):
        self.assertEqual(
            rejected_request_body_status(
                BytesIO(), {"Content-Length": "4500001"}
            ),
            413,
        )
        self.assertEqual(
            rejected_request_body_status(
                BytesIO(),
                {"Content-Length": "1", "Transfer-Encoding": "chunked"},
            ),
            400,
        )

    def test_http_handlers_allow_only_fixed_get_routes(self):
        server = HTTPServer(("127.0.0.1", 0), PreviewHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", PREVIEW_PATH)
            response = connection.getresponse()
            payload = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(payload["result"], execute_platform_job({"action": "evaluate"}))
            self.assertIn("s-maxage=300", response.getheader("Cache-Control"))

            connection.request("POST", PREVIEW_PATH, body=b"{}")
            self.assertEqual(connection.getresponse().status, 405)

            connection.request("GET", PREVIEW_PATH, body=b"x")
            self.assertEqual(connection.getresponse().status, 413)

            connection.request(
                "GET", PREVIEW_PATH, body=[b"x"], encode_chunked=True
            )
            self.assertEqual(connection.getresponse().status, 413)

            connection.request("GET", PREVIEW_PATH + "?path=anything")
            self.assertEqual(connection.getresponse().status, 404)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_health_is_liveness_only_and_rejects_other_routes(self):
        server = HTTPServer(("127.0.0.1", 0), HealthHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request("GET", "/api/health")
            response = connection.getresponse()
            payload = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(payload["scientific_engine"], "not_executed")

            connection.request("GET", "/api/unknown")
            self.assertEqual(connection.getresponse().status, 404)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
