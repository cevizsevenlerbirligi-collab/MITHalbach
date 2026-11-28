# MITHalbach

## Permanent-magnet field modeling, transferability and Halbach design

**Development line:** MAE v0.3+ virtual research infrastructure  
**Evidence status:** software prototype with synthetic verification. No physical validation is claimed.

MITHalbach investigates whether low-parameter, physically interpretable magnetic-field models can be calibrated on magnet A, predict held-out A observations, and transfer to magnet B without refitting. Multi-magnet and variable-angle Halbach design are downstream applications.

## Virtual laboratory layers

1. **Field models**
   - Point dipole: analytical far-field baseline.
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
   - First-order and seeded Monte Carlo propagation of fitted-parameter and optional probe-position covariance.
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
- [Model-selection pre-registration template](docs/MODEL_SELECTION_PREREGISTRATION_TEMPLATE.md)
- [Validation matrix and evidence boundaries](docs/VALIDATION_MATRIX.md)

## Scientific limitations

- All prism solvers assume uniform magnetization. The three-formulation cross-check tests numerical agreement, not independent physical validation or measured-magnet accuracy.
- No third-party FEM cross-check or real A/B measurement validation is included yet.
- Prediction covariance is currently first-order and conditional on supplied assumptions; correlated geometry/sensor covariance and full Monte Carlo prediction propagation remain future work.
- The optimizer is a local coordinate search, not a global-optimum solver.
- Tolerance distributions are assumed until independently measured manufacturing/assembly distributions are available.
- Mutual demagnetization, nonlinear material response, temperature dependence, chamfers and sensor averaging are not automatically modeled.
- Synthetic tests establish software behavior only. They are not experimental evidence.

Never describe a simulated result as an experimental measurement. Preserve calibration, validation and test splits; do not tune parameters on test data.
