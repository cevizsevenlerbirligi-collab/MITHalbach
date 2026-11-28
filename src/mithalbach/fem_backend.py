"""Auditable runner for external Gmsh + GetDP magnetostatic cases.

This module orchestrates external tools; it does not implement FEM or parse
field values. A successful process run is not a validated magnetic prediction.
"""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path


def _safe_relative_file(root: Path, name: str, label: str) -> Path:
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{label} must be a non-empty relative path")
    candidate = Path(name)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"{label} must stay inside the case directory")
    resolved = (root / candidate).resolve()
    if root.resolve() not in resolved.parents and resolved != root.resolve():
        raise ValueError(f"{label} must stay inside the case directory")
    return resolved


def _command_prefix(command, label):
    if isinstance(command, str):
        parts = shlex.split(command, posix=(os.name != "nt"))
    elif isinstance(command, (list, tuple)):
        parts = [str(item) for item in command]
    else:
        raise ValueError(f"{label} must be an executable string or argument sequence")
    if not parts or any(not item for item in parts):
        raise ValueError(f"{label} must not be empty")
    executable = parts[0]
    resolved = shutil.which(executable)
    if resolved is None and Path(executable).is_file():
        resolved = str(Path(executable).resolve())
    if resolved is None:
        raise FileNotFoundError(f"{label} executable not found: {executable}")
    return [resolved, *parts[1:]]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _run_stage(command, cwd: Path, stdout_path: Path, stderr_path: Path,
               timeout_seconds: float, stage: str) -> dict:
    started = time.monotonic()
    with stdout_path.open("w", encoding="utf-8") as stdout, stderr_path.open(
        "w", encoding="utf-8"
    ) as stderr:
        try:
            completed = subprocess.run(
                command, cwd=cwd, stdout=stdout, stderr=stderr,
                text=True, timeout=timeout_seconds, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(
                f"{stage} timed out after {timeout_seconds:g} seconds; "
                f"inspect {stderr_path.name}"
            ) from exc
    elapsed = time.monotonic() - started
    if completed.returncode != 0:
        raise RuntimeError(
            f"{stage} failed with exit code {completed.returncode}; "
            f"inspect {stdout_path.name} and {stderr_path.name}"
        )
    return {
        "return_code": int(completed.returncode),
        "elapsed_seconds": float(elapsed),
        "stdout_log": stdout_path.name,
        "stderr_log": stderr_path.name,
    }


def run_getdp_case(case_directory, geometry_file, model_file,
                   resolution_id, post_operation_id, expected_outputs,
                   mesh_file="case.msh", gmsh_command="gmsh",
                   getdp_command="getdp", timeout_seconds=300.0,
                   max_mesh_size_mb=512.0) -> dict:
    """Generate a 3D mesh and execute a GetDP resolution/post-operation.

    Geometry/model files and expected outputs are relative to case_directory.
    The GetDP model must define the requested resolution and post-operation.
    Output files are expected to be created under case_directory.

    This runner records hashes and logs. It does not interpret FEM field values;
    a separate parser and benchmark comparison are required for scientific use.
    """
    root = Path(case_directory).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"case_directory does not exist: {root}")
    geometry = _safe_relative_file(root, geometry_file, "geometry_file")
    model = _safe_relative_file(root, model_file, "model_file")
    mesh = _safe_relative_file(root, mesh_file, "mesh_file")
    reserved_paths = {
        root / "gmsh.stdout.log", root / "gmsh.stderr.log",
        root / "getdp.stdout.log", root / "getdp.stderr.log",
        root / "fem_run_manifest.json",
    }
    input_paths = {geometry, model, mesh}
    if len(input_paths) != 3:
        raise ValueError("geometry_file, model_file and mesh_file must be distinct")
    if any(path in reserved_paths for path in input_paths):
        raise ValueError("input and mesh files must not overwrite logs or the run manifest")
    if not geometry.is_file():
        raise FileNotFoundError(geometry)
    if not model.is_file():
        raise FileNotFoundError(model)
    if not isinstance(resolution_id, str) or not resolution_id.strip():
        raise ValueError("resolution_id must be non-empty")
    if not isinstance(post_operation_id, str) or not post_operation_id.strip():
        raise ValueError("post_operation_id must be non-empty")
    if not isinstance(expected_outputs, (list, tuple)) or not expected_outputs:
        raise ValueError("expected_outputs must be a non-empty list of relative files")
    output_paths = [
        _safe_relative_file(root, name, "expected output") for name in expected_outputs
    ]
    if len(set(output_paths)) != len(output_paths):
        raise ValueError("expected_outputs must not contain duplicate paths")
    if any(path in input_paths or path in reserved_paths for path in output_paths):
        raise ValueError("expected_outputs must not overwrite inputs, mesh, logs or manifest")
    if mesh in reserved_paths:
        raise ValueError("mesh_file must not overwrite a log or the run manifest")
    timeout = float(timeout_seconds)
    mesh_limit = float(max_mesh_size_mb)
    if not (timeout > 0 and timeout < float("inf")):
        raise ValueError("timeout_seconds must be positive and finite")
    if not (mesh_limit > 0 and mesh_limit < float("inf")):
        raise ValueError("max_mesh_size_mb must be positive and finite")

    gmsh = _command_prefix(gmsh_command, "Gmsh")
    getdp = _command_prefix(getdp_command, "GetDP")
    mesh.parent.mkdir(parents=True, exist_ok=True)
    for output_path in output_paths:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    gmsh_args = gmsh + [
        str(geometry.relative_to(root)), "-3", "-format", "msh4",
        "-o", str(mesh.relative_to(root)),
    ]
    gmsh_result = _run_stage(
        gmsh_args, root, root / "gmsh.stdout.log", root / "gmsh.stderr.log",
        timeout, "Gmsh mesh generation",
    )
    if not mesh.is_file() or mesh.stat().st_size == 0:
        raise RuntimeError("Gmsh returned success but did not create a non-empty mesh")
    mesh_size_mb = mesh.stat().st_size / (1024.0 * 1024.0)
    if mesh_size_mb > mesh_limit:
        raise RuntimeError(
            f"Generated mesh is {mesh_size_mb:.3f} MB, exceeding configured "
            f"file-size guard {mesh_limit:.3f} MB"
        )

    getdp_args = getdp + [
        str(model.relative_to(root)), "-msh", str(mesh.relative_to(root)),
        "-solve", resolution_id, "-pos", post_operation_id,
    ]
    getdp_result = _run_stage(
        getdp_args, root, root / "getdp.stdout.log", root / "getdp.stderr.log",
        timeout, "GetDP solve/post-processing",
    )
    missing = [str(path.relative_to(root)) for path in output_paths
               if not path.is_file() or path.stat().st_size == 0]
    if missing:
        raise RuntimeError(
            "GetDP returned success but expected output files are missing or empty: "
            + ", ".join(missing)
        )

    manifest = {
        "schema_version": 1,
        "evidence_status": "EXTERNAL_FEM_PROCESS_COMPLETED",
        "backend": "Gmsh + GetDP",
        "resolution_id": resolution_id,
        "post_operation_id": post_operation_id,
        "inputs": {
            "geometry_file": str(geometry.relative_to(root)),
            "geometry_sha256": _sha256(geometry),
            "model_file": str(model.relative_to(root)),
            "model_sha256": _sha256(model),
        },
        "mesh": {
            "file": str(mesh.relative_to(root)),
            "sha256": _sha256(mesh),
            "size_mb": mesh_size_mb,
            "configured_file_size_guard_mb": mesh_limit,
        },
        "outputs": [
            {
                "file": str(path.relative_to(root)),
                "sha256": _sha256(path),
                "size_bytes": path.stat().st_size,
            }
            for path in output_paths
        ],
        "commands": {"gmsh": gmsh_args, "getdp": getdp_args},
        "stages": {"gmsh": gmsh_result, "getdp": getdp_result},
        "logs": {
            name: {"sha256": _sha256(root / name), "size_bytes": (root / name).stat().st_size}
            for name in (
                "gmsh.stdout.log", "gmsh.stderr.log",
                "getdp.stdout.log", "getdp.stderr.log",
            )
        },
        "limitations": [
            "This manifest proves external process completion and file identity only.",
            "It does not prove mesh convergence, physical correctness or agreement with measurements.",
            "FEM field output parsing and comparison against identical analytic sample points are separate gates.",
            "Mesh file size is not a direct estimate of peak solver RAM.",
        ],
    }
    manifest_path = root / "fem_run_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    manifest["manifest_file"] = manifest_path.name
    manifest["manifest_sha256"] = _sha256(manifest_path)
    return manifest
