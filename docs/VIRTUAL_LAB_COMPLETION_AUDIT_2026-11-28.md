# Virtual Laboratory Completion Audit

**Audit date:** 2026-11-28  
**Audited ref:** `virtual-lab-development`  
**Audited commit:** `2737a5f0a88c9762b47f5a28409b1c7dad11bb09`  
**Audit type:** Static repository and test-source inspection  
**Execution status:** No local Python suite, Gmsh solve, GetDP solve, or target-laptop benchmark was executed during this audit.

## 1. Decision

The virtual laboratory is a substantial software prototype with working implementation paths represented in source and tests. It is **not yet a fully verified virtual research environment** and is **not scientifically complete**.

The repository contains analytical field models, calibration and evaluation workflows, transfer logic, multi-magnet superposition, Halbach geometry/metrics, several optimizer strategies, robustness simulation, reporting/provenance, resource estimates, and a staged FEM integration.

The main remaining gap is no longer simply the absence of software modules. It is the lack of execution evidence for several critical paths, incomplete physical-model scope, and missing measured inputs needed to set defensible thresholds.

## 2. Evidence classification

| Area | Static source evidence | Test-source evidence | Execution evidence in this audit | Status |
|---|---|---|---|---|
| Analytic dipole/prism | Present | Present in repository | Not run | CODED; test execution NOT VERIFIED |
| Surface and volume numerical formulations | Present | Present | Not run | CODED; numerical cross-check NOT RE-RUN |
| Calibration / frozen evaluation / transfer | Present | Present in repository | Not run | CODED; synthetic workflow status NOT RE-VERIFIED |
| Multi-magnet superposition | Present | Present in repository | Not run | CODED; physical interaction assumptions remain |
| Halbach geometry and region metrics | Present | Present in repository | Not run | CODED; physical validation absent |
| Nominal, multi-start and differential-evolution search | Present | Present in repository | Not run | CODED; heuristic, no global certificate |
| Tolerance Monte Carlo and covariance inputs | Present | Present in repository | Not run | CODED; input distributions are assumptions unless measured |
| Gmsh/GetDP case generation | Present | Text/model tests exist | No actual solver execution | MODEL DECK GENERATED, UNEXECUTED |
| FEM process runner / parser | Present | Mock executables and synthetic files | No actual solver execution | SYNTHETICALLY WORKFLOW TESTED by design; actual FEM NOT EXECUTED |
| FEM three-level evaluator | Present | Synthetic fixtures | No actual FEM samples | EVALUATOR CODED; real mesh convergence NOT ESTABLISHED |
| Resource planning | Present | Unit tests present | No laptop profiling | HEURISTIC ONLY |
| Reporting / hashes | Present | Unit tests present | Not run | CODED; end-to-end clean install NOT VERIFIED |

A source file or test file being present is not evidence that the current commit passed it. The exact CI result must be obtained from the workflow run for the exact commit.

## 3. Confirmed repository consistency defects

### 3.1 Optimization documentation path contains installation guide content

`docs/OPTIMIZATION_ROBUSTNESS.md` was titled as an optimization/robustness guide but contained installation and general usage instructions, duplicating `docs/INSTALLATION.md`. This audit replaces it with documentation matching the actual optimizer implementation.

### 3.2 Metrics dictionary understated implemented Halbach functionality

`docs/METRICS.md` labelled Halbach metrics as planned/not implemented, while the source and tests include target/leakage metrics, homogeneity, direction deviation, and field-gradient summaries. This audit corrects the documentation while preserving the limitations.

These are documentation consistency defects. They do not establish a defect in the underlying numerical implementation.

## 4. Highest-priority unresolved technical gates

### P0: Execute and validate the real FEM toolchain

1. Install or locate actual Gmsh and GetDP executables and record exact versions.
2. Verify the official GetDP scalar-potential library file and its exact revision/hash.
3. Generate one modest axis-aligned cuboid case.
4. Run Gmsh and GetDP, preserving complete logs, mesh and deck hashes.
5. Confirm that exact-point B-vector outputs are generated and parsed from actual solver output.
6. Run at least three systematically refined mesh levels at identical global coordinates.
7. Repeat with increased air-domain padding to quantify outer-boundary sensitivity.
8. Compare with the analytic prism solution only under matching constitutive assumptions.

Do not call a mocked-process test an FEM solve. Do not call one successful solve mesh convergence.

### P1: Numerical and physical-model scope

- Add rotated-cuboid FEM geometry and verify rotation covariance against the analytic model.
- Confirm the scalar-potential source sign, physical group assignments, outer boundary and exported field quantity against the actual GetDP template and solver output.
- Keep the uniform prescribed magnetization and linear recoil-line assumptions explicit.
- Mutual demagnetization, nonlinear B-H response, anisotropy and thermal dependence remain outside the current multi-magnet model.

### P1: Uncertainty completeness

The current prediction workflow does not yet provide a unified joint covariance covering sensor calibration, probe-axis alignment, probe sensitive-element offset, specimen dimensions, specimen center/orientation, magnetization direction and fitted parameters. The Halbach tolerance Monte Carlo supports selected covariance inputs, but those inputs are not automatically measured distributions.

Required next layer:
- define a versioned uncertainty-source schema;
- retain covariance units, coordinate frames, source and provenance;
- validate positive-semidefinite joint covariance;
- propagate correlated sources through the complete prediction;
- compare linearized propagation with seeded Monte Carlo;
- distinguish aleatoric measurement variation from epistemic/model discrepancy.

### P1: Resource and execution reliability

The resource planner is explicitly heuristic. It does not establish actual peak memory or runtime. The target Windows laptop requires measured pilot profiles for:
- analytic prism, surface quadrature and volume integration;
- multi-magnet point evaluation;
- Halbach region evaluation and optimization;
- Monte Carlo uncertainty and tolerance loops;
- Gmsh mesh generation and GetDP solve.

Also unresolved: cancellation, checkpoint/resume, bounded end-to-end batching, thermal throttling and process cleanup after interruption.

### P2: Optimizer evidence

The optimizer has nominal coordinate search, seeded multi-start, differential evolution, Pareto filtering, matched baseline comparison, resolution-ladder evaluation and tolerance Monte Carlo. These are implemented heuristic/search tools, not a proof of global optimality.

Still required:
- compare search methods on the same frozen cases and budgets;
- repeat with independent seeds and report score/metric distributions;
- document stopping conditions and evaluation budgets;
- verify finalists at higher integration resolution;
- use measured assembly tolerance distributions;
- retain Pareto alternatives rather than hiding trade-offs;
- keep objective weights and hard constraints preregistered.

### P2: End-to-end reproducibility and automated audit

- Clean installation from the documented environment.
- Full unit suite and exact CI run captured for the same commit.
- Synthetic end-to-end path from example input through report and manifest.
- A repository auditor that checks documentation links, stale status labels, required provenance fields, test inventory, and evidence vocabulary.
- A durable failure corpus in which each resolved failure is linked to a regression test and learning record.

## 5. External evidence dependencies that software cannot manufacture

These are not solvable by adding more synthetic tests:

- Real A calibration and untouched A validation data.
- Independently characterized magnet B and no-refit transfer data.
- Sensor calibration, probe geometry/alignment and repeatability records.
- Measured isolated and combined two-magnet fields.
- Measured assembly tolerances for the selected Halbach geometry.
- Physical Halbach field-map validation.

Until these exist, the corresponding scientific claims remain BLOCKED, not failed and not passed.

## 6. Immediate execution order

1. Verify the local toolchain and run one real coarse Gmsh/GetDP case.
2. Fix any deck, boundary, parser or executable compatibility failure found by that run.
3. Run the three-level mesh ladder and air-domain sensitivity.
4. Run the full Python suite on the exact resulting commit and capture CI.
5. Add a clean-install end-to-end workflow.
6. Implement the joint uncertainty-source schema and tests.
7. Benchmark actual laptop resource use and implement safe cancellation/checkpointing.
8. Compare optimizer strategies under fixed evaluation budgets.
9. Proceed to physical measurements only when the lab protocol and instrument metadata are ready.

## 7. Audit conclusion

The virtual laboratory is **software-feature rich but evidence-incomplete**. The immediate critical path is actual external FEM execution, followed by reproducible numerical convergence and target-machine profiling. Further optimizer complexity should not take priority over proving that the independent solver pipeline works.

This audit is a static inspection record. It does not claim that tests passed, FEM ran, numerical convergence was demonstrated, or experiments were performed.

## 8. Post-audit CI evidence update

**CI assessed commit:** `5186e31d22153b2d86a6cc0f4cd3c5b5911a138e0`  
**Workflow run:** [scientific-engine-tests #46159920245](https://github.com/[original repository owner]/MITHalbach/actions/runs/46159920245)  
**Result:** 219 tests passed in 29.031 seconds on GitHub Actions, Python 3.12.

This updates the execution status for the Python software test suite only. It does not retroactively mean that tests were executed during the original static audit.

### FEM test evidence clarification

`tests/test_fem_backend.py` constructs temporary Python scripts and passes them as the Gmsh and GetDP commands. Those scripts create synthetic mesh/output files. This is a valid test of the process runner's orchestration, cleanup, timeout and artifact checks, but it is not a Gmsh mesh or a GetDP finite-element solve.

`tests/test_fem_validation.py` supplies synthetic magnetic-field arrays to the mesh-refinement evaluator. Its PASS results verify evaluator logic only; they do not establish physical mesh convergence.

Therefore, the CI log's successful FEM-related test messages must be interpreted as **SYNTHETICALLY_WORKFLOW_TESTED**. The repository remains without confirmed actual Gmsh/GetDP execution, actual three-level mesh convergence, air-domain sensitivity, or target-laptop benchmarking.

The weighted acceptance rules are now defined in [VIRTUAL_LAB_COMPLETION_SCORECARD.md](VIRTUAL_LAB_COMPLETION_SCORECARD.md). No numeric completion score is assigned until its checks are assessed against evidence.

## 9. First actual Gmsh/GetDP execution and failure-driven repair

**Attempted run:** [real-fem-smoke #46160726209](https://github.com/[original repository owner]/MITHalbach/actions/runs/46160726209)  
**Toolchain:** Gmsh 4.14.0; GetDP 3.5.0  
**Outcome:** Both tools ran and produced a mesh and solution files, but the smoke test correctly failed because all three sampled B vectors were zero. This is an invalid model execution, not a successful FEM evidence gate.

The retained MSH4 artifact showed that the magnet volume was not assigned to physical group 1 and the outer boundary surfaces were not assigned to physical group 3. The generated OpenCASCADE entity bounding boxes were expanded by approximately 1e-7 m, while the selector tolerance was only about 3e-9 m. The magnet and boundary selectors therefore returned empty groups without causing Gmsh to exit with an error.

Corrective commits:
- `c5f8644`: replace six fragile exterior surface bounding-box queries with a topological boundary construction.
- `605a3c7`: enlarge the region-selection tolerance to account for observed OpenCASCADE bounding-box expansion.
- `b524af7`: add a regression assertion for the larger selection tolerance.
- `1763995`: add MSH4 physical-group validation to the real FEM smoke runner.
- `3cedc3a`: record the failure, artifact evidence and root-cause analysis in [LEARNING_LOG_FEM_ZERO_FIELD_2026-11-28.md](LEARNING_LOG_FEM_ZERO_FIELD_2026-11-28.md).

The corrected rerun [#46161027456](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161027456) confirms magnet volume tag 1 and air volume tag 2, but GetDP still returned zero exterior B. Diagnostic artifact [#46161175889](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161175889) showed the immediate cause: the topology-based boundary subtraction assigned the Dirichlet physical group to all 12 surfaces, including the magnet-air interface. `hc.pos` was non-zero and `b.pos` showed 1.2 T inside the magnet, but `phi.pos` and air B were approximately zero because the magnet interface was also pinned to phi=0. The generator now uses the six external air-box face queries with the OCC-safe tolerance, and the smoke validator requires exactly six positive outer-boundary surfaces. Successful actual run [#46161387207](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161387207) used Gmsh 4.14.0 and GetDP 3.5.0, passed physical-group validation, and parsed three finite non-zero exterior B vectors. Mesh SHA-256: `96efa4d40b86830fac22f5b5766562914ef819a0efe3f54ca741b063ab57df47`; official GetDP library SHA-256: `a23ad8ddf888c0c1728b7a369c8b8e2f92a0de2aaca6dd10ba19b5f77b61d639`. The actual FEM execution smoke gate is **PASSED**. The first quadratic three-level study [#46162684988](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162684988) also passed the independent analytic prism comparison (1.4816% maximum vector error against a 10% limit) and air-domain sensitivity (1.6753% against a 2% limit), but finest adjacent mesh change was 4.6585%, above the 3% convergence limit. A fourth ultra-fine level has been added; the mesh-convergence gate remains **NOT PASSED** until it passes.


## 10. Four-level FEM convergence gate: post-audit evidence update

**Assessed commit:** `db590f11ad1454dd5e635c813741647cb52062be`  
**Workflow:** [fem-refinement-and-analytic-check #46162983215](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983215)  
**Artifact:** `mithalbach-fem-refinement`, ID `15271030830`, downloaded and inspected.  
**Artifact ZIP SHA-256:** `ed80f0af9f9a0d33dea12cbbbdcdb33650c797d71cb25637a518544a84e8b521`

The artifact contains four actual Gmsh/GetDP P2 solves (coarse, medium, fine, ultra-fine) plus a separate larger-air-domain solve. Each level has a mesh, exact-point parsed B samples, solver logs, input/output hashes and a run manifest. The exact sample coordinates and physical inputs are held fixed across the refinement ladder.

| Criterion | Measured result | Preregistered limit | Status |
|---|---:|---:|---|
| Finest adjacent mesh relative vector change | 1.6513% | < 3.0% | PASS |
| Finest adjacent mesh absolute vector change | 2.1903e-4 T | evaluator's absolute-plus-relative rule | PASS |
| Maximum analytic prism vector error | 0.5828% | < 10.0% | PASS |
| Air-domain sensitivity, 0.30 m to 0.35 m padding | 1.0546% | < 2.0% | PASS |

The four-level FEM convergence gate and aggregate FEM refinement gate are **PASSED** for the single, axis-aligned 10 mm cuboid case with P2 tetrahedra, prescribed uniform remanence 1.2 T, relative permeability 1.0, a linear recoil-line material law and the recorded finite-air-box boundary. This result is not experimental validation and does not yet generalize to rotated magnets, other material parameters, multiple magnets or Halbach arrays.

The ultra-fine GetDP solve took 258.98 s and generated a 35.05 MB mesh on a hosted runner. Peak RAM was not recorded; target-laptop runtime and memory remain unmeasured. The Python CI run [#46162983193](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983193) passed 219 tests in 22.446 s on Python 3.12. The real FEM smoke workflow [#46162983207](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983207) also passed.

**Gate update:** the prior 79/100 hard cap is lifted because both the actual FEM and FEM convergence gates now pass. The next cap is 89/100 until the independent numerical-method and uncertainty gates pass. A weighted completion score remains unassigned until all domain checks are scored; 89 is only the current ceiling, not the measured completion percentage.

The earlier static-audit statements in sections 1-9 describe the state at their respective audit times. This section is the later execution-evidence update and supersedes only the FEM statuses it explicitly updates.


## 11. Independent volume-integral verification evidence

**Workflow:** [independent-volume-integral-verification #46164618944](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618944)  
**Commit:** `fdcb19463dad9c924ffa10bbd1ad44f78ecc7d68`  
**Artifact:** ID `15270817847`; ZIP SHA-256 `f668f5c5885e025fafc836fda76def865c6548ac8dd780d75b615f6d391a8b41`; evidence JSON SHA-256 `a8ba53c91322aea656b45753732e55e297ee83d92a5582a9ae397d7db05c46e6`.

The executed 3D volume integral of the dipole kernel was compared with the closed-form prism solution using quadrature orders 12, 20, 32 and 48. Four cases passed: generic cuboid, high-aspect-ratio cuboid, rotated cuboid and geometrically scaled micro-cuboid. The worst final relative vector error was 4.98e-13; the worst order-32-to-48 relative change was 1.37e-14. Preregistered limits were 1e-4 and 2e-5 respectively. The independent numerical-method gate is **PASSED for this declared matrix**. This is numerical-method agreement under a shared uniform-magnetization assumption, not physical validation.

Python CI [#46164618761](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618761) passed 219 tests on commit `fdcb19463dad9c924ffa10bbd1ad44f78ecc7d68`; real FEM smoke [#46164618769](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618769) also passed. The four-level FEM refinement evidence remains the inspected artifact from #46162983215; the repeated refinement workflow on the newer commit is being rerun because a documentation-only commit changed the checkout SHA.

**Remaining hard-gate blocker:** the unified correlated uncertainty system. The current cap remains 89/100 until that gate and all other required gates are completed. No weighted completion score is assigned yet.


## 12. Joint correlated uncertainty software gate

**End-to-end workflow:** [#46165007455](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007455)  
**Assessed commit:** `d9731ef164a3fe143cc56aafc6fa25b8175546f6`  
**Artifact:** ID `15270679847`; ZIP SHA-256 `f955c17ac6dc34296161265b3214df564ed3ffa4edb28179261242b0dffbe4dd`; JSON SHA-256 `0f6afb5cc199085e817f5e33be1d00f6b58bf9007a4c92fdfc13981949a3f0b9`.

The joint uncertainty engine executed with 12 ordered state variables, four source groups and a full 12x12 covariance matrix containing explicit cross-source correlations. The 5,000-sample seeded Monte Carlo run had 5,000 valid and zero invalid samples. The maximum relative difference between linearized and Monte Carlo field standard deviations was 1.6144%, below the preregistered 8% limit. Non-zero cross-point covariance was retained (maximum absolute value 8.23797e-9 T^2). All software gates passed.

The input covariance and source records are synthetic fixtures. The engine's software capability is verified; actual sensor calibration, probe alignment, specimen dimensions/orientation and data-derived covariance remain unmeasured. Therefore, this result does not constitute a physical uncertainty budget.

The full Python CI [#46165007380](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007380) passed 225 tests on the assessed commit. The software hard-gate ceiling is now 94/100; the clean-install, target-machine resource and learning/auditor gates remain open. The weighted score remains unassigned.


## 13. Clean-install end-to-end reproducibility gate

**Workflow:** [clean-install-end-to-end #46165314772](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165314772)  
**Commit:** `c6feeff6047da5d2b3e592ba8038b77621ec302b`  
**Artifact:** ID `15270889239`; ZIP SHA-256 `e96aab039e0d44ad6c5c6bcf43e0f9992c862fe1af9079ab7dbdc6b9511c5394`.

The workflow created a new virtual environment, installed the package without relying on an editable development install, confirmed the `mithalbach` console entrypoint, ran `halbach-validate` and `halbach-evaluate` against repository example configurations, then generated a Markdown report and SHA-256 manifest. All steps passed. The artifact was downloaded and inspected; it contains preflight, evaluation, report and manifest files with recorded hashes.

The run exposed and repaired a packaging defect: `pyproject.toml` did not declare the documented `mithalbach` console entrypoint. The new `[project.scripts]` mapping is `mithalbach = "mithalbach.cli:main"`. The clean-install gate is **PASSED for this deterministic synthetic workflow**. It does not imply experimental data validation.

The hard-gate ceiling remains 94/100 until target-machine resource measurement and the automated learning/auditor gate pass. The weighted score remains unassigned.
