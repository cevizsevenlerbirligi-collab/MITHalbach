# MITHalbach project state snapshot

> **Latest integrated checkpoint (2026-12-21):** The standard scientific history, isolated sprint platform, and protected primary scientific work were integrated and published at https://github.com/cevizsevenlerbirligi-collab/MITHalbach; `main` is the default branch. The clean public clone passed all 572 tests with no skips. See [the current project state](project/MITHALBACH_PROJECT_STATE.md), [test report](project/MITHALBACH_TEST_REPORT.md), [scientific evidence status](project/MITHALBACH_SCIENTIFIC_VERIFICATION.md), and [deployment readiness](project/MITHALBACH_DEPLOYMENT_READINESS.md). Vercel is authenticated, but the available team lists no project; no deployment or physical experimental validation is claimed.

**Snapshot date:** 2026-11-29
**Development branch:** virtual-lab-development  
**Evidence status:** substantial virtual research software prototype; no physical validation is claimed.

## Research identity

MITHalbach studies physically interpretable magnetic-field models for finite permanent magnets, their calibration and transferability, then applies validated single-magnet models to multi-magnet systems and variable-angle Halbach design.

The primary physical object is a finite cuboid magnet, not a sphere. The point-dipole model is retained only as a far-field baseline. The finite rectangular-prism model is the principal lightweight geometry-aware analytical model. Gmsh + GetDP now provides an executed and mesh-converged 3D FEM checkpoint for one idealized axis-aligned cuboid.

## Core research question

Can a low-parameter physically interpretable field model calibrated on a real magnet A predict held-out A observations and transfer to magnet B without refitting, within a predeclared criterion tied to measurement uncertainty? After that gate passes, can single-magnet predictions support two-magnet superposition and a robust variable-angle Halbach design?

## Evidence and implementation status

### 1. Field models

- [x] Point-dipole analytical far-field baseline.
- [x] Uniformly magnetized cuboid analytical exterior solution.
- [x] Six-face surface-charge quadrature.
- [x] Separate volume-integral quadrature formulation.
- [x] Three-formulation numerical cross-check and stress tests.
- [x] Executed independent volume-integral verification across generic, high-aspect-ratio, rotated and geometrically scaled micro-cuboid cases; orders 12/20/32/48 passed preregistered analytic-error and quadrature-convergence gates.
- [x] Weighted/unweighted dipole and cuboid parameter fitting.
- [x] Gmsh geometry / GetDP scalar-potential model-deck generator for one axis-aligned cuboid.
- [x] External process orchestration, timeout, mesh-size guard, logs and SHA-256 manifest.
- [x] Exact-point GetDP sampling deck generator and strict SimpleTable B-vector parser.
- [x] FEM mesh-refinement and analytic-cuboid benchmark evaluator, tested with synthetic fixtures.
- [x] Actual Gmsh 4.14.0 / GetDP 3.5.0 execution and four-level P2 mesh-refinement study completed; exact-point B vectors, per-level manifests and solver logs retained.
- [ ] Rotated-cuboid FEM geometry.
- [x] Four-level P2 FEM mesh convergence and separate air-domain sensitivity passed on actual solver outputs for the documented single-cuboid case.
- [ ] Third-party FEM comparison with real/known reference data.

**FEM boundary:** the executed GetDP model covers one axis-aligned cuboid, prescribed uniform remanence, constant isotropic relative permeability (mu_r=1.0), a linear recoil-line material law and a finite air box with zero scalar-potential outer boundary. Four P2 mesh levels converged to a 1.6513% finest adjacent-level change; analytic-prism maximum vector error was 0.5828%; air-domain sensitivity was 1.0546%. These results validate numerical behavior only for this idealized case. Rotated geometry, other material parameters, multi-magnet interactions and real-magnet agreement remain unverified.

### 2. Calibration, validation and transfer

- [x] SI-based CSV schema and calibration/validation/test splits.
- [x] Calibration-only parameter estimation with rank, singular-value and conditioning diagnostics.
- [x] Optional generalized least-squares calibration for a full, correlated B-field covariance bound to exact calibration data/order.
- [x] Audited GLS covariance whitening/QR covariance recovery; added optional latent-position EIV calibration for dipole and uniform-prism models using full joint XYZ/B covariance.
- [x] Frozen parameter artifacts and SHA-256 source/config provenance.
- [x] Held-out A evaluation workflow.
- [x] Strict and shared no-refit A-to-B transfer workflows.
- [ ] Real A calibration and untouched A validation.
- [ ] Independently characterized B and no-refit transfer evaluation.
- [ ] Acceptance thresholds preregistered from actual sensor uncertainty.

### 3. Diagnostics and uncertainty

- [x] Vector and magnitude error metrics, component bias and standardized residuals.
- [x] Distance-bin and 3D spatial residual diagnostics.
- [x] Dependency-free SVG residual and field-gradient maps.
- [x] Paired dipole/prism comparison on identical held-out rows.
- [x] Conditional AIC/AICc/BIC under stated uncertainty assumptions.
- [x] First-order parameter/position covariance propagation.
- [x] Seeded Monte Carlo propagation and invalid-sample accounting.
- [x] Generic full joint covariance schema, correlated propagation, cross-point covariance and seeded Monte Carlo; synthetic end-to-end workflow passed.
- [x] Optional joint covariance propagation in same-specimen held-out evaluation; exact parameter/row binding, marginal checks, source provenance and bounded point/spec sizes are regression-tested.
- [x] Latent-position EIV calibration is covered by analytic linear-manifold covariance and objective references, correlation sensitivity, rank/convergence and singular-covariance tests.
- [ ] Replace synthetic covariance fixtures with traceable measured sensor/specimen covariance; add characterized sensor alignment, registration, orientation and magnet-dimension uncertainty models.
- [ ] Data-derived uncertainty distributions and preregistered pass/fail thresholds.

Held-out evaluation propagates the fitted parameter covariance from the frozen artifact. The optional calibration GLS path accepts a full positive-definite B-field covariance for fixed geometry; the optional EIV path accepts a full positive-definite joint covariance for observed XYZ and B components while treating configured magnet geometry as fixed. Both paths are bound to exact calibration data/order and software-tested with synthetic fixtures. No real measurement covariance has been supplied, and joint propagation remains unavailable for A-to-B transfer.

### 4. Multi-magnet and Halbach

- [x] Vector superposition for oriented cuboid magnets.
- [x] Per-magnet field contributions.
- [x] Oriented-box overlap checks.
- [x] Variable-angle multi-ring geometry.
- [x] Target/leakage cylindrical quadrature and field-gradient metrics.
- [x] Focus ratio, target/leakage mean field, magnitude homogeneity and direction deviation.
- [x] Geometric preflight and conservative continuous cylindrical-region clearance bounds.
- [x] Coordinate and multi-start search, differential-evolution heuristic search.
- [x] Pareto filtering, paired baseline comparison and multi-resolution stability checks.
- [x] Seeded tolerance Monte Carlo and lower-tail robust optimization.
- [ ] Exact general 3D region/OBB intersection certification.
- [ ] Complete mechanical, thermal, material and demagnetization constraints.
- [ ] Formal global-optimality bounds.
- [ ] Experimentally measured assembly tolerance distributions.
- [ ] Real two-magnet and Halbach experimental validation.

### 5. Reproducibility, reporting and learning

- [x] Markdown research report and machine-readable SHA-256 run manifest.
- [x] CLI workflows for calibration, evaluation, transfer, comparison, array field, Halbach validation/evaluation/optimization, residual maps and reporting.
- [x] Validation matrix, evidence vocabulary, dependency gates and model-selection preregistration template.
- [x] Evidence-driven self-improvement protocol and reusable failure/learning record templates.
- [x] Final research acceptance contract.
- [x] Agent execution contract and cumulative knowledge index.
- [ ] Automated repository auditor that selects one unblocked task and produces a reproducible audit report.
- [ ] Agent-assisted test execution and diff review with explicit human approval for scientific thresholds and protected branches.
- [ ] Persistent reviewed failure corpus with regression fixtures linked to each resolved issue.
- [ ] Complete provenance for every optimizer/FEM execution, including resource profile, environment and solver settings.
- [x] Clean-install end-to-end reproducibility workflow: fresh venv, installed CLI entrypoint, Halbach preflight/evaluation, report and SHA-256 manifest; [run #46165314772](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165314772).
- [ ] Integrated interactive virtual-laboratory interface.

### 6. Laptop-aware execution

Target development laptop: Intel Core i5-1135G7, 8 GB RAM, Intel Iris Xe integrated graphics, Windows 64-bit.

Current policy:
- NumPy CPU execution is the default; no GPU acceleration is assumed.
- Analytic prism calculations are preferred for routine sweeps.
- Surface quadrature supports memory-bounded point batching.
- Volume quadrature evaluates one observation point at a time.
- Large analytic point sets require caller-side chunking.
- Workload estimates are heuristic and do not silently reduce point count, quadrature order, Monte Carlo sample count or optimizer coverage.
- FEM is reserved for a small number of single-cuboid benchmark checkpoints, not dense full-volume sweeps.

Still required:
- [ ] Benchmark-derived memory/time profiles on target laptop.
- [ ] FEM mesh-size ladder chosen from measured peak RAM and solver time.
- [ ] Cancellation, checkpoint and resume for long optimization/Monte Carlo runs.
- [ ] Resource-aware batching for all solver and optimizer paths.
- [ ] Thermal and wall-clock pilot measurements on target laptop.

## Scientific dependency gates

1. Single-cuboid numerical reliability: analytic/surface/volume agreement, stress tests and real FEM benchmark when available.
2. Calibration identifiability: calibration-only fitting, full rank, conditioning diagnostics and frozen provenance.
3. Independent prediction: held-out A evaluation with residual and uncertainty diagnostics.
4. Cross-specimen transfer: frozen A parameters and independently characterized B.
5. Two-magnet superposition: isolated and combined fields at identical registered points.
6. Halbach application: explicit objective regions, geometry checks, Pareto trade-offs and tolerance robustness.
7. Experimental validation: real Hall-probe data and measurement uncertainty budget.

Failure at an upstream gate blocks scientific claims downstream. Software features may be developed in parallel but outputs remain unvalidated until their evidence gate passes.

## Authoritative completion and learning documents

- [Evidence-based virtual-lab completion scorecard](VIRTUAL_LAB_COMPLETION_SCORECARD.md)

- [Final research acceptance standard](FINAL_RESEARCH_ACCEPTANCE.md)
- [Agent execution contract](AGENT_EXECUTION_CONTRACT.md)
- [Cumulative knowledge index](KNOWLEDGE_BASE_INDEX.md)
- [Self-improvement loop](SELF_IMPROVEMENT_LOOP.md)
- [Learning log template](LEARNING_LOG_TEMPLATE.md)
- [Validation matrix](VALIDATION_MATRIX.md)
- [Roadmap](ROADMAP.md)

## Historical first real-FEM failure record

- [Learning record: zero-field FEM failure](LEARNING_LOG_FEM_ZERO_FIELD_2026-11-28.md)
- [First actual FEM attempt](https://github.com/[original repository owner]/MITHalbach/actions/runs/46160726209)
- Corrective work: OCC-safe volume selector, topology-derived exterior boundary, MSH4 physical-group assertions and non-zero field guard.
- Historical status: the first zero-field failure was resolved through OCC-safe physical-group selection and explicit MSH4 assertions. Subsequent actual Gmsh/GetDP smoke and four-level P2 convergence studies passed for the documented idealized cuboid case. See [FEM refinement learning record](LEARNING_LOG_FEM_REFINEMENT_2026-11-28.md) and [completion scorecard](VIRTUAL_LAB_COMPLETION_SCORECARD.md).

## Evidence vocabulary

- CODED
- UNIT_TESTED
- NUMERICALLY_CROSS_CHECKED
- SYNTHETICALLY_WORKFLOW_TESTED
- FEM_EXECUTED
- FEM_CONVERGED
- HELD_OUT_PREDICTION_EVALUATED
- CROSS_SPECIMEN_TRANSFER_EVALUATED
- EXPERIMENTALLY_VALIDATED

A passing CI run establishes software behavior only. Agreement among solvers sharing the same uniform-magnetization assumption does not establish the physical correctness of that assumption. A successful external process does not establish mesh convergence. A hash establishes file identity, not measurement truth.

## Current development rule

Follow SELF_IMPROVEMENT_LOOP.md for every development cycle. State the failure mode, add explicit validation, add deterministic/adversarial tests, update evidence and learning records, run tests when available, and preserve protected branches.

## Additional final-evidence infrastructure

- [x] Experimental measurement protocol covering A calibration, held-out A, no-refit B transfer, multi-magnet superposition and physical Halbach validation.
- [x] Claim-to-evidence ledger template for tracing conclusions to immutable inputs, configurations, code revisions, tests and measurement records.
- [x] Cumulative knowledge index links all governance, science and experiment documents.

These are documented protocols and templates. They do not imply that laboratory measurements or independent review have occurred. Actual FEM execution and convergence are separately evidenced in the FEM sections above.


## Static completion audit update (2026-11-28)

- [x] Static source/test inventory and evidence-boundary audit recorded in [VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md](VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md).
- [x] Optimization/robustness documentation corrected to describe implemented search and tolerance-analysis methods.
- [x] Metrics dictionary corrected to describe implemented Halbach metrics and optimizer diagnostics.
- [x] CI suite passed on commit `5186e31` (219 tests); latest corrective commits are under re-test.
- [x] Actual Gmsh/GetDP smoke passed; four-level P2 refinement and air-domain sensitivity passed on commit `db590f11ad1454dd5e635c813741647cb52062be`. Evidence: [FEM refinement run #46162983215](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983215), [real FEM smoke #46162983207](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983207), and [Python CI #46162983193](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983193). No experimental validation claim is made.
- [ ] Target-laptop runtime, peak-memory and thermal profiling.
- [x] Clean-install end-to-end reproduction; verified again on the current branch head by run [#46165613472](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165613472).
- [x] Benchmark harness isolated-worker smoke on GitHub-hosted Ubuntu runner; run [#46165613496](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165613496). This validates harness execution only, not target-laptop performance. Its optional FEM case may be explicitly skipped when Gmsh/GetDP are absent.
- [ ] Target-laptop runtime, peak-memory and thermal profiling.

This update is a static repository/documentation audit. It does not promote any test, FEM, convergence or experimental evidence status.


## Four-level FEM convergence result (2026-11-28)

- Exact assessed commit: `db590f11ad1454dd5e635c813741647cb52062be`.
- Four P2 levels: 10 mm, 5 mm, 2.5 mm and 1.5 mm near-air characteristic size; magnet mesh sizes 5 mm, 2.5 mm, 1.25 mm and 0.75 mm.
- Finest adjacent-level maximum relative vector change: 1.6513% (limit 3%).
- Maximum analytic-prism vector error: 0.5828% (limit 10%).
- Air-domain sensitivity from 0.30 m to 0.35 m padding: 1.0546% (limit 2%).
- FEM refinement gate: PASS. The evidence artifact was downloaded and inspected, not inferred from workflow status alone.
- Ultra-fine GetDP solve: 258.98 s; mesh 35.05 MB on hosted CI. Peak RAM and target Windows laptop performance remain unmeasured.
- This is numerical evidence for one idealized axis-aligned cuboid, not a real-magnet validation or a multi-magnet/Halbach validation.
- Next priorities: independently review FEM-backed rotated/multi-magnet cross-checks; replace synthetic covariance with traceable measurement budgets; model geometry/registration uncertainty only when informed by independent calibration; obtain real A validation and no-refit B transfer evidence.


## Independent numerical-method evidence (2026-11-28)

- Workflow [#46164618944](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618944), commit `fdcb19463dad9c924ffa10bbd1ad44f78ecc7d68`, executed the 3D tensor-product Gauss-Legendre volume integral of the dipole kernel at orders 12, 20, 32 and 48.
- Four geometry families passed: generic cuboid, high-aspect-ratio cuboid, rotated cuboid and geometrically scaled micro-cuboid.
- Worst final relative vector error against the closed-form prism solution: 4.98e-13; worst order-32-to-48 relative change: 1.37e-14.
- The independent numerical-method gate passes for this declared matrix. This does not validate real-magnet constitutive assumptions.
- Joint correlated uncertainty software gate passed on synthetic fixtures; physical source distributions remain open. Clean-install reproduction and target-machine benchmarking remain open.


## Joint correlated uncertainty engine (2026-11-28)

- [x] Versioned joint state schema with source IDs, roles, declared units, coordinate frames, characteristic scales and provenance references.
- [x] Full joint covariance validation (symmetry, positive semidefiniteness and zero-variance consistency).
- [x] Correlated central finite-difference propagation, including cross-source covariance terms and cross-point output covariance.
- [x] Seeded full-covariance Monte Carlo with invalid-sample accounting and empirical intervals.
- [x] End-to-end synthetic validation: 5,000/5,000 valid samples; maximum linearized-vs-Monte-Carlo sigma difference 1.6144% (8% limit); non-zero cross-point covariance. See [run #46165007455](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007455).
- [ ] Actual measured sensor/probe/specimen covariance and source distributions; synthetic fixtures are not experimental uncertainty evidence.
- [ ] Automatic unit conversion and strict ingestion-boundary unit/frame guards.

Software uncertainty gate: **PASS for the declared synthetic workflow**. Physical uncertainty budget: **OPEN** pending traceable measurement records.


## Clean-install reproducibility result (2026-11-28)

- Added `[project.scripts]` mapping `mithalbach = "mithalbach.cli:main"` to `pyproject.toml`; this repaired the missing installed console command.
- [Clean-install end-to-end run #46165314772](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165314772) passed on a fresh Python 3.12 virtual environment.
- Halbach preflight returned `VIRTUAL_DESIGN_PREFLIGHT_PASSED`; the analytic evaluation returned `SIMULATED_HALBACH_METRICS`; report and provenance manifest were generated and inspected.
- This verifies clean package installation and a deterministic synthetic CLI workflow. It does not establish physical Halbach performance.


## Historical branch verification snapshot (superseded, 2026-11-28)

- Current branch head at snapshot: `8edf7fed7b4a5cd95b1db9537fa017a986aa24f6`; `main` remains unchanged at `5520237f3918415467308470e1338df24cfd990c`.
- The branch is isolated from `main`; do not merge or modify `main` as part of local testing.
- Clean-install E2E and isolated benchmark-harness CI runs passed on the current head. The current-head scientific test, FEM smoke, FEM refinement, joint-uncertainty and independent-volume workflows were queued at the time of this snapshot; their outcomes must be checked before claiming current-head full CI success.
- Target Windows laptop benchmark has not been run. The hosted-runner artifact is not a substitute.
- Local test instructions: use Python 3.12 as the reference runtime, create a fresh `.venv`, install `.[benchmark]`, run the full unittest suite, then execute `scripts/benchmark_target_machine.py`. Preserve the JSON report and commit/branch identity.


## Security and scientific CI evidence snapshot (2026-11-28)

**Assessed CI commit:** `a1a6723c242476e3cb4973a6809ea9157dfe5c21`  
**Branch:** `virtual-lab-development`

- [Security audit #46175827783](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827783): PASS. pip-audit found no known vulnerabilities in runtime metadata or declared build/runtime/optional requirements; Bandit static scan and compile check passed; full suite passed **244 tests** in 23.361 s.
- [Scientific engine tests #46175827817](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827817): PASS.
- [Independent volume-integral verification #46175827794](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827794): PASS for the declared synthetic numerical test matrix.
- [Joint correlated uncertainty #46175827859](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827859): PASS for the declared synthetic workflow; actual measured sensor/specimen covariance remains unavailable.
- [Clean-install E2E #46175827749](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827749), [benchmark harness #46175827774](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827774), and [real FEM smoke #46175827787](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827787): PASS.
- [Repeated four-level FEM refinement #46175827844](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827844): was still in progress when this evidence snapshot was written. Earlier inspected four-level evidence remains scoped to its own assessed commit.

## Local-platform security hardening submitted after the a1a6723 baseline

Code commit `69d6548baa06b96d9c127da1dc5823607e300a7f` adds strict JSON parsing (duplicate keys and non-finite constants rejected), exact Content-Length verification, bounded retention of 100 generated result artifacts, generated identifier validation, isolated HTTP test output and a Windows-hosted focused CI job.

The new hardening is CODED but must not be labelled CI_PASSED until the exact-head workflow has completed successfully. See [SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md](SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md).

The current development branch remains separate from `main`. The last verified `main` SHA is `5520237f3918415467308470e1338df24cfd990c`; do not modify or merge it during this work.


## Target Windows verification (2026-11-29)

**Assessed code commit:** `3d0f491bb9766ef52792fb04b77337401ac76914`
**Branch:** `virtual-lab-development`
**Environment:** Windows 11 build 10.0.26300, Python 3.12.10, NumPy 2.5.5, psutil 7.2.2, 7.70 GiB RAM, 8 logical CPUs; 0.64 GiB RAM available when the benchmark started.

The target-machine pilot report is [target-machine-benchmark-2026-11-29.json](evidence/target-machine-benchmark-2026-11-29.json) (SHA-256 `886af3eb4ad79f6cc15202271602af12f3df9dc6840a4db87cf8a23a03f6b6ba`). It records:

| Workload | Wall time | Sampled peak process-tree RSS | Status |
|---|---:|---:|---|
| Analytic prism, 2,048 points | 1.277 s | 38.8 MiB | Completed |
| Surface quadrature, 128 points, order 12 | 0.126 s | 39.1 MiB | Completed |
| Volume integral, 64 points, order 12 | 0.085 s | 40.0 MiB | Completed |
| Analytic Halbach, 16 magnets × 512 points | 2.882 s | 40.1 MiB | Completed |
| Halbach target/leakage metrics | 1.274 s | 39.9 MiB | Completed |
| Joint uncertainty Monte Carlo, 1,000 samples | 1.514 s | 51.9 MiB | Completed |
| FEM smoke | — | — | Skipped: Gmsh/GetDP unavailable |

These are pilot measurements without preregistered hardware thresholds. RSS is sampled every 50 ms and can miss short-lived peaks; thermal and power telemetry are not collected. They do not establish maximum supported workloads or FEM performance.

The Windows full suite passed **254 tests** in 74.326 s using the repository virtual environment. A loopback smoke test returned healthy status and completed a bounded analytic Halbach evaluation with `SIMULATED_HALBACH_METRICS`, 32 target and 32 leakage samples, and a valid result hash. This is local software evidence, not physical validation.

### Remaining laptop and research gates

- [ ] Install or otherwise provide the required Gmsh/GetDP toolchain before attempting local FEM; do not treat the skipped case as a pass.
- [ ] Benchmark-derived limits, thermal/power telemetry and broader resource profiles remain open.
- [ ] Measured covariance integration, real A/B measurements, experimental transfer, and physical multi-magnet/Halbach validation remain open.


## Latest code-integrity and CI snapshot (2026-11-28)

**Latest assessed code/workflow commit:** `7466b17aea7f52f4c7d9dcb558a0a1f2ceed081d`  
**Branch:** `virtual-lab-development`  
**Main branch:** unchanged at `5520237f3918415467308470e1338df24cfd990c`.

### Verified on 7466b17
- [Security audit #46178027656](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027656): PASS. `pip check` clean; runtime and full declared dependency audits found no known vulnerabilities; Bandit and compile checks passed; Linux full suite **253 tests passed** in 45.556 s.
- The same workflow's Windows job passed **19 focused local-platform tests** and the complete **253-test suite** in 39.264 s.
- [Scientific engine tests #46178027758](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027758): PASS.
- [Independent volume integral #46178027663](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027663): PASS for the declared synthetic matrix.
- [Joint uncertainty #46178028686](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178028686): PASS for synthetic covariance workflow only.
- [Clean install #46178027693](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027693), [Linux/Windows benchmark harness #46178027628](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027628), and [real FEM smoke #46178027650](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027650): PASS.
- [Four-level FEM refinement #46177408830](https://github.com/[original repository owner]/MITHalbach/actions/runs/46177408830): still running when this snapshot was written. An earlier run on commit `a1a6723` completed with mesh, analytic and air-domain gates PASS; artifact [15276570253](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827844/artifacts/15276570253), SHA-256 `9759a4e76993517c30570b21d225b3b8b8e94889b6619c6cf464c08c46d7cef5`.

### Newly closed data-integrity gaps
- `evaluate` now rejects parameter artifacts calibrated on a different magnet. Cross-specimen evaluation must use the dedicated transfer workflow, which applies B's independently supplied geometry.
- `evaluate` now rejects missing/duplicate calibration measurement IDs and any overlap between fit IDs and the selected held-out split.
- CSV ingestion rejects duplicate or whitespace-padded header names before DictReader can silently shadow columns.
- Regression tests were added for each case. See [evaluation specimen identity learning record](LEARNING_LOG_EVALUATION_SPECIMEN_IDENTITY_2026-11-28.md).

### Current blockers
- Repeated FEM refinement on 7466b17 remains pending; prior inspected FEM convergence is valid only for its exact commit and declared idealized geometry.
- Target Windows laptop runtime, peak memory and thermal measurements are not available from hosted runners.
- Automated repository auditor, cancellation/checkpoint/resume and complete provenance for every optimizer/FEM execution remain open.
- Physical A/B, two-magnet and Halbach measurements remain unavailable.

The virtual-lab score remains **NOT ASSIGNED**. The 95/100 target is not achieved; the target-machine resource gate and learning/auditor gate remain open. No physical validation is claimed.


## Cross-platform target-machine harness check (2026-11-28)

The benchmark harness passed on both Ubuntu and Windows hosted runners in [#46178027628](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027628). The Windows runner reported 7.99 GiB total RAM and 2 logical CPUs; the six non-FEM pilot workloads completed. FEM was explicitly skipped because Gmsh/GetDP were not installed on that runner. The script records the authorized branch and commit, captures whether the worktree was clean at start, refuses to overwrite an existing evidence file, and declares that thermal/power telemetry is not measured.

This does not satisfy the target-laptop resource gate. The actual Windows laptop benchmark and local browser session remain to be run.


## Post-baseline result-retention startup hardening (2026-11-28)

Commit `6da2780fb2ece5f5d68c349a145ad4f922ea1f6e` adds a startup-time pruning call so an old result directory is brought under the 100-artifact cap when the local server starts, rather than waiting for the next successful job. The pre-write pruning path reserves one slot for the incoming result.

**Status:** CODED, CI NOT VERIFIED. GitHub Actions attempts for this revision completed immediately with `runner_id=0`, empty step lists and no logs. The same occurred across multiple workflows, so this is not evidence of a Python test failure. The cause is currently unknown; do not claim this change passed. The last fully verified code/workflow baseline remains `7466b17`.

Regression tests cover both startup pruning and pre-write reserved-slot behavior. They must pass on the target Windows laptop or a functioning hosted runner before this change is promoted to CI_PASSED.


## 2026-12-18 research-scope update: wind-energy system track

### Decision

The project-level energy-source reference has changed from marine current to wind. The proposed system chain is a three-bladed horizontal-axis wind turbine (HAWT), main shaft and bearings, a coaxial magnetic gear (two moving permanent-magnet rotors plus a stationary ferromagnetic modulator), a PMSG reference generator, power electronics and autonomous MPPT. Three blades and HAWT are reference-design assumptions, not proven site-independent optima.

### Relationship to the existing virtual laboratory

This is a new planned application track. It does not replace or weaken the current finite-prism field-model, calibration/transfer, multi-magnet and Halbach software evidence recorded above. In particular, the repository records one actual Gmsh/GetDP four-level P2 FEM study for one idealized axis-aligned cuboid with uniform remanence and constant isotropic relative permeability; its reported convergence/error figures apply only to that case. They are not real-magnet validation, rotated-cuboid validation, multi-magnet validation or CMG gear-level validation.

### Planned, not implemented by this documentation update

- Wind resource/time-series processing at rotor hub height and a complete HAWT/BEM model.
- Atomic/quantum-chemical-to-crystal/micromagnetic parameter transfer for magnetic materials.
- Final CMG pole combination, geometry, rotor kinematics, 3D torque/loss model and mechanical design.
- PMSG, rectifier/DC link/converter, efficiency maps and electrical limits.
- Closed-loop autonomous MPPT, pitch and protection control.
- Optional auxiliary-winding active magnetic excitation.
- Coupled aero-electromagnetic-mechanical-thermal-electrical system model and annual net-energy optimization.

### Unresolved design/evidence decisions

The existing CMG documents contain distinct 2/5/7 and 3/14/17 pole-pair/modulator reference cases. Neither is hereby selected as the final MITHalbach geometry. Source geometry, magnetization vectors/phases, sign convention and kinematic relation must be reconstructed and independently verified before candidate selection. The active-winding concept remains an optional research alternative, not an implemented feature. The optimizer must not be described as globally optimal without a suitable certificate/bounds, and simulated performance must not be described as experimentally validated.

### Authoritative new documents

- [Integrated Turkish research roadmap](MITHALBACH_INTEGRATED_RESEARCH_ROADMAP_TR.md)
- [Turkish formula registry](MITHALBACH_FORMULA_REGISTRY_TR.md)


## C15 — M270-35A tabulated measurement ingestion (2026-12-20)

Added `src/mithalbach/steel_data.py` and `tests/test_steel_data.py` on `virtual-lab-development`. The module reads the research-roadmap dataset shape and keeps the two Dems et al. (2020) laser-cut toroidal sample geometries separate. It provides piecewise-linear H(B), B(H), and specific-loss(B) interpolation at an exact tabulated frequency. It rejects extrapolation, unsupported frequencies, duplicate samples, non-monotonic curves and missing data. It does not invent uncertainty and is not coupled to the coaxial gear field solver, Maxwell-stress torque or the thermal model.

Software CI: [scientific-engine tests run 50540511378](https://github.com/[original repository owner]/MITHalbach/actions/runs/50540511378) passed on the C15 engine commit; full suite **328 tests** passed, including all 14 new steel-data tests. The source dataset and provenance validation live in the separate MITHalbach-Research-Roadmap repository.


## C17 — explicit Halbach angle-frame semantics (2026-12-20)

The previous `phase_rad` was overloaded: in the ideal pattern it changed both ring placement and local magnetization angle, while in the custom pattern it changed placement only. The engine now separates `rotor_phase_rad` (rigid rotation in global frame W) from `magnetization_pattern_phase_rad` (local magnetization offset from +e_r toward +e_phi). Halbach config schema version 2 is enforced by evaluation, optimization and CLI preflight; legacy `phase_rad` is rejected. The optimizer works on absolute local magnetization angles and clears the pattern offset when rebuilding candidates to avoid double application. Optimizer results include an explicit angle-map name and coordinate-definition field. Research register adds machine-readable angle semantics for all radian-valued inputs.



## C18 — ellipsoid demagnetization reference (2026-12-20)

Added `mithalbach.demagnetization` with adaptive Gauss-Legendre evaluation of the exact SI ellipsoid demagnetizing-factor integral and a closed-form uniform linear-recoil operating point. The solver checks convergence and the SI sum rule. It rejects aspect ratios above 100. Tests cover sphere/triaxial/limiting shapes, permutation and scale invariance, constitutive residual, reverse field and temperature bounds. This is an analytical reference only: it is not a rectangular-prism demagnetization model and is not coupled to the gear PDE or Maxwell-stress calculations. CI could not execute because GitHub Actions jobs were created with runner_id=0 and no steps; no CI pass is claimed.


## C19 — cell-centred finite-prism self-demagnetization prototype (2026-12-20)

Added `mithalbach.prism_demagnetization.solve_prism_recoil_cells`. It partitions one rectangular magnet into bounded sub-prisms, computes all source-cell fields at target cell centres using the existing six-face surface-charge kernel, removes the target cell's own \\(\\mu_0 M\\) term to recover internal H, and iterates the local easy-axis linear recoil law with under-relaxation. It raises on nonconvergence and caps the cell count. Tests cover the one-cell cube centre (N=1/3), cubic symmetry, rigid-rotation covariance, reverse field, invalid input and nonconvergence. This is a cell-centred collocation prototype; mesh/quadrature refinement and mutual magnet demagnetization remain open. CI has not run because GitHub Actions jobs have runner_id=0 and no steps.


## C20 — Phase 1 scientific reliability repair (2026-12-20)

Executed on isolated branch `s12-platform-redesign-20261220` at starting commit `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`.

Diagnosed and repaired the seven baseline defects:

- Preserved Halbach ring provenance and magnet-specific angle metadata through `validate_system`; the optimizer no longer rebuilds magnets with metadata stripped.
- Corrected the prism-demagnetization quadrature regression test to use the public two-centre API and required temperature argument. This was a test-call defect, not a solver behavior change.
- Added the MagTense harness `source_decomposition` report field for source-cell contribution audits.
- Kept the MagTense volume-average reference tile at its prescribed magnetization during the independent recoil solve; the independent solve now uses tensor contraction directly.
- Added JSON-safe handling for unavailable energy interpretation and near-zero field relative-RMS metrics.
- Corrected the artifact-comparator face-grid validation message to identify the required complete uniform Cartesian sampling grid.

Validation:

- Focused Phase 1 set: 51 tests passed.
- Full suite: 448 tests ran, 446 passed and 2 skipped, 0 failures, 0 errors.
- No FEM, CFD, experimental, thermal, wind, or system-level validation is claimed by these repairs.
