"""Bounded POST endpoint for finite-prism field samples."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler
import logging

from mithalbach.web_laboratory import (
    FIELD_PATH,
    MAX_RESPONSE_BYTES,
    RequestBodyError,
    calculate_field,
    encode_json_response,
    read_json_request,
)


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict, allow: str | None = None) -> None:
        try:
            body = encode_json_response(payload)
        except ValueError:
            status = 500
            body = b'{"error":"Calculation result unavailable"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if allow is not None:
            self.send_header("Allow", allow)
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._send_json(405, {"error": "Method not allowed"}, allow="POST")

    def do_OPTIONS(self) -> None:
        self._send_json(405, {"error": "Method not allowed"}, allow="POST")

    def do_POST(self) -> None:
        if self.path != FIELD_PATH:
            self._send_json(404, {"error": "Not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "application/json required"})
            return
        try:
            payload = read_json_request(self.rfile, self.headers)
            result = calculate_field(payload)
            body = encode_json_response(result)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Calculation result exceeds the response size limit")
        except RequestBodyError as exc:
            self._send_json(exc.status, {"error": str(exc), "api_version": "v1"})
            return
        except ValueError as exc:
            self._send_json(400, {"error": str(exc), "api_version": "v1"})
            return
        except Exception as exc:
            logging.getLogger(__name__).error(
                "Field calculation failed (%s)", type(exc).__name__
            )
            self._send_json(500, {"error": "Field calculation unavailable"})
            return
        self._send_json(200, result)

    def log_message(self, format: str, *args: object) -> None:
        return
