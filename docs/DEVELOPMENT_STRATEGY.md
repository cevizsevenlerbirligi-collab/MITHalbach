# MITHalbach layered development strategy

## Governing rule
A layer is complete only when equations, assumptions, tests, failure modes and evidence status are explicit. Software tests are not physical validation.

## Layer 0: research governance
Freeze the primary question and H1/H0/H2 hierarchy. Predeclare acceptance criteria before final evaluation. Keep splits immutable. Label outputs theoretical, synthetic/software-test, simulated, measured, validated or inconclusive.

## Layer 1: measurement integrity
Declare SI units, global frame, probe sensing point and transforms. Preserve raw readings and hash raw/metadata files. Record instrument, axes, calibration state, temperature, background procedure and protocol version. Keep repeats until aggregation is justified. Derive uncertainty from actual device specifications, repeatability and positioning.

## Layer 2: physical forward models
Dipole is the far-field baseline. The finite-prism solver assumes uniform magnetization and integrates magnetic surface charge over six faces. Verify quadrature convergence at actual sensor positions and check the far-field dipole limit. Compare models on identical held-out points. It does not automatically represent nonuniform magnetization, chamfers, temperature dependence or sensor volume averaging.

## Layer 3: parameter estimation
Start with a low-parameter identifiable fit. Keep center, dimensions, orientation and sensor transforms independently measured unless identifiability analysis justifies fitting them. Inspect rank, singular values, condition number and residual structure before expanding parameters.

## Layer 4: independent validation and transfer
Fit A calibration rows only. Freeze parameter artifacts and hashes. Evaluate A validation and B strict/shared transfer without refitting. Report dimensional and uncertainty-normalized errors.

## Layer 5: multi-magnet physics
Measure magnet 1, magnet 2 and both together at identical registered points. Compare vectors, not magnitudes. Diagnose fixture, registration, background and specimen-state effects before interpreting residuals.

## Layer 6: Halbach application
Lock geometry, target/leakage regions, weights and baseline before optimization. Vector-sum validated finite-magnet fields. Report target field, leakage, focus ratio, magnitude homogeneity, direction spread and gradients separately. Use multi-objective optimization and tolerance/uncertainty analysis. Experimentally validate selected configurations.

## Layer 7: reproducibility
Every run records code commit, config/input hashes, model, parameters and timestamp. Preserve failed runs and protocol deviations. No novelty claims without systematic literature review.

## v0.2 increment
Introduces a quadrature-based finite-prism forward model and raw-file provenance metadata. It does not complete covariance-aware fitting, physical calibration/transfer, two-magnet validation or Halbach optimization.
