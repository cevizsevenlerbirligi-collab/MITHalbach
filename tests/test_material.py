import unittest

from mithalbach.material import MU0_H_PER_M, PermanentMagnetMaterial


class PermanentMagnetMaterialTests(unittest.TestCase):
    def setUp(self):
        self.material = PermanentMagnetMaterial(
            grade="N50 candidate",
            supplier="Shin-Etsu",
            br_reference_T=1.415,
            br_min_T=1.39,
            br_max_T=1.44,
            mu_recoil=1.05,
            reference_temperature_K=293.15,
            alpha_br_per_K=-0.0012,
            valid_temperature_min_K=293.15,
            valid_temperature_max_K=413.15,
            hcB_min_A_per_m=939e3,
            hcJ_min_A_per_m=995e3,
            alpha_hcJ_per_K=-0.0064,
            source="Shin-Etsu N50 datasheet, April 2016",
        )

    def test_zero_internal_field_gives_br_over_mu0(self):
        value = self.material.magnetization_parallel_Am(0.0, 293.15)
        self.assertAlmostEqual(value, 1.415 / MU0_H_PER_M, places=6)

    def test_recoil_response_uses_local_internal_field(self):
        h_parallel = -100_000.0
        expected = 1.415 / MU0_H_PER_M + 0.05 * h_parallel
        self.assertAlmostEqual(
            self.material.magnetization_parallel_Am(h_parallel, 293.15),
            expected,
            places=8,
        )

    def test_br_temperature_correction(self):
        expected = 1.415 * (1.0 - 0.0012 * 50.0)
        self.assertAlmostEqual(self.material.br_at_temperature(343.15), expected)

    def test_hcj_temperature_correction_is_separate_from_br(self):
        expected = 995e3 * (1.0 - 0.0064 * 50.0)
        self.assertAlmostEqual(
            self.material.hcj_min_at_temperature(343.15), expected
        )

    def test_temperature_outside_source_interval_is_rejected(self):
        with self.assertRaises(ValueError):
            self.material.br_at_temperature(420.0)

    def test_invalid_recoil_permeability_is_rejected(self):
        with self.assertRaises(ValueError):
            PermanentMagnetMaterial(
                grade="bad", supplier="test", br_reference_T=1.2,
                mu_recoil=0.9, reference_temperature_K=300.0,
                alpha_br_per_K=0.0, valid_temperature_min_K=290.0,
                valid_temperature_max_K=310.0,
            )

    def test_br_reference_must_lie_within_supplier_range(self):
        with self.assertRaises(ValueError):
            PermanentMagnetMaterial(
                grade="bad", supplier="test", br_reference_T=1.5,
                mu_recoil=1.05, reference_temperature_K=300.0,
                alpha_br_per_K=0.0, valid_temperature_min_K=290.0,
                valid_temperature_max_K=310.0, br_min_T=1.39, br_max_T=1.44,
            )
    def test_hcj_requires_temperature_coefficient(self):
        with self.assertRaises(ValueError):
            PermanentMagnetMaterial(
                grade="bad", supplier="test", br_reference_T=1.2,
                mu_recoil=1.05, reference_temperature_K=300.0,
                alpha_br_per_K=0.0, valid_temperature_min_K=290.0,
                valid_temperature_max_K=310.0, hcJ_min_A_per_m=900e3,
            )


if __name__ == "__main__":
    unittest.main()
