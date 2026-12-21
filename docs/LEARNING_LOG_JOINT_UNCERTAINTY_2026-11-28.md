# Learning Record: Joint Correlated Uncertainty Engine

**Date:** 2026-11-28  
**Subsystem:** uncertainty schema, full joint covariance, linearized propagation and Monte Carlo  
**Implementation commit:** `e5107f56b4ccb492974025c925c5e4d3efd6df95`  
**End-to-end study commit:** `d9731ef164a3fe143cc56aafc6fa25b8175546f6`

## 1. Previous limitation

The original uncertainty API propagated parameter, per-point position and optional measurement covariance as independent sources. It could accept a full 3x3 covariance for each point, but it did not represent cross-covariance between different source families such as specimen center, probe registration, magnet dimensions and orientation. Consequently, it could not preserve the complete correlated state uncertainty through the prediction.

## 2. Implemented correction

Added `src/mithalbach/joint_uncertainty.py` with:
- ordered state variables carrying role, value, unit, coordinate frame, characteristic finite-difference scale and source ID;
- source records carrying kind, evidence status and provenance reference;
- one full covariance matrix whose row/column order is explicitly the variables list order;
- symmetry, positive-semidefinite and zero-variance consistency checks;
- central finite-difference propagation using the complete covariance, including cross-source terms;
- full output covariance across all field components and observation points;
- seeded multivariate Monte Carlo with invalid-sample accounting and empirical 95% intervals.

Six focused tests cover metadata validation, source identity, PSD rejection, correlated linear propagation, seeded Monte Carlo reproducibility and cross-point covariance retention. The full test suite passed **225 tests** on commit `d9731ef164a3fe143cc56aafc6fa25b8175546f6` in GitHub Actions run [#46165007380](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007380), Python 3.12.

## 3. End-to-end synthetic verification

Workflow [#46165007455](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007455) executed `scripts/run_joint_uncertainty_verification.py` on the exact end-to-end study commit. The artifact `mithalbach-joint-uncertainty` (ID `15270679847`) was downloaded and inspected.

- 12 state variables across material, geometry, orientation and probe-registration source groups.
- Full 12x12 covariance with explicit non-zero cross-source correlations.
- 5,000 seeded Monte Carlo samples; 5,000 valid, 0 invalid.
- Maximum relative difference between linearized and Monte Carlo field standard deviations: **1.6144%**, below the preregistered **8%** limit.
- Maximum cross-point output covariance magnitude: **8.23797e-9 T^2**, confirming shared-state correlations survive into the output covariance.
- All schema, valid-sample, linearized-vs-Monte-Carlo and cross-point covariance gates: **PASS**.

Artifact ZIP SHA-256: `f955c17ac6dc34296161265b3214df564ed3ffa4edb28179261242b0dffbe4dd`.  
Evidence JSON SHA-256: `0f6afb5cc199085e817f5e33be1d00f6b58bf9007a4c92fdfc13981949a3f0b9`.

## 4. Interpretation boundary and remaining work

The study deliberately uses **synthetic** uncertainty values and correlations. It verifies the engine's schema, covariance mathematics, units/frames/provenance metadata handling, correlation propagation, deterministic Monte Carlo and linearization comparison. It does not provide actual Hall-probe calibration uncertainty, measured specimen dimensional uncertainty, measured alignment covariance or data-derived distributions.

The software uncertainty gate is **PASSED for the declared synthetic end-to-end workflow**. The physical uncertainty budget remains open until traceable instrument and specimen records are available. The predictor receives numeric values in the declared units; callers must convert to the solver's expected SI convention before prediction. No automatic unit conversion is claimed.

Next: integrate this schema with real calibration/evaluation data structures, add unit/frame conversion guards at ingestion boundaries, perform finite-difference step sensitivity, and replace synthetic source records with traceable measurement records when available.
