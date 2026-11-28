"""Measure representative workloads and process-tree peak RSS on the machine running this script.

Install the optional benchmark dependency first:
    python -m pip install -e ".[benchmark]"
Run from the repository root:
    python scripts/benchmark_target_machine.py --output results/target-machine-benchmark.json

A hosted CI result is not a target-laptop measurement. The output records the
machine identity and does not assign a performance PASS without preregistered
hardware-specific limits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    "analytic_single_2048",
    "surface_single_128",
    "volume_single_64",
    "halbach_16mag_512",
    "halbach_region_metrics",
    "joint_uncertainty_mc_1000",
    "fem_smoke",
)


def _digest(value) -> str:
    if isinstance(value, np.ndarray):
        payload = np.ascontiguousarray(value).tobytes()
    else:
        payload = json.dumps(value, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _exterior_points(count: int, rng: np.random.Generator) -> np.ndarray:
    directions = rng.normal(size=(count, 3))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    radii = rng.uniform(0.015, 0.060, size=count)
    return directions * radii[:, None]


def _halbach_inputs():
    config = json.loads((ROOT / "config/halbach.example.json").read_text(encoding="utf-8"))
    regions = json.loads((ROOT / "config/regions.example.json").read_text(encoding="utf-8"))
    from mithalbach.halbach import generate_system
    return generate_system(config["rings"]), regions


def _run_case(name: str) -> dict:
    rng = np.random.default_rng(20261128)
    center = np.zeros(3)
    dimensions = np.array([0.010, 0.010, 0.010])
    magnetization = np.array([0.0, 0.0, 8.0e5])

    if name == "analytic_single_2048":
        from mithalbach.prism_analytic import field
        points = _exterior_points(2048, rng)
        result = field(points, center, dimensions, magnetization)
        return {"workload": {"solver": "closed_form_prism", "points": 2048},
                "output_shape": list(result.shape), "output_digest": _digest(result)}
    if name == "surface_single_128":
        from mithalbach.prism import field
        points = _exterior_points(128, rng)
        result = field(points, center, dimensions, magnetization, order=12)
        return {"workload": {"solver": "surface_quadrature", "points": 128, "order": 12},
                "output_shape": list(result.shape), "output_digest": _digest(result)}
    if name == "volume_single_64":
        from mithalbach.prism_volume import field
        points = _exterior_points(64, rng)
        result = field(points, center, dimensions, magnetization, order=12)
        return {"workload": {"solver": "volume_integral", "points": 64, "order": 12},
                "output_shape": list(result.shape), "output_digest": _digest(result)}
    if name == "halbach_16mag_512":
        from mithalbach.halbach import cylindrical_grid
        from mithalbach.multimagnet import field
        magnets, _ = _halbach_inputs()
        points, _, _ = cylindrical_grid(0.0, 0.02, -0.004, 0.004, 4, 32, 4)
        points = points[:512] if len(points) >= 512 else np.resize(points, (512, 3))
        result = field(points, magnets, solver="analytic")
        return {"workload": {"solver": "analytic_multi_magnet", "magnets": len(magnets), "points": len(points)},
                "output_shape": list(result.shape), "output_digest": _digest(result)}
    if name == "halbach_region_metrics":
        from mithalbach.halbach import evaluate_regions
        magnets, regions = _halbach_inputs()
        result = evaluate_regions(
            magnets, regions["target_region"], regions["leakage_region"],
            solver="analytic", target_resolution=(3, 12, 3),
            leakage_resolution=(3, 12, 3),
        )
        return {"workload": {"solver": "analytic_halbach_regions", "magnets": len(magnets),
                             "target_resolution": [3, 12, 3], "leakage_resolution": [3, 12, 3]},
                "output_digest": _digest(result)}
    if name == "joint_uncertainty_mc_1000":
        from mithalbach.joint_uncertainty import propagate_joint_monte_carlo
        namespace = runpy.run_path(str(ROOT / "scripts/run_joint_uncertainty_verification.py"))
        spec = namespace["build_spec"]()
        result = propagate_joint_monte_carlo(
            namespace["predictor"], spec, sample_count=1000, seed=20261128,
        )
        return {"workload": {"solver": "joint_correlated_monte_carlo", "variables": 12, "samples": 1000},
                "valid_fraction": result["valid_fraction"],
                "output_digest": _digest(result["field_mean_T"])}
    if name == "fem_smoke":
        gmsh, getdp = shutil.which("gmsh"), shutil.which("getdp")
        if not gmsh or not getdp:
            return {"status": "SKIPPED_TOOLCHAIN_MISSING",
                    "workload": {"required_tools": ["gmsh", "getdp"]}}
        with tempfile.TemporaryDirectory(prefix="mithalbach-fem-benchmark-") as directory:
            command = [
                sys.executable, str(ROOT / "scripts/run_fem_smoke.py"),
                "--output", str(Path(directory) / "fem-smoke"),
            ]
            completed = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True, timeout=600,
            )
            if completed.returncode != 0:
                raise RuntimeError(
                    "FEM smoke failed: " + (completed.stderr[-3000:] or completed.stdout[-3000:])
                )
            return {"workload": {"solver": "real_gmsh_getdp_smoke", "gmsh": gmsh, "getdp": getdp},
                    "stdout_tail": completed.stdout[-2000:],
                    "output_digest": _digest(completed.stdout)}
    raise ValueError(f"Unknown benchmark case: {name}")


def _worker(name: str) -> int:
    started = time.perf_counter()
    try:
        result = _run_case(name)
        result.update({
            "case": name,
            "status": result.get("status", "COMPLETED"),
            "wall_seconds": time.perf_counter() - started,
        })
        print("BENCH_RESULT_JSON=" + json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except Exception as exc:
        result = {
            "case": name, "status": "FAILED",
            "wall_seconds": time.perf_counter() - started,
            "error_type": type(exc).__name__, "error": str(exc),
        }
        print("BENCH_RESULT_JSON=" + json.dumps(result, sort_keys=True, allow_nan=False))
        return 1


def _tree_rss(process: psutil.Process) -> int:
    total = 0
    for item in [process, *process.children(recursive=True)]:
        try:
            total += item.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return total


def _run_measured_case(name: str, timeout_seconds: float) -> dict:
    command = [sys.executable, str(Path(__file__).resolve()), "--worker-case", name]
    # Redirect to temporary files instead of PIPEs: a verbose child process must
    # never block because the parent is sampling memory rather than draining pipes.
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as stdout_file, \
         tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as stderr_file:
        process = subprocess.Popen(
            command, cwd=ROOT, stdout=stdout_file, stderr=stderr_file, text=True,
        )
        monitored = psutil.Process(process.pid)
        peak_rss = 0
        started = time.perf_counter()
        timed_out = False
        while process.poll() is None:
            try:
                peak_rss = max(peak_rss, _tree_rss(monitored))
            except psutil.NoSuchProcess:
                break
            if time.perf_counter() - started > timeout_seconds:
                timed_out = True
                try:
                    for child in monitored.children(recursive=True):
                        child.kill()
                    monitored.kill()
                except psutil.Error:
                    pass
                break
            time.sleep(0.05)
        process.wait()
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout, stderr = stdout_file.read(), stderr_file.read()
    if timed_out:
        return {"case": name, "status": "TIMEOUT", "timeout_seconds": timeout_seconds,
                "peak_process_tree_rss_bytes": peak_rss, "stderr_tail": stderr[-2000:]}
    marker = next((line[len("BENCH_RESULT_JSON="):] for line in stdout.splitlines()
                   if line.startswith("BENCH_RESULT_JSON=")), None)
    if marker is None:
        return {"case": name, "status": "FAILED", "exit_code": process.returncode,
                "peak_process_tree_rss_bytes": peak_rss, "stdout_tail": stdout[-2000:],
                "stderr_tail": stderr[-2000:]}
    result = json.loads(marker)
    result["exit_code"] = process.returncode
    result["peak_process_tree_rss_bytes"] = peak_rss
    result["memory_measurement"] = "psutil sampled sum of worker and descendant RSS every 50 ms"
    if stderr:
        result["stderr_tail"] = stderr[-1000:]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="results/target-machine-benchmark.json")
    parser.add_argument("--timeout-seconds", type=float, default=600.0)
    parser.add_argument("--worker-case", choices=CASES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.timeout_seconds <= 0:
        parser.error("--timeout-seconds must be greater than zero")
    if args.worker_case:
        return _worker(args.worker_case)

    os.chdir(ROOT)
    git_branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, capture_output=True,
        text=True, check=True,
    ).stdout.strip()
    if git_branch != "virtual-lab-development":
        parser.error(
            "target-machine benchmark must run on the authorized "
            "virtual-lab-development branch"
        )
    output = Path(args.output)
    if output.exists():
        parser.error(
            f"refusing to overwrite existing benchmark evidence: {output}; "
            "choose a new output filename"
        )
    git_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
        text=True, check=True,
    ).stdout.strip()
    git_status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True,
        text=True, check=True,
    ).stdout
    system = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "logical_cpu_count": os.cpu_count(),
        "python": sys.version,
        "numpy": np.__version__,
        "psutil": psutil.__version__,
        "total_ram_bytes": psutil.virtual_memory().total,
        "available_ram_bytes_at_start": psutil.virtual_memory().available,
    }
    results = [
        _run_measured_case(name, args.timeout_seconds)
        for name in CASES
    ]
    report = {
        "schema_version": 1,
        "evidence_status": "MEASURED_MACHINE_BENCHMARK",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit,
        "git_branch": git_branch,
        "git_worktree_clean_at_start": not bool(git_status.strip()),
        "system": system,
        "method": {
            "timing": "wall-clock perf_counter measured inside each isolated worker",
            "memory": "psutil process-tree RSS sampled by parent every 50 ms",
            "limits": "No hardware-specific pass/fail thresholds are assigned by this measurement harness.",
        },
        "cases": results,
        "all_completed_or_explicitly_skipped": all(
            row["status"] in {"COMPLETED", "SKIPPED_TOOLCHAIN_MISSING"} for row in results
        ),
        "limitations": [
            "A benchmark run on GitHub-hosted CI is not a benchmark of the target Windows laptop.",
            "No thermal, fan-speed or power telemetry is sampled by this harness.",
            "RSS sampling can miss very short-lived peaks between samples.",
            "FEM smoke is skipped when Gmsh or GetDP is unavailable; skipped is not a pass.",
            "Workload sizes are pilot workloads, not a claim of maximum supported problem size.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation preserves earlier measurement evidence; never overwrite.
    with output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(f"BENCHMARK_REPORT: {output}")
    print(f"Git: {git_branch}@{git_commit} | worktree_clean_at_start={not bool(git_status.strip())}")
    print(f"Machine: {system['platform']} | RAM: {system['total_ram_bytes'] / 2**30:.2f} GiB | CPUs: {system['logical_cpu_count']}")
    for row in results:
        rss = row.get("peak_process_tree_rss_bytes")
        rss_text = "n/a" if rss is None else f"{rss / 2**20:.1f} MiB"
        print(f"{row['case']}: {row['status']} | {row.get('wall_seconds', 0):.3f} s | peak RSS {rss_text}")
    return 0 if report["all_completed_or_explicitly_skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
