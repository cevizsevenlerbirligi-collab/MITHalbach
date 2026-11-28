# MITHalbach

## Permanent-magnet field modeling, transferability and Halbach design

**Development line:** MAE v0.3+ virtual research infrastructure  
**Evidence status:** software prototype with synthetic verification. No physical validation is claimed.

MITHalbach investigates whether low-parameter physically interpretable magnetic-field models can be calibrated on magnet A, predict held-out A observations and transfer to magnet B without refitting. Multi-magnet and variable-angle Halbach design are downstream applications.

## Virtual laboratory layers

1. **Field models**
   - Point dipole: analytical far-field baseline.
   - Rectangular prism, closed form: geometry-aware analytical solution.
   - Rectangular prism, surface quadrature: six-face magnetic surface-charge integration.
   - Rectangular prism, volume integral: separate numerical formulation integrating dipole kernels over magnet volume.

2. **Calibration and inference**
   - Weighted/unweighted dipole and prism calibration.
   - Rank, singular-value and condition-number diagnostics.
   - Frozen A validation and strict/shared no-refit transfer to B.
   - Conditional parameter covariance when justified component standard uncertainties are supplied.

3. **Diagnostics and comparison**
   - Per-measurement vector residuals, standardized residuals and residual maps.
   - Distance-bin diagnostics and paired held-out model comparison.
   - Conditional AIC/AICc/BIC when uncertainty assumptions are satisfied.

4. **Uncertainty and provenance**
   - First-order and seeded Monte Carlo propagation of fitted-parameter and optional probe-position covariance.
   - Raw/result SHA-256 manifests and reproducibility reports.

5. **Multi-magnet and Halbach**
   - Vector superposition across non-overlapping oriented prisms.
   - Variable-angle multi-ring geometry and target/leakage metrics.
   - Coordinate/multi-start and differential-evolution heuristic optimization, Pareto filtering and tolerance studies.
   - Conservative geometry preflight and resolution checks.

## Research governance and cumulative learning

The final research completion contract is [docs/FINAL_RESEARCH_ACCEPTANCE.md](docs/FINAL_RESEARCH_ACCEPTANCE.md). Agent permissions and limits are [docs/AGENT_EXECUTION_CONTRACT.md](docs/AGENT_EXECUTION_CONTRACT.md). The cumulative knowledge entry point is [docs/KNOWLEDGE_BASE_INDEX.md](docs/KNOWLEDGE_BASE_INDEX.md).

For every development cycle, follow [docs/SELF_IMPROVEMENT_LOOP.md](docs/SELF_IMPROVEMENT_LOOP.md) and use [docs/LEARNING_LOG_TEMPLATE.md](docs/LEARNING_LOG_TEMPLATE.md) for non-trivial failures. The loop preserves user corrections, test failures, literature findings and verified engineering lessons as Markdown records, tests and provenance.

The agent cannot inspect hidden training examples or private internal experiences of the model-development team, cannot rewrite its model weights during a chat, and cannot operate continuously between sessions. It can use accessible project history and general scientific knowledge, then preserve verified lessons in the repository. Do not claim background progress that did not occur.

## Installation

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for platform-specific setup.

Quick start:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tests -v
~~~

## Core workflows

See the detailed command examples in the installation guide and the specific technical documents:
- [Multi-magnet engine](docs/MULTI_MAGNET_ENGINE.md)
- [Halbach geometry](docs/HALBACH_GEOMETRY.md)
- [Optimization and robustness](docs/OPTIMIZATION_ROBUSTNESS.md)
- [Three-formulation solver cross-check](docs/SOLVER_CROSSCHECK.md)
- [FEM backend plan](docs/FEM_BACKEND_PLAN.md)
- [Uncertainty engine](docs/UNCERTAINTY_ENGINE.md)
- [Reproducibility reporting](docs/REPRODUCIBILITY_REPORTING.md)
- [Validation matrix](docs/VALIDATION_MATRIX.md)
- [Virtual laboratory architecture](docs/VIRTUAL_LAB_ARCHITECTURE.md)

## Scientific limitations

- All prism solvers assume uniform magnetization. Their numerical agreement is not independent physical validation.
- No actual Gmsh/GetDP solve or real A/B measurement validation is claimed yet.
- Correlated geometry/sensor covariance and complete Monte Carlo prediction propagation remain future work.
- The optimizer is heuristic, not a global-optimum solver.
- Tolerance distributions are assumptions until independently measured.
- Mutual demagnetization, nonlinear material response, temperature dependence, chamfers and sensor averaging are not automatically modeled.
- Synthetic tests establish software behavior only, not experimental evidence.

Never describe a simulated result as an experimental measurement. Preserve calibration, validation and test splits; do not tune parameters on test data.
