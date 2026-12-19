import copy
import unittest

from mithalbach.material_catalog import (
    load_permanent_magnet_material,
    validate_material_catalog,
)


MATERIAL_ID = "PM-NDFEB-N50-SHINETSU-CANDIDATE"


def fixture_data():
    source = {
        "source_id": "SRC-N50",
        "title": "N50 supplier datasheet",
        "url": "https://example.invalid/n50.pdf",
    }
    parameter_specs = [
        ("BRMIN", 1.39, "T"),
        ("BRMAX", 1.44, "T"),
        ("MUR", 1.05, "1"),
        ("ABR", -0.0012, "1/K"),
        ("HCB", 939000.0, "A/m"),
        ("HCJ", 995000.0, "A/m"),
        ("AHCJ", -0.0064, "1/K"),
    ]
    parameters = [
        {
            "parameter_id": key,
            "value_si": value,
            "unit_si": unit,
            "provenance_class": "MANUFACTURER_SPECIFIED",
        }
        for key, value, unit in parameter_specs
    ]
    mapping = {
        "br_reference_selected_value_name": "fixture_br",
        "br_min_parameter_id": "BRMIN",
        "br_max_parameter_id": "BRMAX",
        "mu_recoil_parameter_id": "MUR",
        "alpha_br_parameter_id": "ABR",
        "hcB_min_parameter_id": "HCB",
        "hcJ_min_parameter_id": "HCJ",
        "alpha_hcJ_parameter_id": "AHCJ",
    }
    material = {
        "material_id": MATERIAL_ID,
        "material_family": "Sintered Nd-Fe-B permanent magnet",
        "grade": "N50",
        "supplier": "Example supplier",
        "record_status": "CANDIDATE_ONLY",
        "evidence_class": "MANUFACTURER_SPECIFIED",
        "source_ids": ["SRC-N50"],
        "property_parameter_ids": [item[0] for item in parameter_specs],
        "model_selected_values": [{
            "name": "fixture_br",
            "value_si": 1.415,
            "unit_si": "T",
            "provenance_class": "ASSUMPTION",
            "purpose": "Test fixture only",
            "not_supplier_guarantee": True,
        }],
        "reference_temperature_K": 293.15,
        "valid_temperature_interval_K": [293.15, 413.15],
        "model_parameter_map": mapping,
        "model_support": {"implemented_models": [], "not_implemented": []},
        "curve_datasets": [{
            "curve_type": "typical_demagnetization",
            "source_id": "SRC-N50",
            "availability": "PUBLISHED_CURVE_AVAILABLE",
            "temperature_points_K": [293.15],
            "digitization_status": "NOT_DIGITIZED",
            "digitization_method": None,
            "digitization_uncertainty": None,
            "points": [],
        }],
        "limitations": ["No specimen measurement"],
    }
    catalog = {
        "schema_version": 1,
        "catalog_id": "MITHALBACH_MATERIAL_CATALOG",
        "canonical_policy": {"internal_units": "SI", "temperature_unit": "K"},
        "materials": [material],
    }
    register = {"sources": [source], "parameters": parameters}
    return catalog, register


class MaterialCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog, self.register = fixture_data()

    def test_valid_catalog_register_links(self):
        self.assertEqual(validate_material_catalog(self.catalog, self.register), [])

    def test_loader_refuses_assumption_by_default(self):
        with self.assertRaisesRegex(ValueError, "is an assumption"):
            load_permanent_magnet_material(
                self.catalog, self.register, MATERIAL_ID
            )

    def test_loader_maps_candidate_when_assumption_explicitly_allowed(self):
        material = load_permanent_magnet_material(
            self.catalog, self.register, MATERIAL_ID, allow_assumptions=True
        )
        self.assertEqual(material.grade, "N50")
        self.assertEqual(material.br_reference_T, 1.415)
        self.assertEqual(material.br_min_T, 1.39)
        self.assertEqual(material.br_max_T, 1.44)
        self.assertEqual(material.hcB_min_A_per_m, 939000.0)
        self.assertAlmostEqual(material.magnetization_parallel_Am(0.0, 293.15),
                               1.415 / (4.0e-7 * 3.141592653589793))
        self.assertIn("N50 supplier datasheet", material.source)

    def test_unknown_parameter_reference_is_reported(self):
        broken = copy.deepcopy(self.catalog)
        broken["materials"][0]["model_parameter_map"]["mu_recoil_parameter_id"] = "MISSING"
        errors = validate_material_catalog(broken, self.register)
        self.assertTrue(any("unknown MISSING" in error for error in errors))

    def test_unit_mismatch_is_reported_and_loader_rejects(self):
        broken = copy.deepcopy(self.register)
        next(p for p in broken["parameters"] if p["parameter_id"] == "MUR")["unit_si"] = "A/m"
        errors = validate_material_catalog(self.catalog, broken)
        self.assertTrue(any("unit must be 1" in error for error in errors))
        with self.assertRaisesRegex(ValueError, "integrity errors"):
            load_permanent_magnet_material(
                self.catalog, broken, MATERIAL_ID, allow_assumptions=True
            )

    def test_missing_source_is_reported(self):
        broken = copy.deepcopy(self.catalog)
        broken["materials"][0]["source_ids"] = ["UNKNOWN"]
        errors = validate_material_catalog(broken, self.register)
        self.assertTrue(any("unknown source_id UNKNOWN" in error for error in errors))

    def test_undigitized_curve_cannot_contain_points(self):
        broken = copy.deepcopy(self.catalog)
        broken["materials"][0]["curve_datasets"][0]["points"] = [{"x": 0.0, "y": 1.0}]
        errors = validate_material_catalog(broken, self.register)
        self.assertTrue(any("NOT_DIGITIZED curve must not contain points" in error for error in errors))

    def test_out_of_range_selected_br_is_rejected(self):
        broken = copy.deepcopy(self.catalog)
        broken["materials"][0]["model_selected_values"][0]["value_si"] = 1.5
        with self.assertRaisesRegex(ValueError, "outside the manufacturer"):
            load_permanent_magnet_material(
                broken, self.register, MATERIAL_ID, allow_assumptions=True
            )

    def test_material_without_mapping_is_not_loadable(self):
        broken = copy.deepcopy(self.catalog)
        broken["materials"][0]["model_parameter_map"] = {}
        with self.assertRaisesRegex(ValueError, "no implemented model"):
            load_permanent_magnet_material(
                broken, self.register, MATERIAL_ID, allow_assumptions=True
            )


if __name__ == "__main__":
    unittest.main()
