import json
import tempfile
import unittest
from pathlib import Path

from mithalbach import __version__

from mithalbach.cli import build_parser, _spatial_edges, main


class CliParserTests(unittest.TestCase):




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
            "--uncertainty-seed", "9",
        ])
        self.assertEqual(args.uncertainty_method, "monte_carlo")
        self.assertEqual(args.uncertainty_samples, 250)
        self.assertEqual(args.uncertainty_seed, 9)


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


if __name__ == "__main__":
    unittest.main()
