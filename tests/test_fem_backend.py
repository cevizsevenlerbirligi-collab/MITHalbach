import sys
import tempfile
import unittest
from pathlib import Path

from mithalbach.fem_backend import run_getdp_case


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
