# Virtual Laboratory Architecture and Dependency Gates

## System objective

Build a virtual research environment in which every downstream result depends on explicitly checked upstream structures. Make it difficult to turn an unverified assumption into a confident-looking conclusion.

The development process is itself a controlled feedback loop. See SELF_IMPROVEMENT_LOOP.md, AGENT_EXECUTION_CONTRACT.md and FINAL_RESEARCH_ACCEPTANCE.md.

## Dependency chain

~~~text
Raw inputs + metadata + SHA-256
              |
              v
Single-magnet field solvers
(dipole / analytic prism / surface quadrature / volume integral)
              |
              +---- optional external Gmsh mesh + GetDP FEM checkpoint
              |
              v
Calibration + identifiability + frozen parameter artifact
              |
              v
Held-out A evaluation and no-refit B transfer
              |
              +-----------------------------+
              |                             |
              v                             v
Residual diagnostics                Uncertainty propagation
              |                             |
              +--------------+--------------+
                             |
                             v
                    Paired model comparison
                             |
                             v
                Multi-magnet vector superposition
                             |
                             v
                 Variable-angle Halbach geometry
                             |
                             v
          Target/leakage metrics + field gradients
                             |
                             v
              Coordinate / multi-start optimization
                             |
                             v
                Monte Carlo tolerance analysis
                             |
                             v
              Report + machine-readable manifest

Cumulative development loop:
baseline -> classify -> reproduce -> competing hypotheses
         -> root-cause fix -> regression/adversarial tests
         -> independent verification -> learning record
         -> updated state -> next highest-priority task
~~~

## Hard dependency gates

### Gate A: single-magnet numerical reliability
Required: solver stress tests, scale covariance, far-field consistency, analytic/surface/volume cross-checks and explicit exterior/surface limitations.

Failure consequence: do not trust calibration, residual diagnostics or array optimization built on the affected solver.

### Gate B: calibration and identifiability
Required: calibration rows only, full-rank design, singular values/condition number, frozen parameter artifact with source hashes and justified covariance assumptions.

Failure consequence: no prediction uncertainty claim and no downstream parameter interpretation.

### Gate C: independent prediction
Required: held-out A validation, no refitting, residual/uncertainty diagnostics and same-point paired model comparisons.

Failure consequence: do not declare a model suitable for application or use it as a validated source for Halbach design.

### Gate D: cross-specimen transfer
Required: frozen A parameters, independently established B geometry/direction/volume, declared strict/shared hypothesis and uncertainty-aware B test.

Failure consequence: no transferability claim.

### Gate E: multi-magnet superposition
Required: trusted single-magnet predictions, non-overlapping geometry, identical coordinate frame/sample locations and explicit fixed-magnetization assumption.

Failure consequence: do not interpret multi-magnet residuals as evidence about physical superposition.

### Gate F: Halbach optimization
Required: explicit geometry/angle convention, fixed target/leakage volumes, continuous conservative clearance bounds, declared objective/Pareto criteria, solver-resolution checks and justified tolerance distributions.

Failure consequence: no unique best-geometry claim. Report trade-offs and assumptions.

### Gate G: independent FEM numerical cross-check
Required: actual Gmsh mesh and GetDP solve, documented constitutive law and boundary conditions, at least three mesh levels, domain-size sensitivity, exact-coordinate B export and compatible analytic benchmark.

Failure consequence: keep FEM unavailable/inconclusive. A mocked process test or process exit alone is not FEM validation.

## Failure propagation rules

- Missing uncertainty never becomes zero uncertainty.
- Invalid geometry is rejected, not silently repaired.
- Overlapping magnets are rejected before field evaluation.
- Test split is not used for fitting, threshold selection or optimizer tuning.
- Failed Monte Carlo samples are counted and reported, not silently discarded.
- Lower RMSE does not establish physical correctness.
- Agreement between solvers does not establish the uniform-magnetization assumption.
- A hash establishes file identity, not measurement truth.
- CI establishes tested software behavior only.
- A mocked FEM process test establishes runner behavior only.
- A development agent must not weaken scientific gates to make a test pass.
- Unresolved causes remain inconclusive; downstream claims stay blocked.

## Evidence vocabulary

Use CODED, UNIT_TESTED, NUMERICALLY_CROSS_CHECKED, SYNTHETICALLY_WORKFLOW_TESTED, FEM_EXECUTED, FEM_CONVERGED, HELD_OUT_PREDICTION_EVALUATED, CROSS_SPECIMEN_TRANSFER_EVALUATED and EXPERIMENTALLY_VALIDATED. Never promote a result without corresponding evidence.

## Learning and audit records

- Follow SELF_IMPROVEMENT_LOOP.md for every cycle.
- Record investigated failures with LEARNING_LOG_TEMPLATE.md.
- Preserve failing input and add regression test before closing a software defect.
- Keep final test/transfer splits sealed from fitting and threshold selection.
- Human approval is required for scientific threshold changes and protected-branch operations.
- The agent must use the knowledge index and verify previous lessons against current code before reuse.
