import sys
import tempfile
import unittest
from pathlib import Path

from mithalbach.fem_backend import (run_getdp_case, write_getdp_point_sampling_deck, parse_getdp_point_samples)


class ExternalFemRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "cube.geo").write_text("// test geometry\n", encoding="utf-8")
        (self.root / "cube.pro").write_text("// test model\n", encoding="utf-8")
        self.gmsh_script = self.root / "fake_gmsh.py"
        self.gmsh_script.write_text(
            "import pathlib, sys\n"
            "args=sys.argv[1:]\n"
            "out=pathlib.Path(args[args.index('-o')+1])\n"
            "out.write_text('synthetic mesh')\n",
            encoding="utf-8",
        )
        self.getdp_script = self.root / "fake_getdp.py"
        self.getdp_script.write_text(
            "import pathlib, sys\n"
            "pathlib.Path('field.pos').write_text('synthetic field output')\n",
            encoding="utf-8",
        )
        self.gmsh = [sys.executable, str(self.gmsh_script)]
        self.getdp = [sys.executable, str(self.getdp_script)]

    def tearDown(self):
        self.temp.cleanup()

    def run_case(self, **overrides):
        options = {
            "case_directory": self.root,
            "geometry_file": "cube.geo",
            "model_file": "cube.pro",
            "resolution_id": "Magnetostatics_phi",
            "post_operation_id": "Magnetostatics_phi",
            "expected_outputs": ["field.pos"],
            "gmsh_command": self.gmsh,
            "getdp_command": self.getdp,
        }
        options.update(overrides)
        return run_getdp_case(**options)

    def test_point_sampling_deck_generates_expected_onpoint_records(self):
        result = write_getdp_point_sampling_deck(
            self.root, "cube.pro", "cube_samples.pro",
            [[0.01, 0.02, 0.03], [-0.01, 0.0, 0.02]],
            ["A-01", "A-02"],
        )
        self.assertEqual(result["evidence_status"], "FEM_POINT_SAMPLING_DECK_GENERATED")
        self.assertEqual(len(result["expected_output_files"]), 2)
        post = (self.root / "mithalbach_point_samples.pro").read_text(encoding="utf-8")
        self.assertIn("OnPoint { 0.01, 0.02, 0.029999999999999999 }", post)
        model = (self.root / "cube_samples.pro").read_text(encoding="utf-8")
        self.assertIn('Include "mithalbach_point_samples.pro";', model)

    def test_point_sampling_rejects_invalid_getdp_identifier(self):
        with self.assertRaises(ValueError):
            write_getdp_point_sampling_deck(
                self.root, "cube.pro", "cube_samples.pro",
                [[0.0, 0.0, 0.0]], ["P1"],
                post_operation_id="Bad Name",
            )

    def test_point_sampling_rejects_duplicate_ids(self):
        with self.assertRaises(ValueError):
            write_getdp_point_sampling_deck(
                self.root, "cube.pro", "cube_samples.pro",
                [[0.0, 0.0, 0.0], [0.1, 0.1, 0.1]], ["P1", "P1"],
            )

    def test_point_sampling_rejects_quoted_path_injection(self):
        with self.assertRaises(ValueError):
            write_getdp_point_sampling_deck(
                self.root, "cube.pro", "cube_samples.pro",
                [[0.0, 0.0, 0.0]], ["P1"],
                post_file='samples"; SystemCall["whoami"]; Include "x.pro',
            )
        with self.assertRaises(ValueError):
            write_getdp_point_sampling_deck(
                self.root, "cube.pro", "cube_samples.pro",
                [[0.0, 0.0, 0.0]], ["P1"],
                output_directory='samples"; SystemCall["whoami"];',
            )

    def test_run_rejects_getdp_option_or_identifier_injection(self):
        for key, value in (
            ("resolution_id", "--help"),
            ("post_operation_id", "Bad Name"),
            ("post_operation_id", "Solve;SystemCall"),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.run_case(**{key: value})

    def test_parser_returns_vector_fields_and_hashes(self):
        output = self.root / "fem_samples"
        output.mkdir()
        (output / "point_00000.txt").write_text(
            "1.0e-2 2.0e-2 3.0e-2 0.1 0.2 0.3\n", encoding="utf-8"
        )
        (output / "point_00001.txt").write_text(
            "-1.0e-2 0.0 2.0e-2 -0.1 0.0 0.4\n", encoding="utf-8"
        )
        result = parse_getdp_point_samples(
            self.root, ["P1", "P2"],
            [[0.01, 0.02, 0.03], [-0.01, 0.0, 0.02]],
        )
        self.assertEqual(result["evidence_status"], "EXTERNAL_FEM_FIELD_SAMPLES_PARSED")
        self.assertEqual(result["components"], ["Bx", "By", "Bz"])
        self.assertEqual(result["predicted_B_T"][0], [0.1, 0.2, 0.3])
        self.assertEqual(len(result["outputs"]), 2)

    def test_parser_rejects_coordinate_mismatch(self):
        output = self.root / "fem_samples"
        output.mkdir()
        (output / "point_00000.txt").write_text(
            "0.2 0.0 0.0 0.1 0.2 0.3\n", encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            parse_getdp_point_samples(self.root, ["P1"], [[0.0, 0.0, 0.0]])

    def test_parser_rejects_malformed_vector_row(self):
        output = self.root / "fem_samples"
        output.mkdir()
        (output / "point_00000.txt").write_text(
            "0.0 0.0 0.0 0.1 0.2\n", encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            parse_getdp_point_samples(self.root, ["P1"], [[0.0, 0.0, 0.0]])

    def test_point_sampling_model_cannot_overwrite_runner_logs(self):
        with self.assertRaises(ValueError):
            write_getdp_point_sampling_deck(
                self.root, "cube.pro", "gmsh.stdout.log",
                [[0.0, 0.0, 0.0]], ["P1"],
            )

    def test_parser_rejects_non_numeric_row(self):
        output = self.root / "fem_samples"
        output.mkdir()
        (output / "point_00000.txt").write_text(
            "sample point 0.0 0.0 0.0 0.1 0.2 0.3\n", encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            parse_getdp_point_samples(self.root, ["P1"], [[0.0, 0.0, 0.0]])

    def test_parser_rejects_empty_measurement_id(self):
        output = self.root / "fem_samples"
        output.mkdir()
        (output / "point_00000.txt").write_text(
            "0.0 0.0 0.0 0.1 0.2 0.3\n", encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            parse_getdp_point_samples(self.root, [""], [[0.0, 0.0, 0.0]])

    def test_successful_two_dimensional_run_records_mesh_dimension(self):
        result = self.run_case(mesh_dimension=2)
        self.assertEqual(result["mesh_dimension"], 2)
        self.assertIn("-2", result["commands"]["gmsh"])
        self.assertEqual(result["evidence_status"], "EXTERNAL_FEM_PROCESS_COMPLETED")

    def test_mesh_dimension_must_be_two_or_three(self):
        for dimension in (0, 1, 4, True, "2"):
            with self.subTest(dimension=dimension), self.assertRaises(ValueError):
                self.run_case(mesh_dimension=dimension)

    def test_successful_run_writes_hash_manifest(self):
        result = self.run_case()
        self.assertEqual(result["evidence_status"], "EXTERNAL_FEM_PROCESS_COMPLETED")
        self.assertEqual(result["backend"], "Gmsh + GetDP")
        self.assertEqual(len(result["mesh"]["sha256"]), 64)
        self.assertEqual(len(result["outputs"][0]["sha256"]), 64)
        self.assertTrue((self.root / "fem_run_manifest.json").is_file())

    def test_missing_geometry_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.run_case(geometry_file="missing.geo")

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            self.run_case(geometry_file="../outside.geo")

    def test_missing_expected_output_rejected(self):
        with self.assertRaises(RuntimeError):
            self.run_case(expected_outputs=["not-created.pos"])

    def test_stale_mesh_is_not_accepted_when_gmsh_creates_nothing(self):
        (self.root / "case.msh").write_text("stale mesh", encoding="utf-8")
        no_mesh_script = self.root / "no_mesh_gmsh.py"
        no_mesh_script.write_text("pass" + chr(10), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "non-empty mesh"):
            self.run_case(gmsh_command=[sys.executable, str(no_mesh_script)])
        self.assertFalse((self.root / "case.msh").exists())

    def test_stale_field_output_is_not_accepted_when_getdp_creates_nothing(self):
        (self.root / "field.pos").write_text("stale field", encoding="utf-8")
        no_output_script = self.root / "no_output_getdp.py"
        no_output_script.write_text("pass" + chr(10), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "missing or empty"):
            self.run_case(getdp_command=[sys.executable, str(no_output_script)])
        self.assertFalse((self.root / "field.pos").exists())

    def test_stale_manifest_is_removed_before_failed_run(self):
        old_manifest = self.root / "fem_run_manifest.json"
        old_manifest.write_text('{"evidence_status":"OLD_SUCCESS"}', encoding="utf-8")
        no_mesh_script = self.root / "no_mesh_gmsh.py"
        no_mesh_script.write_text("pass" + chr(10), encoding="utf-8")
        with self.assertRaises(RuntimeError):
            self.run_case(gmsh_command=[sys.executable, str(no_mesh_script)])
        self.assertFalse(old_manifest.exists())

    def test_mesh_size_guard_rejected(self):
        with self.assertRaises(RuntimeError):
            self.run_case(max_mesh_size_mb=0.000001)

    def test_missing_executable_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.run_case(gmsh_command="definitely-not-a-real-gmsh-binary")

    def test_mesh_cannot_overwrite_input(self):
        with self.assertRaises(ValueError):
            self.run_case(mesh_file="cube.geo")

    def test_duplicate_expected_outputs_rejected(self):
        with self.assertRaises(ValueError):
            self.run_case(expected_outputs=["field.pos", "field.pos"])

    def test_expected_output_cannot_overwrite_manifest(self):
        with self.assertRaises(ValueError):
            self.run_case(expected_outputs=["fem_run_manifest.json"])

    def test_input_cannot_overwrite_runner_logs(self):
        (self.root / "gmsh.stdout.log").write_text("collision", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_case(geometry_file="gmsh.stdout.log")

    def test_invalid_timeout_rejected(self):
        with self.assertRaises(ValueError):
            self.run_case(timeout_seconds=0)


if __name__ == "__main__":
    unittest.main()
