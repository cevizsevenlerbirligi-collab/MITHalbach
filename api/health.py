"""Vercel liveness endpoint; it does not execute the scientific engine."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler

from mithalbach.vercel_http import rejected_request_body_status


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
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
        if self.path != "/api/health":
            self._send_json(404, {"error": "Not found"})
            return
        self._send_json(200, {
            "status": "ok",
            "api_version": "v1",
            "scientific_engine": "not_executed",
        })

    def do_POST(self) -> None:
        rejected_request_body_status(self.rfile, self.headers)
        self._send_json(405, {"error": "Method not allowed", "allow": "GET"})

    def log_message(self, format: str, *args: object) -> None:
        return
