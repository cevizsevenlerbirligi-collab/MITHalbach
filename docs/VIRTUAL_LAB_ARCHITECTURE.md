# Virtual Laboratory Architecture and Dependency Gates

## System objective

Build a virtual research environment in which every downstream result depends on explicitly checked upstream structures. The system must make it difficult to turn an unverified assumption into a confident-looking conclusion.

The development process itself is also a controlled feedback loop: inspect evidence, reproduce failures, identify causes, repair, add regression tests, independently verify, and update the project state. See [SELF_IMPROVEMENT_LOOP.md](SELF_IMPROVEMENT_LOOP.md).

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
(distance + 3D spatial bins)         (parameter + probe position)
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

Development feedback loop:
baseline -> failure classification -> competing hypotheses
         -> minimal reproducer -> root-cause correction
         -> regression/adversarial tests -> independent check
         -> learning record -> updated evidence and next task
~~~

## Hard dependency gates

### Gate A: single-magnet numerical reliability
Required:
- solver stress tests;
- scale covariance and far-field consistency;
- analytic/surface/volume cross-checks;
- explicit exterior/surface limitations.

Failure consequence: do not trust calibration, residual diagnostics or any array optimization built on the affected solver. FEM process completion alone is not a passed numerical or physical gate.

### Gate B: calibration and identifiability
Required:
- calibration rows only;
- full-rank parameter design;
- singular values and condition number;
- frozen parameter artifact with source hashes;
- covariance only when justified input uncertainties exist.

Failure consequence: no prediction uncertainty claim and no downstream parameter interpretation.

### Gate C: independent prediction
Required:
- held-out A validation;
- no refitting;
- residual and uncertainty diagnostics;
- same-point paired model comparisons.

Failure consequence: do not declare a model suitable for the application or use it as a validated source for Halbach design.

### Gate D: cross-specimen transfer
Required:
- frozen A parameters;
- independently established B geometry/direction/volume;
- declared strict/shared hypothesis;
- uncertainty-aware B test evaluation.

Failure consequence: no claim of transferability.

### Gate E: multi-magnet superposition
Required:
- trusted single-magnet field predictions;
- non-overlapping geometry;
- identical coordinate frame and sample locations;
- explicit fixed-magnetization assumption.

Failure consequence: do not interpret multi-magnet residuals as evidence about physical superposition.

### Gate F: Halbach optimization
Required:
- explicit geometry and magnetization-angle convention;
- fixed target/leakage volumes;
- continuous conservative region-to-magnet clearance bounds and sampled evaluation-point clearance;
- declared objective weights or Pareto criteria;
- solver and quadrature resolution checks;
- seeded tolerance distributions.

Failure consequence: no unique "best" geometry claim. Report trade-offs and assumptions.

### Gate G: independent FEM numerical cross-check
Required:
- actual 3D Gmsh mesh and GetDP solve;
- documented permanent-magnet constitutive law and boundary conditions;
- at least three mesh levels and domain-size sensitivity;
- B-vector export at the exact analytic comparison coordinates;
- FEM-versus-analytic cuboid benchmark within a predeclared numerical tolerance.

Failure consequence: keep FEM marked unavailable/inconclusive; do not substitute another solver or label a process-only run as FEM validation.

## Failure propagation rules

- Missing uncertainty never becomes zero uncertainty.
- Invalid geometry is rejected, not silently repaired.
- Overlapping magnets are rejected before field evaluation.
- Test split is not used for fitting, threshold selection or optimizer tuning.
- A failed Monte Carlo sample is counted and reported, not silently discarded.
- A lower RMSE does not establish physical correctness.
- Agreement between numerical solvers does not establish the uniform-magnetization assumption.
- A hash establishes file identity, not measurement truth.
- A successful CI run establishes tested software behavior only.
- A mocked Gmsh/GetDP process test establishes runner behavior only, not that either external solver produced a physical solution.
- A development agent must not weaken scientific gates to make a test pass.
- Unresolved causes remain explicitly inconclusive; downstream claims stay blocked.

## Evidence vocabulary

Use one of these labels in reports:
- CODED
- UNIT_TESTED
- NUMERICALLY_CROSS_CHECKED
- SYNTHETICALLY_WORKFLOW_TESTED
- HELD_OUT_PREDICTION_EVALUATED
- CROSS_SPECIMEN_TRANSFER_EVALUATED
- EXPERIMENTALLY_VALIDATED

Do not promote a result to a stronger label without the corresponding evidence.

## Learning and audit records

- Follow [SELF_IMPROVEMENT_LOOP.md](SELF_IMPROVEMENT_LOOP.md) for every development cycle.
- Record investigated failures with [LEARNING_LOG_TEMPLATE.md](LEARNING_LOG_TEMPLATE.md).
- Preserve the failing input and add a regression test before closing a software defect.
- Keep test data and final transfer/test splits sealed from fitting and threshold selection.
- Human approval is required for scientific threshold changes and protected-branch operations.
