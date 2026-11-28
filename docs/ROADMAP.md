# Development roadmap

## v0.1 foundation
- [x] Research question, hypotheses, dipole baseline, calibration, frozen evaluation, no-refit transfer and synthetic tests.

## v0.2 measurement integrity + finite-prism model
- [x] Raw-file SHA-256 manifest and minimum metadata validation.
- [x] Uniformly magnetized rectangular-prism surface-charge quadrature solver.
- [x] Closed-form exterior rectangular-prism geometry-tensor solver.
- [x] Cross-method comparison tests at generic exterior points.
- [x] Geometry-tensor symmetry and trace-free tests.
- [x] Magnetization linearity and rotation-covariance tests.
- [x] Far-field dipole-limit regression test.
- [x] Numerical stress-test suite: high aspect ratio, near-face exterior points, scale covariance, far-field dipole limit, inversion symmetry and invalid geometry (CI run #27 passed).
- [x] Independent volume-integral quadrature solver, cross-checked against the closed-form solver; 78-test CI pass. This is an independent numerical formulation, not independent physical validation.
- [x] Three-formulation cross-check report: closed form versus surface-charge and volume-integral quadrature, per-point vector errors and separate final-order gates; rotated/high-aspect-ratio test coverage (158-test CI pass).
- [x] Three-formulation cross-check report: closed form versus surface-charge and volume-integral quadrature, per-point vector errors and separately declared final-order gates.
- [ ] Third-party/FEM cross-check and experimental validation.
- [ ] Actual sensor/fixture/specimen uncertainty budget.
- [x] Conditional parameter covariance for weighted dipole/prism fits; first-order field covariance propagation from fitted parameters and optional probe-position uncertainty; strict/shared transfer covariance mapping (63-test CI pass).
- [x] Seeded nonlinear Monte Carlo prediction propagation available in the low-level API and evaluation/transfer CLI.
- [ ] Correlated geometry/sensor covariance ingestion, covariance-aware fitting with uncertain coordinates and independent uncertainty validation.

## v0.3 calibration and model comparison
- [x] Model-selectable calibration workflow: point dipole or uniform rectangular prism.
- [x] Linear weighted least-squares fit of global prism magnetization.
- [x] Rank, singular-value and condition-number diagnostics.
- [x] Conditional parameter covariance when component standard uncertainties are supplied.
- [x] Frozen-parameter A evaluation and B no-refit transfer for finite-prism model.
- [x] Synthetic end-to-end workflow tests and full CI pass (33 tests).
- [x] Per-measurement residual vectors, norms, standardized residuals and explicit distance-bin diagnostics integrated into frozen A evaluation and B transfer.
- [x] Coordinate-preserving 3D spatial residual bins with original IDs and cell bounds integrated into evaluation/transfer CLI (104-test CI pass).
- [x] Dependency-free SVG residual maps (xy/xz/yz, residual norm or components) from coordinate-preserving residual records.
- [x] Paired comparison of frozen dipole/prism predictions on identical held-out rows, with residual metrics and conditional Gaussian AIC/AICc/BIC when justified component uncertainties exist (72-test CI pass).
- [ ] Pre-register decision thresholds and model-selection policy tied to measurement uncertainty before examining final test results.

## v0.4 experimental validation
- [ ] Real A/B specimen metadata and Hall-probe data.
- [ ] Pre-registered thresholds from actual measurement uncertainty.
- [ ] A calibration, independent validation and B no-refit transfer.

## v0.5 multi-magnet physics
- [x] Virtual multi-magnet vector-field engine with analytic, surface-quadrature and volume-integral solver choices; oriented-box overlap checks and per-magnet contributions (86-test CI pass).
- [ ] Experimental isolated/combined measurements at identical points.
- [ ] Diagnose registration, fixture, background and specimen-state discrepancies from real measurements.

## v0.6 Halbach application
- [ ] Lock final geometry and target/leakage volumes.
- [x] Variable-angle radial/tangential ring geometry, multi-ring builder, ideal dipole-order starting pattern, cylindrical target/leakage quadrature and volume-weighted focus/homogeneity metrics (94-test CI pass).
- [x] Virtual design preflight: unique ring IDs, valid/non-overlapping oriented magnet geometry, disjoint cylindrical objective regions and sampled quadrature-point clearance from magnet volumes.
- [x] Matched-resolution initial-pattern versus optimized-pattern comparison, reporting per-metric absolute/relative changes with preferred directions.
- [x] Optional multi-resolution finalist verification for both baseline and candidate, with adjacent-level metric convergence diagnostics.
- [ ] Additional continuous-domain, mechanical, thermal and material constraints.
- [x] Target-region finite-difference field-gradient tensor summaries (mean/p95/max Frobenius norm and axial gradient).
- [x] Deterministic coordinate-search angle optimizer with explicit objective weights and Pareto-front filtering; seeded multi-start coordinate search, Pareto filtering and Monte Carlo tolerance distributions for magnetization azimuth, 3D mechanical orientation, position, dimensions and magnitude, including within-magnet correlated position covariance (158-test CI pass).
- [x] Seeded Monte Carlo lower-tail robust angle optimization (P05 focus ratio, P95 homogeneity/direction), paired common random numbers, minimum valid-fraction and per-metric coverage gates; integrated into config workflow.
- [x] Seeded differential-evolution population search (DE/rand/1/bin) with periodic angle wrapping, configurable population/generations and deterministic tests (158-test CI pass); treated as a global-search heuristic, not a proof of global optimality.
- [x] Full joint Gaussian tolerance covariance across all magnets and 11 per-magnet variables, with symmetry/PSD/shape validation and seeded sampling.
- [ ] Formal global-optimality bounds and data-driven estimation/validation of tolerance covariance.
- [ ] Experimental validation of selected configurations.

## v0.7 reproducibility and delivery
- [x] Markdown research report and machine-readable SHA-256 run manifest CLI.
- [x] Windows PowerShell, Windows Command Prompt, macOS and Linux installation guide; README and development changelog refreshed (101-test CI pass).
- [x] Virtual-lab dependency architecture, failure-propagation gates and model-selection pre-registration template.
- [x] CLI workflows for multi-magnet field prediction, Halbach design preflight, region evaluation, field-gradient diagnostics and angle optimization/robustness.
- [x] Coordinate-preserving SVG residual maps and plotting CLI (158-test CI pass).
- [x] Coordinate-resolved target-region field-gradient samples and dependency-free SVG visualization (Frobenius norm or axial dBz/dz).

## Explicit non-goals
No invented measurements, unsupported novelty claims, physical Halbach design recommendations before single-/two-magnet validation gates, or tuning on test data.

## Evidence boundary
The v0.3 implementation and synthetic tests establish software functionality only. They do not validate the uniform-magnetization assumption for any physical specimen.
