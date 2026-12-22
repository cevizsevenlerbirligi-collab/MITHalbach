"""Auditable runner for external Gmsh + GetDP magnetostatic cases.

This module orchestrates external tools; it does not implement FEM or parse
field values. A successful process run is not a validated magnetic prediction.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import math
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


def _safe_getdp_literal_path(root: Path, name: str, label: str) -> Path:
    """Resolve a path that will be embedded in a quoted GetDP string literal."""
    resolved = _safe_relative_file(root, name, label)
    relative = resolved.relative_to(root.resolve()).as_posix()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", relative):
        raise ValueError(
            f"{label} may contain only letters, digits, dot, underscore, hyphen and /"
        )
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
                   max_mesh_size_mb=64.0, mesh_dimension=3) -> dict:
    """Generate a 2D or 3D mesh and execute a GetDP resolution/post-operation.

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
    resolution_id = _getdp_identifier(resolution_id, "resolution_id")
    post_operation_id = _getdp_identifier(post_operation_id, "post_operation_id")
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
    if isinstance(mesh_dimension, bool) or not isinstance(mesh_dimension, int) or mesh_dimension not in (2, 3):
        raise ValueError("mesh_dimension must be 2 or 3")
    timeout = float(timeout_seconds)
    mesh_limit = float(max_mesh_size_mb)
    if not (timeout > 0 and timeout < float("inf")):
        raise ValueError("timeout_seconds must be positive and finite")
    if not (mesh_limit > 0 and mesh_limit < float("inf")):
        raise ValueError("max_mesh_size_mb must be positive and finite")

    gmsh = _command_prefix(gmsh_command, "Gmsh")
    getdp = _command_prefix(getdp_command, "GetDP")

    # Previous successful artifacts must never make an incomplete rerun look
    # successful. Invalidate generated files before invoking either tool.
    manifest_path = root / "fem_run_manifest.json"
    generated_paths = [mesh, *output_paths, manifest_path]
    for path in generated_paths:
        if path.exists() and path.is_dir():
            raise ValueError(f"generated output path must be a file, not a directory: {path}")
    for path in generated_paths:
        if path.exists():
            path.unlink()

    mesh.parent.mkdir(parents=True, exist_ok=True)
    for output_path in output_paths:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    gmsh_args = gmsh + [
        str(geometry.relative_to(root)), f"-{mesh_dimension}", "-format", "msh4",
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
        "mesh_dimension": mesh_dimension,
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


def _getdp_identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value):
        raise ValueError(f"{label} must be a valid GetDP identifier")
    return value


def write_getdp_point_sampling_deck(case_directory, source_model_file,
                                    output_model_file, points_m, measurement_ids,
                                    post_processing_id="Magnetostatics_phi",
                                    post_operation_id="MITHalbachPointSamples",
                                    field_quantity="b",
                                    post_file="mithalbach_point_samples.pro",
                                    output_directory="fem_samples") -> dict:
    """Create a GetDP PostOperation that samples B at exact requested points.

    The source model must already define the requested PostProcessing quantity
    (normally vector B named 'b') and solve formulation. The generated model
    includes the sampling PostOperation. Output uses SimpleTable format:
    x, y, z, Bx, By, Bz.
    """
    root = Path(case_directory).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"case_directory does not exist: {root}")
    source = _safe_relative_file(root, source_model_file, "source_model_file")
    output_model = _safe_relative_file(root, output_model_file, "output_model_file")
    post_path = _safe_getdp_literal_path(root, post_file, "post_file")
    if not source.is_file():
        raise FileNotFoundError(source)
    if source in {output_model, post_path} or output_model == post_path:
        raise ValueError("source model, generated model and post file must be distinct")
    protected_deck_paths = {
        root / "fem_run_manifest.json", root / "gmsh.stdout.log",
        root / "gmsh.stderr.log", root / "getdp.stdout.log", root / "getdp.stderr.log",
    }
    if output_model in protected_deck_paths or post_path in protected_deck_paths:
        raise ValueError("generated model and post file must not overwrite logs or manifest")
    post_processing_id = _getdp_identifier(post_processing_id, "post_processing_id")
    post_operation_id = _getdp_identifier(post_operation_id, "post_operation_id")
    field_quantity = _getdp_identifier(field_quantity, "field_quantity")

    if not isinstance(points_m, (list, tuple)) or not points_m:
        raise ValueError("points_m must be a non-empty sequence of 3D points")
    points = []
    for point in points_m:
        if not isinstance(point, (list, tuple)) or len(point) != 3:
            raise ValueError("each point_m must contain exactly three coordinates")
        row = tuple(float(value) for value in point)
        if not all(math.isfinite(value) for value in row):
            raise ValueError("point coordinates must be finite")
        points.append(row)
    if not isinstance(measurement_ids, (list, tuple)) or len(measurement_ids) != len(points):
        raise ValueError("measurement_ids must match points_m length")
    if any(not isinstance(value, str) or not value.strip() for value in measurement_ids):
        raise ValueError("measurement_ids must be non-empty strings")
    if len(set(measurement_ids)) != len(measurement_ids):
        raise ValueError("measurement_ids must be unique")

    output_root = _safe_getdp_literal_path(root, str(output_directory), "output_directory")
    output_root.mkdir(parents=True, exist_ok=True)

    sample_files = [output_root / f"point_{index:05d}.txt" for index in range(len(points))]
    protected = {
        source, output_model, post_path, root / "fem_run_manifest.json",
        root / "gmsh.stdout.log", root / "gmsh.stderr.log",
        root / "getdp.stdout.log", root / "getdp.stderr.log",
    }
    if any(path in protected for path in sample_files):
        raise ValueError("sample output path collides with a model, log or manifest")

    lines = [
        "// Generated by MITHalbach. Field quantity is expected in tesla.",
        "PostOperation {",
        f'  {{ Name {post_operation_id}; NameOfPostProcessing {post_processing_id};',
        "    Operation {",
    ]
    for point, sample_path in zip(points, sample_files):
        coordinates = ", ".join(format(value, ".17g") for value in point)
        relative_output = sample_path.relative_to(root).as_posix()
        lines.append(
            f'      Print[ {field_quantity}, OnPoint {{ {coordinates} }}, '
            f'Format SimpleTable, File "{relative_output}" ];'
        )
    lines.extend(["    }", "  }", "}"])
    post_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    source_text = source.read_text(encoding="utf-8")
    include_line = f'Include "{post_path.relative_to(root).as_posix()}";'
    if include_line in source_text:
        raise ValueError("source model already includes this generated post file")
    output_model.write_text(
        source_text.rstrip() + "\n\n" + include_line + "\n",
        encoding="utf-8",
    )
    return {
        "evidence_status": "FEM_POINT_SAMPLING_DECK_GENERATED",
        "source_model": str(source.relative_to(root)),
        "generated_model": str(output_model.relative_to(root)),
        "post_file": str(post_path.relative_to(root)),
        "post_operation_id": post_operation_id,
        "post_processing_id": post_processing_id,
        "field_quantity": field_quantity,
        "field_unit": "T",
        "measurement_ids": list(measurement_ids),
        "points_m": [list(point) for point in points],
        "expected_output_files": [str(path.relative_to(root)) for path in sample_files],
        "limitations": [
            "The source GetDP model must correctly define magnetostatic physics and B.",
            "Deck generation does not prove GetDP syntax or solver execution.",
            "The generated output requires parser checks and analytic benchmark comparison.",
        ],
    }


def parse_getdp_point_samples(case_directory, measurement_ids, points_m,
                              output_directory="fem_samples",
                              coordinate_tolerance_m=1e-9) -> dict:
    """Parse one GetDP SimpleTable row per point into B-vector samples in tesla."""
    root = Path(case_directory).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"case_directory does not exist: {root}")
    if not isinstance(measurement_ids, (list, tuple)) or not measurement_ids:
        raise ValueError("measurement_ids must be a non-empty sequence")
    if not isinstance(points_m, (list, tuple)) or len(points_m) != len(measurement_ids):
        raise ValueError("points_m must match measurement_ids length")
    if any(not isinstance(value, str) or not value.strip() for value in measurement_ids):
        raise ValueError("measurement_ids must be non-empty strings")
    if len(set(measurement_ids)) != len(measurement_ids):
        raise ValueError("measurement_ids must be unique")
    tolerance = float(coordinate_tolerance_m)
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("coordinate_tolerance_m must be positive and finite")
    output_root = (root / output_directory).resolve()
    if root not in output_root.parents and output_root != root:
        raise ValueError("output_directory must stay inside the case directory")

    parsed_points = []
    parsed_fields = []
    output_records = []
    for index, (measurement_id, expected_point) in enumerate(zip(measurement_ids, points_m)):
        if not isinstance(expected_point, (list, tuple)) or len(expected_point) != 3:
            raise ValueError("each point_m must contain exactly three coordinates")
        expected = tuple(float(value) for value in expected_point)
        if not all(math.isfinite(value) for value in expected):
            raise ValueError("expected coordinates must be finite")
        path = output_root / f"point_{index:05d}.txt"
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"missing or empty GetDP point output: {path}")
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "//")):
                continue
            try:
                values = [float(token) for token in stripped.replace(",", " ").split()]
            except ValueError as exc:
                raise ValueError(f"{path.name} contains a non-numeric data row") from exc
            if values:
                rows.append(values)
        if len(rows) != 1 or len(rows[0]) != 6:
            raise ValueError(
                f"{path.name} must contain exactly one SimpleTable row with x,y,z,Bx,By,Bz"
            )
        row = rows[0]
        if not all(math.isfinite(value) for value in row):
            raise ValueError(f"{path.name} contains non-finite values")
        if max(abs(row[axis] - expected[axis]) for axis in range(3)) > tolerance:
            raise ValueError(f"{path.name} coordinates do not match requested sample point")
        parsed_points.append(row[:3])
        parsed_fields.append(row[3:])
        output_records.append({
            "measurement_id": measurement_id,
            "file": str(path.relative_to(root)),
            "sha256": _sha256(path),
        })

    return {
        "schema_version": 1,
        "evidence_status": "EXTERNAL_FEM_FIELD_SAMPLES_PARSED",
        "backend": "GetDP",
        "field_unit": "T",
        "components": ["Bx", "By", "Bz"],
        "measurement_ids": list(measurement_ids),
        "points_m": parsed_points,
        "predicted_B_T": parsed_fields,
        "outputs": output_records,
        "coordinate_tolerance_m": tolerance,
        "limitations": [
            "Successful parsing does not establish FEM mesh convergence or physical accuracy.",
            "The GetDP model must use a documented constitutive law and boundary conditions.",
        ],
    }
