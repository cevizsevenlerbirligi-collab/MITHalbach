import json,tempfile,unittest
from pathlib import Path
from mithalbach.provenance import validate_metadata,build_manifest
class ProvenanceTests(unittest.TestCase):
    def test_missing_fields_rejected(self):
        with self.assertRaises(ValueError): validate_metadata({"experiment_id":"E1"})
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); raw=root/"raw.csv"; meta=root/"meta.json"
            raw.write_text("x,y\n1,2\n",encoding="utf-8")
            data={"experiment_id":"E1","protocol_version":"0.2","instrument":{"make":"unknown"},
              "probe_axes":3,"calibration_status":"not_verified","global_frame":{"definition":"x,y,z"},
              "background_procedure":{"method":"separate"},"temperature_K":293.15,
              "operator":"operator","timestamp_utc":"2026-11-27T00:00:00Z"}
            meta.write_text(json.dumps(data),encoding="utf-8")
            self.assertEqual(len(build_manifest(raw,meta)["raw_sha256"]),64)
if __name__=="__main__": unittest.main()
