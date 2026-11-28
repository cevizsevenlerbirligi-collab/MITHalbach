# Development roadmap

## v0.1 research foundation
- [x] Research question, hypotheses, data splits, frozen calibration, A validation and no-refit B transfer workflow.
- [x] SI-based data schema, metadata checks and SHA-256 provenance.

## v0.2 finite cuboid field models
- [x] Point-dipole far-field baseline.
- [x] Uniformly magnetized cuboid analytic exterior solution.
- [x] Six-face surface-charge quadrature.
- [x] Independent volume-integral quadrature.
- [x] Stress tests: scale covariance, rotation, inversion, far-field limit, high aspect ratio and near-surface points.
- [x] Three-formulation numerical cross-check.
- [x] Optional Gmsh/GetDP external-process runner with timeout, mesh-size guard and SHA-256 manifest (mocked process tests).
- [x] FEM runner invalidates stale mesh/output/manifest artifacts before each run.
- [x] Axis-aligned cuboid/air Gmsh + GetDP model-deck generator (generated deck remains unexecuted).
- [x] GetDP exact-point sampling deck generator and strict SimpleTable B-vector parser (synthetic outputs only).
- [x] FEM mesh-refinement and analytic-cuboid benchmark evaluator (synthetic fixtures only).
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
- [ ] Preregistered acceptance thresholds based on actual sensor uncertainty.

## v0.4 multi-magnet physics
- [x] Vector superposition for oriented cuboid magnets.
- [x] Per-magnet field contributions and oriented-box overlap checks.
- [ ] FEM benchmark comparison for selected single-cube and two-cube arrangements.
- [ ] Experimental isolated/combined-field comparison.

## v0.5 Halbach design and optimization
- [x] Variable-angle multi-ring geometry and target/leakage quadrature.
- [x] Focus ratio, target/leakage averages, magnitude homogeneity and direction deviation.
- [x] Field-gradient metrics.
- [x] Geometric preflight and sampled evaluation-point clearance.
- [x] Coordinate, multi-start and differential-evolution heuristic searches.
- [x] Pareto filtering, paired baseline comparison and multi-resolution stability diagnostics.
- [x] Seeded tolerance Monte Carlo, lower-tail robust optimization and joint covariance support.
- [x] Conservative continuous cylindrical-region-to-oriented-box clearance gate.
- [ ] Exact 3D region/OBB intersection certification and complete mechanical/material/thermal constraints.
- [ ] Formal global-optimality bounds and data-derived tolerance distributions.
- [ ] Experimental validation of selected Halbach configuration.

## v0.6 reproducibility, reporting and delivery
- [x] Markdown research report and machine-readable SHA-256 run manifest.
- [x] CLI workflows for calibration, evaluation, transfer, comparison, arrays, Halbach validation/evaluation/optimization and reports.
- [x] Validation matrix, evidence vocabulary, dependency gates and model-selection preregistration template.
- [x] Evidence-driven self-improvement protocol and learning record template.
- [ ] Complete run provenance for every optimizer/FEM execution, including resource profile and environment.
- [ ] Integrated interactive virtual-lab interface.
- [ ] End-to-end reproducibility test from clean installation and example configuration.

## v0.7 laptop-aware execution
- [x] Memory-bounded surface quadrature batching without silently changing quadrature resolution.
- [x] Heuristic workload estimator for analytic, surface and volume solvers.
- [ ] Benchmark-derived performance profiles on target 8 GB laptop.
- [ ] Cancellation/checkpoint/resume for long Monte Carlo and optimization jobs.
- [ ] Resource-aware batching for every solver and optimizer path.

## v0.8 evidence-driven development loop
- [x] Failure classification, reproducible baseline and competing-hypothesis protocol.
- [x] Regression-first repair policy and independent-verification rules.
- [x] Learning-record template and conservative evidence-promotion policy.
- [ ] Automated repository auditor that reads state and selects one unblocked task.
- [ ] Agent-assisted test execution and diff review with explicit human approval gates.
- [ ] Persistent reviewed failure corpus with regression fixtures.

## v0.9 final research governance and cumulative knowledge
- [x] Final research acceptance standard with mandatory evidence gates A-J.
- [x] Agent execution contract with protected-branch, evidence and session-boundary rules.
- [x] Cumulative knowledge index and evidence-quality labels.
- [x] Cross-session learning protocol that records user corrections, failures and external literature with provenance.
- [x] Experimental measurement protocol with background, repeatability, coordinate registration, uncertainty and split controls.
- [x] Claim-to-evidence ledger template.
- [ ] Claim-to-evidence ledger populated with actual run/test/experiment artifacts.
- [ ] Independent review of acceptance gates and research scope.
- [ ] Final reproducibility package and independent reproduction.

## Explicit evidence boundary

Automated tests and synthetic workflows establish software behavior only. Numerical solver agreement does not establish the uniform-magnetization assumption for a real specimen. No physical A/B, two-magnet or Halbach validation is claimed.

Every cycle follows SELF_IMPROVEMENT_LOOP.md and AGENT_EXECUTION_CONTRACT.md. A project is not complete until FINAL_RESEARCH_ACCEPTANCE.md is satisfied for the declared research scope.

## v0.9 additional research execution controls
- [x] Full uncertainty-aware experimental measurement protocol for single-magnet, transfer, multi-magnet and Halbach campaigns.
- [x] Claim-to-evidence ledger template for auditable final conclusions.
- [ ] Populate the ledger with actual test logs, FEM outputs and experimental measurements as those become available.
- [ ] Independent review and sign-off of the completed evidence package.
