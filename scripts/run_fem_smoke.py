"""Run a real, coarse Gmsh + GetDP magnetostatic smoke case.

This is an execution smoke test, not a mesh-convergence or physical-validation
claim. It records tool/library versions and preserves solver artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from mithalbach.fem_backend import run_getdp_case, write_getdp_point_sampling_deck, parse_getdp_point_samples
from mithalbach.fem_case import write_cuboid_getdp_case


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def command_output(command: list[str]) -> str:
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    return (completed.stdout + completed.stderr).strip()


def locate_getdp_library() -> Path:
    roots = [Path("/usr/share/doc/getdp"), Path("/usr/local/share/getdp")]
    matches = []
    for root in roots:
        if root.exists():
            matches.extend(root.rglob("Lib_Magnetostatics_a_phi.pro"))
    if not matches:
        raise FileNotFoundError(
            "Official Lib_Magnetostatics_a_phi.pro was not found in the installed GetDP package"
        )
    # Prefer the package's templates directory, not a user-created substitute.
    matches.sort(key=lambda p: ("/templates/" not in p.as_posix(), len(p.as_posix())))
    return matches[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artifacts/fem-smoke")
    args = parser.parse_args()

    gmsh = shutil.which("gmsh")
    getdp = shutil.which("getdp")
    if not gmsh or not getdp:
        raise FileNotFoundError("Both gmsh and getdp executables must be installed")

    output_root = Path(args.output).resolve()
    case = output_root / "case"
    case.mkdir(parents=True, exist_ok=True)

    library_source = locate_getdp_library()
    library_copy = case / "Lib_Magnetostatics_a_phi.pro"
    shutil.copy2(library_source, library_copy)

    model = write_cuboid_getdp_case(
        case,
        dimensions_m=(0.01, 0.01, 0.01),
        center_m=(0.0, 0.0, 0.0),
        remanence_vector_T=(1.2, 0.0, 0.0),
        relative_permeability=1.0,
        air_padding_m=0.03,
        magnet_mesh_size_m=0.005,
        air_mesh_size_m=0.02,
    )
    points = [
        [0.020, 0.002, 0.003],
        [-0.020, 0.002, 0.003],
        [0.002, 0.020, 0.003],
    ]
    measurement_ids = ["SMOKE-XP", "SMOKE-XN", "SMOKE-YP"]
    sampling = write_getdp_point_sampling_deck(
        case,
        source_model_file="cuboid.pro",
        output_model_file="cuboid_samples.pro",
        points_m=points,
        measurement_ids=measurement_ids,
    )

    expected = sampling["expected_output_files"]
    run = run_getdp_case(
        case_directory=case,
        geometry_file="cuboid.geo",
        model_file="cuboid_samples.pro",
        resolution_id="Magnetostatics_phi",
        post_operation_id="MITHalbachPointSamples",
        expected_outputs=expected,
        mesh_file="case.msh",
        gmsh_command=[gmsh],
        getdp_command=[getdp],
        timeout_seconds=180.0,
        max_mesh_size_mb=64.0,
    )
    samples = parse_getdp_point_samples(
        case, measurement_ids, points, coordinate_tolerance_m=1e-8
    )
    magnitudes = [
        sum(component * component for component in vector) ** 0.5
        for vector in samples["predicted_B_T"]
    ]
    if not all(value > 1e-10 for value in magnitudes):
        raise RuntimeError(f"FEM smoke output contains a zero/near-zero field: {magnitudes}")

    package_versions = command_output(
        ["dpkg-query", "-W", "-f=${Package}=${Version}\\n", "gmsh", "getdp"]
    )
    evidence = {
        "schema_version": 1,
        "evidence_status": "REAL_FEM_EXECUTED",
        "scope": "single coarse axis-aligned cuboid execution smoke test",
        "claim_boundary": [
            "This proves actual Gmsh and GetDP processes ran and produced parsed point samples.",
            "It does not establish mesh convergence, air-domain independence or real-magnet accuracy.",
        ],
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip(),
        "executables": {
            "gmsh_path": gmsh,
            "gmsh_version": command_output([gmsh, "-version"]),
            "getdp_path": getdp,
            "getdp_version": command_output([getdp, "-version"]),
            "package_versions": package_versions,
        },
        "official_getdp_library": {
            "source_path": str(library_source),
            "copied_path": str(library_copy.relative_to(output_root)),
            "sha256": sha256(library_copy),
        },
        "model_generation": model,
        "point_sampling_deck": sampling,
        "run": run,
        "parsed_samples": samples,
        "field_magnitudes_T": magnitudes,
    }
    evidence_path = output_root / "fem_smoke_evidence.json"
    evidence_path.write_text(
        json.dumps(evidence, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"REAL_FEM_EXECUTED: {evidence_path}")
    print(f"Mesh SHA-256: {run['mesh']['sha256']}")
    print(f"GetDP library SHA-256: {evidence['official_getdp_library']['sha256']}")
    print(f"Parsed B vectors (T): {samples['predicted_B_T']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
