import json
import tempfile
import unittest
from pathlib import Path

from mithalbach.gradient_plot import write_gradient_map, write_gradient_map_from_result


class GradientPlotTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {"point_m": [0.01, 0.02, 0.03], "frobenius_norm_T_per_m": 0.12, "dBz_dz_T_per_m": 0.08},
            {"point_m": [0.02, 0.01, 0.03], "frobenius_norm_T_per_m": 0.21, "dBz_dz_T_per_m": -0.11},
        ]

    def test_gradient_svg_written_and_hashed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gradient.svg"
            result = write_gradient_map(self.records, path)
            self.assertTrue(path.is_file())
            self.assertEqual(result["evidence_status"], "FIELD_GRADIENT_MAP_RENDERED")
            self.assertEqual(result["n_points"], 2)
            self.assertEqual(len(result["sha256"]), 64)
            self.assertIn("<svg", path.read_text(encoding="utf-8"))

    def test_component_and_plane(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = write_gradient_map(
                self.records, Path(tmp) / "dbz.svg", plane="xz", component="dBz_dz"
            )
            self.assertEqual(result["component"], "dBz_dz")
            self.assertEqual(result["plane"], "xz")

    def test_result_wrapper_requires_gradient_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "result.json"
            source.write_text(json.dumps({"target_gradient_samples": self.records}), encoding="utf-8")
            result = write_gradient_map_from_result(source, Path(tmp) / "map.svg")
            self.assertEqual(result["n_points"], 2)

    def test_empty_and_invalid_data_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                write_gradient_map([], Path(tmp) / "empty.svg")
            with self.assertRaises(ValueError):
                write_gradient_map([{"point_m": [0, 0], "frobenius_norm_T_per_m": 1}],
                                   Path(tmp) / "invalid.svg")


if __name__ == "__main__":
    unittest.main()
