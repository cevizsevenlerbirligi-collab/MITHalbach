from __future__ import annotations

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from api.health import handler as HealthHandler
from api.v1.field import FIELD_PATH, handler as FieldHandler
from api.v1.halbach import HALBACH_PATH, handler as HalbachHandler


class LaboratoryHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def _send_json(self, status: int, payload: dict, allow: str | None = None) -> None:
        body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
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
        if self.path == "/api/health":
            HealthHandler.do_GET(self)
        elif self.path == FIELD_PATH:
            FieldHandler.do_GET(self)
        elif self.path == HALBACH_PATH:
            HalbachHandler.do_GET(self)
        else:
            super().do_GET()

    def do_POST(self) -> None:
        if self.path == FIELD_PATH:
            FieldHandler.do_POST(self)
        elif self.path == HALBACH_PATH:
            HalbachHandler.do_POST(self)
        else:
            self._send_json(404, {"error": "Not found"})

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 4173), LaboratoryHandler)
    print("MITHalbach static + real Python API test server on http://127.0.0.1:4173", flush=True)
    server.serve_forever()
