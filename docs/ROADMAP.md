# Development roadmap

## v0.1 research foundation
- [x] Research question, hypotheses, data splits, frozen calibration, A validation and no-refit B transfer workflow.
- [x] SI-based data schema, metadata checks, unique CSV header enforcement and SHA-256 provenance.

## v0.2 finite cuboid field models
- [x] Point-dipole far-field baseline.
- [x] Uniformly magnetized cuboid analytic exterior solution.
- [x] Six-face surface-charge quadrature.
- [x] Independent volume-integral quadrature.
- [x] Stress tests: scale covariance, rotation, inversion, far-field limit, high aspect ratio and near-surface points.
- [x] Three-formulation numerical cross-check.
- [x] Optional Gmsh/GetDP external-process runner with timeout, mesh-size guard and SHA-256 manifest (mocked process tests).
- [x] FEM runner invalidates stale mesh/output/manifest artifacts before each run.
- [x] Axis-aligned cuboid/air Gmsh + GetDP model-deck generator, executed on the declared idealized case.
- [x] GetDP exact-point sampling deck generator and strict SimpleTable B-vector parser, exercised with actual FEM smoke outputs.
- [x] FEM mesh-refinement and analytic-cuboid benchmark evaluator; actual four-level P2 convergence and air-domain sensitivity evidence exists for one idealized axis-aligned cuboid.
- [x] Actual Gmsh/GetDP execution, exact-point B-vector parsing and four-level P2 mesh-refinement/air-domain validation for one idealized axis-aligned cuboid.
- [ ] Rotated-cuboid FEM geometry and independent third-party FEM comparison.
- [ ] Real Hall-probe validation.

## v0.3 inference, diagnostics and uncertainty
- [x] Dipole and finite-prism weighted calibration.
- [x] Rank, singular values, condition number and conditional parameter covariance.
- [x] Frozen A validation and strict/shared B no-refit transfer workflows.
- [x] Per-row residuals, standardized residuals, distance bins and 3D spatial bins.
- [x] Residual maps and field-gradient maps.
- [x] Paired model comparison on identical held-out rows; conditional AIC/AICc/BIC.
- [x] First-order and seeded Monte Carlo uncertainty propagation.
- [x] Full joint covariance schema and correlated propagation across geometry/sensor/parameter state, including cross-point covariance; synthetic end-to-end validation passed.
- [x] Integrate the joint covariance engine into same-specimen held-out evaluation with exact parameter/measurement binding, fitted/position marginal checks, provenance and bounded execution.
- [x] Add optional fixed-geometry GLS calibration from a full positive-definite B-field covariance bound to exact CSV hash, selected rows, values and component order.
- [x] Audit GLS and joint-covariance mathematics; standardize covariance whitening, use QR parameter-covariance recovery, and independently test a latent-position EIV fit with full joint position/field covariance.
- [ ] Replace synthetic covariance fixtures with traceable measured data; add geometry, registration and sensor-frame nuisance uncertainty only when characterized covariance/priors and identifiability support it; extend to transfer.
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
- [x] Limited loopback-only browser interface for fixed-example preflight and analytic evaluation; not a complete interactive research workbench.
- [x] End-to-end clean-install reproducibility workflow from fresh environment to CLI evaluation, report and SHA-256 manifest.

## v0.7 laptop-aware execution
- [x] Memory-bounded surface quadrature batching without silently changing quadrature resolution.
- [x] Heuristic workload estimator for analytic, surface and volume solvers.
- [ ] Complete benchmark-derived performance envelope and acceptance limits on target 8 GB laptop.
- [x] Actual Windows laptop pilot profile recorded on 2026-11-29; full performance envelopes, thermal/power telemetry and hardware-specific acceptance limits remain open. See [target-machine evidence](evidence/target-machine-benchmark-2026-11-29.json).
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


## 2026-11-28 evidence reconciliation and security hardening

### Confirmed on commit a1a6723
- [x] Full security workflow: runtime and all declared build/optional dependency audits reported no known vulnerabilities; Bandit and compile checks passed; 244 unit/integration tests passed. Evidence: [security audit #46175827783](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827783).
- [x] Scientific engine suite passed: [#46175827817](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827817).
- [x] Independent volume-integral verification passed: [#46175827794](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827794).
- [x] Joint correlated uncertainty synthetic workflow passed: [#46175827859](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827859).
- [x] Clean-install E2E, benchmark harness and real FEM smoke passed: [#46175827749](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827749), [#46175827774](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827774), [#46175827787](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46175827787).
- [ ] Repeated four-level FEM refinement on the same commit; the prior inspected convergence evidence remains valid only for its documented earlier commit until this rerun is inspected.

### Security hardening submitted after that baseline
- [x] Strict JSON parsing rejects duplicate object keys and NaN/Infinity constants.
- [x] Request parser verifies the exact declared Content-Length was read.
- [x] Generated result artifacts are bounded to the newest 100 UUID JSON files in the dedicated platform directory.
- [x] Atomic result writer validates its generated identifier independently.
- [x] HTTP integration tests isolate result files in temporary directories.
- [x] Windows-hosted CI job added for focused local-platform tests.
- [ ] Exact-head CI verification of the hardening changes.
- [ ] Actual target Windows laptop validation and loopback-only listener check.

See [local-platform security review](SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md). This hardening does not change the local-only threat model: loopback is not authentication and the browser worker is not approved for FEM/long-running workloads.

### Remaining highest-priority work
1. Complete exact-head CI and inspect the repeated FEM refinement artifact.
2. Run the focused and full test suites on the target Windows laptop; measure runtime, peak RAM and thermal behavior.
3. Implement resource-aware batching/cancellation/checkpoint-resume for long jobs before expanding the browser worker.
4. Integrate measured covariance and covariance-aware fitting; preserve A validation and no-refit B transfer split boundaries.
5. Obtain supervised Hall-probe measurements for A/B, two-magnet and Halbach validation.
6. Populate the claim-to-evidence ledger and obtain independent review.

The 95/100 virtual-lab target remains unawarded until all seven scorecard hard gates pass. Physical validation remains a separate requirement for the full scientific objective.


## 2026-11-29 target Windows verification

- [x] Ran the isolated pilot benchmark on `virtual-lab-development` at `3d0f491bb9766ef52792fb04b77337401ac76914`; six software workloads completed and FEM was explicitly skipped because Gmsh/GetDP were unavailable. Results are in [target-machine-benchmark-2026-11-29.json](evidence/target-machine-benchmark-2026-11-29.json).
- [x] Ran the complete Windows unittest suite: 254 tests passed in 74.326 s.
- [x] Started the local platform on loopback, checked `/api/health`, submitted the bounded analytic evaluation, and verified completed status, simulation evidence label, sample counts and result SHA-256.
- [ ] FEM on the target laptop remains blocked on the missing Gmsh/GetDP toolchain; no FEM result is inferred from the skipped benchmark case.
- [ ] Pilot timings have no hardware-specific pass/fail thresholds and do not measure thermal or power behavior.


## 2026-11-28 verification and integrity update (code/workflow commit 7466b17)

- [x] Security audit passed on the current code commit: both declared dependency audit sets found no known vulnerabilities; Bandit and compile checks passed; full Linux suite passed **253 tests on Linux and Windows**. [Run #46177408930](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46177408930).
- [x] Focused Windows local-platform suite passed **19 tests**, followed by the complete **253-test suite** on Windows Server 2025 / Python 3.12. [Latest security workflow #46178027656](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46178027656).
- [x] Scientific engine tests passed on b747e70. [#46177408847](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46177408847).
- [x] Independent volume verification passed. [#46177408845](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46177408845).
- [x] Joint correlated uncertainty synthetic verification passed. [#46177408881](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46177408881).
- [x] Clean-install E2E, Linux/Windows benchmark harness and real FEM smoke passed. [#46178027693](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46178027693), [#46178027628](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46178027628), [#46178027650](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46178027650).
- [x] Calibration/evaluation specimen identity guard, calibration-ID overlap guard and duplicate CSV header rejection implemented with regression tests.
- [ ] Repeated four-level FEM refinement on 7466b17 is still running. Previously inspected four-level convergence evidence remains scoped to commit a1a6723 and its idealized axis-aligned cuboid case.
- [ ] Target Windows laptop profiling and actual local browser run. Hosted Windows benchmark is not a target-machine result; its FEM case was explicitly skipped because Gmsh/GetDP were unavailable on that runner.
- [ ] Automated repository auditor and persistent reviewed failure corpus.

The exact evidence, limitations and residual risks are recorded in the security review and learning records linked from KNOWLEDGE_BASE_INDEX.md.


### Cross-platform benchmark harness evidence (7466b17)
- [x] The benchmark harness now runs on both Ubuntu and Windows GitHub-hosted runners, records branch/commit and worktree cleanliness, refuses to overwrite an existing report, and explicitly states that it does not measure temperature or power.
- [x] Windows hosted runner: 7.99 GiB RAM, 2 logical CPUs; analytic single 2048 points 0.275 s, surface 128 points 0.014 s, volume 64 points 0.021 s, 16-magnet/512-point analytic 0.997 s, Halbach region metrics 0.419 s, joint uncertainty MC 1000 0.613 s. Process-tree RSS sampled peak 29.7–38.1 MiB. FEM case explicitly skipped because Gmsh/GetDP were unavailable.
- [x] Ubuntu hosted runner: 7.74 GiB RAM, 2 logical CPUs; all six analytic/uncertainty cases completed, FEM case explicitly skipped. These hosted-runner numbers are not target-laptop measurements.
- [ ] Run the same benchmark on the actual Windows laptop and collect a separate thermal/power observation if available.


### Post-baseline retention hardening (6da2780)
- [x] Startup now prunes the dedicated artifact directory to the configured cap before accepting requests; pre-write pruning reserves a slot for the incoming result.
- [x] Regression tests added for startup and pre-write retention.
- [ ] Exact-head CI verification remains pending. GitHub created workflow jobs but assigned no runner (`runner_id=0`, no steps/logs); cause unknown.
- [ ] Verify on the target Windows laptop after safely updating the local checkout.

The last fully verified code/workflow baseline is `7466b17`. Do not promote commit `6da2780` to PASS until its regression tests execute successfully.
