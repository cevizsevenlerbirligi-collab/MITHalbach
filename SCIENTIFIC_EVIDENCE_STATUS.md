# MITHalbach Scientific Evidence Status

Status date: 2026-12-21

## Publicly claimed implementation

The public frontend is a static interface backed by Python API handlers that call the canonical MITHalbach field and Halbach modules. These routes are implemented and pass local software tests.

## Evidence classes

| Capability | Evidence status | Limitation |
|---|---|---|
| Finite-prism field model | IMPLEMENTED, TESTED, NUMERICALLY_VERIFIED where independent checks exist | No physical magnet measurements |
| Public field API contract | IMPLEMENTED, TESTED | Local engine parity only |
| Public field browser workspace | IMPLEMENTED, TESTED | No hosted browser or external smoke verification |
| Halbach ring model/search | IMPLEMENTED, TESTED | Fixed-resolution local heuristic; no global optimum claim |
| Public Halbach API/browser | IMPLEMENTED, TESTED | Local handler only; no hosted behavior or measurement |
| Wind, PMSG dq, MPPT reference, thermal formulas | IMPLEMENTED, TESTED | Formula-level modules, not complete validated subsystems |
| Physical MITHalbach machine | NOT EXPERIMENTALLY VALIDATED | No actual measurement data |
| Energy or torque improvement | NOT_YET_REVIEWED / no validation | No device data or system experiment |
| Generated JSON artifacts | NOT_YET_REVIEWED | Hashes establish provenance only |

## Scientific statements

- Field outputs are analytical finite-prism model outputs for uniform prescribed magnetization.
- No point-dipole replacement is used for the public finite-prism calculation.
- Halbach search results are hypothetical local-search comparisons at fixed quadrature and with fixed objective weights.
- The public interface must not claim experimental verification, manufacturing feasibility, a global optimum or performance improvement.
- Software tests establish implementation behavior, not physical validity.
