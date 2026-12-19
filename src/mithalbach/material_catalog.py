"""Strict bridge from the research material catalog to the analysis engine.

The loader consumes parsed JSON objects or explicit JSON file paths. It never
silently promotes assumptions to manufacturer data and never fetches remote
files. The research catalog and parameter register remain separate artifacts.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Mapping

from mithalbach.material import PermanentMagnetMaterial


_REQUIRED_UNITS = {
    "br_min_parameter_id": "T",
    "br_max_parameter_id": "T",
    "mu_recoil_parameter_id": "1",
    "alpha_br_parameter_id": "1/K",
    "hcB_min_parameter_id": "A/m",
    "hcJ_min_parameter_id": "A/m",
    "alpha_hcJ_parameter_id": "1/K",
}


def validate_material_catalog(
    catalog: Mapping[str, Any], register: Mapping[str, Any]
) -> list[str]:
    """Return cross-file integrity errors; an empty list means structurally linked."""
    errors: list[str] = []
    if catalog.get("schema_version") != 1:
        errors.append("catalog schema_version must be 1")
    if catalog.get("catalog_id") != "MITHALBACH_MATERIAL_CATALOG":
        errors.append("unexpected catalog_id")
    if catalog.get("canonical_policy", {}).get("internal_units") != "SI":
        errors.append("catalog internal_units must be SI")
    if catalog.get("canonical_policy", {}).get("temperature_unit") != "K":
        errors.append("catalog temperature_unit must be K")

    parameters = register.get("parameters", [])
    sources = register.get("sources", [])
    parameter_ids = [p.get("parameter_id") for p in parameters]
    source_ids = [s.get("source_id") for s in sources]
    parameter_set, source_set = set(parameter_ids), set(source_ids)
    if len(parameter_ids) != len(parameter_set):
        errors.append("parameter register contains duplicate parameter_id values")
    if len(source_ids) != len(source_set):
        errors.append("parameter register contains duplicate source_id values")

    material_ids: list[str] = []
    for material in catalog.get("materials", []):
        material_id = material.get("material_id", "<unknown>")
        material_ids.append(material_id)
        if len(material.get("source_ids", [])) != len(set(material.get("source_ids", []))):
            errors.append(f"{material_id}: duplicate source_ids")
        if len(material.get("property_parameter_ids", [])) != len(set(material.get("property_parameter_ids", []))):
            errors.append(f"{material_id}: duplicate property_parameter_ids")
        for source_id in material.get("source_ids", []):
            if source_id not in source_set:
                errors.append(f"{material_id}: unknown source_id {source_id}")
        for parameter_id in material.get("property_parameter_ids", []):
            if parameter_id not in parameter_set:
                errors.append(f"{material_id}: unknown parameter_id {parameter_id}")
        for curve in material.get("curve_datasets", []):
            if curve.get("source_id") not in material.get("source_ids", []):
                errors.append(f"{material_id}: curve source is not listed in source_ids")
            if curve.get("digitization_status") == "NOT_DIGITIZED" and curve.get("points"):
                errors.append(f"{material_id}: NOT_DIGITIZED curve must not contain points")
        mapping = material.get("model_parameter_map", {})
        for field, expected_unit in _REQUIRED_UNITS.items():
            parameter_id = mapping.get(field)
            if parameter_id is None:
                continue
            if parameter_id not in parameter_set:
                errors.append(f"{material_id}: model map references unknown {parameter_id}")
                continue
            record = next(p for p in parameters if p.get("parameter_id") == parameter_id)
            if record.get("unit_si") != expected_unit:
                errors.append(
                    f"{material_id}: {parameter_id} unit must be {expected_unit}, "
                    f"got {record.get('unit_si')}"
                )
            if parameter_id not in material.get("property_parameter_ids", []):
                errors.append(f"{material_id}: mapped parameter {parameter_id} is not in property_parameter_ids")
        selected_names = [v.get("name") for v in material.get("model_selected_values", [])]
        if len(selected_names) != len(set(selected_names)):
            errors.append(f"{material_id}: duplicate model_selected_values names")

    if len(material_ids) != len(set(material_ids)):
        errors.append("catalog contains duplicate material_id values")
    return errors


def _parameter_index(register: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {p["parameter_id"]: p for p in register.get("parameters", [])}


def _mapped_value(
    material: Mapping[str, Any],
    parameters: Mapping[str, Mapping[str, Any]],
    map_key: str,
    expected_unit: str,
    *,
    required: bool = False,
) -> float | None:
    parameter_id = material.get("model_parameter_map", {}).get(map_key)
    if parameter_id is None:
        if required:
            raise ValueError(f"material mapping is missing {map_key}")
        return None
    if parameter_id not in parameters:
        raise ValueError(f"parameter register has no {parameter_id}")
    record = parameters[parameter_id]
    if record.get("unit_si") != expected_unit:
        raise ValueError(
            f"{parameter_id} has unit {record.get('unit_si')}, expected {expected_unit}"
        )
    value = record.get("value_si")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"{parameter_id} value_si must be a finite number")
    if record.get("provenance_class") != "MANUFACTURER_SPECIFIED":
        raise ValueError(f"{parameter_id} must be manufacturer-specified")
    return float(value)


def load_permanent_magnet_material(
    catalog: Mapping[str, Any],
    register: Mapping[str, Any],
    material_id: str,
    *,
    allow_assumptions: bool = False,
) -> PermanentMagnetMaterial:
    """Build a C06-compatible material object from explicit catalog mappings.

    The selected Br reference in the current N50 record is a test-fixture
    assumption. Loading it requires allow_assumptions=True.
    """
    errors = validate_material_catalog(catalog, register)
    if errors:
        raise ValueError("catalog/register integrity errors: " + "; ".join(errors))

    matches = [
        item for item in catalog.get("materials", [])
        if item.get("material_id") == material_id
    ]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one material {material_id!r}")
    record = matches[0]
    mapping = record.get("model_parameter_map", {})
    if not mapping:
        raise ValueError(f"material {material_id} has no implemented model parameter mapping")
    if record.get("material_family", "").lower().find("permanent magnet") < 0:
        raise ValueError("only permanent-magnet catalog records are supported")
    if record.get("record_status") != "CANDIDATE_ONLY":
        raise ValueError("only candidate-only records are supported by this loader")

    selected_name = mapping.get("br_reference_selected_value_name")
    selected = [
        value for value in record.get("model_selected_values", [])
        if value.get("name") == selected_name
    ]
    if len(selected) != 1:
        raise ValueError("expected exactly one selected Br model value")
    selected_value = selected[0]
    if selected_value.get("unit_si") != "T":
        raise ValueError("selected Br model value must use T")
    if selected_value.get("provenance_class") not in {"ASSUMPTION", "SYNTHETIC_TEST_ONLY", "DERIVED"}:
        raise ValueError("selected Br value has unsupported provenance")
    if selected_value.get("not_supplier_guarantee") is not True:
        raise ValueError("selected Br assumption must be explicitly marked not_supplier_guarantee")
    if not allow_assumptions:
        raise ValueError(
            "selected Br reference is an assumption/test fixture; pass "
            "allow_assumptions=True only for controlled calculations"
        )
    br_reference = selected_value.get("value_si")
    if not isinstance(br_reference, (int, float)) or isinstance(br_reference, bool) or not math.isfinite(br_reference):
        raise ValueError("selected Br reference must be finite")
    br_reference = float(br_reference)

    parameters = _parameter_index(register)
    br_min = _mapped_value(record, parameters, "br_min_parameter_id", "T", required=True)
    br_max = _mapped_value(record, parameters, "br_max_parameter_id", "T", required=True)
    mu_recoil = _mapped_value(record, parameters, "mu_recoil_parameter_id", "1", required=True)
    alpha_br = _mapped_value(record, parameters, "alpha_br_parameter_id", "1/K", required=True)
    hcB_min = _mapped_value(record, parameters, "hcB_min_parameter_id", "A/m")
    hcJ_min = _mapped_value(record, parameters, "hcJ_min_parameter_id", "A/m")
    alpha_hcJ = _mapped_value(record, parameters, "alpha_hcJ_parameter_id", "1/K")

    if not br_min <= br_reference <= br_max:
        raise ValueError("selected Br reference lies outside the manufacturer Br interval")
    if (hcJ_min is None) != (alpha_hcJ is None):
        raise ValueError("HcJ minimum and its temperature coefficient must be mapped together")

    interval = record.get("valid_temperature_interval_K")
    if not isinstance(interval, list) or len(interval) != 2:
        raise ValueError("valid_temperature_interval_K must contain [min, max]")
    reference_temperature = record.get("reference_temperature_K")
    if not isinstance(reference_temperature, (int, float)) or isinstance(reference_temperature, bool):
        raise ValueError("reference_temperature_K must be numeric")

    source_records = {s["source_id"]: s for s in register.get("sources", [])}
    source_descriptions = []
    for source_id in record.get("source_ids", []):
        source = source_records[source_id]
        source_descriptions.append(f"{source.get('title', source_id)} ({source.get('url', '')})")

    return PermanentMagnetMaterial(
        grade=record["grade"],
        supplier=record["supplier"],
        br_reference_T=br_reference,
        br_min_T=br_min,
        br_max_T=br_max,
        mu_recoil=mu_recoil,
        reference_temperature_K=float(reference_temperature),
        alpha_br_per_K=alpha_br,
        valid_temperature_min_K=float(interval[0]),
        valid_temperature_max_K=float(interval[1]),
        hcB_min_A_per_m=hcB_min,
        hcJ_min_A_per_m=hcJ_min,
        alpha_hcJ_per_K=alpha_hcJ,
        source="; ".join(source_descriptions),
        evidence_status="PROVISIONAL_SUPPLIER_DATA_WITH_ASSUMED_MODEL_REFERENCE",
    )


def load_permanent_magnet_material_from_files(
    catalog_path: str | Path,
    register_path: str | Path,
    material_id: str,
    *,
    allow_assumptions: bool = False,
) -> PermanentMagnetMaterial:
    """Load local JSON files explicitly; no network or repository lookup occurs."""
    try:
        catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        register = json.loads(Path(register_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read material catalog/register JSON: {exc}") from exc
    return load_permanent_magnet_material(
        catalog, register, material_id, allow_assumptions=allow_assumptions
    )
