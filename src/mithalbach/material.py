"""Source-backed permanent-magnet data and bounded linear recoil response.

This module deliberately does not solve a magnetostatic field problem and does
not predict irreversible demagnetization. It evaluates a scalar, easy-axis
recoil-line approximation from a caller-supplied local internal field.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

MU0_H_PER_M = 4.0e-7 * math.pi


@dataclass(frozen=True)
class PermanentMagnetMaterial:
    """Material parameters at a stated reference temperature.

    br_reference_T is a selected value within the source's Br range, not an
    automatically inferred value. Coercivity fields are optional lower-bound
    data and are not used to construct the recoil line.
    """

    grade: str
    supplier: str
    br_reference_T: float
    mu_recoil: float
    reference_temperature_K: float
    alpha_br_per_K: float
    valid_temperature_min_K: float
    valid_temperature_max_K: float
    br_min_T: float | None = None
    br_max_T: float | None = None
    hcB_min_A_per_m: float | None = None
    hcJ_min_A_per_m: float | None = None
    alpha_hcJ_per_K: float | None = None
    source: str = ""
    evidence_status: str = "PROVISIONAL_SUPPLIER_DATA"

    def __post_init__(self) -> None:
        if not self.grade.strip() or not self.supplier.strip():
            raise ValueError("grade and supplier must be non-empty")
        positive = {
            "br_reference_T": self.br_reference_T,
            "mu_recoil": self.mu_recoil,
            "reference_temperature_K": self.reference_temperature_K,
            "valid_temperature_min_K": self.valid_temperature_min_K,
            "valid_temperature_max_K": self.valid_temperature_max_K,
        }
        for name, value in positive.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite")
        if self.br_min_T is not None and (not math.isfinite(self.br_min_T) or self.br_min_T <= 0):
            raise ValueError("br_min_T must be positive and finite when supplied")
        if self.br_max_T is not None and (not math.isfinite(self.br_max_T) or self.br_max_T <= 0):
            raise ValueError("br_max_T must be positive and finite when supplied")
        if (self.br_min_T is None) != (self.br_max_T is None):
            raise ValueError("br_min_T and br_max_T must be supplied together")
        if self.br_min_T is not None and (
            self.br_max_T < self.br_min_T
            or not self.br_min_T <= self.br_reference_T <= self.br_max_T
        ):
            raise ValueError("br_reference_T must lie within the supplied Br range")
        if self.mu_recoil < 1.0:
            raise ValueError("mu_recoil must be >= 1 for this recoil-line model")
        if self.valid_temperature_max_K < self.valid_temperature_min_K:
            raise ValueError("valid temperature interval is reversed")
        if not (
            self.valid_temperature_min_K
            <= self.reference_temperature_K
            <= self.valid_temperature_max_K
        ):
            raise ValueError("reference temperature must lie in the valid interval")
        if not math.isfinite(self.alpha_br_per_K):
            raise ValueError("alpha_br_per_K must be finite")
        for name in ("hcB_min_A_per_m", "hcJ_min_A_per_m"):
            value = getattr(self, name)
            if value is not None and (not math.isfinite(value) or value <= 0):
                raise ValueError(f"{name} must be positive and finite when supplied")
        if self.alpha_hcJ_per_K is not None and not math.isfinite(self.alpha_hcJ_per_K):
            raise ValueError("alpha_hcJ_per_K must be finite when supplied")
        if self.hcJ_min_A_per_m is not None and self.alpha_hcJ_per_K is None:
            raise ValueError("alpha_hcJ_per_K is required when hcJ data is supplied")

    def _check_temperature(self, temperature_K: float) -> float:
        temperature = float(temperature_K)
        if not math.isfinite(temperature):
            raise ValueError("temperature_K must be finite")
        if not self.valid_temperature_min_K <= temperature <= self.valid_temperature_max_K:
            raise ValueError("temperature is outside the source-valid interval")
        return temperature

    def br_at_temperature(self, temperature_K: float) -> float:
        """First-order Br correction, valid only in the declared interval."""
        temperature = self._check_temperature(temperature_K)
        factor = 1.0 + self.alpha_br_per_K * (
            temperature - self.reference_temperature_K
        )
        if factor <= 0.0:
            raise ValueError("temperature correction produced non-positive Br")
        return self.br_reference_T * factor

    def hcj_min_at_temperature(self, temperature_K: float) -> float:
        """Temperature-adjusted supplier lower bound; not a knee curve."""
        temperature = self._check_temperature(temperature_K)
        if self.hcJ_min_A_per_m is None or self.alpha_hcJ_per_K is None:
            raise ValueError("intrinsic coercivity data is not available")
        factor = 1.0 + self.alpha_hcJ_per_K * (
            temperature - self.reference_temperature_K
        )
        if factor <= 0.0:
            raise ValueError("temperature correction produced non-positive HcJ")
        return self.hcJ_min_A_per_m * factor

    def magnetization_parallel_Am(
        self, internal_field_parallel_A_per_m: float, temperature_K: float
    ) -> float:
        """Return M_parallel on the linear recoil line [A/m].

        H_parallel is the local internal field component along the defined
        magnet easy axis. This reversible scalar approximation is not a
        hysteresis-loop or irreversible-demagnetization model.
        """
        field = float(internal_field_parallel_A_per_m)
        if not math.isfinite(field):
            raise ValueError("internal_field_parallel_A_per_m must be finite")
        br = self.br_at_temperature(temperature_K)
        return br / MU0_H_PER_M + (self.mu_recoil - 1.0) * field
