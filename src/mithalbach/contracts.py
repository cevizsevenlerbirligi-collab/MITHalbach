"""Typed versioned contracts for the local MITHalbach API."""
from __future__ import annotations

from typing import TypedDict


class UnitQuantity(TypedDict):
    value: object
    unit: str


class JobRequestV1(TypedDict):
    schema_version: str
    action: str
    n_r: int
    n_phi: int
    n_z: int


HALBACH_CONFIGURATION_CONTRACT_V1 = {
    "contract_id": "mithalbach.fixed_halbach_configuration",
    "contract_version": "1",
    "coordinate_frame": "global Cartesian XY plane with Z axial offset",
    "units": {
        "length": "m",
        "angle": "rad",
        "magnetization": "A/m",
        "field": "T",
    },
    "angle_semantics": {
        "rotor_phase_rad": "rigid ring rotation in global XY frame",
        "magnetization_pattern_phase_rad": "local offset from radial toward tangential direction",
        "magnetization_angle_from_radial_rad": "absolute local angle used by optimizer",
    },
    "result_schema": "mithalbach.fixed_halbach_job_result",
    "result_schema_version": "1",
    "evidence_rule": "The fixed Halbach example is illustrative/synthetic; numerical output is not experimental validation.",
}


def fixed_halbach_configuration_snapshot(config: dict, regions: dict) -> dict:
    """Create a read-only contract response from the fixed repository inputs."""
    snapshot = {
        "contract": HALBACH_CONFIGURATION_CONTRACT_V1,
        "configuration": config,
        "regions": regions,
    }
    return snapshot
