# Changelog

## 0.3.0.dev0
- Audited GLS and joint-covariance propagation; improved scale-aware whitening and QR-based parameter covariance, and added optional latent-position EIV calibration with full joint XYZ/field covariance and independent mathematical reference tests.
- Recorded a target Windows laptop pilot benchmark and local loopback API evaluation with commit-specific evidence; FEM was explicitly skipped because Gmsh/GetDP were unavailable.
- Added optional full joint-covariance propagation to frozen held-out evaluation, bound to the exact fitted parameters and selected measurement coordinates, with marginal consistency checks and bounded input/point counts.
- Added optional fixed-geometry generalized least-squares fitting for full correlated B-field covariance, with exact CSV/row/value binding, positive-definite validation and source provenance.
- Added scale-aware numerical stress tests for the finite-prism solvers.
- Added per-measurement residual analysis and explicit distance-bin diagnostics.
- Added first-order and seeded Monte Carlo parameter/position uncertainty propagation, with invalid-sample accounting and strict/shared transfer covariance mapping.
- Added paired frozen-model comparison with conditional Gaussian AIC/AICc/BIC.
- Added independent volume-integral prism solver for numerical cross-checking.
- Added multi-magnet vector superposition, per-magnet contributions and oriented-box overlap checks.
- Added variable-angle Halbach ring/multi-ring geometry and cylindrical target/leakage metrics.
- Added deterministic coordinate-search angle optimization, Pareto filtering and seeded tolerance Monte Carlo.
- Added coordinate-preserving spatial residual bins, dependency-free SVG residual maps, coordinate-resolved target field-gradient samples and SVG gradient maps.
- Added hard virtual design preflight gates for Halbach geometry, objective-region disjointness and sampled solver-domain clearance.
- Added matched-resolution baseline-versus-optimized Halbach metric comparison to optimization results.
- Added optional multi-resolution quadrature stability verification for baseline and optimized finalist designs.
- Added CLI workflows for multi-magnet field prediction, Halbach design preflight, region evaluation and angle optimization.
- Added Markdown research reports and SHA-256 run manifests.
- Added cross-platform installation and scientific-scope documentation.
- No physical validation is claimed.

## 0.2.0
- Added a numerical uniformly magnetized rectangular-prism field solver based on six-face magnetic surface-charge integration.
- Added quadrature-order convergence diagnostics.
- Added experiment metadata validation and SHA-256 raw/metadata manifests.
- Added regression tests for far-field dipole behavior, finite center field, surface handling and provenance.
- Expanded the layered scientific development strategy and roadmap.
- No physical validation is claimed. The prism solver still requires an independent trusted-reference cross-check.

## 0.1.0
- Added research question, hypotheses and staged validation protocol.
- Added point-dipole field and moment calibration.
- Added frozen validation and strict/shared no-refit transfer.
- Added vector-field metrics, uncertainty diagnostics and synthetic tests.


## 2026-12-18 - Research-scope and documentation update
- Added the Turkish integrated research roadmap for the wind-turbine / coaxial magnetic gear / PMSG / MPPT system.
- Added a Turkish formula registry covering wind resource, BEM, MPPT, CMG, Maxwell stress, drivetrain dynamics, generator, thermal losses and annual net energy.
- Recorded the change from marine-current concept to wind as the current reference energy-source scenario.
- Added an explicit multiscale material research track from atomic/quantum chemistry through crystal/micromagnetic parameters to finite-magnet models.
- Preserved the existing virtual-laboratory roadmap and documented numerical/experimental evidence boundaries, including unresolved CMG pole-reference alternatives.
- Documentation-only change: no simulation, source-code implementation, test run or physical experiment is claimed by this entry.
