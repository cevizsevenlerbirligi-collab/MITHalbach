"""Sample one complete magnetic-gear load-angle cycle on an aligned 2-D mesh.

This is a static load-angle sweep, not a time-domain simulation. Fourteen
samples are a screening resolution only; they do not certify high-order
torque ripple or a continuous-cycle maximum.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

from mithalbach.polar_field_2d import (
    build_polar_material_map,
    maxwell_stress_torque,
    prepare_polar_operator,
    solve_polar_vector_potential,
)
from mithalbach.torque_metrics import periodic_torque_metrics

ROOT = Path(__file__).resolve().parents[1]
AXIS_PATH = ROOT / "scripts" / "run_cmg_axis_separated_convergence.py"
SPEC = importlib.util.spec_from_file_location("cmg_axis_sweep_helpers", AXIS_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load CMG shared helpers")
AXIS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AXIS)

CASE_PATH = ROOT / "data" / "javanmardi_2024_reference_case.json"
R_MAX_M = 0.100
RADIAL_CELLS = 400
ANGULAR_CELLS = 1400
SAMPLE_COUNT = 14
BASE_INNER_PHASE_CELL = 22
INNER_PHASE_STEP_CELLS = 50
TOLERANCE = 1e-8
MAX_ITERATIONS = 15000
AXIAL_LENGTH_M = 1.0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    case_bytes = CASE_PATH.read_bytes()
    case = json.loads(case_bytes)
    samples = []
    reference_mu = None
    prepared_operator = None

    for index in range(SAMPLE_COUNT):
        phase_cell = BASE_INNER_PHASE_CELL + index * INNER_PHASE_STEP_CELLS
        theta_inner = phase_cell * 2.0 * math.pi / ANGULAR_CELLS
        theta_outer = 0.0
        theta_modulator = 0.0
        load_angle = (
            2.0 * theta_inner
            + 5.0 * theta_outer
            - 7.0 * theta_modulator
        ) % (2.0 * math.pi)

        sectors, metadata = AXIS.build_javanmardi_2024_sectors(
            case,
            R_MAX_M,
            inner_rotor_angle_rad=theta_inner,
            outer_rotor_angle_rad=theta_outer,
            modulator_phase_rad=theta_modulator,
        )
        angular_alignment = AXIS.angular_boundary_alignment_residuals(
            sectors, ANGULAR_CELLS
        )
        AXIS.require(
            bool(angular_alignment)
            and max(angular_alignment.values()) <= 1e-10,
            f"sector edges are not aligned at phase sample {index}",
        )

        material = build_polar_material_map(
            R_MAX_M, RADIAL_CELLS, ANGULAR_CELLS, sectors
        )
        if reference_mu is None:
            reference_mu = material["mu_r"].copy()
            prepared_operator = prepare_polar_operator(
                material["mu_r"], R_MAX_M
            )
        else:
            AXIS.require(
                np.array_equal(reference_mu, material["mu_r"]),
                "permeability map changed during the phase sweep; prepared operator is invalid",
            )

        stencil_audit = {
            gap: [
                AXIS.air_gradient_stencil_indices(material, radius)
                for radius in radii
            ]
            for gap, radii in AXIS.CONTOURS_M.items()
        }
        solution = solve_polar_vector_potential(
            material["mu_r"],
            material["remanence_radial_t"],
            material["remanence_tangential_t"],
            R_MAX_M,
            relative_tolerance=TOLERANCE,
            max_iterations=MAX_ITERATIONS,
            prepared_operator=prepared_operator,
        )
        AXIS.require(solution["converged"], f"PCG did not converge at phase sample {index}")
        AXIS.require(
            math.isfinite(solution["relative_residual"]),
            f"PCG residual is non-finite at phase sample {index}",
        )

        gap_torques = {}
        for gap, radii in AXIS.CONTOURS_M.items():
            contour_values = []
            for radius in radii:
                torque = float(maxwell_stress_torque(
                    solution, radius, AXIAL_LENGTH_M
                )["torque_z_Nm"])
                AXIS.require(math.isfinite(torque), "non-finite contour torque")
                contour_values.append(torque)
            gap_torques[gap] = {
                "contour_torques_Nm": contour_values,
                "mean_enclosed_torque_Nm": float(np.mean(contour_values)),
                "relative_contour_spread": AXIS.relative_spread(contour_values),
            }

        tau_inner = gap_torques["inner"]["mean_enclosed_torque_Nm"]
        tau_outer = gap_torques["outer"]["mean_enclosed_torque_Nm"]
        samples.append({
            "sample_index": index,
            "inner_phase_cell": phase_cell,
            "inner_rotor_phase_rad": theta_inner,
            "outer_rotor_phase_rad": theta_outer,
            "modulator_phase_rad": theta_modulator,
            "load_angle_rad": load_angle,
            "pcg_iterations": solution["iterations"],
            "pcg_relative_residual": solution["relative_residual"],
            "inner_enclosed_torque_Nm": tau_inner,
            "outer_enclosed_torque_Nm": tau_outer,
            "inner_rotor_torque_Nm": tau_inner,
            "outer_rotor_torque_Nm": -tau_outer,
            "stationary_modulator_reaction_Nm": tau_outer - tau_inner,
            "gap_torques": gap_torques,
            "air_only_gradient_stencil_preflight": stencil_audit,
        })

    # Evaluate each torque channel over one full generalized load-angle cycle.
    metrics = {}
    channels = {
        "inner_rotor": [x["inner_rotor_torque_Nm"] for x in samples],
        "outer_rotor": [x["outer_rotor_torque_Nm"] for x in samples],
        "stationary_modulator_reaction": [
            x["stationary_modulator_reaction_Nm"] for x in samples
        ],
    }
    angles = [x["load_angle_rad"] for x in samples]
    for name, values in channels.items():
        metrics[name] = periodic_torque_metrics(angles, values, period_rad=2.0 * math.pi)

    report = {
        "schema_version": 1,
        "study": "CMG static load-angle screening sweep",
        "evidence_status": "SCREENING_SWEEP_OUTPUT_NOT_YET_REVIEWED",
        "case_sha256": hashlib.sha256(case_bytes).hexdigest(),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "solver_sha256": sha256(ROOT / "src" / "mithalbach" / "polar_field_2d.py"),
        "geometry_builder_sha256": sha256(ROOT / "src" / "mithalbach" / "gear_benchmarks.py"),
        "torque_metrics_sha256": sha256(ROOT / "src" / "mithalbach" / "torque_metrics.py"),
        "grid": {
            "r_max_m": R_MAX_M,
            "radial_cells": RADIAL_CELLS,
            "angular_cells": ANGULAR_CELLS,
            "dr_m": R_MAX_M / RADIAL_CELLS,
            "dtheta_rad": 2.0 * math.pi / ANGULAR_CELLS,
        },
        "kinematics": {
            "inner_pole_pairs": 2,
            "outer_pole_pairs": 5,
            "modulator_teeth": 7,
            "generalized_load_angle_rad": "2*theta_inner + 5*theta_outer - 7*theta_modulator",
            "sample_count": SAMPLE_COUNT,
            "period_rad": 2.0 * math.pi,
            "maximum_angular_gap_rad": 2.0 * math.pi / SAMPLE_COUNT,
            "phase_step_cells": INNER_PHASE_STEP_CELLS,
        },
        "model_scope": [
            "static magnetostatic phase sweep; not a time-domain motion simulation",
            "radial-alternating PM magnetization is assumed, not source-confirmed",
            "outer rotor and modulator phases held at zero while inner phase is swept",
            "the 14-point sweep is screening resolution and may under-resolve high-order ripple",
            "axial length normalized to 1 m; source active length unspecified",
            "2-D linear isotropic model; no nonlinear B-H, recoil coupling, eddy currents or 3-D end effects",
            "no experimental validation",
        ],
        "samples": samples,
        "periodic_torque_metrics": metrics,
        "interpretation_warning": (
            "The load-angle sweep varies the static phase relation; it is not the "
            "synchronous time trajectory, along which generalized load angle is constant. "
            "Fourteen samples do not certify high-order torque ripple. Refine angular "
            "sampling if higher harmonics or narrow extrema are present."
        ),
    }
    out = ROOT / "artifacts" / "cmg_load_angle_sweep.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(out.relative_to(ROOT)),
        "runner_sha256": report["runner_sha256"],
        "grid": report["grid"],
        "samples": [
            {
                "index": x["sample_index"],
                "load_angle_rad": x["load_angle_rad"],
                "inner_rotor_torque_Nm": x["inner_rotor_torque_Nm"],
                "outer_rotor_torque_Nm": x["outer_rotor_torque_Nm"],
                "modulator_reaction_Nm": x["stationary_modulator_reaction_Nm"],
                "pcg_residual": x["pcg_relative_residual"],
            }
            for x in samples
        ],
        "periodic_torque_metrics": metrics,
    }, indent=2))


if __name__ == "__main__":
    main()
