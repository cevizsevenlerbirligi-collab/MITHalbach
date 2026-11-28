# Virtual Laboratory Validation Matrix

This matrix distinguishes software checks from scientific evidence.

| Layer | Primary tests | What is checked | What is not established |
|---|---|---|---|
| Dipole model | test_engine.py | Axis formula, field behavior, moment recovery | Validity in the near field of finite magnets |
| Analytic prism | test_prism_analytic.py | Closed-form properties, rotation, exterior/surface handling | Uniform magnetization of real specimens |
| Surface quadrature | test_prism.py | Quadrature behavior and numerical convergence | Independent physical validation |
| Volume integral | test_prism_volume.py | Separate integral representation, analytic comparison, far-field limit | Third-party FEM agreement |
| Three-formulation solver cross-check | test_solver_crosscheck.py | Per-point and maximum relative vector errors for surface/volume quadrature against closed form, separate final-order gates | Uniform-magnetization physical assumption or real-magnet accuracy |
| Calibration/provenance | test_engine.py, test_provenance.py | Calibration-only fitting, rank/conditioning, hashes and metadata | Accuracy/authenticity of unmeasured inputs |
| Residual diagnostics | test_residuals.py, test_residual_plot.py, test_engine.py | Per-row residuals, standardized values, distance bins, 3D spatial cells and coordinate-preserving SVG maps | Whether residuals are caused by a particular physical mechanism |
| Linearized uncertainty | test_uncertainty.py | Jacobian covariance propagation, PSD/shape checks | Correctness of supplied uncertainty budget |
| Monte Carlo uncertainty | test_uncertainty.py, test_engine.py | Seed reproducibility, correlated point covariance API, invalid-sample accounting | Correctness of assumed input distributions |
| Model comparison | test_model_comparison.py, test_engine.py | Same held-out rows, descriptive metrics, conditional AIC/AICc/BIC | Universal superiority or physical truth |
| Multi-magnet | test_multimagnet.py | Vector sum, per-magnet contributions, OBB overlap and solver choices | Mutual demagnetization or measured combined-field agreement |
| Halbach geometry/metrics | test_halbach.py, test_virtual_workflows.py, test_gradient_plot.py, test_design_constraints.py | Ring convention, multi-ring geometry, region quadrature, pointwise gradients, SVG maps, oriented-box overlap checks and conservative continuous cylindrical-region clearance gates | Optimality or physical performance of a real array |
| Optimization/robustness | test_optimization.py, test_virtual_workflows.py | Nominal coordinate and differential-evolution search, lower-tail robust search, paired seeded Monte Carlo, full cross-magnet/cross-variable covariance, matched baseline comparison and multi-resolution stability checks | Global optimum or measured tolerance distributions |
| CLI/reporting | test_cli.py, test_reporting.py, test_virtual_workflows.py | Argument parsing, end-to-end workflows, hashes and reports | Reproducibility of external instruments or laboratory procedures |
| Resource planning and batching | test_resources.py | Heuristic workload estimates, surface-batch invariance, solver-specific batching policy and input guards | Actual peak RAM, wall-clock speed or laptop thermal behavior |
| External FEM orchestration and sampling | test_fem_backend.py | Mock-process ordering, timeout/error handling, path safety, mesh-size guard, axis-aligned cuboid deck generation, exact-point deck generation, strict SimpleTable parsing and artifact hashes | A real GetDP solve or physical validation |
| FEM mesh-refinement evaluator | test_fem_validation.py | Three-level ordering, exact coordinate registration, per-point mesh-change gate, analytic cuboid agreement gate, near-zero-safe relative metrics and invalid-input rejection | Actual external solver execution or real-magnet accuracy |

The runner removes prior mesh/output/manifest artifacts before each execution, so stale files cannot satisfy a fresh run's output checks.

## CI interpretation

The current CI count is a count of automated software tests on the development branch. Tests include deterministic synthetic cases. They are not independent experiments, and a passing test count must never be used as a proxy for physical validity.

## Required future evidence

1. Independent sensor and fixture uncertainty budget.
2. Independently measured magnet A and magnet B data.
3. Pre-registered thresholds tied to measurement uncertainty.
4. Third-party/FEM reference comparison for selected geometries.
5. Measured isolated/combined multi-magnet comparison.
6. Independent validation of optimized Halbach geometry.
