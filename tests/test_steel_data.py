import copy
import unittest

from mithalbach.steel_data import (
    SpecificCoreLossCurve,
    TabulatedBHCurve,
    load_m270_35a_dataset,
)


def fixture():
    return {
        "dataset_id": "DEMS2020-M270-35A-TOROIDAL",
        "grade": "M270-35A",
        "measurement_context": {"uncertainty_status": "NOT_REPORTED"},
        "samples": [
            {
                "sample_id": "TOROIDAL-400-420",
                "geometry": {"inner_diameter_mm": 400, "outer_diameter_mm": 420},
                "b_h_points": [
                    {"B_T": 0.2, "H_A_per_m": 76},
                    {"B_T": 0.6, "H_A_per_m": 184},
                    {"B_T": 1.0, "H_A_per_m": 332},
                    {"B_T": 1.4, "H_A_per_m": 904},
                    {"B_T": 1.8, "H_A_per_m": 11420},
                ],
                "specific_core_loss": [
                    {"frequency_Hz": 50, "points": [
                        {"B_T": 0.2, "loss_W_per_kg": 0.14},
                        {"B_T": 0.6, "loss_W_per_kg": 0.75},
                        {"B_T": 1.0, "loss_W_per_kg": 1.52},
                        {"B_T": 1.4, "loss_W_per_kg": 2.68},
                        {"B_T": 1.8, "loss_W_per_kg": 5.33},
                    ]},
                    {"frequency_Hz": 1000, "points": [
                        {"B_T": 0.2, "loss_W_per_kg": 6.64},
                        {"B_T": 0.6, "loss_W_per_kg": 44.76},
                    ]},
                ],
            },
            {
                "sample_id": "TOROIDAL-70-120",
                "geometry": {"inner_diameter_mm": 70, "outer_diameter_mm": 120},
                "b_h_points": [
                    {"B_T": 0.2, "H_A_per_m": 37},
                    {"B_T": 0.6, "H_A_per_m": 83},
                    {"B_T": 1.0, "H_A_per_m": 170},
                    {"B_T": 1.4, "H_A_per_m": 666},
                    {"B_T": 1.8, "H_A_per_m": 11537},
                ],
                "specific_core_loss": [
                    {"frequency_Hz": 50, "points": [
                        {"B_T": 0.2, "loss_W_per_kg": 0.08},
                        {"B_T": 0.6, "loss_W_per_kg": 0.51},
                        {"B_T": 1.0, "loss_W_per_kg": 1.18},
                        {"B_T": 1.4, "loss_W_per_kg": 2.29},
                        {"B_T": 1.8, "loss_W_per_kg": 5.34},
                    ]}
                ],
            },
        ],
    }


class SteelDataTests(unittest.TestCase):
    def setUp(self):
        self.dataset = load_m270_35a_dataset(fixture())

    def test_h_at_b_matches_published_node(self):
        self.assertEqual(self.dataset.h_at_b("TOROIDAL-400-420", 1.0), 332.0)

    def test_b_at_h_linear_interpolation(self):
        self.assertAlmostEqual(self.dataset.b_at_h("TOROIDAL-400-420", 258.0), 0.8)

    def test_loss_at_published_node(self):
        self.assertEqual(self.dataset.loss_at("TOROIDAL-400-420", 50, 1.0), 1.52)

    def test_loss_interpolation_at_fixed_frequency(self):
        self.assertAlmostEqual(self.dataset.loss_at("TOROIDAL-400-420", 50, 0.8), 1.135)

    def test_samples_are_not_merged(self):
        self.assertNotEqual(
            self.dataset.h_at_b("TOROIDAL-400-420", 1.0),
            self.dataset.h_at_b("TOROIDAL-70-120", 1.0),
        )

    def test_no_extrapolation_below_range(self):
        with self.assertRaisesRegex(ValueError, "outside the tabulated range"):
            self.dataset.h_at_b("TOROIDAL-400-420", 0.1)

    def test_no_extrapolation_above_loss_range(self):
        with self.assertRaisesRegex(ValueError, "outside the tabulated range"):
            self.dataset.loss_at("TOROIDAL-400-420", 1000, 1.0)

    def test_no_frequency_interpolation(self):
        with self.assertRaisesRegex(ValueError, "not tabulated"):
            self.dataset.loss_at("TOROIDAL-400-420", 60, 1.0)

    def test_missing_loss_cell_is_not_filled(self):
        with self.assertRaisesRegex(ValueError, "outside the tabulated range"):
            self.dataset.loss_at("TOROIDAL-400-420", 1000, 1.0)

    def test_unknown_sample_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown or ambiguous"):
            self.dataset.h_at_b("NOT-A-SAMPLE", 1.0)

    def test_nonmonotonic_bh_rejected(self):
        data = fixture()
        data["samples"][0]["b_h_points"][1]["B_T"] = 0.1
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            load_m270_35a_dataset(data)

    def test_duplicate_sample_rejected(self):
        data = fixture()
        data["samples"].append(copy.deepcopy(data["samples"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate sample_id"):
            load_m270_35a_dataset(data)

    def test_wrong_dataset_id_rejected(self):
        data = fixture()
        data["dataset_id"] = "OTHER"
        with self.assertRaisesRegex(ValueError, "unsupported material dataset_id"):
            load_m270_35a_dataset(data)

    def test_bad_loss_curve_rejected(self):
        with self.assertRaises(ValueError):
            SpecificCoreLossCurve("sample", 50, (0.2, 0.2), (0.1, 0.2))

    def test_bad_bh_curve_rejected(self):
        with self.assertRaises(ValueError):
            TabulatedBHCurve("sample", (0.2, 1.0), (200.0, 100.0))


if __name__ == "__main__":
    unittest.main()
