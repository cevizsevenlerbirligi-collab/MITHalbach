"""Run four real GetDP P2 mesh levels, an analytic prism comparison and an air-domain sensitivity test."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from mithalbach.dipole import MU0
from mithalbach.fem_backend import (
    parse_getdp_point_samples,
    run_getdp_case,
    write_getdp_point_sampling_deck,
)
from mithalbach.fem_case import write_cuboid_getdp_case
from mithalbach.fem_validation import evaluate_mesh_refinement
from mithalbach.prism_analytic import field as analytic_prism_field


POINTS_M = [
    [0.020, 0.002, 0.003],
    [-0.020, 0.002, 0.003],
    [0.002, 0.020, 0.003],
]
MEASUREMENT_IDS = ["REF-XP", "REF-XN", "REF-YP"]
DIMENSIONS_M = (0.01, 0.01, 0.01)
CENTER_M = (0.0, 0.0, 0.0)
REMANENCE_T = 1.2
MU_R = 1.0
PADDING_M = 0.30

# These criteria are fixed before inspecting this run's results.
MAX_MESH_CHANGE_RELATIVE = 0.03
MAX_ANALYTIC_RELATIVE_ERROR = 0.10
ABSOLUTE_TOLERANCE_T = 1e-5
MAX_AIR_DOMAIN_CHANGE_RELATIVE = 0.02


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def command_output(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return (result.stdout + result.stderr).strip()


def locate_getdp_library() -> Path:
    roots = [Path("/usr/share/doc/getdp"), Path("/usr/local/share/getdp")]
    matches = []
    for root in roots:
        if root.exists():
            matches.extend(root.rglob("Lib_Magnetostatics_a_phi.pro"))
    if not matches:
        raise FileNotFoundError("Official GetDP Lib_Magnetostatics_a_phi.pro not found")
    matches.sort(key=lambda path: ("/templates/" not in path.as_posix(), len(path.as_posix())))
    return matches[0]


def validate_msh_physical_groups(mesh_path: Path) -> dict:
    lines = mesh_path.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index("$Entities") + 1
        end = lines.index("$EndEntities")
    except ValueError as exc:
        raise RuntimeError("Missing MSH4 $Entities section") from exc
    entities = lines[start:end]
    counts = [int(value) for value in entities[0].split()]
    if len(counts) != 4:
        raise RuntimeError("Invalid MSH4 entity-count header")
    n_points, n_curves, n_surfaces, n_volumes = counts
    surface_start = 1 + n_points + n_curves
    volume_start = surface_start + n_surfaces
    if volume_start + n_volumes != len(entities):
        raise RuntimeError("MSH4 entity section length mismatch")

    def record(line: str) -> tuple[int, list[int]]:
        fields = line.split()
        if len(fields) < 8:
            raise RuntimeError(f"Malformed MSH4 entity: {line}")
        tag = int(fields[0])
        number_of_groups = int(fields[7])
        if len(fields) < 8 + number_of_groups:
            raise RuntimeError(f"Truncated MSH4 entity: {line}")
        return tag, [int(value) for value in fields[8:8 + number_of_groups]]

    surfaces = [record(line) for line in entities[surface_start:volume_start]]
    volumes = [record(line) for line in entities[volume_start:volume_start + n_volumes]]
    magnet = [tag for tag, groups in volumes if 1 in groups]
    air = [tag for tag, groups in volumes if 2 in groups]
    outer = [tag for tag, groups in surfaces if 3 in groups]
    negative_outer = [tag for tag, groups in surfaces if -3 in groups]
    if not magnet or not air or len(outer) != 6 or negative_outer:
        raise RuntimeError(
            "Invalid physical groups: "
            f"magnet={magnet}, air={air}, outer={outer}, negative_outer={negative_outer}"
        )
    return {
        "status": "PASS",
        "magnet_volume_entities": magnet,
        "air_volume_entities": air,
        "outer_boundary_surface_entities": outer,
        "outer_boundary_surface_count": len(outer),
    }


def run_case(
    root: Path,
    name: str,
    magnet_mesh_size_m: float,
    air_mesh_size_m: float,
    air_padding_m: float,
    near_mesh_size_m: float,
    element_order: int,
    gmsh: str,
    getdp: str,
    library_source: Path,
) -> dict:
    case = root / name
    case.mkdir(parents=True, exist_ok=True)
    library_copy = case / "Lib_Magnetostatics_a_phi.pro"
    shutil.copy2(library_source, library_copy)
    source_library_sha256 = sha256(library_source)
    integration_extension = "not_required_for_linear_elements"
    if element_order == 2:
        library_text = library_copy.read_text(encoding="utf-8")
        if "GeoElement Tetrahedron2" in library_text or "GeoElement Triangle2" in library_text:
            raise RuntimeError("Quadratic integration rules already exist; refusing duplicate patch")
        tetra_pattern = re.compile(r"(\{\s*GeoElement Tetrahedron;\s*NumberOfPoints\s+\d+;\s*\})")
        triangle_pattern = re.compile(r"(\{\s*GeoElement Triangle;\s*NumberOfPoints\s+\d+;\s*\})")
        if len(tetra_pattern.findall(library_text)) != 1 or len(triangle_pattern.findall(library_text)) != 1:
            raise RuntimeError("Unexpected official GetDP integration template; refusing unsafe patch")
        library_text = tetra_pattern.sub(r"\1\n          { GeoElement Tetrahedron2; NumberOfPoints 15; }", library_text, count=1)
        library_text = triangle_pattern.sub(r"\1\n          { GeoElement Triangle2; NumberOfPoints 6; }", library_text, count=1)
        library_copy.write_text(library_text, encoding="utf-8")
        integration_extension = "added 6-point Triangle2 and 15-point Tetrahedron2 Gauss rules to case-local library copy"

    model = write_cuboid_getdp_case(
        case,
        dimensions_m=DIMENSIONS_M,
        center_m=CENTER_M,
        remanence_vector_T=(REMANENCE_T, 0.0, 0.0),
        relative_permeability=MU_R,
        air_padding_m=air_padding_m,
        magnet_mesh_size_m=magnet_mesh_size_m,
        air_mesh_size_m=air_mesh_size_m,
        near_mesh_size_m=near_mesh_size_m,
        element_order=element_order,
    )
    sampling = write_getdp_point_sampling_deck(
        case,
        source_model_file="cuboid.pro",
        output_model_file="cuboid_samples.pro",
        points_m=POINTS_M,
        measurement_ids=MEASUREMENT_IDS,
    )
    run = run_getdp_case(
        case_directory=case,
        geometry_file="cuboid.geo",
        model_file="cuboid_samples.pro",
        resolution_id="Magnetostatics_phi",
        post_operation_id="MITHalbachPointSamples",
        expected_outputs=sampling["expected_output_files"],
        mesh_file="case.msh",
        gmsh_command=[gmsh],
        getdp_command=[getdp],
        timeout_seconds=300.0,
        max_mesh_size_mb=256.0,
    )
    groups = validate_msh_physical_groups(case / "case.msh")
    samples = parse_getdp_point_samples(
        case, MEASUREMENT_IDS, POINTS_M, coordinate_tolerance_m=1e-8
    )
    vectors = np.asarray(samples["predicted_B_T"], dtype=float)
    if not np.all(np.isfinite(vectors)) or np.any(np.linalg.norm(vectors, axis=1) <= 1e-10):
        raise RuntimeError(f"{name}: invalid zero/non-finite B samples: {vectors.tolist()}")

    return {
        "name": name,
        "characteristic_size_m": near_mesh_size_m,
        "magnet_mesh_size_m": magnet_mesh_size_m,
        "near_mesh_size_m": near_mesh_size_m,
        "air_mesh_size_m": air_mesh_size_m,
        "element_order": element_order,
        "air_padding_m": air_padding_m,
        "model_generation": model,
        "mesh_group_validation": groups,
        "run": run,
        "samples": samples,
        "getdp_library_source_sha256": source_library_sha256,
        "getdp_library_runtime_sha256": sha256(library_copy),
        "getdp_integration_extension": integration_extension,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artifacts/fem-refinement")
    args = parser.parse_args()

    gmsh = shutil.which("gmsh")
    getdp = shutil.which("getdp")
    if not gmsh or not getdp:
        raise FileNotFoundError("gmsh and getdp must both be installed")
    root = Path(args.output).resolve()
    root.mkdir(parents=True, exist_ok=True)
    library = locate_getdp_library()

    level_specs = [
        ("coarse", 0.0050, 0.0300, 0.0100),
        ("medium", 0.0025, 0.0300, 0.0050),
        ("fine", 0.00125, 0.0300, 0.0025),
        ("ultra_fine", 0.00075, 0.0300, 0.0015),
    ]
    levels = [
        run_case(root, name, h_mag, h_air, PADDING_M, h_near, 2, gmsh, getdp, library)
        for name, h_mag, h_air, h_near in level_specs
    ]

    magnetization = [REMANENCE_T / MU0, 0.0, 0.0]
    analytic = analytic_prism_field(
        POINTS_M, CENTER_M, DIMENSIONS_M, magnetization
    )
    mesh_validation = evaluate_mesh_refinement(
        [
            {
                "name": item["name"],
                "characteristic_size_m": item["characteristic_size_m"],
                "points_m": item["samples"]["points_m"],
                "predicted_B_T": item["samples"]["predicted_B_T"],
            }
            for item in levels
        ],
        analytic.tolist(),
        analytic_points_m=POINTS_M,
        relative_permeability=MU_R,
        max_mesh_change_relative=MAX_MESH_CHANGE_RELATIVE,
        max_analytic_relative_error=MAX_ANALYTIC_RELATIVE_ERROR,
        absolute_tolerance_T=ABSOLUTE_TOLERANCE_T,
        coordinate_tolerance_m=1e-8,
    )

    # Isolate outer-boundary truncation: same fine mesh sizes, larger air box.
    larger_domain = run_case(
        root,
        "fine_larger_air_domain",
        magnet_mesh_size_m=level_specs[-1][1],
        air_mesh_size_m=level_specs[-1][2],
        air_padding_m=0.35,
        near_mesh_size_m=level_specs[-1][3],
        element_order=2,
        gmsh=gmsh,
        getdp=getdp,
        library_source=library,
    )
    fine_B = np.asarray(levels[-1]["samples"]["predicted_B_T"], dtype=float)
    larger_B = np.asarray(larger_domain["samples"]["predicted_B_T"], dtype=float)
    delta = np.linalg.norm(larger_B - fine_B, axis=1)
    denominator = np.maximum(np.linalg.norm(larger_B, axis=1), ABSOLUTE_TOLERANCE_T)
    relative_changes = delta / denominator
    max_air_change = float(np.max(relative_changes))
    air_domain_pass = max_air_change <= MAX_AIR_DOMAIN_CHANGE_RELATIVE

    tool_versions = {
        "gmsh": command_output([gmsh, "-version"]),
        "getdp": command_output([getdp, "-version"]),
        "packages": command_output(
            ["dpkg-query", "-W", "-f=${Package}=${Version}\\n", "gmsh", "getdp"]
        ),
    }
    report = {
        "schema_version": 1,
        "evidence_status": "REAL_FEM_REFINEMENT_AND_ANALYTIC_COMPARISON",
        "git_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip(),
        "tool_versions": tool_versions,
        "official_getdp_library": {
            "source_path": str(library),
            "source_sha256": sha256(library),
            "runtime_extension": "case-local Triangle2 6-point and Tetrahedron2 15-point Gauss rules",
        },
        "fixed_physics": {
            "dimensions_m": list(DIMENSIONS_M),
            "center_m": list(CENTER_M),
            "remanence_T": REMANENCE_T,
            "relative_permeability": MU_R,
            "air_padding_for_mesh_refinement_m": PADDING_M,
            "element_order": 2,
            "sample_points_m": POINTS_M,
        },
        "preregistered_criteria": {
            "max_mesh_change_relative": MAX_MESH_CHANGE_RELATIVE,
            "max_analytic_relative_error": MAX_ANALYTIC_RELATIVE_ERROR,
            "absolute_tolerance_T": ABSOLUTE_TOLERANCE_T,
            "max_air_domain_change_relative": MAX_AIR_DOMAIN_CHANGE_RELATIVE,
        },
        "mesh_refinement_validation": mesh_validation,
        "analytic_B_T": analytic.tolist(),
        "mesh_levels": levels,
        "air_domain_sensitivity": {
            "baseline_padding_m": PADDING_M,
            "larger_padding_m": 0.35,
            "baseline_B_T": fine_B.tolist(),
            "larger_domain_B_T": larger_B.tolist(),
            "per_point_relative_change": relative_changes.tolist(),
            "max_relative_change": max_air_change,
            "status": "PASS" if air_domain_pass else "FAIL",
            "larger_domain_run": larger_domain,
        },
    }
    overall_pass = (
        mesh_validation["overall_gate"] == "PASS" and air_domain_pass
    )
    report["overall_gate"] = "PASS" if overall_pass else "FAIL"
    report_path = root / "fem_refinement_evidence.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"FEM_REFINEMENT_EVIDENCE: {report_path}")
    print(f"Mesh gate: {mesh_validation['mesh_convergence_gate']['status']}")
    print(f"Analytic gate: {mesh_validation['analytic_benchmark_gate']['status']}")
    print(f"Air-domain gate: {report['air_domain_sensitivity']['status']}")
    print(f"Overall gate: {report['overall_gate']}")
    print(f"Analytic B (T): {analytic.tolist()}")
    print(f"Fine FEM B (T): {fine_B.tolist()}")
    return 0 if overall_pass else 1


if __name__ == "__main__":
    sys.exit(main())
