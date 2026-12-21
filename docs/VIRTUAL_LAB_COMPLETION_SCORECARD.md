# Virtual Laboratory Evidence-Based Completion Scorecard

**Version:** 1.3  
**Created:** 2026-11-28  
**Applies to:** `virtual-lab-development`  
**Purpose:** Measure virtual-laboratory engineering readiness without confusing implementation volume, synthetic tests, solver execution and experimental truth.

## 1. What the percentage means

The score measures the maturity of the **software-based virtual research environment**. It does not measure the truth of the physical model for real magnets and does not replace experimental validation.

The target before real experimental data is **95/100**. The final five percentage points are deliberately reserved for evidence that software cannot manufacture: real specimen calibration, independent held-out validation, no-refit transfer to a separately characterized specimen, and measured multi-magnet/Halbach comparisons.

The 95-point target is not automatic. Every point must be earned by a passed acceptance criterion and retained evidence.

## 2. Weighted domains

| Domain | Weight | Evidence required for full domain credit |
|---|---:|---|
| Physical/numerical model implementation | 15 | Defined equations, units, assumptions, edge-case tests, stable outputs and documented validity domain |
| Independent numerical verification | 15 | Cross-formulation checks plus at least one genuinely independent numerical method; convergence and adversarial cases |
| External FEM pipeline | 15 | Actual Gmsh/GetDP versions and hashes, real solve, parsed exact-point vectors, four-level mesh study, air-domain sensitivity, verified boundary/source conventions |
| Uncertainty system | 15 | Versioned source schema, units/frames/provenance, valid joint covariance, correlated propagation, seeded Monte Carlo and linearized-vs-Monte-Carlo comparison |
| Multi-magnet and Halbach engineering | 12 | Geometry/preflight, field metrics, constraints, matched-budget optimizers, independent seeds, resolution verification and robust sensitivity |
| Reproducibility and provenance | 10 | Clean install, deterministic end-to-end run, immutable inputs/config/code hashes, machine-readable manifest and report |
| Target-machine performance/reliability | 8 | Measured wall time/peak RAM on target laptop, bounded batching, cancellation, checkpoint/resume and cleanup tests |
| Automated quality and self-improvement | 10 | Full CI, static auditor, failure-to-regression-test links, cumulative learning records and claim/evidence ledger |

**Total: 100 points.** The internal virtual-lab score is reported out of 100. A result of 95/100 means the internal virtual environment has met the pre-experimental target; it does not mean the physical research is 95% validated.

## 3. Credit rules

Each domain is decomposed into explicit acceptance checks in the implementation plan. A check receives:
- **0% credit:** absent, failing, or unsupported.
- **25% credit:** designed/documented, but no executable implementation.
- **50% credit:** implemented and covered by tests, but test execution is not confirmed for the assessed commit.
- **75% credit:** automated tests pass on the exact commit, but independent execution/benchmark evidence is missing.
- **100% credit:** all domain-specific acceptance evidence exists and is reviewed.

Intermediate credit is allowed only when a criterion explicitly defines a measurable partial state. Do not award points merely because a module, document, command or test file exists.

A passing synthetic test can earn software-behavior credit. It cannot earn real FEM, mesh-convergence, target-laptop benchmark or experimental-validation credit.

## 4. Hard gates and caps

The following gates cannot be replaced by additional unit tests:

1. **Real FEM gate:** at least one actual Gmsh mesh and GetDP solve, with exact versions, commands, logs, hashes and parsed field outputs.
2. **FEM convergence gate:** four strictly refined P2 meshes at identical physical sample coordinates, plus a separate air-domain sensitivity run.
3. **Numerical independence gate:** comparison against a method that does not merely reimplement the same surface-charge derivation.
4. **Uncertainty gate:** correlated uncertainty sources are represented in consistent units/frames and propagated end-to-end.
5. **Reproducibility gate:** clean environment install and deterministic synthetic end-to-end workflow from inputs to report/manifest.
6. **Resource gate:** measured performance and peak memory on the specified target laptop, not a heuristic estimate.
7. **Learning gate:** every confirmed defect has a reproducer, root-cause record, regression test and verification record.

Until gates 1 and 2 pass, the overall score is capped at **79/100**. Until gates 3 and 4 pass, it is capped at **89/100**. Until gates 5, 6 and 7 pass, it is capped at **94/100**. These caps prevent a feature-rich codebase from appearing mature when its critical evidence paths remain unexecuted.

The 95/100 pre-experimental target requires all seven gates to pass. The score is then calculated from the weighted domain checks, not assigned by judgement.

## 5. Evidence labels

Use these labels precisely:
- `DESIGNED`
- `CODED`
- `UNIT_TESTED`
- `CI_PASSED`
- `SYNTHETICALLY_WORKFLOW_TESTED`
- `NUMERICALLY_CROSS_CHECKED`
- `INDEPENDENT_METHOD_VERIFIED`
- `FEM_EXECUTED`
- `FEM_CONVERGED`
- `TARGET_MACHINE_BENCHMARKED`
- `HELD_OUT_PREDICTION_EVALUATED`
- `CROSS_SPECIMEN_TRANSFER_EVALUATED`
- `EXPERIMENTALLY_VALIDATED`

A test name, printed status string, output hash or successful subprocess is not sufficient on its own to promote an evidence label. Verify the actual executable, its identity and the artifacts it produced.

## 6. Historical verified baseline (superseded by newer CI)

**Latest clean-install assessed commit:** `c6feeff6047da5d2b3e592ba8038b77621ec302b`  
**Branch:** `virtual-lab-development`

- [Python CI #46165007380](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007380) passed **225 tests** in 22.782 seconds on GitHub Actions, Python 3.12.
- [Real FEM smoke #46165007371](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007371) executed Gmsh 4.14.0 and GetDP 3.5.0, with solver evidence uploaded.
- [Four-level FEM refinement #46162983215](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983215) executed four P2 mesh levels and a separate larger-air-domain solve. The artifact `mithalbach-fem-refinement` (artifact ID `15271030830`) was downloaded and its `fem_refinement_evidence.json` inspected. A repeated run on the newer assessed commit is being executed; the previously inspected four-level artifact remains the accepted convergence evidence.
- Mesh levels: coarse 10 mm, medium 5 mm, fine 2.5 mm, ultra-fine 1.5 mm characteristic near-air size. Magnet mesh sizes were respectively 5 mm, 2.5 mm, 1.25 mm and 0.75 mm. All used P2 elements, 30 mm far-air mesh and 300 mm air padding.
- Finest adjacent-level maximum relative vector change: **1.6513%**, below the preregistered **3%** criterion. The corresponding maximum absolute vector change was **2.1903e-4 T**.
- Maximum analytic-prism vector error: **0.5828%**, below the preregistered **10%** criterion; vector RMSE was **8.4857e-5 T**.
- Air-domain sensitivity from 300 mm to 350 mm padding: **1.0546%**, below the preregistered **2%** criterion.
- Overall FEM refinement gate: **PASS**. The four-level numerical convergence and air-domain subgates are now passed for the stated idealized single axis-aligned cuboid case.
- The ultra-fine GetDP solve took approximately **259 s** on the hosted runner; its mesh file was approximately **35.05 MB**. This is not a peak-RAM measurement and is not a target-laptop benchmark.
- [Independent volume-integral verification #46164618944](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618944) passed on the latest assessed commit. The downloaded artifact (ID `15270817847`) was inspected. A 3D volume integral of the dipole kernel, independent of the six-face surface-charge quadrature, matched the closed-form prism solution across generic, high-aspect-ratio, rotated and geometrically scaled micro-cuboid cases. Quadrature orders 12/20/32/48 were used; worst final relative error was 4.98e-13 and worst final-order change was 1.37e-14 against preregistered limits 1e-4 and 2e-5. The independent numerical-method gate is **PASS for this declared test matrix**.
- [Joint correlated uncertainty verification #46165007455](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007455) passed on commit `d9731ef164a3fe143cc56aafc6fa25b8175546f6`. Its artifact (ID `15270679847`) was downloaded and inspected: 12 variables, four synthetic source groups, a full 12x12 covariance, 5,000/5,000 valid Monte Carlo samples, 1.6144% maximum linearized-vs-Monte-Carlo standard-deviation difference (limit 8%), and non-zero cross-point covariance. The uncertainty **software gate** passes for this declared synthetic workflow; actual measured sensor/specimen uncertainty values are not present.
- [Clean install and end-to-end reproducibility #46165314772](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165314772) passed on commit `c6feeff6047da5d2b3e592ba8038b77621ec302b`. A fresh virtual environment installed the package, resolved the `mithalbach` console command, ran Halbach preflight and evaluation, then generated a Markdown report and SHA-256 provenance manifest. The artifact (ID `15270889239`) was downloaded and inspected; ZIP SHA-256: `e96aab039e0d44ad6c5c6bcf43e0f9992c862fe1af9079ab7dbdc6b9511c5394`. The reproducibility gate is **PASS for this deterministic synthetic workflow**.
- No physical magnet data is present. The FEM case uses uniform prescribed remanence, linear isotropic permeability μr=1, and a finite air box. Rotated cuboids, nonlinear/recoil-material characterization, mutual demagnetization and real-magnet agreement remain outside this evidence.

**Current numeric score: NOT YET ASSIGNED.** The FEM, independent numerical-method, synthetic uncertainty software and clean-install reproducibility gates now pass for their declared scopes. The remaining hard-gate ceiling is **94/100** until target-machine resource measurement and learning/auditor gates pass. Actual measured uncertainty distributions and physical validation remain separate evidence dependencies. This is a ceiling, not a measured score. Do not convert it into a completion percentage.

## 7. Latest code-integrity and cross-platform CI baseline

**Assessed code/workflow commit:** `7466b17aea7f52f4c7d9dcb558a0a1f2ceed081d` on `virtual-lab-development`.

- [Security audit #46178027656](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027656): PASS. Runtime and declared build/optional dependency audits found no known vulnerabilities; Bandit and compile checks passed; **253 tests passed** on Linux in 45.556 s.
- The same security workflow passed **19 focused local-platform tests** and the complete **253-test suite** on Windows in 39.264 s.
- [Scientific engine suite #46178027758](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027758): PASS.
- [Independent volume verification #46178027663](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027663): PASS for the declared synthetic numerical matrix.
- [Joint correlated uncertainty #46178028686](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178028686): PASS for synthetic inputs only.
- [Clean install #46178027693](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027693), [Linux/Windows benchmark harness #46178027628](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027628), and [real FEM smoke #46178027650](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027650): PASS.
- Repeated four-level FEM refinement [#46178027641](https://github.com/[original repository owner]/MITHalbach/actions/runs/46178027641) is still running. Previously inspected FEM convergence evidence on commit `a1a6723` passed for one idealized axis-aligned cuboid; artifact [15276570253](https://github.com/[original repository owner]/MITHalbach/actions/runs/46175827844/artifacts/15276570253).

### Hosted benchmark evidence, not target-machine evidence

The Windows hosted runner reported 7.99 GiB RAM and 2 logical CPUs. The six non-FEM workloads completed: analytic 2048 points 0.275 s; surface quadrature 128 points 0.014 s; volume integral 64 points 0.021 s; 16-magnet/512-point Halbach 0.997 s; Halbach region metrics 0.419 s; joint uncertainty MC 1000 samples 0.613 s. Sampled process-tree peak RSS ranged 29.7–38.1 MiB. FEM was explicitly skipped because Gmsh/GetDP were unavailable. The Ubuntu hosted runner also completed all six non-FEM workloads. These results cannot be transferred to the target laptop.

The benchmark harness records branch/commit and worktree cleanliness, refuses to overwrite an existing result, and declares that it does not measure temperature or power.

The latest code rejects cross-specimen misuse of `evaluate` parameters, calibration/held-out ID overlap and ambiguous CSV headers. See [the specimen identity learning record](LEARNING_LOG_EVALUATION_SPECIMEN_IDENTITY_2026-11-28.md).

**Numeric score: NOT ASSIGNED.** The 95/100 pre-experimental target is not achieved. Target-laptop runtime/peak-RAM/thermal measurement and the learning/auditor hard gate remain open. Hosted benchmark results are not target-machine measurements. Real measured uncertainty and physical validation remain separate evidence dependencies.

## 8. Update protocol

At each development cycle:
1. Select the highest-priority unblocked acceptance check.
2. Record its expected result and failure conditions before implementation.
3. Implement the smallest testable change.
4. Run focused tests, then the complete suite.
5. Inspect logs and generated artifacts, not only exit codes.
6. Obtain independent numerical or execution evidence where required.
7. Update this scorecard only for checks whose evidence changed.
8. Link the evidence to exact commit, inputs, configuration, environment and artifact hashes.

A failed gate remains visible. A later correction adds a new record; it does not erase the failed attempt.


### Unverified post-baseline change

Commit `6da2780fb2ece5f5d68c349a145ad4f922ea1f6e` adds server-startup artifact pruning and a regression test. It is **CODED, NOT CI_PASSED**. GitHub Actions attempts failed before runner assignment (`runner_id=0`, no steps/logs); the cause is unknown. The latest fully verified baseline remains `7466b17`. Do not award score credit for this unverified change.
