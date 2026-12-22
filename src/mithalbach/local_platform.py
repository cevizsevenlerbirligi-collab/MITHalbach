"""Safe, loopback-only browser interface for the MITHalbach engine.

The interface is loopback-only and exposes bounded, validated simulations. It
does not accept paths, shell commands, uploads, arbitrary solver executables,
or remote bind addresses.
"""
from __future__ import annotations

import hashlib
import json
import os
import queue
import re
import threading
import tempfile
import time
import uuid
from datetime import datetime, timezone
import numpy as np
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from .design_constraints import validate_halbach_design
from .workflow import evaluate_halbach_config
from .contracts import (
    HALBACH_CONFIGURATION_CONTRACT_V1,
    fixed_halbach_configuration_snapshot,
)
from .system_reference import reference_system
from .canonical_geometry import (
    GEOMETRY_SCHEMA_VERSION,
    HALBACH_CONFIG_PATH,
    REGIONS_CONFIG_PATH,
    canonical_geometry_snapshot,
    load_canonical_halbach_config,
    validate_geometry_payload,
)
from .multimagnet import (
    field as multi_magnet_field,
    interaction_analysis,
)
from .inverse_design import solve_target_field
from .cmg_assembly import build_cmg_3d_assembly
from .cmg_operating_state import build_cmg_operating_state

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = HALBACH_CONFIG_PATH
REGIONS_PATH = REGIONS_CONFIG_PATH
RESULTS_DIR = ROOT / "results" / "platform-jobs"
GEOMETRY_SNAPSHOTS_DIR = ROOT / "results" / "geometry-snapshots"
MAX_BODY_BYTES = 8192
MAX_GEOMETRY_BODY_BYTES = 65536
MAX_RETAINED_JOBS = 100
MAX_RETAINED_ARTIFACTS = 100
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
DEFAULT_RESOLUTION = {"n_r": 2, "n_phi": 8, "n_z": 2}
RESOLUTION_LIMITS = {
    "n_r": (2, 4),
    "n_phi": (4, 16),
    "n_z": (2, 4),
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
    load_canonical_halbach_config()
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


MAX_FIELD_POINTS = 4096
MAX_FIELD_GEOMETRY_BODY_BYTES = 65536
FIELD_API_VERSION = "v1"
FIELD_SAMPLE_PATHS = frozenset({
    "/api/v1/field/samples",
    "/api/field/samples",
})


def validate_field_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object")
    allowed = {"x_range_m", "y_range_m", "z_range_m", "nx", "ny", "nz", "geometry"}
    if set(payload) - allowed:
        raise ValueError("Request contains unsupported fields")
    required = {"x_range_m", "y_range_m", "z_range_m", "nx", "ny", "nz"}
    if set(payload) - allowed or not required.issubset(set(payload)):
        raise ValueError("x_range_m, y_range_m, z_range_m, nx, ny and nz are required")

    normalized_ranges: dict[str, list[float]] = {}
    for key in ("x_range_m", "y_range_m", "z_range_m"):
        value = payload[key]
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError(f"{key} must be a two-element array")
        if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
            raise ValueError(f"{key} values must be numbers")
        low, high = (float(value[0]), float(value[1]))
        if not np.isfinite(low) or not np.isfinite(high) or high <= low:
            raise ValueError(f"{key} must contain finite increasing bounds")
        normalized_ranges[key] = [low, high]

    counts: dict[str, int] = {}
    for key in ("nx", "ny", "nz"):
        value = payload[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 2 <= value <= 32:
            raise ValueError(f"{key} must be an integer between 2 and 32")
        counts[key] = value
    total = counts["nx"] * counts["ny"] * counts["nz"]
    if total > MAX_FIELD_POINTS:
        raise ValueError(f"Field grid must contain at most {MAX_FIELD_POINTS} points")
    normalized = {
        **normalized_ranges,
        **counts,
    }
    if "geometry" in payload:
        normalized["geometry"] = validate_geometry_payload(payload["geometry"])
    return normalized


def _canonical_sha256(value: dict[str, Any]) -> str:
    serialized = json.dumps(
        value, ensure_ascii=True, allow_nan=False,
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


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
        self.inverse_jobs: dict[str, dict[str, Any]] = {}
        self.inverse_jobs_lock = threading.Lock()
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
                    error_code = "CALCULATION_FAILED"
                    if isinstance(exc, ValueError):
                        error_code = "INVALID_CALCULATION_INPUT"
                    with self.jobs_lock:
                        self.jobs[job_id].update(
                            status="failed",
                            error=f"{type(exc).__name__}: job failed",
                            error_code=error_code,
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


def _prune_geometry_snapshots(root: Path, max_snapshots: int = 100) -> None:
    root.mkdir(parents=True, exist_ok=True)
    resolved_root = root.resolve()
    if not resolved_root.is_relative_to(ROOT.resolve()):
        raise ValueError("Geometry snapshot directory escaped the repository")
    artifacts = sorted(
        (
            item for item in resolved_root.iterdir()
            if item.is_file()
            and item.suffix == ".json"
            and re.fullmatch(r"[0-9a-f]{64}", item.stem)
        ),
        key=lambda item: item.stat().st_mtime_ns,
    )
    for item in artifacts[max(0, max_snapshots):]:
        item.unlink()


def _write_geometry_snapshot(payload: dict[str, Any], root: Path) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    resolved_root = root.resolve()
    if not resolved_root.is_relative_to(ROOT.resolve()):
        raise ValueError("Geometry snapshot directory escaped the repository")
    geometry = validate_geometry_payload(payload)
    digest = geometry["geometry_sha256"]
    serialized = json.dumps(
        {"api_version": "v1", **geometry},
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"
    target = resolved_root / f"{digest}.json"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{digest}-", suffix=".tmp", dir=resolved_root
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    _prune_geometry_snapshots(resolved_root)
    return _strict_json_loads(target.read_text(encoding="utf-8"))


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
        self.close_connection = True
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _drain_request_body(self) -> None:
        """Consume bounded request bytes before an early HTTP rejection."""
        length_header = self.headers.get("Content-Length")
        if not length_header or not length_header.isdecimal():
            return
        length = int(length_header)
        if length < 1:
            return
        remaining = min(length, MAX_FIELD_GEOMETRY_BODY_BYTES)
        while remaining:
            chunk = self.rfile.read(min(remaining, 8192))
            if not chunk:
                break
            remaining -= len(chunk)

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
        if path.path == "/api/v1/cmg/operating-state":
            try:
                query = parse_qs(path.query, keep_blank_values=True, strict_parsing=True)
                required = {
                    "duration_s", "inner_rotor_speed_rad_s",
                    "modulator_speed_rad_s",
                }
                if set(query) != required:
                    raise ValueError("duration_s, inner_rotor_speed_rad_s and modulator_speed_rad_s are required")
                if any(len(values) != 1 for values in query.values()):
                    raise ValueError("query parameters must not be repeated")
                values = {name: float(query[name][0]) for name in required}
                if not all(np.isfinite(value) for value in values.values()):
                    raise ValueError("operating-state inputs must be finite")
                duration = values["duration_s"]
                if duration <= 0.0 or duration > 60.0:
                    raise ValueError("duration_s must be in (0, 60]")
                benchmark_path = ROOT / "data" / "javanmardi_2024_reference_case.json"
                benchmark = _load_fixed_json(benchmark_path)
                topology = benchmark["topology"]
                sample_count = 101
                samples = [
                    build_cmg_operating_state(
                        time_s=duration * index / (sample_count - 1),
                        inner_rotor_speed_rad_s=values["inner_rotor_speed_rad_s"],
                        modulator_speed_rad_s=values["modulator_speed_rad_s"],
                        inner_pole_pairs=int(topology["inner_pole_pairs"]),
                        outer_pole_pairs=int(topology["outer_pole_pairs"]),
                        modulator_tooth_count=int(topology["modulator_tooth_count"]),
                    )
                    for index in range(sample_count)
                ]
                trajectory = {
                    "topology_id": benchmark["benchmark_id"],
                    "duration_s": duration,
                    "sample_count": sample_count,
                    "input_assumptions": values,
                    "samples": samples,
                    "evidence_status": "IDEAL_KINEMATIC_TRAJECTORY_NOT_FIELD_COUPLED_DYNAMIC",
                }
                self._send_json(200, {
                    "api_version": "v1",
                    "trajectory_sha256": _canonical_sha256(trajectory),
                    **trajectory,
                })
            except (ValueError, OSError, json.JSONDecodeError, KeyError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_CMG_OPERATING_STATE",
                    "error": str(exc),
                })
            return
        if path.path == "/api/v1/cmg/assembly":
            try:
                query = parse_qs(path.query, keep_blank_values=True, strict_parsing=True)
                allowed = {
                    "axial_length_m", "inner_rotor_angle_rad",
                    "outer_rotor_angle_rad", "modulator_phase_rad",
                }
                if set(query) - allowed or "axial_length_m" not in query:
                    raise ValueError("axial_length_m is required; only documented angle parameters are accepted")
                if any(len(values) != 1 for values in query.values()):
                    raise ValueError("query parameters must not be repeated")
                def read_number(name: str, default: float | None = None) -> float:
                    if name not in query:
                        if default is None:
                            raise ValueError(f"{name} is required")
                        return default
                    value = float(query[name][0])
                    if not np.isfinite(value):
                        raise ValueError(f"{name} must be finite")
                    return value
                axial_length = read_number("axial_length_m")
                if axial_length <= 0.0 or axial_length > 1.0:
                    raise ValueError("axial_length_m must be in (0, 1] m")
                angles = {
                    "inner_rotor_angle_rad": read_number("inner_rotor_angle_rad", 0.0),
                    "outer_rotor_angle_rad": read_number("outer_rotor_angle_rad", 0.0),
                    "modulator_phase_rad": read_number("modulator_phase_rad", 0.0),
                }
                benchmark_path = ROOT / "data" / "javanmardi_2024_reference_case.json"
                benchmark = _load_fixed_json(benchmark_path)
                assembly = build_cmg_3d_assembly(
                    benchmark, axial_length_m=axial_length, **angles
                )
                benchmark_sha256 = _sha256_file(benchmark_path)
                assembly_sha256 = _canonical_sha256(assembly)
                self._send_json(200, {
                    "api_version": "v1",
                    "evidence_status": "GEOMETRY_DERIVED_FROM_2D_ASSUMED_MAGNETIZATION_SCENARIO",
                    "benchmark_sha256": benchmark_sha256,
                    "assembly_sha256": assembly_sha256,
                    "assembly": assembly,
                })
            except (ValueError, OSError, json.JSONDecodeError, KeyError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_CMG_ASSEMBLY_REQUEST",
                    "error": str(exc),
                })
            return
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
        if path.path == "/api/contracts":
            self._send_json(200, {
                "contracts": [HALBACH_CONFIGURATION_CONTRACT_V1],
            })
            return
        if path.path == "/api/configuration":
            try:
                config = _load_fixed_json(CONFIG_PATH)
                regions = _load_fixed_json(REGIONS_PATH)
                snapshot = fixed_halbach_configuration_snapshot(config, regions)
            except Exception as exc:
                self._send_json(500, {
                    "error": f"{type(exc).__name__}: fixed configuration unavailable"
                })
                return
            self._send_json(200, snapshot)
            return
        if path.path == "/api/system-reference":
            self._send_json(200, reference_system())
        if path.path in {"/api/geometry", "/api/v1/geometry/reference"}:
            try:
                snapshot = canonical_geometry_snapshot()
                if path.path == "/api/v1/geometry/reference":
                    snapshot = {
                        "api_version": "v1",
                        "schema_version": GEOMETRY_SCHEMA_VERSION,
                        "coordinate_frame": "global_cartesian",
                        "units": {"length": "m", "magnetization": "A/m"},
                        **snapshot,
                    }
                self._send_json(200, snapshot)
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(503, {
                    "error_code": "GEOMETRY_UNAVAILABLE",
                    "error": "Canonical geometry could not be loaded",
                })
            return
        if path.path == "/api/v1/interaction/analysis":
            try:
                snapshot = canonical_geometry_snapshot()
                result = interaction_analysis(snapshot["magnets"], solver="analytic")
                self._send_json(200, {
                    "api_version": "v1",
                    "geometry_id": snapshot["geometry_id"],
                    "geometry_sha256": snapshot["geometry_sha256"],
                    **result,
                })
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(503, {
                    "error_code": "INTERACTION_ANALYSIS_UNAVAILABLE",
                    "error": "Interaction analysis could not be completed",
                })
            return
        inverse_match = re.fullmatch(
            r"/api/v1/inverse-design/jobs/([0-9a-f]{32})",
            path.path,
        )
        if inverse_match:
            job_id = inverse_match.group(1)
            with self.server.inverse_jobs_lock:
                job = self.server.inverse_jobs.get(job_id)
            if job is None:
                self._send_json(404, {"error_code": "INVERSE_DESIGN_JOB_NOT_FOUND"})
            else:
                response = {"job_id": job_id, "status": job["status"]}
                if job["status"] == "completed":
                    response["result"] = job["result"]
                    response["result_sha256"] = job["result_sha256"]
                elif job["status"] == "failed":
                    response["error_code"] = "INVERSE_DESIGN_FAILED"
                    response["error"] = "Inverse design calculation could not be completed"
                self._send_json(200, response)
            return
        snapshot_match = re.fullmatch(
            r"/api/v1/geometry/snapshots/([0-9a-f]{64})",
            path.path,
        )
        if snapshot_match:
            digest = snapshot_match.group(1)
            target = GEOMETRY_SNAPSHOTS_DIR / f"{digest}.json"
            try:
                target_resolved = target.resolve(strict=True)
                if not target_resolved.is_relative_to(GEOMETRY_SNAPSHOTS_DIR.resolve()):
                    raise ValueError("Snapshot path escaped its directory")
                payload = _strict_json_loads(target_resolved.read_text(encoding="utf-8"))
                if payload.get("geometry_sha256") != digest:
                    raise ValueError("Snapshot hash does not match filename")
                self._send_json(200, payload)
            except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError):
                self._send_json(404, {"error_code": "GEOMETRY_SNAPSHOT_NOT_FOUND"})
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
                        response["error_code"] = job.get("error_code", "CALCULATION_FAILED")
                    self._send_json(200, response)
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if not self._request_origin_is_local():
            self._drain_request_body()
            self._send_json(403, {"error": "Local host/origin required"})
            return
        if self.path == "/api/v1/interaction/analysis":
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error_code": "UNSUPPORTED_MEDIA_TYPE"})
                return
            length_header = self.headers.get("Content-Length")
            if not length_header or not length_header.isdecimal():
                self._send_json(411, {"error_code": "CONTENT_LENGTH_REQUIRED"})
                return
            try:
                length = int(length_header)
            except ValueError:
                self._send_json(400, {"error_code": "INVALID_CONTENT_LENGTH"})
                return
            if length < 1 or length > MAX_GEOMETRY_BODY_BYTES:
                self.rfile.read(length)
                self._send_json(413, {"error_code": "GEOMETRY_BODY_LIMIT"})
                return
            try:
                raw_body = self.rfile.read(length)
                if len(raw_body) != length:
                    self._send_json(400, {"error_code": "INVALID_INTERACTION_REQUEST"})
                    return
                payload = _strict_json_loads(raw_body.decode("utf-8"))
                if set(payload) != {
                    "schema_version",
                    "coordinate_frame",
                    "units",
                    "magnets",
                }:
                    raise ValueError("Interaction request must contain only version-1 geometry fields")
                geometry = validate_geometry_payload(payload)
                result = interaction_analysis(
                    geometry["magnets"],
                    solver="analytic",
                )
                self._send_json(200, {
                    "api_version": "v1",
                    "geometry_id": geometry["geometry_id"],
                    "geometry_sha256": geometry["geometry_sha256"],
                    **result,
                })
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_INTERACTION_REQUEST",
                    "error": str(exc),
                })
            return
        if self.path == "/api/v1/inverse-design/solve":
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error_code": "UNSUPPORTED_MEDIA_TYPE"})
                return
            length_header = self.headers.get("Content-Length")
            if not length_header or not length_header.isdecimal():
                self._send_json(411, {"error_code": "CONTENT_LENGTH_REQUIRED"})
                return
            try:
                length = int(length_header)
            except ValueError:
                self._send_json(400, {"error_code": "INVALID_CONTENT_LENGTH"})
                return
            if length < 1 or length > MAX_GEOMETRY_BODY_BYTES:
                self.rfile.read(length)
                self._send_json(413, {"error_code": "INVERSE_DESIGN_BODY_LIMIT"})
                return
            try:
                raw_body = self.rfile.read(length)
                if len(raw_body) != length:
                    self._send_json(400, {"error_code": "INVALID_INVERSE_DESIGN"})
                    return
                payload = _strict_json_loads(raw_body.decode("utf-8"))
                from .inverse_design import validate_target_field_payload
                validate_target_field_payload(payload)
                job_id = uuid.uuid4().hex
                with self.server.inverse_jobs_lock:
                    self.server.inverse_jobs[job_id] = {
                        "status": "queued",
                        "payload": payload,
                    }

                def run_inverse(job_id=job_id, payload=payload):
                    with self.server.inverse_jobs_lock:
                        self.server.inverse_jobs[job_id]["status"] = "running"
                    try:
                        result = solve_target_field(payload)
                        serialized = json.dumps(
                            result,
                            ensure_ascii=True,
                            allow_nan=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ).encode("utf-8")
                        result_hash = hashlib.sha256(serialized).hexdigest()
                        with self.server.inverse_jobs_lock:
                            self.server.inverse_jobs[job_id].update(
                                status="completed",
                                result=result,
                                result_sha256=result_hash,
                            )
                    except Exception:
                        with self.server.inverse_jobs_lock:
                            self.server.inverse_jobs[job_id]["status"] = "failed"

                threading.Thread(
                    target=run_inverse,
                    daemon=True,
                    name=f"mithalbach-inverse-{job_id}",
                ).start()
                self._send_json(202, {
                    "api_version": "v1",
                    "job_id": job_id,
                    "status": "queued",
                })
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_INVERSE_DESIGN",
                    "error": str(exc),
                })
            return
        if self.path == "/api/v1/geometry/snapshots":
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error_code": "UNSUPPORTED_MEDIA_TYPE"})
                return
            length_header = self.headers.get("Content-Length")
            if not length_header or not length_header.isdecimal():
                self._send_json(411, {"error_code": "CONTENT_LENGTH_REQUIRED"})
                return
            try:
                length = int(length_header)
            except ValueError:
                self._send_json(400, {"error_code": "INVALID_CONTENT_LENGTH"})
                return
            if length < 1 or length > MAX_GEOMETRY_BODY_BYTES:
                self.rfile.read(length)
                self._send_json(413, {"error_code": "GEOMETRY_BODY_LIMIT"})
                return
            try:
                raw_body = self.rfile.read(length)
                if len(raw_body) != length:
                    self._send_json(400, {"error_code": "INVALID_GEOMETRY"})
                    return
                payload = _strict_json_loads(raw_body.decode("utf-8"))
                snapshot = _write_geometry_snapshot(payload, GEOMETRY_SNAPSHOTS_DIR)
                self._send_json(201, snapshot)
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError, OSError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_GEOMETRY",
                    "error": str(exc),
                })
            return
        if self.path == "/api/v1/geometry/validate":
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error_code": "UNSUPPORTED_MEDIA_TYPE"})
                return
            length_header = self.headers.get("Content-Length")
            if not length_header or not length_header.isdecimal():
                self._send_json(411, {"error_code": "CONTENT_LENGTH_REQUIRED"})
                return
            try:
                length = int(length_header)
            except ValueError:
                self._send_json(400, {"error_code": "INVALID_CONTENT_LENGTH"})
                return
            if length < 1 or length > MAX_GEOMETRY_BODY_BYTES:
                self.rfile.read(length)
                self._send_json(413, {"error_code": "GEOMETRY_BODY_LIMIT"})
                return
            try:
                raw_body = self.rfile.read(length)
                if len(raw_body) != length:
                    self._send_json(400, {"error_code": "INVALID_GEOMETRY"})
                    return
                payload = _strict_json_loads(raw_body.decode("utf-8"))
                geometry = validate_geometry_payload(payload)
                self._send_json(200, {"api_version": "v1", **geometry})
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_GEOMETRY",
                    "error": str(exc),
                })
            return
        if self.path in FIELD_SAMPLE_PATHS:
            if self.headers.get_content_type() != "application/json":
                self._send_json(415, {"error": "application/json required"})
                return
            length_header = self.headers.get("Content-Length")
            if not length_header or not length_header.isdecimal():
                self._send_json(411, {"error": "Content-Length required"})
                return
            length = int(length_header)
            if length < 1 or length > MAX_FIELD_GEOMETRY_BODY_BYTES:
                self.rfile.read(length)
                self._send_json(413, {"error": "Request body too large or empty"})
                return
            try:
                raw_body = self.rfile.read(length)
                payload = _strict_json_loads(raw_body.decode("utf-8"))
                request = validate_field_payload(payload)
                calculation_started = time.perf_counter()
                canonical = canonical_geometry_snapshot()
                snapshot = request.get("geometry", canonical)
                if "geometry" in request:
                    snapshot = {
                        **snapshot,
                        "regions_sha256": canonical["regions_sha256"],
                        "configuration_evidence_status": (
                            "USER_DEFINED_SIMULATION_CONFIGURATION"
                        ),
                    }
                engine_sha256 = _canonical_sha256({
                    "multimagnet.py": _sha256_file(
                        Path(__file__).with_name("multimagnet.py")
                    ),
                    "prism_analytic.py": _sha256_file(
                        Path(__file__).with_name("prism_analytic.py")
                    ),
                })
                configuration_sha256 = _canonical_sha256({
                    "geometry_sha256": snapshot["geometry_sha256"],
                    "engine_sha256": engine_sha256,
                    "solver": "analytic",
                    "physical_assumption": (
                        "uniform prescribed magnetization; material interaction "
                        "and demagnetization are not modeled"
                    ),
                })
                x = np.linspace(*request["x_range_m"], request["nx"], dtype=float)
                y = np.linspace(*request["y_range_m"], request["ny"], dtype=float)
                z = np.linspace(*request["z_range_m"], request["nz"], dtype=float)
                xx, yy, zz = np.meshgrid(x, y, z, indexing="xy")
                points = np.column_stack((xx.ravel(), yy.ravel(), zz.ravel()))
                field = multi_magnet_field(points, snapshot["magnets"], solver="analytic")
                magnitude = np.linalg.norm(field, axis=1)
                samples = [
                    {
                        "x_m": float(point[0]),
                        "y_m": float(point[1]),
                        "z_m": float(point[2]),
                        "Bx_T": float(value[0]),
                        "By_T": float(value[1]),
                        "Bz_T": float(value[2]),
                        "B_magnitude_T": float(norm),
                    }
                    for point, value, norm in zip(points, field, magnitude)
                ]
                calculation_sha256 = _canonical_sha256({
                    "api_version": FIELD_API_VERSION,
                    "configuration_sha256": configuration_sha256,
                    "request": request,
                })
                elapsed_ms = (time.perf_counter() - calculation_started) * 1000.0
                computed_at_utc = datetime.now(timezone.utc).isoformat(
                    timespec="milliseconds"
                ).replace("+00:00", "Z")
                self._send_json(200, {
                    "api_version": FIELD_API_VERSION,
                    "coordinate_frame": "global_cartesian",
                    "sample_order": "y-major,x-middle,z-fastest",
                    "evidence_status": "SIMULATED_SPATIAL_FIELD",
                    "units": {
                        "coordinate": "m",
                        "field": "T",
                        "magnitude": "T",
                    },
                    "solver": "analytic",
                    "geometry_id": snapshot["geometry_id"],
                    "geometry_sha256": snapshot["geometry_sha256"],
                    "regions_sha256": snapshot["regions_sha256"],
                    "configuration_sha256": configuration_sha256,
                    "configuration_evidence_status": snapshot["configuration_evidence_status"],
                    "grid": {
                        "nx": request["nx"],
                        "ny": request["ny"],
                        "nz": request["nz"],
                        "point_count": len(samples),
                        "max_point_count": MAX_FIELD_POINTS,
                        "x_range_m": request["x_range_m"],
                        "y_range_m": request["y_range_m"],
                        "z_range_m": request["z_range_m"],
                    },
                    "provenance": {
                        "evidence_status": "SIMULATED_SPATIAL_FIELD",
                        "engine": "mithalbach.multimagnet.field",
                        "engine_sha256": engine_sha256,
                        "solver": "analytic",
                        "configuration_sha256": configuration_sha256,
                        "calculation_sha256": calculation_sha256,
                        "computed_at_utc": computed_at_utc,
                        "elapsed_ms": elapsed_ms,
                    },
                    "samples": samples,
                })
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                self._send_json(400, {
                    "error_code": "INVALID_FIELD_REQUEST",
                    "error": str(exc),
                })
            except (OSError, RuntimeError) as exc:
                self._send_json(503, {
                    "error_code": "FIELD_CALCULATION_UNAVAILABLE",
                    "error": "Spatial field calculation could not be completed",
                })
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
            # Drain only the bounded request prefix so HTTP clients receive a
            # deterministic 413 instead of a socket-level connection abort.
            try:
                self.rfile.read(min(length, MAX_BODY_BYTES + 1))
            except (ConnectionError, TimeoutError, OSError):
                # The client may disconnect before the bounded drain completes.
                # Continue to send the deterministic 413 response.
                pass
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
