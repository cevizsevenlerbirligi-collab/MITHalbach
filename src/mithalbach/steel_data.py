"""Strict sample-specific interpolation for published M270-35A measurements.

This module is a tabulated-data utility. It does not provide a general steel
constitutive law, frequency interpolation, uncertainty propagation, or gear
solver coupling.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping


def _finite_sequence(values: tuple[float, ...], label: str) -> None:
    if len(values) < 2 or any(not math.isfinite(float(v)) for v in values):
        raise ValueError(f"{label} must contain at least two finite values")


def _strictly_increasing(values: tuple[float, ...], label: str) -> None:
    _finite_sequence(values, label)
    if any(a >= b for a, b in zip(values, values[1:])):
        raise ValueError(f"{label} must be strictly increasing")


def _interpolate(x: float, xs: tuple[float, ...], ys: tuple[float, ...], label: str) -> float:
    x = float(x)
    if not math.isfinite(x):
        raise ValueError(f"{label} query must be finite")
    if x < xs[0] or x > xs[-1]:
        raise ValueError(f"{label} query is outside the tabulated range [{xs[0]}, {xs[-1]}]")
    if x == xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            fraction = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + fraction * (ys[i + 1] - ys[i])
    raise ValueError(f"{label} query could not be bracketed")


@dataclass(frozen=True)
class TabulatedBHCurve:
    sample_id: str
    flux_density_T: tuple[float, ...]
    field_strength_A_per_m: tuple[float, ...]

    def __post_init__(self) -> None:
        if not self.sample_id.strip():
            raise ValueError("sample_id must be non-empty")
        if len(self.flux_density_T) != len(self.field_strength_A_per_m):
            raise ValueError("B and H arrays must have equal lengths")
        _strictly_increasing(self.flux_density_T, "B_T")
        _strictly_increasing(self.field_strength_A_per_m, "H_A_per_m")
        if self.flux_density_T[0] <= 0 or self.field_strength_A_per_m[0] < 0:
            raise ValueError("B must be positive and H must be non-negative")

    def h_at_b(self, flux_density_T: float) -> float:
        """Piecewise-linear H(B), bounded to the published B interval."""
        return _interpolate(flux_density_T, self.flux_density_T,
                            self.field_strength_A_per_m, "B_T")

    def b_at_h(self, field_strength_A_per_m: float) -> float:
        """Piecewise-linear inverse B(H), bounded to the published H interval."""
        return _interpolate(field_strength_A_per_m, self.field_strength_A_per_m,
                            self.flux_density_T, "H_A_per_m")


@dataclass(frozen=True)
class SpecificCoreLossCurve:
    sample_id: str
    frequency_Hz: float
    flux_density_T: tuple[float, ...]
    loss_W_per_kg: tuple[float, ...]

    def __post_init__(self) -> None:
        if not self.sample_id.strip():
            raise ValueError("sample_id must be non-empty")
        if not math.isfinite(self.frequency_Hz) or self.frequency_Hz <= 0:
            raise ValueError("frequency_Hz must be positive and finite")
        if len(self.flux_density_T) != len(self.loss_W_per_kg):
            raise ValueError("B and loss arrays must have equal lengths")
        _strictly_increasing(self.flux_density_T, "loss B_T")
        _finite_sequence(self.loss_W_per_kg, "loss_W_per_kg")
        if any(v < 0 for v in self.loss_W_per_kg):
            raise ValueError("specific core loss must be non-negative")

    def loss_at_b(self, flux_density_T: float) -> float:
        """Piecewise-linear loss(B) at this curve's exact frequency only."""
        return _interpolate(flux_density_T, self.flux_density_T,
                            self.loss_W_per_kg, "loss B_T")


@dataclass(frozen=True)
class M270SampleData:
    sample_id: str
    inner_diameter_mm: float
    outer_diameter_mm: float
    bh_curve: TabulatedBHCurve
    loss_curves: tuple[SpecificCoreLossCurve, ...]

    def loss_curve(self, frequency_Hz: float) -> SpecificCoreLossCurve:
        matches = [c for c in self.loss_curves if c.frequency_Hz == float(frequency_Hz)]
        if len(matches) != 1:
            available = ", ".join(str(c.frequency_Hz) for c in self.loss_curves)
            raise ValueError(
                f"frequency {frequency_Hz!r} Hz is not tabulated for {self.sample_id}; "
                f"available: {available}"
            )
        return matches[0]


@dataclass(frozen=True)
class M270MaterialDataset:
    dataset_id: str
    grade: str
    samples: tuple[M270SampleData, ...]

    def sample(self, sample_id: str) -> M270SampleData:
        matches = [s for s in self.samples if s.sample_id == sample_id]
        if len(matches) != 1:
            raise ValueError(f"unknown or ambiguous sample_id {sample_id!r}")
        return matches[0]

    def h_at_b(self, sample_id: str, flux_density_T: float) -> float:
        return self.sample(sample_id).bh_curve.h_at_b(flux_density_T)

    def b_at_h(self, sample_id: str, field_strength_A_per_m: float) -> float:
        return self.sample(sample_id).bh_curve.b_at_h(field_strength_A_per_m)

    def loss_at(self, sample_id: str, frequency_Hz: float, flux_density_T: float) -> float:
        return self.sample(sample_id).loss_curve(frequency_Hz).loss_at_b(flux_density_T)


def load_m270_35a_dataset(dataset: Mapping[str, Any]) -> M270MaterialDataset:
    """Load the research-repository JSON shape without silently filling gaps."""
    if dataset.get("dataset_id") != "DEMS2020-M270-35A-TOROIDAL":
        raise ValueError("unsupported material dataset_id")
    if dataset.get("grade") != "M270-35A":
        raise ValueError("dataset grade must be M270-35A")
    if dataset.get("measurement_context", {}).get("uncertainty_status") != "NOT_REPORTED":
        raise ValueError("this dataset loader expects explicit NOT_REPORTED uncertainty")
    samples: list[M270SampleData] = []
    seen: set[str] = set()
    for raw in dataset.get("samples", []):
        sample_id = raw["sample_id"]
        if sample_id in seen:
            raise ValueError(f"duplicate sample_id {sample_id}")
        seen.add(sample_id)
        geometry = raw["geometry"]
        inner = float(geometry["inner_diameter_mm"])
        outer = float(geometry["outer_diameter_mm"])
        if not (math.isfinite(inner) and math.isfinite(outer) and 0 < inner < outer):
            raise ValueError(f"{sample_id}: invalid toroidal geometry")
        bh = raw["b_h_points"]
        bh_curve = TabulatedBHCurve(
            sample_id=sample_id,
            flux_density_T=tuple(float(p["B_T"]) for p in bh),
            field_strength_A_per_m=tuple(float(p["H_A_per_m"]) for p in bh),
        )
        loss_curves = tuple(
            SpecificCoreLossCurve(
                sample_id=sample_id,
                frequency_Hz=float(curve["frequency_Hz"]),
                flux_density_T=tuple(float(p["B_T"]) for p in curve["points"]),
                loss_W_per_kg=tuple(float(p["loss_W_per_kg"]) for p in curve["points"]),
            )
            for curve in raw["specific_core_loss"]
        )
        frequencies = [curve.frequency_Hz for curve in loss_curves]
        if len(frequencies) != len(set(frequencies)):
            raise ValueError(f"{sample_id}: duplicate loss frequencies")
        samples.append(M270SampleData(sample_id, inner, outer, bh_curve, loss_curves))
    if not samples:
        raise ValueError("dataset must contain at least one sample")
    return M270MaterialDataset(dataset["dataset_id"], dataset["grade"], tuple(samples))
