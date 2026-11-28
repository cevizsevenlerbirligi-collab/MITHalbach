# Development roadmap

## v0.1 research foundation
- [x] Research question, H1/H0/H2 hierarchy, data splits, frozen calibration, A validation and no-refit B transfer workflow.
- [x] SI-based data schema, metadata checks and SHA-256 provenance.

## v0.2 finite cuboid field models
- [x] Point-dipole far-field baseline.
- [x] Uniformly magnetized cuboid analytic exterior solution.
- [x] Six-face surface-charge quadrature.
- [x] Independent volume-integral quadrature.
- [x] Stress tests: scale covariance, rotation, inversion, far-field limit, high aspect ratio and near-surface points.
- [x] Three-formulation numerical cross-check.
- [x] Optional Gmsh/GetDP external-process runner with timeout, mesh-size guard and SHA-256 run manifest (process orchestration tested with mocked executables).
- [x] FEM runner invalidates stale mesh, field outputs and prior manifests before each run; regression tests prevent false success from leftover artifacts.
- [x] Axis-aligned cuboid/air Gmsh + GetDP scalar-potential model-deck generator (generated deck remains unexecuted).
- [x] GetDP exact-point sampling post-operation generator and strict SimpleTable B-vector parser (synthetic outputs only).
- [x] FEM mesh-refinement and analytic-cuboid benchmark evaluator with exact analytic/FEM coordinate matching, a unit-relative-permeability material compatibility gate, explicit per-point tolerances and near-zero-safe metrics (synthetic unit fixtures only).
- [x] CLI pipeline for axis-aligned case generation, exact-point sampling, external FEM execution and parsed B-vector output (mocked executables only).
- [ ] Actual Gmsh/GetDP execution, rotated-cuboid geometry, real field parsing and mesh-refinement validation.
- [ ] Real Hall-probe validation.

## v0.3 inference, diagnostics and uncertainty
- [x] Dipole and finite-prism weighted calibration.
- [x] Rank, singular values, condition number and conditional parameter covariance.
- [x] Frozen A validation and strict/shared B no-refit transfer workflows.
- [x] Per-row residuals, standardized residuals, distance bins and 3D spatial bins.
- [x] Residual maps and field-gradient maps.
- [x] Paired model comparison on identical held-out rows; conditional AIC/AICc/BIC.
- [x] First-order and seeded Monte Carlo uncertainty propagation.
- [ ] Full correlated geometry/sensor/parameter covariance and covariance-aware fitting.
- [ ] Pre-registered acceptance thresholds based on actual sensor uncertainty.

## v0.4 multi-magnet physics
- [x] Vector superposition for oriented cuboid magnets.
- [x] Per-magnet field contributions and oriented-box overlap checks.
- [ ] FEM benchmark comparison for a selected single cube and two-cube arrangement.
- [ ] Experimental isolated/combined-field comparison.

## v0.5 Halbach design and optimization
- [x] Variable-angle multi-ring geometry and target/leakage quadrature.
- [x] Focus ratio, target/leakage averages, magnitude homogeneity and direction deviation.
- [x] Field-gradient metrics.
- [x] Geometric preflight and sampled evaluation-point clearance.
- [x] Coordinate, multi-start and differential-evolution heuristic searches.
- [x] Pareto filtering, paired baseline comparison and multi-resolution stability diagnostics.
- [x] Seeded tolerance Monte Carlo, lower-tail robust optimization and joint covariance support.
- [x] Conservative continuous cylindrical-region-to-oriented-box clearance gate using exact radial projection bounds and axial intervals, plus sampled evaluation-point checks.
- [ ] Exact 3D region/OBB intersection certification and complete mechanical/material/thermal constraints.
- [ ] Formal global-optimality bounds and data-derived tolerance distributions.
- [ ] Experimental validation of selected Halbach configuration.

## v0.6 reproducibility, reporting and delivery
- [x] Markdown research report and machine-readable SHA-256 run manifest.
- [x] CLI workflows for calibration, evaluation, transfer, comparison, arrays, Halbach validation/evaluation/optimization and reports.
- [x] Validation matrix, evidence vocabulary, dependency gates and model-selection pre-registration template.
- [ ] Complete run provenance for every optimizer/FEM execution, including resource profile and environment.
- [ ] Integrated interactive virtual-lab interface.
- [ ] End-to-end reproducibility test from clean installation and example configuration.

## v0.7 laptop-aware execution
- [x] Memory-bounded surface quadrature batching without silently changing quadrature resolution.
- [x] Heuristic workload estimator for analytic, surface and volume solvers, exposed through the CLI.
- [ ] Benchmark-derived performance profiles on the target 8 GB laptop.
- [ ] Cancellation / checkpoint / resume for long Monte Carlo and optimization jobs.
- [ ] Resource-aware batching for every solver and optimizer path.

## Explicit evidence boundary

Automated tests and synthetic workflows establish software behavior only. Numerical solver agreement does not establish the uniform-magnetization assumption for a real specimen. No physical A/B, two-magnet or Halbach validation is claimed.
