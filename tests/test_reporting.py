import json
import tempfile
import unittest
from pathlib import Path

from mithalbach.reporting import generate_report


class ReportingTests(unittest.TestCase):
    def test_report_and_manifest_are_written_with_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result_path = root / "evaluation.json"
            result_path.write_text(json.dumps({
                "evidence_status": "TEST_METRICS",
                "model": "point_dipole",
                "split": "test",
                "data_file_sha256": "abc123",
                "metrics": {"vector_rmse_T": 1e-6},
                "target_gradient_metrics": {"max_frobenius_norm_T_per_m": 0.1},
                "robustness_analysis": {"valid_samples": 10},
                "warning": "Synthetic data only.",
            }), encoding="utf-8")
            report_path = root / "reports" / "report.md"
            manifest_path = root / "reports" / "manifest.json"
            result = generate_report(
                [result_path], report_path, manifest_path,
                code_revision="deadbeef", notes=["test run"],
            )
            self.assertTrue(report_path.is_file())
            self.assertTrue(manifest_path.is_file())
            self.assertEqual(result["artifact_count"], 1)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["software"]["code_revision"], "deadbeef")
            self.assertEqual(manifest["embedded_source_hashes"][0]["sha256"], "abc123")
            report_text = report_path.read_text(encoding="utf-8")
            self.assertIn("Synthetic data only", report_text)
            self.assertIn("Target Gradient Metrics", report_text)
            self.assertIn("Robustness Analysis", report_text)

    def test_empty_result_list_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                generate_report([], Path(tmp) / "r.md", Path(tmp) / "m.json")

    def test_non_object_json_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result_path = root / "bad.json"
            result_path.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_report([result_path], root / "r.md", root / "m.json")


if __name__ == "__main__":
    unittest.main()
