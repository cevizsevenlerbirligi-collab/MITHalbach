"""Typed Stage 0 reference architecture for MITHalbach."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    value: Any
    unit: str | None
    status: str
    evidence: str


@dataclass(frozen=True)
class SystemComponent:
    component_id: str
    name: str
    status: str
    parameters: tuple[ParameterSpec, ...]


@dataclass(frozen=True)
class SystemConnection:
    source_id: str
    target_id: str
    quantity: str
    unit: str
    status: str


def reference_system() -> dict:
    """Build the declared system architecture without fabricating missing values."""
    missing = "MISSING_INPUT"
    components = (
        SystemComponent(
            "wind_source", "Atmospheric wind input",
            "S1",
            (
                ParameterSpec("wind_speed", None, "m/s", missing, "No live or validated dataset"),
                ParameterSpec("air_density", None, "kg/m^3", missing, "No source-connected atmosphere model"),
                ParameterSpec("wind_direction", None, "rad", missing, "No source-connected wind-direction input"),
            ),
        ),
        SystemComponent(
            "hawt", "Horizontal-axis wind turbine",
            "S0",
            (
                ParameterSpec("rotor_radius", None, "m", missing, "Reference turbine dimensions unspecified"),
                ParameterSpec("blade_count", None, "1", missing, "Reference turbine geometry unspecified"),
                ParameterSpec("airfoil_polars", None, None, missing, "No validated airfoil data"),
                ParameterSpec("power_coefficient_model", None, "1", missing, "No source-backed Cp(lambda,beta) map"),
            ),
        ),
        SystemComponent(
            "cmg", "Coaxial magnetic gear",
            "S2",
            (
                ParameterSpec("inner_pole_pairs", 2, "1", "IMPLEMENTED_KINEMATIC_REFERENCE", "Javanmardi & Rahideh 2024 Table 3"),
                ParameterSpec("outer_pole_pairs", 5, "1", "IMPLEMENTED_KINEMATIC_REFERENCE", "Javanmardi & Rahideh 2024 Table 3"),
                ParameterSpec("modulator_segments", 7, "1", "IMPLEMENTED_KINEMATIC_REFERENCE", "Javanmardi & Rahideh 2024 Table 3"),
                ParameterSpec("speed_ratio_inner_over_outer", -2.5, "1", "THEORETICAL_RELATION", "Stationary modulator: omega_i/omega_o=-p_o/p_i"),
            ),
        ),
        SystemComponent(
            "pmsg", "Permanent-magnet synchronous generator",
            "S0",
            (
                ParameterSpec("pole_pairs", None, "1", missing, "Reference PMSG parameters unspecified"),
                ParameterSpec("stator_resistance", None, "ohm", missing, "No generator parameter source"),
                ParameterSpec("d_axis_inductance", None, "H", missing, "No generator parameter source"),
                ParameterSpec("q_axis_inductance", None, "H", missing, "No generator parameter source"),
                ParameterSpec("flux_linkage", None, "Wb", missing, "No generator parameter source"),
            ),
        ),
        SystemComponent(
            "rectifier", "Controlled or passive rectifier",
            "S0",
            (
                ParameterSpec("model", None, None, missing, "No power-electronics model"),
            ),
        ),
        SystemComponent(
            "dc_link", "DC link",
            "S0",
            (
                ParameterSpec("capacitance", None, "F", missing, "No DC-link parameter source"),
                ParameterSpec("nominal_voltage", None, "V", missing, "No system operating-point source"),
            ),
        ),
        SystemComponent(
            "dc_dc", "DC/DC converter",
            "S0",
            (
                ParameterSpec("conversion_model", None, None, missing, "No converter topology/parameters"),
            ),
        ),
        SystemComponent(
            "mppt", "MPPT controller",
            "S0",
            (
                ParameterSpec("strategy", None, None, missing, "No connected turbine/generator control model"),
            ),
        ),
        SystemComponent(
            "load", "Electrical load",
            "S0",
            (
                ParameterSpec("load_model", None, None, missing, "No load operating-point source"),
            ),
        ),
    )
    connections = (
        SystemConnection("wind_source", "hawt", "wind power", "W", "S1 formula; no validated turbine"),
        SystemConnection("hawt", "cmg", "mechanical torque", "N*m", "S1 relation; dynamic model absent"),
        SystemConnection("cmg", "pmsg", "mechanical torque/speed", "N*m; rad/s", "S2 kinematics; no generator model"),
        SystemConnection("pmsg", "rectifier", "AC electrical power", "W", "S0"),
        SystemConnection("rectifier", "dc_link", "DC power", "W", "S0"),
        SystemConnection("dc_link", "dc_dc", "DC power", "W", "S0"),
        SystemConnection("dc_dc", "mppt", "controlled DC power", "W", "S0"),
        SystemConnection("mppt", "load", "electrical power", "W", "S0"),
    )
    return {
        "schema_version": "1",
        "architecture": "wind_hawt_cmg_pmsg_rectifier_dc_link_dc_dc_mppt_load",
        "coordinate_convention": "SI; positive-z torque convention is maintained by CMG polar solver",
        "components": [asdict(component) for component in components],
        "connections": [asdict(connection) for connection in connections],
        "missing_inputs_policy": "Missing values remain null and MISSING_INPUT; never substituted with zero",
        "evidence_status": "SYSTEM_ARCHITECTURE_S1_NOT_INTEGRATED",
    }
