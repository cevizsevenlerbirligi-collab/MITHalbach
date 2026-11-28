# Virtual Laboratory Evidence-Based Completion Scorecard

**Version:** 1.0  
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
| External FEM pipeline | 15 | Actual Gmsh/GetDP versions and hashes, real solve, parsed exact-point vectors, three-level mesh study, air-domain sensitivity, verified boundary/source conventions |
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
2. **FEM convergence gate:** three strictly refined meshes at identical physical sample coordinates, plus separate air-domain sensitivity.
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

## 6. Current verified baseline

Assessed commit: `5186e31d22153b2d86a6cc0f4cd3c5b5911a138e0`.

- GitHub Actions run [#46159920245](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46159920245) completed successfully.
- The exact run reports **219 tests passed** in 29.031 seconds.
- The FEM backend unit tests create Python scripts named as fake Gmsh/GetDP executables. These validate process orchestration, artifact checks, parsing and failure handling. They are **not real FEM execution**.
- The mesh-refinement evaluator tests use synthetic field arrays. They validate the evaluator's logic, not actual mesh convergence.
- A separate real-solver workflow [#46161387207](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46161387207) successfully executed Gmsh 4.14.0 and GetDP 3.5.0, validated magnet/air/outer-boundary physical groups, and parsed three finite non-zero B vectors. Mesh and official GetDP library SHA-256 values are preserved in the workflow artifact.
- The real FEM single-run smoke gate is passed. The first quadratic FEM study passed analytic comparison (1.48% max error) and air-domain sensitivity (1.68%), but adjacent mesh convergence remained 4.66% against a 3% limit. A fourth ultra-fine level is now being tested. Target-laptop performance remains unmeasured.
- No physical magnet data is present in this evidence baseline.

**Current numeric score: NOT YET ASSIGNED.** The single-run real FEM gate passes, and analytic/air-domain subchecks pass; the mesh-convergence subcheck remains open. Under the hard-gate rules, the overall virtual-lab score remains capped at 79/100 until that second gate passes. Do not reuse earlier informal percentages as measured values.

## 7. Update protocol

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
