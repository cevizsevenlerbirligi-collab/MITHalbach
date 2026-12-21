from __future__ import annotations

import unittest

from mithalbach.loss_registry import LOSS_REGISTRY, LossLedger, loss_registry
from mithalbach.pmsg import pmsg_dq_operating_point


class LossRegistryTests(unittest.TestCase):
    def test_pmsg_copper_loss_is_owned_and_aggregated_once(self):
        operating_point = {
            "r_s_ohm": 0.1,
            "i_d_a": 0.0,
            "i_q_a": 10.0,
        }
        pmsg = pmsg_dq_operating_point(
            pole_pairs=4,
            flux_linkage_wb=0.2,
            rotor_speed_rad_s=10.0,
            i_d_a=operating_point["i_d_a"],
            i_q_a=operating_point["i_q_a"],
            l_d_h=0.01,
            l_q_h=0.01,
            r_s_ohm=operating_point["r_s_ohm"],
        )
        ledger = LossLedger()
        record = ledger.record(
            "pmsg_stator_copper",
            "pmsg-1",
            pmsg["copper_loss_W"],
            operating_point,
        )
        self.assertEqual(
            record.model_owner, "mithalbach.pmsg.pmsg_dq_operating_point"
        )
        self.assertAlmostEqual(ledger.total_loss_W, 15.0)
        self.assertEqual(
            ledger.as_dict()["evidence_status"],
            "COMPONENT_LOSS_LEDGER_NOT_SYSTEM_VALIDATED",
        )

    def test_duplicate_loss_and_unmodeled_mechanisms_are_rejected(self):
        ledger = LossLedger()
        operating_point = {"r_s_ohm": 0.1, "i_d_a": 0.0, "i_q_a": 10.0}
        ledger.record("pmsg_stator_copper", "pmsg-1", 15.0, operating_point)
        with self.assertRaisesRegex(ValueError, "already recorded"):
            ledger.record("pmsg_stator_copper", "pmsg-1", 15.0, operating_point)
        with self.assertRaisesRegex(ValueError, "no implemented total-watt model"):
            ledger.record(
                "m270_specific_core_loss",
                "stator-core",
                1.0,
                {
                    "sample_id": 1.0,
                    "frequency_Hz": 50.0,
                    "flux_density_T": 1.0,
                },
            )
        with self.assertRaisesRegex(ValueError, "no implemented total-watt model"):
            ledger.record(
                "bearing_friction",
                "bearing-1",
                0.0,
                {"bearing_type": 1.0, "load": 1.0, "speed": 1.0, "lubrication": 1.0},
            )

    def test_invalid_loss_values_and_incomplete_operating_point_rejected(self):
        ledger = LossLedger()
        operating_point = {"r_s_ohm": 0.1, "i_d_a": 0.0, "i_q_a": 10.0}
        for power in (-1.0, float("nan"), True):
            with self.subTest(power=power), self.assertRaises(ValueError):
                ledger.record(
                    "pmsg_stator_copper", "pmsg-1", power, operating_point
                )
        with self.assertRaisesRegex(ValueError, "missing required inputs"):
            ledger.record(
                "pmsg_stator_copper",
                "pmsg-1",
                15.0,
                {"r_s_ohm": 0.1, "i_q_a": 10.0},
            )

    def test_registry_keeps_data_only_and_unimplemented_losses_explicit(self):
        public = {item["loss_id"]: item for item in loss_registry()}
        self.assertEqual(
            public["m270_specific_core_loss"]["status"], "TABULATED_DATA_ONLY"
        )
        self.assertIsNone(LOSS_REGISTRY["pmsg_iron_core"].equation)
        self.assertEqual(
            public["power_electronics"]["status"], "NOT_IMPLEMENTED"
        )
        self.assertEqual(
            LOSS_REGISTRY["m270_specific_core_loss"].output_unit, "W/kg"
        )


if __name__ == "__main__":
    unittest.main()
