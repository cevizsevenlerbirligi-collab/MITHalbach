"""Bounded, stateless Vercel adapter for the fixed illustrative Halbach case."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
import platform
from typing import Any

import numpy as np

from mithalbach.local_platform import execute_platform_job
from mithalbach.vercel_http import rejected_request_body_status

MAX_RESPONSE_BYTES = 64 * 1024
PREVIEW_PATH = "/api/v1/preview"


def build_preview_payload() -> dict[str, Any]:
    result = execute_platform_job({"action": "evaluate"})
    return {
        "schema_version": "1",
        "api_version": "v1",
        "model_id": "fixed_halbach_analytic_prism",
        "evidence_status": "ILLUSTRATIVE_MODEL_OUTPUT_NOT_EXPERIMENTAL_VALIDATION",
        "configuration_evidence_status": result["configuration_evidence_status"],
        "reproducibility": {
            "solver": result["solver"],
            "quadrature_order": result["quadrature_order"],
            "target_resolution": result["target_resolution"],
            "leakage_resolution": result["leakage_resolution"],
            "config_sha256": result["config_sha256"],
            "regions_sha256": result["regions_sha256"],
            "python_version": platform.python_version(),
            "numpy_version": np.__version__,
        },
        "result": result,
    }


def encode_preview_payload(payload: dict[str, Any]) -> bytes:
    body = json.dumps(
        payload, allow_nan=False, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("Preview response exceeds the configured size limit")
    return body


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = encode_preview_payload(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Cache-Control", "public, s-maxage=300, stale-while-revalidate=3600"
        )
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        body_status = rejected_request_body_status(self.rfile, self.headers)
        if body_status is not None:
            message = (
                "Invalid Content-Length"
                if body_status == 400
                else "Request bodies are not accepted"
            )
            self._send_json(body_status, {"error": message})
            return
        if self.path != PREVIEW_PATH:
            self._send_json(404, {"error": "Not found"})
            return
        try:
            self._send_json(200, build_preview_payload())
        except Exception as exc:
            self.log_error("Preview calculation failed (%s)", type(exc).__name__)
            self._send_json(500, {"error": "Preview calculation unavailable"})

    def do_POST(self) -> None:
        rejected_request_body_status(self.rfile, self.headers)
        self._send_json(405, {"error": "Method not allowed", "allow": "GET"})

    def log_message(self, format: str, *args: object) -> None:
        return
