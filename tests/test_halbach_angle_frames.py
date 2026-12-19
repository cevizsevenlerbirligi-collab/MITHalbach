import copy
import json
from pathlib import Path
import unittest

import numpy as np

from mithalbach.halbach import generate_ring, validate_halbach_config
from mithalbach.optimization import _build_system

ROOT=Path(__file__).resolve().parents[1]


class HalbachAngleFrameTests(unittest.TestCase):
    def setUp(self):
        self.config=json.loads((ROOT/"config"/"halbach.example.json").read_text())

    def test_schema_v2_example_config_passes(self):
        validated=validate_halbach_config(self.config)
        self.assertIs(validated,self.config)

    def test_schema_v1_config_is_rejected(self):
        config=copy.deepcopy(self.config); config["schema_version"]=1
        with self.assertRaisesRegex(ValueError,"schema_version 2"):
            validate_halbach_config(config)

    def test_legacy_phase_field_is_rejected(self):
        config=copy.deepcopy(self.config); config["rings"][0]["phase_rad"]=0.1
        with self.assertRaisesRegex(ValueError,"phase_rad is ambiguous"):
            validate_halbach_config(config)

    def test_missing_rotor_phase_is_rejected(self):
        config=copy.deepcopy(self.config); del config["rings"][0]["rotor_phase_rad"]
        with self.assertRaisesRegex(ValueError,"missing required fields"):
            validate_halbach_config(config)

    def test_noninteger_schema_version_is_rejected(self):
        config=copy.deepcopy(self.config); config["schema_version"]=2.0
        with self.assertRaisesRegex(ValueError,"schema_version 2"):
            validate_halbach_config(config)

    def test_ideal_pattern_rejects_unused_custom_angles(self):
        config=copy.deepcopy(self.config)
        config["rings"][0]["magnetization_angles_rad"]=[0.0]*8
        with self.assertRaisesRegex(ValueError,"derives its local angles"):
            validate_halbach_config(config)

    def test_custom_pattern_requires_per_magnet_angles(self):
        config=copy.deepcopy(self.config)
        config["rings"][0]["pattern"]="custom"
        with self.assertRaisesRegex(ValueError,"requires magnetization_angles_rad"):
            validate_halbach_config(config)

    def test_custom_pattern_phase_offsets_local_angles_only(self):
        base=generate_ring(
            "C",4,0.04,0.0,[0.01,0.01,0.01],8e5,
            magnetization_angles_rad=np.zeros(4),
            magnetization_pattern_phase_rad=0.0,
        )
        offset=0.2
        shifted=generate_ring(
            "C",4,0.04,0.0,[0.01,0.01,0.01],8e5,
            magnetization_angles_rad=np.zeros(4),
            magnetization_pattern_phase_rad=offset,
        )
        np.testing.assert_allclose([m["center_m"] for m in shifted],[m["center_m"] for m in base])
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in shifted],
            np.full(4,offset),
        )

    def test_optimizer_does_not_apply_pattern_phase_twice(self):
        ring=copy.deepcopy(self.config["rings"][0])
        ring["magnetization_pattern_phase_rad"]=0.19
        generated=generate_ring(**ring)
        initial=[m["magnetization_angle_from_radial_rad"] for m in generated]
        rebuilt=_build_system([ring],initial)
        np.testing.assert_allclose(
            [m["magnetization_angle_from_radial_rad"] for m in rebuilt],
            initial,
        )
        np.testing.assert_allclose(
            [m["center_m"] for m in rebuilt],
            [m["center_m"] for m in generated],
        )


if __name__=="__main__":
    unittest.main()
