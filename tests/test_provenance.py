import json
import tempfile
import unittest
from pathlib import Path

from mithalbach.provenance import validate_metadata, build_manifest


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {
            "experiment_id": "E1",
            "protocol_version": "0.2",
            "instrument": {"make": "unknown", "model": "unknown"},
            "probe_axes": 3,
            "calibration_status": "not_verified",
            "global_frame": {"definition": "x,y,z"},
            "background_procedure": {"method": "separate"},
            "temperature_K": 293.15,
            "operator": "operator",
            "timestamp_utc": "2026-11-27T00:00:00Z",
        }

    def test_missing_fields_rejected(self):
        with self.assertRaises(ValueError):
            validate_metadata({"experiment_id": "E1"})

    def test_non_finite_temperature_rejected(self):
        for value in (float("inf"), float("-inf"), float("nan")):
            metadata = dict(self.metadata)
            metadata["temperature_K"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_metadata(metadata)

    def test_boolean_numeric_metadata_rejected(self):
        for key in ("temperature_K", "probe_axes"):
            metadata = dict(self.metadata)
            metadata[key] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_metadata(metadata)

    def test_string_temperature_rejected(self):
        metadata = dict(self.metadata)
        metadata["temperature_K"] = "293.15"
        with self.assertRaises(ValueError):
            validate_metadata(metadata)

    def test_invalid_or_non_utc_timestamps_rejected(self):
        for value in ("not-a-timestamp", "2026-11-27T00:00:00", "2026-11-27T03:00:00+03:00"):
            metadata = dict(self.metadata)
            metadata["timestamp_utc"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_metadata(metadata)

    def test_empty_identity_fields_rejected(self):
        metadata = dict(self.metadata)
        metadata["experiment_id"] = "  "
        with self.assertRaises(ValueError):
            validate_metadata(metadata)

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw.csv"
            meta = root / "meta.json"
            raw.write_text("x,y\\n1,2\\n", encoding="utf-8")
            meta.write_text(json.dumps(self.metadata), encoding="utf-8")
            result = build_manifest(raw, meta)
            self.assertEqual(len(result["raw_sha256"]), 64)
            self.assertEqual(result["evidence_status"], "RAW_FILE_REGISTERED")


if __name__ == "__main__":
    unittest.main()
