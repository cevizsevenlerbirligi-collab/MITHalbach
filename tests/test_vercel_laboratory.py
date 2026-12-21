from __future__ import annotations

import http.client
from http.server import HTTPServer
import json
import threading
import unittest

from api.v1.field import handler as FieldHandler
from api.v1.halbach import handler as HalbachHandler
from mithalbach.web_laboratory import FIELD_PATH, HALBACH_PATH, MAX_REQUEST_BYTES
try:
    from tests.test_web_laboratory import field_request, halbach_request
except ModuleNotFoundError:
    from test_web_laboratory import field_request, halbach_request


class VercelLaboratoryHTTPTests(unittest.TestCase):
    def request(self, handler, method, path, body=None, headers=None):
        server = HTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        connection = http.client.HTTPConnection(*server.server_address, timeout=10)
        request_headers = dict(headers or {})
        raw_body = body
        if isinstance(body, dict):
            raw_body = json.dumps(body, separators=(",", ":")).encode("utf-8")
        if raw_body is not None:
            request_headers.setdefault("Content-Type", "application/json")
            request_headers.setdefault("Content-Length", str(len(raw_body)))
        try:
            connection.request(method, path, body=raw_body, headers=request_headers)
            response = connection.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_field_endpoint_calculates_and_rejects_invalid_requests(self):
        status, body, headers = self.request(
            FieldHandler, "POST", FIELD_PATH, field_request()
        )
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["model_id"], "uniformly_magnetized_rectangular_prism_exterior")
        self.assertEqual(headers["Cache-Control"], "no-store")

        status, body, _ = self.request(FieldHandler, "POST", FIELD_PATH, b'{"schema_version":"1","schema_version":"2"}')
        self.assertEqual(status, 400)
        self.assertIn("Duplicate JSON key", json.loads(body)["error"])

        status, _, _ = self.request(
            FieldHandler,
            "POST",
            FIELD_PATH,
            b'{"schema_version":"1","magnets":[],"grid":{},"number":NaN}',
        )
        self.assertEqual(status, 400)

        status, _, _ = self.request(
            FieldHandler,
            "POST",
            FIELD_PATH,
            b"x" * (MAX_REQUEST_BYTES + 1),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 413)

        status, _, headers = self.request(FieldHandler, "GET", FIELD_PATH)
        self.assertEqual(status, 405)
        self.assertEqual(headers["Allow"], "POST")

        status, _, headers = self.request(FieldHandler, "OPTIONS", FIELD_PATH)
        self.assertEqual(status, 405)
        self.assertEqual(headers["Allow"], "POST")

    def test_halbach_endpoint_returns_bounded_optimizer_and_validation_errors(self):
        status, body, _ = self.request(
            HalbachHandler, "POST", HALBACH_PATH, halbach_request()
        )
        payload = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(payload["model_id"], "finite_prism_halbach_region_metrics")
        self.assertEqual(
            payload["comparison"]["integrated_focus_ratio_eta"]["baseline"],
            payload["baseline"]["metrics"]["integrated_focus_ratio_eta"],
        )

        invalid = halbach_request()
        invalid["optimization"]["max_sweeps"] = 999
        status, body, _ = self.request(HalbachHandler, "POST", HALBACH_PATH, invalid)
        self.assertEqual(status, 400)
        self.assertIn("max_sweeps", json.loads(body)["error"])


if __name__ == "__main__":
    unittest.main()
