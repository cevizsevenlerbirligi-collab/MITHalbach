# MITHalbach Final Research Acceptance Standard

**Status:** Proposed acceptance contract, not evidence that the gates have passed.
**Rule:** MITHalbach is complete only when every mandatory gate below is passed with independently inspectable evidence. A software feature checklist is not a substitute.

## 1. Final research objective

Establish with reproducible, uncertainty-aware evidence whether a physically interpretable finite-magnet field model can:
1. Represent the measured external field of a characterized magnet A.
2. Be calibrated on a declared calibration subset of A.
3. Predict untouched observations of A without refitting.
4. Transfer to a separately characterized magnet B without refitting, within a predeclared measurement-informed criterion.
5. Predict the combined field of multiple magnets under explicitly stated superposition assumptions.
6. Support a variable-angle Halbach design robust to measured manufacturing, assembly and measurement uncertainty.
7. Agree with an independently implemented numerical reference where the comparison is physically and mathematically compatible.

The objective is not the lowest training error or the most impressive field plot. It is a defensible chain from raw observations to a design decision.

## 2. Evidence classes

| Label | Minimum meaning | Does not establish |
|---|---|---|
| CODED | Implementation exists | Correct behavior |
| UNIT_TESTED | Declared tests pass | Physical validity |
| NUMERICALLY_CROSS_CHECKED | Independent numerical formulation agrees within justified tolerance | Correctness of shared physical assumptions |
| SYNTHETICALLY_WORKFLOW_TESTED | Full workflow runs on synthetic fixtures | Real measurement performance |
| FEM_EXECUTED | Actual external FEM executable completed and outputs were parsed | Mesh convergence or agreement |
| FEM_CONVERGED | Declared mesh/domain convergence checks passed | Physical validity of the material model |
| HELD_OUT_PREDICTION_EVALUATED | Frozen model evaluated on untouched measured data | Cross-specimen transfer |
| CROSS_SPECIMEN_TRANSFER_EVALUATED | Frozen A model evaluated on independently characterized B | Generality beyond tested specimens |
| MULTI_MAGNET_EXPERIMENTALLY_VALIDATED | Isolated and combined fields compared with measurements | Full Halbach design validity |
| HALBACH_EXPERIMENTALLY_VALIDATED | Predicted and measured selected configuration compared under documented uncertainty | Universal optimality |
| REPRODUCED_INDEPENDENTLY | Another operator reproduces the result from archived inputs and instructions | Generality beyond tested scope |

Evidence labels are not an automatic ladder. A FEM run can be executed but not converged.

## 3. Gate A: measurement system and specimen characterization

Required evidence:
- Magnet identity, grade/manufacturer if known, dimensions and dimensional measurement uncertainty.
- Magnetization direction and its uncertainty.
- Sensor model, identifier, range, resolution, calibration status and stated accuracy.
- Probe sensitive-element location relative to its housing and uncertainty.
- Sensor-axis alignment and coordinate-frame transformation.
- Background-field measurement and subtraction method.
- Fixture geometry, material, repeatability and non-magnetic verification where relevant.
- Temperature, measurement date/time, operator and instrument configuration.
- Immutable raw data with units, metadata and SHA-256 hashes.
- Repeated measurements sufficient to estimate repeatability and drift.

Acceptance: all model inputs must be measured, independently specified or explicitly represented as uncertain. Missing information is never assigned zero uncertainty. If required information cannot be established, mark the gate BLOCKED or narrow the model scope transparently.

## 4. Gate B: single-magnet model verification

Required evidence:
- Dipole retained as a far-field baseline, not misrepresented as a near-field cuboid model.
- Finite rectangular-prism analytic implementation tested against mathematical limiting cases.
- Surface and volume quadrature convergence documented.
- Coordinate transformations and magnetization conventions tested with rotated cases.
- Scale, symmetry, far-field and zero-magnetization invariants tested.
- Near-surface and ill-conditioned locations handled explicitly.
- Numerical tolerances justified by convergence and floating-point behavior.

Acceptance: in-repository formulations agree within declared numerical tolerances over a documented domain and resolution sweep. Because they share the uniform-magnetization premise, this is numerical cross-check evidence only.

## 5. Gate C: independent FEM reference

Required evidence:
- Exact Gmsh/GetDP versions, executable paths and platform recorded.
- Generated geometry, mesh, material law, source terms, gauge/constraint, outer boundary and solver settings archived.
- Actual solver process executed; no mocked executable used for this evidence label.
- Solver logs and exit codes archived.
- B vectors parsed at exactly the same physical coordinates as the analytical reference.
- At least three systematically refined mesh levels.
- Domain-size and outer-boundary sensitivity sweep.
- Mesh quality and element counts reported.
- Analytical comparison only when constitutive assumptions match, such as the declared unit-relative-permeability uniform-magnetization benchmark.
- Every discrepancy investigated rather than hidden by loosening tolerance.

Acceptance: mesh convergence and domain sensitivity meet thresholds declared before final comparison. The finest mesh agrees with the compatible analytical cuboid reference within a tolerance justified by the numerical study. If the target laptop cannot execute a sufficiently resolved case, mark FEM resource-blocked.

## 6. Gate D: calibration identifiability

Required evidence:
- A calibration, validation and final test partitions defined before fitting.
- Spatially representative measurement design for the domain covered by claims.
- Parameter definitions, units, bounds and physical meaning.
- Calibration uses calibration rows only.
- Frozen parameter artifacts record calibrated specimen identity and the exact calibration measurement IDs.
- The evaluation workflow must reject a requested specimen ID that differs from the artifact's calibrated specimen ID.
- Rank, singular values, condition number and parameter correlations reported.
- Residual structure inspected, not only aggregate RMSE.
- Parameter uncertainty assumptions disclosed.
- Frozen parameter artifact and hashes created before opening validation/test results.

Acceptance: fitted parameters are identifiable enough for their intended interpretation. For rank deficiency or severe ill-conditioning, reduce the parameterization, add informative measurements or report parameters as unidentifiable. An optimizer success flag is insufficient.

## 7. Gate E: held-out prediction on A

Required evidence:
- Frozen A parameters.
- Validation/test observations never used for fitting, feature selection or threshold tuning.
- Calibration fit measurement IDs must be disjoint from held-out measurement IDs; the executable workflow must enforce this, not merely document it.
- CSV ingestion rejects duplicate or ambiguous header names so a measurement column cannot be silently shadowed.
- Vector residuals, component bias, magnitude error, spatial residual maps and distance dependence.
- Measurement and prediction uncertainty treated consistently.
- Repeated measurement variability and instrument uncertainty included.
- Comparison with a preregistered baseline.

Acceptance criterion: no universal percentage threshold is assumed. Before final evaluation, define acceptable vector error and coverage using calibrated sensor uncertainty, repeatability, operating region and application tolerance. Report bias and spatially structured error separately. A low aggregate RMSE cannot compensate for systematic directional bias. Evaluate empirical interval coverage on untouched observations and report uncertainty in the coverage estimate.

## 8. Gate F: no-refit transfer to B

Required evidence:
- B independently characterized: geometry, magnetization direction and relevant material information.
- A fitted-parameter artifact frozen and hash-verified.
- Strict/shared transfer hypothesis selected before inspecting B test residuals.
- No B-specific refitting or post-hoc parameter correction.
- B measurements acquired using a documented comparable coordinate and sensor protocol.
- Prediction metrics and uncertainty reported over B's declared domain.
- Failure analysis considers specimen-to-specimen physical differences.

Acceptance: the preregistered measurement-informed criterion passes on untouched B data. Failure is a valid scientific result. Do not relabel B as calibration data or modify A after seeing B.

## 9. Gate G: multi-magnet superposition

Required evidence:
- Each magnet characterized individually.
- Individual and combined measurements at the same registered coordinates.
- Magnet positions, orientations and gaps measured with uncertainty.
- Background field and sensor placement controlled.
- Non-overlap and geometry checks pass.
- Superposition prediction generated without fitting to combined measurements.
- Residuals compared against propagated measurement and geometry uncertainty.

Acceptance: measured combined field is consistent with the vector sum within a preregistered uncertainty-aware criterion over the declared domain. If not, investigate magnetization changes, demagnetization, material nonlinearity, positioning, sensor disturbance and fixture effects before changing the model.

## 10. Gate H: variable-angle Halbach optimization

Required evidence:
- Exact geometry and angle convention documented.
- Magnet dimensions, magnetization magnitude/direction and material assumptions stated.
- Target and leakage regions fixed in physical units and volume.
- Objective metrics defined before optimization.
- Hard constraints separated from soft objectives.
- Baseline design included.
- Multiple independent initializations and search methods compared.
- Pareto trade-offs retained.
- Quadrature/resolution sensitivity of finalist designs checked.
- Tolerance distributions based on measured or explicitly assumed data.
- Robustness assessed with seeded Monte Carlo, lower-tail metrics and sensitivity analysis.
- Mechanical, thermal, assembly and material constraints included or clearly excluded.

Acceptance: the selected configuration is robust under the declared uncertainty set and outperforms the baseline according to predeclared metrics. Claim a robust design candidate, not a proven global optimum, unless a valid global-optimality certificate exists.

## 11. Gate I: physical Halbach validation

Required evidence:
- Selected design physically assembled.
- Magnet positions and angles measured after assembly.
- Probe coordinate frame registered to the design frame.
- Background and repeatability controls documented.
- Predicted and measured fields compared at predeclared coordinates.
- Uncertainty budget propagated to predicted and measured quantities.
- Deviations and failed measurements retained.
- Independent reproduction or review where feasible.

Acceptance: measured design metrics and spatial field map satisfy the preregistered uncertainty-aware criterion. If not, diagnose the discrepancy, revise the physical model with justification, and reserve new measurements for independent confirmation.

## 12. Gate J: reproducibility and software integrity

- Clean environment installation from documented instructions.
- Full test suite with captured output and versions on the supported operating systems; hosted runners are not substitutes for the target laptop.
- Dependency vulnerability audit, static security scan and documented local-service threat model; explicitly state scanner and penetration-test limits.
- Target-machine runtime and peak-memory measurement on the actual laptop; hosted CI timing is not accepted as target-hardware evidence.
- End-to-end workflow from immutable raw inputs to report and manifest.
- All outputs traceable to code revision, configuration and input hashes.
- No stale artifacts accepted as current output.
- No silent fallback, data deletion or resolution reduction.
- Deterministic seeds and nondeterminism disclosed.
- Reports distinguish unavailable, skipped, failed and passed checks.
- Independent operator can reproduce the result.

## 13. Completion decision

MITHalbach may be declared complete for its stated research objective only when Gates A through J pass, or a deliberately narrowed research claim has a justified and approved subset of gates; evidence artifacts are archived and independently inspectable; no unresolved critical defect compromises the conclusion; known limitations and negative results are disclosed; and every final claim maps to its supporting evidence.

A gate is not passed because a document says it passed. It passes only when raw evidence, test output, solver output, measurement record and calculation can be inspected.

## 14. Required final proof package

1. Research question, hypotheses and preregistration.
2. Specimen and instrument characterization.
3. Immutable raw datasets and checksums.
4. Calibration artifacts and identifiability analysis.
5. Held-out A and no-refit B results.
6. Numerical cross-check and actual FEM convergence report.
7. Uncertainty budget and coverage analysis.
8. Isolated/combined multi-magnet experiment.
9. Halbach optimization, robustness and physical validation.
10. Reproducible software environment, complete test logs and run manifests.
11. Failure/learning log, limitations and independent reproduction record.
12. Claim-to-evidence index showing why every conclusion is warranted.

**Current status:** This document defines the acceptance contract. It does not imply any mandatory gate has passed.