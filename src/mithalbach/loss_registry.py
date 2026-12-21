"""Explicit inventory and de-duplicating ledger for modeled component losses."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from types import MappingProxyType
from typing import Any, Mapping


@dataclass(frozen=True)
class LossDefinition:
    loss_id: str
    mechanism: str
    equation: str | None
    required_inputs: tuple[str, ...]
    output_unit: str
    status: str
    model_owner: str | None
    validity_range: str
    uncertainty_status: str
    verification_method: str


LOSS_REGISTRY = MappingProxyType({
    "pmsg_stator_copper": LossDefinition(
        loss_id="pmsg_stator_copper",
        mechanism="Three-phase PMSG stator copper loss",
        equation="P_cu = 3/2 * R_s * (i_d^2 + i_q^2)",
        required_inputs=("r_s_ohm", "i_d_a", "i_q_a"),
        output_unit="W",
        status="IMPLEMENTED_FORMULA",
        model_owner="mithalbach.pmsg.pmsg_dq_operating_point",
        validity_range=(
            "Balanced three-phase, peak-valued synchronous dq currents, "
            "constant stator resistance; no temperature dependence"
        ),
        uncertainty_status="NOT_PROPAGATED",
        verification_method="PMSG unit tests and steady-state dq power balance",
    ),
    "m270_specific_core_loss": LossDefinition(
        loss_id="m270_specific_core_loss",
        mechanism="Sample-specific M270-35A specific core-loss data",
        equation="tabulated specific loss(B) at an exact published frequency",
        required_inputs=("sample_id", "frequency_Hz", "flux_density_T"),
        output_unit="W/kg",
        status="TABULATED_DATA_ONLY",
        model_owner="mithalbach.steel_data.M270MaterialDataset.loss_at",
        validity_range=(
            "Two published toroidal samples; piecewise-linear B interpolation "
            "within the tabulated range at tabulated frequencies only"
        ),
        uncertainty_status="NOT_REPORTED_IN_SOURCE",
        verification_method="Published-node and interpolation tests",
    ),
    "pmsg_iron_core": LossDefinition(
        loss_id="pmsg_iron_core",
        mechanism="PMSG stator iron loss",
        equation=None,
        required_inputs=("core_geometry", "material_loss_data", "flux_waveform"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No generator core geometry or flux waveform is available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires a validated frequency/flux-dependent core model",
    ),
    "permanent_magnet_eddy": LossDefinition(
        loss_id="permanent_magnet_eddy",
        mechanism="Permanent-magnet eddy-current loss",
        equation=None,
        required_inputs=("conductivity", "segmentation", "time_varying_field"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No transient field or magnet segmentation model is available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires a transient electromagnetic benchmark",
    ),
    "gear_core_loss": LossDefinition(
        loss_id="gear_core_loss",
        mechanism="Coaxial magnetic gear core loss",
        equation=None,
        required_inputs=("gear_geometry", "material_bh_data", "flux_waveform"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No dynamic gear field or validated loss model is available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires source-backed gear materials and dynamic validation",
    ),
    "bearing_friction": LossDefinition(
        loss_id="bearing_friction",
        mechanism="Shaft and bearing friction",
        equation=None,
        required_inputs=("bearing_type", "load", "speed", "lubrication"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No bearing design or load data is available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires bearing-specific model and measurements",
    ),
    "windage": LossDefinition(
        loss_id="windage",
        mechanism="Mechanical windage",
        equation=None,
        required_inputs=("rotor_geometry", "air_properties", "speed"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No supported rotor geometry or validated flow model is available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires a documented aerodynamic model or measurements",
    ),
    "power_electronics": LossDefinition(
        loss_id="power_electronics",
        mechanism="Rectifier and DC/DC converter losses",
        equation=None,
        required_inputs=("topology", "switching_parameters", "current", "voltage"),
        output_unit="W",
        status="NOT_IMPLEMENTED",
        model_owner=None,
        validity_range="No power-electronic topology or component parameters are available",
        uncertainty_status="UNAVAILABLE",
        verification_method="Requires topology-specific efficiency or switching model",
    ),
})


@dataclass(frozen=True)
class LossRecord:
    loss_id: str
    component_id: str
    power_W: float
    model_owner: str
    operating_point: tuple[tuple[str, float], ...]


class LossLedger:
    """Aggregate only implemented, non-duplicated component loss records."""

    def __init__(self) -> None:
        self._records: dict[tuple[str, str], LossRecord] = {}

    def record(
        self,
        loss_id: str,
        component_id: str,
        power_W: float,
        operating_point: Mapping[str, Any],
    ) -> LossRecord:
        definition = LOSS_REGISTRY.get(loss_id)
        if definition is None:
            raise ValueError(f"Unknown loss_id {loss_id!r}")
        if definition.status != "IMPLEMENTED_FORMULA" or definition.output_unit != "W":
            raise ValueError(f"Loss {loss_id!r} has no implemented total-watt model")
        if not isinstance(component_id, str) or not component_id.strip():
            raise ValueError("component_id must be a non-empty string")
        if isinstance(power_W, bool) or not isinstance(power_W, (int, float)):
            raise ValueError("power_W must be a finite non-negative number")
        power = float(power_W)
        if not math.isfinite(power) or power < 0:
            raise ValueError("power_W must be a finite non-negative number")
        if not isinstance(operating_point, Mapping):
            raise ValueError("operating_point must be a mapping")

        normalized_point: dict[str, float] = {}
        for name, value in operating_point.items():
            if not isinstance(name, str) or not name:
                raise ValueError("operating_point keys must be non-empty strings")
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(
                    f"operating_point[{name!r}] must be finite and numeric"
                )
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(
                    f"operating_point[{name!r}] must be finite and numeric"
                )
            normalized_point[name] = numeric_value
        missing = set(definition.required_inputs) - normalized_point.keys()
        if missing:
            raise ValueError(
                f"operating_point is missing required inputs: {', '.join(sorted(missing))}"
            )

        key = (loss_id, component_id)
        if key in self._records:
            raise ValueError(
                f"Loss {loss_id!r} is already recorded for component {component_id!r}"
            )
        record = LossRecord(
            loss_id=loss_id,
            component_id=component_id,
            power_W=power,
            model_owner=definition.model_owner or "",
            operating_point=tuple(sorted(normalized_point.items())),
        )
        self._records[key] = record
        return record

    @property
    def total_loss_W(self) -> float:
        try:
            total = math.fsum(record.power_W for record in self._records.values())
        except OverflowError as exc:
            raise ValueError("Total loss is outside the finite numeric range") from exc
        if not math.isfinite(total):
            raise ValueError("Total loss is outside the finite numeric range")
        return total

    def as_dict(self) -> dict[str, Any]:
        return {
            "evidence_status": "COMPONENT_LOSS_LEDGER_NOT_SYSTEM_VALIDATED",
            "entries": [
                {
                    "loss_id": record.loss_id,
                    "component_id": record.component_id,
                    "power_W": record.power_W,
                    "unit": "W",
                    "model_owner": record.model_owner,
                    "operating_point": dict(record.operating_point),
                }
                for record in self._records.values()
            ],
            "total_component_loss_W": self.total_loss_W,
            "unmodeled_loss_ids": [
                loss_id for loss_id, definition in LOSS_REGISTRY.items()
                if definition.status == "NOT_IMPLEMENTED"
            ],
        }


def loss_registry() -> tuple[dict[str, Any], ...]:
    """Return a JSON-friendly snapshot of all implemented and missing mechanisms."""
    return tuple(asdict(definition) for definition in LOSS_REGISTRY.values())
