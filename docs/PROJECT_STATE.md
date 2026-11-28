# MITHalbach project state snapshot

**Snapshot date:** 2026-11-28  
**Development branch:** `virtual-lab-development`  
**Evidence status:** substantial virtual research software prototype; no physical validation is claimed.

## Research identity

MITHalbach studies physically interpretable magnetic-field models for finite permanent magnets, their calibration and transferability, then applies validated single-magnet models to multi-magnet systems and variable-angle Halbach design.

The primary physical object is a finite cuboid magnet, not a sphere. The point-dipole model is retained only as a far-field baseline and comparison model. The finite rectangular-prism model is the principal lightweight geometry-aware analytical model. Gmsh + GetDP is the planned independent 3D FEM checkpoint.

## Core research question

Can a low-parameter physically interpretable field model calibrated on a real magnet A predict held-out A observations and transfer to magnet B without refitting, within a predeclared criterion tied to the measurement system's uncertainty? After that gate passes, can single-magnet predictions support two-magnet superposition and a robust variable-angle Halbach design?

## Evidence and implementation status

### 1. Field models

- [x] Point-dipole analytical far-field baseline.
- [x] Uniformly magnetized cuboid analytical exterior solution.
- [x] Six-face surface-charge quadrature.
- [x] Separate volume-integral quadrature formulation.
- [x] Three-formulation numerical cross-check and stress tests.
- [x] Weighted/unweighted dipole and cuboid parameter fitting.
- [x] Gmsh geometry / GetDP scalar-potential model-deck generator for one axis-aligned cuboid.
- [x] External process orchestration, timeout, mesh-size guard, logs and SHA-256 manifest.
- [x] Exact-point GetDP sampling deck generator and strict SimpleTable B-vector parser.
- [x] FEM mesh-refinement and analytic-cuboid benchmark evaluator, currently tested only with synthetic fixtures.
- [ ] Actual Gmsh/GetDP execution on a real installed toolchain.
- [ ] Rotated-cuboid FEM geometry.
- [ ] FEM mesh-refinement and air-domain sensitivity using actual solver outputs.
- [ ] Third-party FEM comparison with real/known reference data.

**FEM boundary:** generated GetDP model assumes an axis-aligned cuboid, prescribed uniform remanence, constant isotropic relative permeability, a linear recoil-line material law and a finite air box with a zero scalar-potential outer boundary. It requires the official GetDP scalar-potential library file. The generated deck and mocked runner tests do not prove that GetDP has solved the model correctly.

### 2. Calibration, validation and transfer workflows

- [x] SI-based CSV schema and calibration/validation/test splits.
- [x] Calibration-only parameter estimation with rank, singular-value and conditioning diagnostics.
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
- [ ] Full correlated sensor/geometry/parameter covariance in fitting and workflow.
- [ ] Sensor averaging, probe alignment and magnet-dimension uncertainty models.
- [ ] Data-derived uncertainty distributions and preregistered pass/fail thresholds.

### 4. Multi-magnet and Halbach design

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
- [ ] Automated agent execution of the full inspect -> reproduce -> fix -> regression -> independent verification cycle.
- [ ] Complete provenance for every optimizer and FEM execution, including resource profile, environment and all solver settings.
- [ ] Clean-install end-to-end reproducibility test using documented example workflows.
- [ ] Integrated interactive virtual-laboratory interface.

### 6. Laptop-aware execution

Target development laptop:
- Intel Core i5-1135G7.
- 8 GB RAM.
- Intel Iris Xe integrated graphics.
- Windows 64-bit.

Current software policy:
- NumPy CPU execution is the default; no GPU acceleration is assumed.
- Analytic prism calculations are preferred for routine sweeps.
- Surface quadrature supports memory-bounded point batching.
- Volume quadrature evaluates one observation point at a time.
- Large analytic point sets require caller-side chunking.
- Workload estimates are heuristic and do not automatically reduce point count, quadrature order, Monte Carlo sample count or optimizer coverage.
- FEM is reserved for a small number of single-cuboid benchmark checkpoints, not dense full-volume sweeps.

Still required:
- [ ] Benchmark-derived memory/time profiles on the target laptop.
- [ ] FEM mesh-size ladder chosen from measured peak RAM and solver time.
- [ ] Cancellation, checkpoint and resume for long optimization/Monte Carlo runs.
- [ ] Resource-aware batching for all solver and optimizer paths.
- [ ] Thermal and wall-clock pilot measurements on the target laptop.

## Scientific dependency gates

1. **Single-cuboid numerical reliability:** analytic/surface/volume agreement, stress tests, and a real FEM benchmark when available.
2. **Calibration identifiability:** calibration-only fitting, full rank, conditioning diagnostics and frozen provenance.
3. **Independent prediction:** held-out A evaluation with residual and uncertainty diagnostics.
4. **Cross-specimen transfer:** frozen A parameters and independently characterized B.
5. **Two-magnet superposition:** isolated and combined fields at identical registered points.
6. **Halbach application:** only after preceding gates, with explicit objective regions, geometry checks, Pareto trade-offs and tolerance robustness.
7. **Experimental validation:** real Hall-probe data and a measurement uncertainty budget.

Failure at an upstream gate blocks scientific claims downstream. Software features may be developed in parallel, but outputs must remain labelled as unvalidated until their evidence gate is passed.

## Evidence vocabulary

- `CODED`
- `UNIT_TESTED`
- `NUMERICALLY_CROSS_CHECKED`
- `SYNTHETICALLY_WORKFLOW_TESTED`
- `HELD_OUT_PREDICTION_EVALUATED`
- `CROSS_SPECIMEN_TRANSFER_EVALUATED`
- `EXPERIMENTALLY_VALIDATED`

A passing CI run establishes software behavior only. Agreement among solvers sharing the same uniform-magnetization assumption does not establish the physical correctness of that assumption. A successful external process does not establish mesh convergence. A hash establishes file identity, not measurement truth.

## Current development rule

Follow `docs/SELF_IMPROVEMENT_LOOP.md` for each development cycle. For every new structure:
1. State the physical or software failure mode it prevents.
2. Implement explicit input and numerical validation.
3. Add deterministic tests, including adversarial and failure cases.
4. Update the roadmap, validation matrix and learning record.
5. Run CI and inspect failures before claiming completion.
6. Keep the main branch and open pull request untouched unless explicitly authorized.
