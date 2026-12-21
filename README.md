# MITHalbach

## Permanent-magnet field modeling, transferability and Halbach design

**Development line:** MAE v0.3+ virtual research infrastructure  
**Evidence status:** software prototype with synthetic verification. No physical validation is claimed.

MITHalbach investigates whether low-parameter, physically interpretable magnetic-field models can be calibrated on magnet A, predict held-out A observations, and transfer to magnet B without refitting. Multi-magnet and variable-angle Halbach design are downstream applications.

## Virtual laboratory layers

1. **Field models**
   - Point-dipole: analytical far-field baseline.
   - Rectangular prism, closed form: exterior geometry-tensor solution.
   - Rectangular prism, surface quadrature: six-face magnetic surface-charge integration.
   - Rectangular prism, volume integral: independent numerical formulation integrating dipole kernels over the magnet volume.

2. **Calibration and inference**
   - Weighted/unweighted dipole and prism calibration.
   - Rank, singular-value and condition-number diagnostics.
   - Frozen A validation and strict/shared no-refit transfer to B.
   - Conditional parameter covariance when justified component standard uncertainties are supplied.

3. **Diagnostics and comparison**
   - Per-measurement vector residuals, standardized residuals and dependency-free SVG residual maps.
   - Explicit distance-bin diagnostics.
   - Paired dipole/prism comparison on identical held-out rows.
   - Conditional Gaussian AIC/AICc/BIC when uncertainty assumptions are satisfied.

4. **Uncertainty and provenance**
   - First-order and seeded Monte Carlo propagation for fitted parameters and probe positions.
   - Full joint correlated covariance schema across material, geometry, orientation and probe-registration state variables, with cross-point output covariance.
   - Strict/shared transfer covariance mapping.
   - Raw/result SHA-256 manifests and reproducibility reports.

5. **Multi-magnet and Halbach**
   - Vector superposition across non-overlapping oriented prisms.
   - Per-magnet field contributions and solver selection.
   - Variable-angle radial/tangential ring geometry and multi-ring construction.
   - Cylindrical target/leakage quadrature, focus ratio, magnitude homogeneity and direction deviation.
   - Seeded coordinate/multi-start and differential-evolution angle optimization, Pareto filtering, correlated Monte Carlo tolerance studies.
   - Hard preflight gates for ring/magnet geometry, target/leakage region separation, conservative continuous cylindrical-region clearance and sampled solver-domain clearance.
   - Matched-resolution baseline-versus-optimized per-metric comparison and optional multi-resolution finalist verification.

## Self-improvement and failure learning

The development cycle is evidence-driven rather than commit-driven. Follow [docs/SELF_IMPROVEMENT_LOOP.md](docs/SELF_IMPROVEMENT_LOOP.md): establish a baseline, classify and reproduce failures, test competing explanations, fix the root cause, add regression/adversarial tests, independently verify, and update the evidence state. Record investigations with [docs/LEARNING_LOG_TEMPLATE.md](docs/LEARNING_LOG_TEMPLATE.md).

The loop must never tune against final test data, silently weaken tolerances, treat missing uncertainty as zero, or promote synthetic evidence to experimental validation. It is a documented protocol, not a claim that an autonomous agent runs continuously between sessions.

## Installation

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for Windows PowerShell, Windows Command Prompt, macOS and Linux instructions.

Quick start:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -v
```

## Local browser platform

A loopback-only browser interface is available for bounded example Halbach preflight and analytic evaluation. It does not expose arbitrary paths, shell commands, uploads or remote access. See [docs/LOCAL_PLATFORM.md](docs/LOCAL_PLATFORM.md) for its security model and launch instructions. Start it with `mithalbach serve-local` and open `http://127.0.0.1:8765`.

## Core CLI

```powershell
mithalbach fit --data data/raw/measurements.csv --magnet-config config/magnets.json --magnet-id A --model uniform_prism_exterior --out results/A-prism.json

mithalbach evaluate --data data/raw/measurements.csv --params results/A-prism.json --magnet-id A --split validation --out results/A-validation.json

mithalbach transfer --data data/raw/measurements.csv --params results/A-prism.json --magnet-config config/magnets.json --target-magnet-id B --mode shared --split test --out results/B-transfer.json

mithalbach compare --data data/raw/measurements.csv --params-a results/A-dipole.json --params-b results/A-prism.json --magnet-id A --split validation --out results/model-comparison.json

mithalbach report --results results/A-validation.json results/B-transfer.json --out results/report.md --manifest-out results/run-manifest.json --revision YOUR_GIT_COMMIT
```

Multi-magnet and Halbach geometry/optimization are available through both CLI workflows and the Python API. Example commands:
- [Multi-magnet engine](docs/MULTI_MAGNET_ENGINE.md)
- [Halbach geometry](docs/HALBACH_GEOMETRY.md)
- [Optimization and robustness](docs/OPTIMIZATION_ROBUSTNESS.md)
- [Residual analysis](docs/RESIDUAL_ANALYSIS.md)
- [Three-formulation prism solver cross-check](docs/SOLVER_CROSSCHECK.md)
- [FEM mesh-refinement and analytic benchmark gate](docs/FEM_MESH_VALIDATION.md)
- [Uncertainty engine](docs/UNCERTAINTY_ENGINE.md)
- [Model comparison](docs/MODEL_COMPARISON.md)
- [Reproducibility reporting](docs/REPRODUCIBILITY_REPORTING.md)
- [Virtual laboratory architecture and dependency gates](docs/VIRTUAL_LAB_ARCHITECTURE.md)
- [Master system audit and prioritized implementation gates](docs/MASTER_SYSTEM_AUDIT.md)
- [Versioned spatial field API contract](docs/SPATIAL_FIELD_API_V1.md)
- [Claim-to-evidence ledger](docs/EVIDENCE_LEDGER.md)
- [Model-selection pre-registration template](docs/MODEL_SELECTION_PREREGISTRATION_TEMPLATE.md)
- [Validation matrix and evidence boundaries](docs/VALIDATION_MATRIX.md)

### Multi-magnet and Halbach CLI

Run `mithalbach halbach-validate` first to check the design geometry and sampled evaluation-domain constraints before launching evaluation or optimization.

~~~powershell
mithalbach array-field --config config/arrays.example.json --points-csv data/templates/points_template.csv --solver analytic --out results/array-field.json

mithalbach halbach-evaluate --config config/halbach.example.json --regions config/regions.example.json --solver analytic --n-r 4 --n-phi 16 --n-z 4 --gradient-step-m 0.0001 --out results/halbach-metrics.json

mithalbach halbach-optimize --config config/halbach.example.json --regions config/regions.example.json --solver analytic --out results/halbach-optimization.json
~~~

## Laptop-aware execution

The surface-quadrature solver batches observation points to limit temporary memory. The default memory budget is a heuristic, not an operating-system hard cap. Batching does not reduce quadrature order or scientific resolution.

A workload estimate can be generated from Python:

```python
from mithalbach.resources import host_profile, plan_workload

print(host_profile(total_ram_gib=8, cpu_cores=8))
plan = plan_workload(
    "surface_quadrature",
    point_count=2048,
    magnet_count=16,
    order=16,
    memory_budget_mb=128,
    monte_carlo_samples=100,
    optimizer_population=12,
    optimizer_generations=20,
)
print(plan)
```

The estimator is advisory. It never silently reduces point counts, mesh resolution, quadrature order, Monte Carlo samples or optimizer coverage. Surface quadrature uses internal memory-bounded batching; volume integration evaluates one observation point at a time; the analytic prism solver currently vectorizes its full point set, so the planner explicitly recommends external chunking for very large point sets.

CLI equivalent: `mithalbach resource-plan --solver surface_quadrature --points 2048 --magnets 16 --order 16 --memory-budget-mb 128 --mc-samples 100 --optimizer-population 12 --optimizer-generations 20 --total-ram-gib 8 --logical-cpus 8 --out results/resource-plan.json`.

## FEM mesh-refinement gate

After collecting parsed GetDP point samples at four strictly refined mesh levels, place the levels, analytic reference vectors, the exact analytic sample coordinates (`analytic_points_m`), `relative_permeability: 1.0` and preregistered thresholds in a JSON input file. The evaluator rejects coordinate mismatches and non-unit relative permeability because the current analytic cuboid reference assumes uniform magnetization. Run:

~~~powershell
mithalbach fem-validate --input results/fem-mesh-levels.json --out results/fem-benchmark-check.json
~~~

This command evaluates mesh convergence and finest-mesh agreement with the analytic cuboid model. It does not execute FEM.

## 3D FEM workflow (optional external tools)

Install Gmsh and GetDP from their official sites and place the official GetDP file `Lib_Magnetostatics_a_phi.pro` in the case directory. The generated model uses a linear recoil-line source, constant relative permeability, an axis-aligned cuboid and a finite air box. Supply material values explicitly.

Example only, with nominal/unverified Br=1.45 T along x and idealized mu_r=1:

    mithalbach fem-case --case-dir cases/cubeA --dimensions-m 0.01 0.01 0.01 --center-m 0 0 0 --remanence-T 1.45 0 0 --mu-r 1.0 --out cases/cubeA/model.json

Populate data/templates/fem_points_template.csv with requested coordinates, then run:

    mithalbach fem-sample-deck --case-dir cases/cubeA --source-model-file cuboid.pro --points-csv data/templates/fem_points_template.csv --out cases/cubeA/sampling.json
    mithalbach fem-run --case-dir cases/cubeA --sampling-manifest cases/cubeA/sampling.json --out results/fem-cubeA.json

Run one solve per mesh resolution. Combine parsed fields from at least three mesh levels with analytic cuboid values and preregistered thresholds in a JSON input, then run mithalbach fem-validate --input mesh-levels.json --out fem-validation.json. Mocked solver tests do not establish that the generated model is accepted by Gmsh/GetDP.

## 3D FEM status

An axis-aligned cuboid Gmsh/GetDP model-deck generator, external process runner, exact-point sampling-deck generator and SimpleTable B-vector parser are implemented. Actual Gmsh 4.14.0 / GetDP 3.5.0 execution and a four-level P2 refinement study have passed for one idealized single cuboid, including analytic-prism comparison and air-domain sensitivity. This is numerical evidence for the stated linear, uniform-remanence model only; rotated cuboids, other material parameters, multi-magnet FEM and real-magnet comparison remain open. See [docs/FEM_BACKEND_PLAN.md](docs/FEM_BACKEND_PLAN.md). The analytic, surface and volume solvers are separate non-FEM formulations.

## Scientific limitations

- All prism solvers assume uniform magnetization. The three-formulation cross-check and executed independent volume-integral study test numerical agreement, not independent physical validation or measured-magnet accuracy.
- No third-party FEM cross-check or real A/B measurement validation is included yet.
- The generic joint uncertainty engine supports full correlated covariance, seeded Monte Carlo and cross-point output covariance; frozen same-specimen held-out evaluation can consume a bound joint-covariance specification. Optional fixed-geometry GLS accepts full B-field covariance, and a latent-position errors-in-variables fit accepts full joint XYZ/B covariance for dipole and prism models. These workflows are tested with synthetic source values; real covariance, geometry uncertainty, transfer uncertainty and experimental validation remain open.
- The optimizer is a local coordinate search, not a global-optimum solver.
- Tolerance distributions are assumed until independently measured manufacturing/assembly distributions are available.
- Mutual demagnetization, nonlinear material response, temperature dependence, chamfers and sensor averaging are not automatically modeled.
- Synthetic tests establish software behavior only. They are not experimental evidence.

Never describe a simulated result as an experimental measurement. Preserve calibration, validation and test splits; do not tune parameters on test data.


## Final research completion and cumulative knowledge

The final evidence gates and the required proof package are defined in [docs/FINAL_RESEARCH_ACCEPTANCE.md](docs/FINAL_RESEARCH_ACCEPTANCE.md). The agent's operating limits and protected-branch rules are in [docs/AGENT_EXECUTION_CONTRACT.md](docs/AGENT_EXECUTION_CONTRACT.md). The cumulative documentation and learning entry point is [docs/KNOWLEDGE_BASE_INDEX.md](docs/KNOWLEDGE_BASE_INDEX.md).

All research plans, project state, acceptance criteria, learning records and session handoffs are maintained as Markdown documents. The agent must preserve user corrections and verified lessons in the repository, not claim that its underlying model weights change or that it continues running between sessions.

## Experimental protocol and final evidence traceability

Use [docs/EXPERIMENTAL_MEASUREMENT_PROTOCOL.md](docs/EXPERIMENTAL_MEASUREMENT_PROTOCOL.md) for specimen characterization, sensor setup, coordinate registration, background controls, repeated measurements, uncertainty budgets, A/B split discipline, multi-magnet measurements and physical Halbach validation. Use [docs/CLAIM_EVIDENCE_LEDGER_TEMPLATE.md](docs/CLAIM_EVIDENCE_LEDGER_TEMPLATE.md) to link each scientific claim to exact data hashes, code revisions, tests, solver outputs and experiment records.


## Virtual-lab completion audit

The latest static completion audit and its evidence boundaries are recorded in [VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md](docs/VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md). Optimization behavior and limitations are documented in [OPTIMIZATION_ROBUSTNESS.md](docs/OPTIMIZATION_ROBUSTNESS.md).


## Integrated wind-energy research track (2026-12-18)

The project now maintains a separate planned system-level research track: a horizontal-axis wind turbine, a coaxial magnetic gear (CMG), a PMSG, power electronics and autonomous MPPT. This track supersedes the earlier sea-current concept as the current reference energy-source scenario. It does **not** imply that the wind turbine, integrated CMG drivetrain, generator, MPPT, active magnetic excitation or annual-energy model has been implemented or validated.

The existing finite-magnet virtual-laboratory scope and its evidence boundaries remain in force. The documented single axis-aligned cuboid Gmsh/GetDP study is a numerical checkpoint for its declared idealized material model, not real-magnet or gear-level experimental validation. See:
- [Integrated Turkish research roadmap](docs/MITHALBACH_INTEGRATED_RESEARCH_ROADMAP_TR.md)
- [Turkish formula registry](docs/MITHALBACH_FORMULA_REGISTRY_TR.md)
- [Current project state](docs/PROJECT_STATE.md)
- [Existing CMG verification protocol](docs/CMG_PHASE0_2_UNIFIED_VERIFICATION_PROTOCOL.md)
