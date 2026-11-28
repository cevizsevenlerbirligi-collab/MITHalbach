"""Safe, loopback-only browser interface for the MITHalbach engine.

This first platform slice intentionally exposes only fixed example-config
preflight/evaluation jobs. It does not accept paths, shell commands, uploads,
arbitrary solver executables, or remote bind addresses.
"""
from __future__ import annotations

import json
import os
import queue
import re
import threading
import tempfile
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .design_constraints import validate_halbach_design
from .workflow import evaluate_halbach_config

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "halbach.example.json"
REGIONS_PATH = ROOT / "config" / "regions.example.json"
RESULTS_DIR = ROOT / "results" / "platform-jobs"
MAX_BODY_BYTES = 8192
MAX_RETAINED_JOBS = 100
MAX_RETAINED_ARTIFACTS = 100
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
DEFAULT_RESOLUTION = {"n_r": 2, "n_phi": 8, "n_z": 2}
RESOLUTION_LIMITS = {
    "n_r": (1, 4),
    "n_phi": (4, 16),
    "n_z": (1, 4),
}

INDEX_HTML = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")


def validate_job_payload(payload: Any) -> dict[str, Any]:
    """Validate a small allow-listed job request without accepting paths."""
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object")
    allowed = {"action", *RESOLUTION_LIMITS}
    if set(payload) - allowed:
        raise ValueError("Request contains unsupported fields")
    action = payload.get("action")
    if not isinstance(action, str) or action not in {"preflight", "evaluate"}:
        raise ValueError("Unsupported operation")
    normalized: dict[str, Any] = {"action": action}
    for key, (minimum, maximum) in RESOLUTION_LIMITS.items():
        value = payload.get(key, DEFAULT_RESOLUTION[key])
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{key} must be an integer")
        if not minimum <= value <= maximum:
            raise ValueError(f"{key} must be between {minimum} and {maximum}")
        normalized[key] = value
    return normalized


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_nonfinite_json_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON constant is not permitted: {value}")


def _strict_json_loads(value: str | bytes) -> Any:
    """Parse standards-compliant JSON with duplicate-key and NaN rejection."""
    return json.loads(
        value,
        object_pairs_hook=_reject_duplicate_json_keys,
        parse_constant=_reject_nonfinite_json_constant,
    )


def _load_fixed_json(path: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(ROOT.resolve()):
        raise ValueError("Configured input is outside the repository")
    value = _strict_json_loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Configured JSON must contain an object")
    return value


def execute_platform_job(job: dict[str, Any]) -> dict[str, Any]:
    """Run only the two fixed, bounded operations exposed by the local UI."""
    request = validate_job_payload(job)
    config = _load_fixed_json(CONFIG_PATH)
    regions = _load_fixed_json(REGIONS_PATH)
    resolution = (request["n_r"], request["n_phi"], request["n_z"])
    if request["action"] == "preflight":
        return validate_halbach_design(
            config.get("rings"),
            regions.get("target_region"),
            regions.get("leakage_region"),
            target_resolution=resolution,
            leakage_resolution=resolution,
        )
    return evaluate_halbach_config(
        CONFIG_PATH,
        REGIONS_PATH,
        solver="analytic",
        order=8,
        target_resolution=resolution,
        leakage_resolution=resolution,
    )


class LocalPlatformHTTPServer(HTTPServer):
    """Single-request-thread HTTP server bound exclusively to IPv4 loopback."""

    def __init__(self, address: tuple[str, int]):
        if address[0] != "127.0.0.1":
            raise ValueError("MITHalbach local platform must bind to 127.0.0.1")
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        results_root = RESULTS_DIR.resolve()
        if not results_root.is_relative_to(ROOT.resolve()):
            raise ValueError("Platform result directory escaped the repository")
        _prune_result_artifacts(results_root)
        super().__init__(address, LocalPlatformHandler)
        self.jobs: dict[str, dict[str, Any]] = {}
        self.jobs_lock = threading.Lock()
        self.job_queue: queue.Queue[str] = queue.Queue(maxsize=1)
        self._worker_stop = threading.Event()
        self.worker = threading.Thread(target=self._worker_loop, daemon=True,
                                       name="mithalbach-local-job-worker")
        self.worker.start()

    def server_close(self) -> None:
        """Stop the idle worker and wait briefly for an active bounded job."""
        self._worker_stop.set()
        super().server_close()
        if threading.current_thread() is not self.worker:
            self.worker.join(timeout=5.0)

    def _worker_loop(self) -> None:
        while not self._worker_stop.is_set():
            try:
                job_id = self.job_queue.get(timeout=0.25)
            except queue.Empty:
                continue
            try:
                if self._worker_stop.is_set():
                    continue
                with self.jobs_lock:
                    job = self.jobs.get(job_id)
                    if job is None:
                        continue
                    job["status"] = "running"
                    request = dict(job["request"])
                try:
                    result = execute_platform_job(request)
                    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
                    results_root = RESULTS_DIR.resolve()
                    if not results_root.is_relative_to(ROOT.resolve()):
                        raise ValueError("Platform result directory escaped the repository")
                    _prune_result_artifacts(results_root, reserve_slot=True)
                    result_path = _write_result_atomically(result, job_id, results_root)
                    with self.jobs_lock:
                        self.jobs[job_id].update(
                            status="completed", result=result,
                            result_sha256=_sha256_file(result_path),
                        )
                except Exception as exc:
                    # Keep internal paths/tracebacks out of the HTTP response.
                    with self.jobs_lock:
                        self.jobs[job_id].update(
                            status="failed", error=f"{type(exc).__name__}: job failed"
                        )
            finally:
                self.job_queue.task_done()


def _prune_result_artifacts(root: Path, reserve_slot: bool = False) -> None:
    """Keep the newest generated job JSON artifacts, optionally reserving one write slot."""
    resolved_root = root.resolve(strict=True)
    if not resolved_root.is_relative_to(ROOT.resolve()):
        raise ValueError("Platform result directory escaped the repository")
    artifacts = [
        item for item in resolved_root.iterdir()
        if item.suffix == ".json"
        and JOB_ID_RE.fullmatch(item.stem)
        and not item.is_symlink()
        and item.is_file()
    ]
    artifacts.sort(key=lambda item: item.stat().st_mtime_ns)
    keep_count = MAX_RETAINED_ARTIFACTS - (1 if reserve_slot else 0)
    excess = max(0, len(artifacts) - keep_count)
    for item in artifacts[:excess]:
        item.unlink()


def _write_result_atomically(payload: dict[str, Any], job_id: str, root: Path) -> Path:
    if not JOB_ID_RE.fullmatch(job_id):
        raise ValueError("Invalid generated job identifier")
    """Write a result through an exclusive temporary file and atomic replacement."""
    target = root / f"{job_id}.json"
    serialized = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{job_id}-", suffix=".tmp", dir=root
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
        # Replacing a pre-created symlink replaces the link itself, not its target.
        os.replace(temporary, target)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        finally:
            raise
    return target


def _sha256_file(path: Path) -> str:
    import hashlib
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class LocalPlatformHandler(BaseHTTPRequestHandler):
    server: LocalPlatformHTTPServer
    protocol_version = "HTTP/1.0"
    server_version = "MITHalbachLocal/0.1"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:
        # Avoid logging request bodies or untrusted header contents.
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(5.0)

    def _request_host_is_local(self) -> bool:
        expected_host = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == expected_host

    def _request_origin_is_local(self) -> bool:
        expected_host = f"127.0.0.1:{self.server.server_port}"
        return (
            self._request_host_is_local()
            and self.headers.get("Origin") == f"http://{expected_host}"
        )

    def do_GET(self) -> None:
        if not self._request_host_is_local():
            self._send_json(403, {"error": "Local host/origin required"})
            return
        path = urlsplit(self.path)
        if path.query or path.fragment:
            self._send_json(400, {"error": "Query strings are not supported"})
            return
        if path.path == "/":
            body = INDEX_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; connect-src 'self'; "
                             "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)
            return
        if path.path == "/api/health":
            self._send_json(200, {
                "status": "ok",
                "branch_policy": "local-only; code changes remain on virtual-lab-development",
            })
            return
        match = re.fullmatch(r"/api/jobs/([0-9a-f]{32})", path.path)
        if match:
            with self.server.jobs_lock:
                job = self.server.jobs.get(match.group(1))
                if job is None:
                    self._send_json(404, {"error": "İş not found"})
                else:
                    response = {
                        "job_id": match.group(1),
                        "status": job["status"],
                    }
                    if job["status"] == "completed":
                        response["result"] = job["result"]
                        response["result_sha256"] = job["result_sha256"]
                    elif job["status"] == "failed":
                        response["error"] = job["error"]
                    self._send_json(200, response)
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if not self._request_origin_is_local():
            self._send_json(403, {"error": "Local host/origin required"})
            return
        if self.path != "/api/jobs":
            self._send_json(404, {"error": "Not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "application/json required"})
            return
        length_header = self.headers.get("Content-Length")
        if not length_header or not length_header.isdecimal():
            self._send_json(411, {"error": "Content-Length required"})
            return
        try:
            length = int(length_header)
        except ValueError:
            self._send_json(400, {"error": "Invalid Content-Length"})
            return
        if length < 1 or length > MAX_BODY_BYTES:
            self._send_json(413, {"error": "Request body too large or empty"})
            return
        try:
            raw_body = self.rfile.read(length)
            if len(raw_body) != length:
                self._send_json(400, {"error": "Request body length does not match Content-Length"})
                return
            payload = _strict_json_loads(raw_body.decode("utf-8"))
            request = validate_job_payload(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
            return
        job_id = uuid.uuid4().hex
        with self.server.jobs_lock:
            if len(self.server.jobs) >= MAX_RETAINED_JOBS:
                completed = [key for key, value in self.server.jobs.items()
                             if value["status"] in {"completed", "failed"}]
                if completed:
                    del self.server.jobs[completed[0]]
                else:
                    self._send_json(429, {"error": "İş history is full; restart the local platform"})
                    return
            self.server.jobs[job_id] = {"status": "queued", "request": request}
            try:
                self.server.job_queue.put_nowait(job_id)
            except queue.Full:
                del self.server.jobs[job_id]
                self._send_json(429, {"error": "A calculation is already queued; retry later"})
                return
        self._send_json(202, {"job_id": job_id, "status": "queued"})


def serve_local(port: int = 8765) -> None:
    """Start the local-only platform; never expose a host/network bind option."""
    if isinstance(port, bool) or not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError("Port must be an integer between 1024 and 65535")
    server = LocalPlatformHTTPServer(("127.0.0.1", port))
    print(f"MITHalbach local platform: http://127.0.0.1:{port}")
    print("Loopback-only. Press Ctrl+C to stop. No external network listener is opened.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MITHalbach local platform…")
    finally:
        server.shutdown()
        server.server_close()
