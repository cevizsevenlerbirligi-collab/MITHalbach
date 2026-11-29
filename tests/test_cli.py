import json
import tempfile
import unittest
from pathlib import Path

from mithalbach import __version__

from mithalbach.cli import build_parser, _spatial_edges, main


class CliParserTests(unittest.TestCase):

    def test_fit_accepts_full_measurement_covariance_specification(self):
        args = build_parser().parse_args([
            "fit", "--data", "measurements.csv", "--magnet-config", "magnets.json",
            "--magnet-id", "A", "--eiv-covariance", "joint-covariance.json",
            "--out", "fit.json",
        ])
        self.assertEqual(args.command, "fit")
        self.assertEqual(args.eiv_covariance, "joint-covariance.json")

    def test_fit_rejects_both_covariance_modes(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args([
                "fit", "--data", "measurements.csv", "--magnet-config", "magnets.json",
                "--magnet-id", "A", "--measurement-covariance", "field-covariance.json",
                "--eiv-covariance", "joint-covariance.json", "--out", "fit.json",
            ])


    def test_fem_validate_cli_writes_benchmark_result(self):
        points = [[0.02, 0.0, 0.0], [0.0, 0.02, 0.0]]
        reference = [[0.1, 0.0, 0.0], [0.0, 0.1, 0.0]]
        levels = []
        for name, size, offset in (("coarse", 0.004, 1e-4),
                                   ("medium", 0.002, 1e-5),
                                   ("fine", 0.001, 1e-6)):
            levels.append({
                "name": name,
                "characteristic_size_m": size,
                "points_m": points,
                "predicted_B_T": [[x + offset, y, z] for x, y, z in reference],
            })
        payload = {
            "mesh_levels": levels,
            "analytic_B_T": reference,
            "analytic_points_m": points,
            "relative_permeability": 1.0,
            "max_mesh_change_relative": 1e-3,
            "max_analytic_relative_error": 1e-2,
            "absolute_tolerance_T": 1e-8,
        }
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.json"
            output_path = Path(directory) / "output.json"
            input_path.write_text(json.dumps(payload), encoding="utf-8")
            result = main(["fem-validate", "--input", str(input_path), "--out", str(output_path)])
            self.assertEqual(result, 0)
            written = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(written["overall_gate"], "PASS")

    def test_fem_case_sample_and_run_commands_parse(self):
        case_args = build_parser().parse_args([
            "fem-case", "--case-dir", "cases/cubeA",
            "--dimensions-m", "0.01", "0.01", "0.01",
            "--remanence-T", "1.45", "0", "0", "--mu-r", "1.0",
            "--out", "cases/cubeA/model.json",
        ])
        self.assertEqual(case_args.command, "fem-case")
        sample_args = build_parser().parse_args([
            "fem-sample-deck", "--case-dir", "cases/cubeA",
            "--source-model-file", "cuboid.pro",
            "--points-csv", "points.csv", "--out", "sampling.json",
        ])
        self.assertEqual(sample_args.command, "fem-sample-deck")
        run_args = build_parser().parse_args([
            "fem-run", "--case-dir", "cases/cubeA",
            "--sampling-manifest", "sampling.json", "--out", "fem.json",
        ])
        self.assertEqual(run_args.command, "fem-run")

    def test_resource_plan_command(self):
        args = build_parser().parse_args([
            "resource-plan", "--solver", "surface_quadrature",
            "--points", "2048", "--magnets", "16", "--order", "16",
            "--memory-budget-mb", "128", "--mc-samples", "100",
            "--optimizer-population", "12", "--optimizer-generations", "20",
            "--total-ram-gib", "8", "--logical-cpus", "8", "--out", "plan.json",
        ])
        self.assertEqual(args.command, "resource-plan")
        self.assertEqual(args.points, 2048)
        self.assertEqual(args.total_ram_gib, 8.0)
        self.assertEqual(args.logical_cpus, 8)

    def test_halbach_validate_command(self):
        args = build_parser().parse_args([
            "halbach-validate", "--config", "array.json", "--regions", "regions.json",
            "--n-r", "3", "--n-phi", "12", "--n-z", "3", "--out", "preflight.json",
        ])
        self.assertEqual(args.command, "halbach-validate")
        self.assertEqual((args.n_r, args.n_phi, args.n_z), (3, 12, 3))

    def test_plot_gradients_command(self):
        args = build_parser().parse_args([
            "plot-gradients", "--input", "h.json", "--out", "gradient.svg",
            "--plane", "yz", "--component", "dBz_dz",
        ])
        self.assertEqual(args.command, "plot-gradients")
        self.assertEqual(args.plane, "yz")
        self.assertEqual(args.component, "dBz_dz")

    def test_plot_residuals_command(self):
        args = build_parser().parse_args([
            "plot-residuals", "--input", "e.json", "--out", "map.svg",
            "--plane", "xz", "--component", "bz",
        ])
        self.assertEqual(args.command, "plot-residuals")
        self.assertEqual(args.plane, "xz")
        self.assertEqual(args.component, "bz")

    def test_package_version_matches_development_release(self):
        self.assertEqual(__version__, "0.3.0.dev0")

    def test_array_field_command(self):
        args = build_parser().parse_args([
            "array-field", "--config", "a.json", "--points-csv", "p.csv",
            "--solver", "volume_integral", "--order", "12", "--out", "o.json",
        ])
        self.assertEqual(args.command, "array-field")
        self.assertEqual(args.order, 12)

    def test_halbach_evaluate_command(self):
        args = build_parser().parse_args([
            "halbach-evaluate", "--config", "h.json", "--regions", "r.json",
            "--n-r", "4", "--n-phi", "16", "--n-z", "4", "--out", "o.json",
        ])
        self.assertEqual(args.command, "halbach-evaluate")
        self.assertEqual((args.n_r, args.n_phi, args.n_z), (4, 16, 4))

    def test_halbach_optimize_command(self):
        args = build_parser().parse_args([
            "halbach-optimize", "--config", "h.json", "--regions", "r.json",
            "--out", "o.json",
        ])
        self.assertEqual(args.command, "halbach-optimize")

    def test_report_command(self):
        args = build_parser().parse_args([
            "report", "--results", "a.json", "b.json", "--out", "r.md",
            "--manifest-out", "m.json", "--revision", "abc",
        ])
        self.assertEqual(args.command, "report")
        self.assertEqual(args.revision, "abc")

    def test_evaluate_accepts_monte_carlo_uncertainty_options(self):
        args = build_parser().parse_args([
            "evaluate", "--data", "d.csv", "--params", "p.json",
            "--magnet-id", "A", "--split", "validation", "--out", "o.json",
            "--uncertainty-method", "monte_carlo", "--uncertainty-samples", "250",
            "--uncertainty-seed", "9", "--joint-uncertainty", "joint.json",
        ])
        self.assertEqual(args.uncertainty_method, "monte_carlo")
        self.assertEqual(args.uncertainty_samples, 250)
        self.assertEqual(args.uncertainty_seed, 9)
        self.assertEqual(args.joint_uncertainty, "joint.json")


    def test_transfer_accepts_monte_carlo_uncertainty_options(self):
        args = build_parser().parse_args([
            "transfer", "--data", "d.csv", "--params", "p.json",
            "--magnet-config", "m.json", "--target-magnet-id", "B",
            "--mode", "shared", "--uncertainty-method", "monte_carlo",
            "--uncertainty-samples", "500", "--uncertainty-seed", "4",
            "--out", "o.json",
        ])
        self.assertEqual(args.uncertainty_method, "monte_carlo")
        self.assertEqual(args.uncertainty_samples, 500)
        self.assertEqual(args.uncertainty_seed, 4)

    def test_spatial_edges_accept_all_three_axes(self):
        args = build_parser().parse_args([
            "evaluate", "--data", "d.csv", "--params", "p.json",
            "--magnet-id", "A", "--split", "validation", "--out", "o.json",
            "--spatial-bin-edges-x-m", "-1", "0", "1",
            "--spatial-bin-edges-y-m", "-1", "1",
            "--spatial-bin-edges-z-m", "-1", "1",
        ])
        self.assertEqual(_spatial_edges(args), [[-1.0, 0.0, 1.0], [-1.0, 1.0], [-1.0, 1.0]])

    def test_partial_spatial_edges_rejected(self):
        args = build_parser().parse_args([
            "evaluate", "--data", "d.csv", "--params", "p.json",
            "--magnet-id", "A", "--split", "validation", "--out", "o.json",
            "--spatial-bin-edges-x-m", "-1", "1",
        ])
        with self.assertRaises(ValueError):
            _spatial_edges(args)



class FemCliWorkflowTests(unittest.TestCase):
    def test_sample_deck_run_and_parse_pipeline_with_mock_solvers(self):
        import sys
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            case = root / "case"
            case.mkdir()
            (case / "cuboid.geo").write_text("// fake geo\n", encoding="utf-8")
            (case / "cuboid.pro").write_text("// fake GetDP model\n", encoding="utf-8")
            points = root / "points.csv"
            points.write_text(
                "measurement_id,x_m,y_m,z_m\n"
                "P1,0.01,0.02,0.03\n"
                "P2,-0.01,0.0,0.02\n",
                encoding="utf-8",
            )
            sampling_manifest = case / "sampling.json"
            result_path = root / "fem-result.json"
            gmsh_script = root / "fake_gmsh.py"
            gmsh_script.write_text(
                "import pathlib,sys\n"
                "args=sys.argv[1:]\n"
                "pathlib.Path(args[args.index('-o')+1]).write_text('mesh')\n",
                encoding="utf-8",
            )
            getdp_script = root / "fake_getdp.py"
            getdp_script.write_text(
                "import pathlib\n"
                "out=pathlib.Path('fem_samples')\n"
                "out.mkdir(exist_ok=True)\n"
                "(out/'point_00000.txt').write_text('0.01 0.02 0.03 0.1 0.2 0.3\\n')\n"
                "(out/'point_00001.txt').write_text('-0.01 0.0 0.02 -0.1 0.0 0.4\\n')\n",
                encoding="utf-8",
            )
            self.assertEqual(main([
                "fem-sample-deck", "--case-dir", str(case),
                "--source-model-file", "cuboid.pro",
                "--points-csv", str(points), "--out", str(sampling_manifest),
            ]), 0)
            self.assertEqual(main([
                "fem-run", "--case-dir", str(case),
                "--sampling-manifest", str(sampling_manifest),
                "--gmsh-command", f"{sys.executable} {gmsh_script}",
                "--getdp-command", f"{sys.executable} {getdp_script}",
                "--out", str(result_path),
            ]), 0)
            result = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertEqual(
                result["field_samples"]["predicted_B_T"],
                [[0.1, 0.2, 0.3], [-0.1, 0.0, 0.4]],
            )
            self.assertEqual(result["evidence_status"], "EXTERNAL_FEM_RUN_AND_SAMPLES_PARSED")


if __name__ == "__main__":
    unittest.main()
