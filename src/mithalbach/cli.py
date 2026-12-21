"""Command-line interface for the MITHalbach Analysis Engine."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .workflow import (calibrate, compare_models, evaluate, transfer, write_json,
                       evaluate_array_config, evaluate_halbach_config,
                       optimize_halbach_config)
from .reporting import generate_report
from .residual_plot import write_residual_map_from_result
from .gradient_plot import write_gradient_map_from_result
from .design_constraints import validate_halbach_design
from .halbach import generate_system, validate_halbach_config
from .resources import host_profile, plan_workload
from .fem_validation import evaluate_mesh_refinement
from .fem_case import write_cuboid_getdp_case
from .fem_backend import (run_getdp_case, write_getdp_point_sampling_deck,
                          parse_getdp_point_samples)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mithalbach", description="MITHalbach Analysis Engine")
    commands = parser.add_subparsers(dest="command", required=True)

    fit = commands.add_parser("fit", help="Fit calibration rows using a selected field model")
    fit.add_argument("--data", required=True)
    fit.add_argument("--magnet-config", required=True)
    fit.add_argument("--magnet-id", required=True)
    fit.add_argument("--model", choices=("point_dipole", "uniform_prism_exterior"),
                     default="point_dipole")
    covariance_group = fit.add_mutually_exclusive_group()
    covariance_group.add_argument(
        "--measurement-covariance",
        help="JSON full covariance for calibration B-field samples",
    )
    covariance_group.add_argument(
        "--eiv-covariance",
        help="JSON full joint XYZ-position/B-field covariance for latent-position calibration",
    )
    fit.add_argument("--out", required=True)

    ev = commands.add_parser("evaluate", help="Evaluate frozen parameters on validation/test rows")
    ev.add_argument("--data", required=True)
    ev.add_argument("--params", required=True)
    ev.add_argument("--magnet-id", required=True)
    ev.add_argument("--split", choices=("validation", "test"), required=True)
    ev.add_argument("--out", required=True)
    ev.add_argument(
        "--joint-uncertainty",
        help="JSON joint-covariance specification bound to the fitted parameters and selected rows",
    )
    ev.add_argument("--distance-bin-edges-m", nargs="+", type=float,
                    help="Optional increasing distance-bin edges from magnet center, in metres")

    cmp = commands.add_parser("compare", help="Compare two frozen models on identical held-out rows")
    cmp.add_argument("--data", required=True)
    cmp.add_argument("--params-a", required=True)
    cmp.add_argument("--params-b", required=True)
    cmp.add_argument("--magnet-id", required=True)
    cmp.add_argument("--split", choices=("validation", "test"), required=True)
    cmp.add_argument("--out", required=True)

    report = commands.add_parser("report", help="Build a Markdown report and reproducibility manifest")
    report.add_argument("--results", nargs="+", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--manifest-out", required=True)
    report.add_argument("--revision")
    report.add_argument("--note", action="append", default=[])

    tr = commands.add_parser("transfer", help="Evaluate A parameters on B without refitting")
    tr.add_argument("--data", required=True)
    tr.add_argument("--params", required=True)
    tr.add_argument("--magnet-config", required=True)
    tr.add_argument("--target-magnet-id", required=True)
    tr.add_argument("--mode", choices=("strict", "shared"), required=True)
    tr.add_argument("--split", choices=("validation", "test"), default="test")
    tr.add_argument("--out", required=True)
    tr.add_argument("--distance-bin-edges-m", nargs="+", type=float,
                    help="Optional increasing distance-bin edges from target magnet center, in metres")
    ev.add_argument("--spatial-bin-edges-x-m", nargs="+", type=float)
    ev.add_argument("--spatial-bin-edges-y-m", nargs="+", type=float)
    ev.add_argument("--spatial-bin-edges-z-m", nargs="+", type=float)
    tr.add_argument("--spatial-bin-edges-x-m", nargs="+", type=float)
    tr.add_argument("--spatial-bin-edges-y-m", nargs="+", type=float)
    tr.add_argument("--spatial-bin-edges-z-m", nargs="+", type=float)
    for command_parser in (ev, tr):
        command_parser.add_argument("--uncertainty-method", choices=("linearized", "monte_carlo"), default="linearized")
        command_parser.add_argument("--uncertainty-samples", type=int, default=1000)
        command_parser.add_argument("--uncertainty-seed", type=int, default=2026)

    array_field = commands.add_parser("array-field", help="Predict fields from a multi-magnet JSON system")
    array_field.add_argument("--config", required=True)
    array_field.add_argument("--points-csv", required=True)
    array_field.add_argument("--solver", choices=("analytic", "surface_quadrature", "volume_integral"), default="analytic")
    array_field.add_argument("--order", type=int, default=16)
    array_field.add_argument("--out", required=True)

    halbach_eval = commands.add_parser("halbach-evaluate", help="Evaluate target/leakage regions for a Halbach system")
    halbach_eval.add_argument("--config", required=True)
    halbach_eval.add_argument("--regions", required=True)
    halbach_eval.add_argument("--solver", choices=("analytic", "surface_quadrature", "volume_integral"), default="analytic")
    halbach_eval.add_argument("--order", type=int, default=16)
    halbach_eval.add_argument("--n-r", type=int, default=8)
    halbach_eval.add_argument("--n-phi", type=int, default=32)
    halbach_eval.add_argument("--n-z", type=int, default=8)
    halbach_eval.add_argument("--gradient-step-m", type=float)
    halbach_eval.add_argument("--out", required=True)

    halbach_opt = commands.add_parser("halbach-optimize", help="Optimize variable-angle Halbach rings")
    halbach_opt.add_argument("--config", required=True)
    halbach_opt.add_argument("--regions", required=True)
    halbach_opt.add_argument("--solver", choices=("analytic", "surface_quadrature", "volume_integral"), default="analytic")
    halbach_opt.add_argument("--order", type=int, default=16)
    halbach_opt.add_argument("--out", required=True)


    halbach_validate = commands.add_parser("halbach-validate", help="Run geometric and evaluation-domain preflight gates")
    halbach_validate.add_argument("--config", required=True)
    halbach_validate.add_argument("--regions", required=True)
    halbach_validate.add_argument("--n-r", type=int, default=8)
    halbach_validate.add_argument("--n-phi", type=int, default=32)
    halbach_validate.add_argument("--n-z", type=int, default=8)
    halbach_validate.add_argument("--out", required=True)

    plot_residuals = commands.add_parser("plot-residuals", help="Render coordinate-preserving SVG residual map")
    plot_residuals.add_argument("--input", required=True, help="Evaluation/transfer JSON result")
    plot_residuals.add_argument("--out", required=True, help="Output SVG path")
    plot_residuals.add_argument("--plane", choices=("xy", "xz", "yz"), default="xy")
    plot_residuals.add_argument("--component", choices=("norm", "bx", "by", "bz"), default="norm")
    plot_residuals.add_argument("--width", type=int, default=1000)
    plot_residuals.add_argument("--height", type=int, default=720)

    plot_gradients = commands.add_parser("plot-gradients", help="Render coordinate-resolved SVG field-gradient map")
    plot_gradients.add_argument("--input", required=True, help="Halbach evaluation JSON created with --gradient-step-m")
    plot_gradients.add_argument("--out", required=True, help="Output SVG path")
    plot_gradients.add_argument("--plane", choices=("xy", "xz", "yz"), default="xy")
    plot_gradients.add_argument("--component", choices=("frobenius_norm", "dBz_dz"), default="frobenius_norm")
    plot_gradients.add_argument("--width", type=int, default=1000)
    plot_gradients.add_argument("--height", type=int, default=720)

    resource_plan = commands.add_parser("resource-plan", help="Estimate solver and optimization workload")
    resource_plan.add_argument("--solver", choices=("analytic", "surface_quadrature", "volume_integral"), required=True)
    resource_plan.add_argument("--points", type=int, required=True)
    resource_plan.add_argument("--magnets", type=int, default=1)
    resource_plan.add_argument("--order", type=int, default=16)
    resource_plan.add_argument("--memory-budget-mb", type=float, default=128.0)
    resource_plan.add_argument("--mc-samples", type=int, default=1)
    resource_plan.add_argument("--optimizer-population", type=int, default=1)
    resource_plan.add_argument("--optimizer-generations", type=int, default=1)
    resource_plan.add_argument("--total-ram-gib", type=float)
    resource_plan.add_argument("--logical-cpus", type=int)
    resource_plan.add_argument("--out", required=True)

    fem_validate = commands.add_parser(
        "fem-validate",
        help="Evaluate parsed FEM mesh-refinement levels against an analytic cuboid benchmark",
    )
    fem_validate.add_argument("--input", required=True, help="JSON benchmark input")
    fem_validate.add_argument("--out", required=True, help="JSON validation result")


    fem_case = commands.add_parser("fem-case", help="Generate an axis-aligned cuboid GetDP/Gmsh case")
    fem_case.add_argument("--case-dir", required=True)
    fem_case.add_argument("--dimensions-m", nargs=3, type=float, required=True)
    fem_case.add_argument("--center-m", nargs=3, type=float, default=(0.0, 0.0, 0.0))
    fem_case.add_argument("--remanence-T", nargs=3, type=float, required=True)
    fem_case.add_argument("--mu-r", type=float, required=True)
    fem_case.add_argument("--air-padding-m", nargs=3, type=float, default=(0.05, 0.05, 0.05))
    fem_case.add_argument("--magnet-mesh-size-m", type=float, default=0.001)
    fem_case.add_argument("--air-mesh-size-m", type=float, default=0.005)
    fem_case.add_argument("--geometry-file", default="cuboid.geo")
    fem_case.add_argument("--model-file", default="cuboid.pro")
    fem_case.add_argument("--library-file", default="Lib_Magnetostatics_a_phi.pro")
    fem_case.add_argument("--out", required=True)

    fem_sample = commands.add_parser("fem-sample-deck", help="Add exact-point B sampling to a GetDP model")
    fem_sample.add_argument("--case-dir", required=True)
    fem_sample.add_argument("--source-model-file", required=True)
    fem_sample.add_argument("--output-model-file", default="cuboid_samples.pro")
    fem_sample.add_argument("--points-csv", required=True,
                            help="CSV columns: measurement_id,x_m,y_m,z_m")
    fem_sample.add_argument("--post-processing-id", default="Magnetostatics_phi")
    fem_sample.add_argument("--post-operation-id", default="MITHalbachPointSamples")
    fem_sample.add_argument("--field-quantity", default="b")
    fem_sample.add_argument("--post-file", default="mithalbach_point_samples.pro")
    fem_sample.add_argument("--output-directory", default="fem_samples")
    fem_sample.add_argument("--out", required=True)

    fem_run = commands.add_parser("fem-run", help="Run Gmsh/GetDP and parse exact-point B vectors")
    fem_run.add_argument("--case-dir", required=True)
    fem_run.add_argument("--geometry-file", default="cuboid.geo")
    fem_run.add_argument("--sampling-manifest", required=True)
    fem_run.add_argument("--resolution-id", default="Magnetostatics_phi")
    fem_run.add_argument("--mesh-file", default="case.msh")
    fem_run.add_argument("--gmsh-command", default="gmsh")
    fem_run.add_argument("--getdp-command", default="getdp")
    fem_run.add_argument("--timeout-seconds", type=float, default=300.0)
    fem_run.add_argument("--max-mesh-size-mb", type=float, default=64.0)
    fem_run.add_argument("--coordinate-tolerance-m", type=float, default=1e-9)
    fem_run.add_argument("--out", required=True)

    local_platform = commands.add_parser(
        "serve-local", help="Start the loopback-only local browser platform"
    )
    local_platform.add_argument("--port", type=int, default=8765)

    return parser

def _spatial_edges(args):
    values = [args.spatial_bin_edges_x_m, args.spatial_bin_edges_y_m, args.spatial_bin_edges_z_m]
    if all(value is None for value in values):
        return None
    if any(value is None for value in values):
        raise ValueError("Provide spatial bin edges for all three axes or none")
    return values


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "serve-local":
            from .local_platform import serve_local
            serve_local(args.port)
            return 0
        if args.command == "fem-case":
            case_dir = Path(args.case_dir)
            case_dir.mkdir(parents=True, exist_ok=True)
            result = write_cuboid_getdp_case(
                case_dir,
                dimensions_m=args.dimensions_m,
                center_m=args.center_m,
                remanence_vector_T=args.remanence_T,
                relative_permeability=args.mu_r,
                air_padding_m=args.air_padding_m,
                magnet_mesh_size_m=args.magnet_mesh_size_m,
                air_mesh_size_m=args.air_mesh_size_m,
                geometry_file=args.geometry_file,
                model_file=args.model_file,
                library_file=args.library_file,
            )
            write_json(result, args.out)
            print("Generated Gmsh/GetDP case in " + str(case_dir))
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "fem-sample-deck":
            points = []
            measurement_ids = []
            with open(args.points_csv, "r", newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                required = {"measurement_id", "x_m", "y_m", "z_m"}
                if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                    raise ValueError("points CSV must contain measurement_id,x_m,y_m,z_m")
                for row in reader:
                    if not row or not any(value for value in row.values() if value is not None):
                        continue
                    measurement_ids.append(row["measurement_id"].strip())
                    points.append([float(row["x_m"]), float(row["y_m"]), float(row["z_m"])])
            result = write_getdp_point_sampling_deck(
                args.case_dir, args.source_model_file, args.output_model_file,
                points, measurement_ids,
                post_processing_id=args.post_processing_id,
                post_operation_id=args.post_operation_id,
                field_quantity=args.field_quantity,
                post_file=args.post_file,
                output_directory=args.output_directory,
            )
            write_json(result, args.out)
            print("Generated exact-point GetDP sampling deck")
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "fem-run":
            sampling = json.loads(Path(args.sampling_manifest).read_text(encoding="utf-8"))
            process_result = run_getdp_case(
                args.case_dir, args.geometry_file, sampling["generated_model"],
                args.resolution_id, sampling["post_operation_id"],
                sampling["expected_output_files"],
                mesh_file=args.mesh_file, gmsh_command=args.gmsh_command,
                getdp_command=args.getdp_command,
                timeout_seconds=args.timeout_seconds,
                max_mesh_size_mb=args.max_mesh_size_mb,
            )
            field_result = parse_getdp_point_samples(
                args.case_dir, sampling["measurement_ids"], sampling["points_m"],
                output_directory=str(Path(sampling["expected_output_files"][0]).parent),
                coordinate_tolerance_m=args.coordinate_tolerance_m,
            )
            result = {
                "evidence_status": "EXTERNAL_FEM_RUN_AND_SAMPLES_PARSED",
                "process_run": process_result,
                "field_samples": field_result,
            }
            write_json(result, args.out)
            print("Completed external FEM process and parsed B-vector samples")
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "fem-validate":
            payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
            result = evaluate_mesh_refinement(
                payload["mesh_levels"],
                payload["analytic_B_T"],
                analytic_points_m=payload["analytic_points_m"],
                relative_permeability=payload["relative_permeability"],
                max_mesh_change_relative=payload["max_mesh_change_relative"],
                max_analytic_relative_error=payload["max_analytic_relative_error"],
                absolute_tolerance_T=payload["absolute_tolerance_T"],
                coordinate_tolerance_m=payload.get("coordinate_tolerance_m", 1e-10),
            )
            write_json(result, args.out)
            print("Wrote " + args.out)
            print("FEM benchmark gate: " + result["overall_gate"])
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "resource-plan":
            profile = host_profile(total_ram_gib=args.total_ram_gib, cpu_cores=args.logical_cpus)
            workload = plan_workload(
                args.solver, args.points, args.magnets, args.order,
                args.memory_budget_mb, args.mc_samples,
                args.optimizer_population, args.optimizer_generations,
            )
            result = {"evidence_status": "HEURISTIC_RESOURCE_PLAN",
                      "host_profile": profile, "workload": workload}
            write_json(result, args.out)
            print("Wrote " + args.out)
            print("Evidence status: " + result["evidence_status"])
            for warning in workload["warnings"]:
                print("WARNING: " + warning, file=sys.stderr)
            return 0
        if args.command == "plot-residuals":
            result = write_residual_map_from_result(
                args.input, args.out, plane=args.plane, component=args.component,
                width=args.width, height=args.height,
            )
            print("Wrote " + result["path"])
            print("SHA-256: " + result["sha256"])
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "plot-gradients":
            result = write_gradient_map_from_result(
                args.input, args.out, plane=args.plane, component=args.component,
                width=args.width, height=args.height,
            )
            print("Wrote " + result["path"])
            print("SHA-256: " + result["sha256"])
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "halbach-validate":
            config = json.loads(Path(args.config).read_text(encoding="utf-8"))
            validate_halbach_config(config)
            regions = json.loads(Path(args.regions).read_text(encoding="utf-8"))
            result = validate_halbach_design(
                config.get("rings"), regions.get("target_region"), regions.get("leakage_region"),
                target_resolution=(args.n_r, args.n_phi, args.n_z),
                leakage_resolution=(args.n_r, args.n_phi, args.n_z),
            )
            write_json(result, args.out)
            print("Design preflight passed; wrote " + args.out)
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "report":
            result = generate_report(
                args.results, args.out, args.manifest_out,
                code_revision=args.revision, notes=args.note,
            )
            print("Wrote " + result["report_path"])
            print("Wrote " + result["manifest_path"])
            print("Evidence status: " + result["evidence_status"])
            return 0
        if args.command == "array-field":
            result = evaluate_array_config(args.config, args.points_csv, args.solver, args.order)
        elif args.command == "halbach-evaluate":
            resolution = (args.n_r, args.n_phi, args.n_z)
            result = evaluate_halbach_config(
                args.config, args.regions, args.solver, args.order,
                target_resolution=resolution, leakage_resolution=resolution,
                gradient_step_m=args.gradient_step_m,
            )
        elif args.command == "halbach-optimize":
            result = optimize_halbach_config(args.config, args.regions, args.solver, args.order)
        elif args.command == "fit":
            result = calibrate(
                args.data, args.magnet_config, args.magnet_id, args.model,
                measurement_covariance_path=args.measurement_covariance,
                eiv_covariance_path=args.eiv_covariance,
            )
        elif args.command == "evaluate":
            result = evaluate(args.data, args.params, args.magnet_id, args.split,
                              args.distance_bin_edges_m, _spatial_edges(args), args.uncertainty_method,
                              args.uncertainty_samples, args.uncertainty_seed,
                              joint_uncertainty_path=args.joint_uncertainty)
        elif args.command == "compare":
            result = compare_models(args.data, args.params_a, args.params_b,
                                    args.magnet_id, args.split)
        else:
            result = transfer(args.data, args.params, args.magnet_config,
                              args.target_magnet_id, args.mode, args.split,
                              args.distance_bin_edges_m, _spatial_edges(args))
        write_json(result, args.out)
        print(f"Wrote {args.out}")
        print(f"Evidence status: {result['evidence_status']}")
        return 0
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
