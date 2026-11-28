import json
import tempfile
import unittest
from pathlib import Path

from mithalbach.residual_plot import write_residual_map, write_residual_map_from_result


class ResidualPlotTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {
                "measurement_id": "m1", "point_m": [0.01, 0.02, 0.03],
                "residual_measured_minus_predicted_T": [1e-6, 2e-6, 3e-6],
            },
            {
                "measurement_id": "m2", "point_m": [0.02, 0.01, 0.03],
                "residual_measured_minus_predicted_T": [-1e-6, 1e-6, 0.5e-6],
            },
        ]

    def test_svg_residual_map_written_and_hashed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "map.svg"
            result = write_residual_map(self.records, path, plane="xy", component="norm")
            self.assertTrue(path.is_file())
            self.assertEqual(result["evidence_status"], "RESIDUAL_MAP_RENDERED")
            self.assertEqual(result["n_measurements"], 2)
            self.assertEqual(len(result["sha256"]), 64)
            content = path.read_text(encoding="utf-8")
            self.assertIn("<svg", content)
            self.assertIn("m1", content)

    def test_component_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = write_residual_map(
                self.records, Path(tmp) / "bz.svg", plane="xz", component="bz"
            )
            self.assertEqual(result["component"], "bz")

    def test_result_file_wrapper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "result.json"
            source.write_text(json.dumps({
                "residual_analysis": {"records": self.records}
            }), encoding="utf-8")
            result = write_residual_map_from_result(
                source, root / "map.svg", plane="yz"
            )
            self.assertEqual(result["plane"], "yz")

    def test_invalid_plane_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                write_residual_map(self.records, Path(tmp) / "map.svg", plane="zx")

    def test_empty_records_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                write_residual_map([], Path(tmp) / "map.svg")


if __name__ == "__main__":
    unittest.main()
