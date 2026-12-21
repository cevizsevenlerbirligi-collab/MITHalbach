# Virtual Laboratory Validation Matrix

This matrix distinguishes software checks from scientific evidence. The authoritative completion gates are in FINAL_RESEARCH_ACCEPTANCE.md.

| Layer | Primary tests | What is checked | What is not established |
|---|---|---|---|
| Dipole model | test_engine.py | Axis formula, field behavior, moment recovery | Validity in near field of finite magnets |
| Analytic prism | test_prism_analytic.py, test_prism_stress.py | Closed-form properties, rotation, exterior/surface handling, edge/corner rejection, far-field convergence and exterior finite-difference divergence/curl | Uniform magnetization of real specimens; no interior constitutive H/M solution |
| Unified simulation result | test_simulation_engine.py | Component/magnitude contract delegated to the existing multi-magnet analytic engine; unit/frame and invalid-solver guards | Experimental accuracy or an independent interior-magnet model |
| Coupled fixed-magnetization interaction | test_multimagnet.py; test_local_platform.py | 240 directed canonical pair records, direct source-field equality, individual external-field decomposition and unsupported torque/energy/material-response flags | Mutual demagnetization, nonlinear permeability, torque, energy or physical interaction validation |
| Target-field inverse design | test_inverse_design.py; test_local_platform.py | Vector residual objective, 16-angle mapping, deterministic seed reproducibility, bounded async job and zero-target relative-error guard | Experimental calibration, no-refit transfer, global optimality, real target accuracy or uncertainty |
| Surface quadrature | test_prism.py | Quadrature behavior and numerical convergence | Independent physical validation |
| Volume integral | test_prism_volume.py | Separate integral representation, analytic comparison, far-field limit | Third-party FEM agreement |
| Three-formulation solver cross-check | test_solver_crosscheck.py | Per-point and maximum relative vector errors for surface/volume quadrature against closed form | Uniform-magnetization physical assumption or real-magnet accuracy |
| Dataset schema and evaluation integrity | test_data.py, test_engine.py | Unique CSV headers, non-empty schema, calibration specimen identity, disjoint fit/held-out measurement IDs and explicit no-refit transfer boundary | Accuracy/authenticity of supplied measurements or independent B characterization |
| Calibration/provenance | test_engine.py, test_provenance.py | Calibration-only fitting, rank/conditioning, hashes and metadata | Accuracy/authenticity of unmeasured inputs |
| Correlated GLS calibration | test_engine.py, test_prism_fit.py, test_cli.py | Cholesky-whitened dipole/prism fits, independently checked parameter covariance, exact data/row binding, CSV marginal agreement and positive-definite covariance requirement | Correctness/authenticity of supplied covariance; uncertain positions/geometry, transfer, or real measurement validity |
| Latent-position EIV calibration | test_errors_in_variables.py, test_engine.py, test_cli.py | Full joint XYZ/B covariance, analytic linear-manifold parameter covariance, independent Mahalanobis objective, correlation sensitivity, rank/convergence failures, and dipole/prism workflow binding | Geometry/orientation/registration/sensor-frame uncertainty; covariance authenticity; physical or experimental validity |
| Residual diagnostics | test_residuals.py, test_residual_plot.py, test_engine.py | Per-row residuals, standardized values, distance bins, 3D spatial cells and coordinate-preserving SVG maps | Unique physical cause of residuals |
| Linearized uncertainty | test_uncertainty.py | Jacobian covariance propagation, PSD/shape checks | Correctness of supplied uncertainty budget |
| Monte Carlo uncertainty | test_uncertainty.py, test_engine.py | Seed reproducibility, correlated point covariance API, invalid-sample accounting | Correctness of assumed input distributions |
| Joint held-out evaluation | test_engine.py, test_joint_uncertainty.py, test_cli.py | Exact frozen-parameter and held-out-row binding; fitted/position marginal checks; cross-source covariance propagation; deterministic Monte Carlo; spec hash and resource bounds | Correlated calibration fitting, transfer covariance, measurement authenticity, or physical validation |
| Model comparison | test_model_comparison.py, test_engine.py | Same held-out rows, descriptive metrics, conditional AIC/AICc/BIC | Universal superiority or physical truth |
| Multi-magnet | test_multimagnet.py | Vector sum, per-magnet contributions, OBB overlap and solver choices | Mutual demagnetization or measured combined-field agreement |
| Halbach geometry/metrics | test_halbach.py, test_virtual_workflows.py, test_gradient_plot.py, test_design_constraints.py | Ring convention, multi-ring geometry, region quadrature, pointwise gradients, SVG maps, overlap and conservative continuous clearance gates | Optimality or physical performance of a real array |
| Optimization/robustness | test_optimization.py, test_virtual_workflows.py | Nominal coordinate/DE search, lower-tail robust search, paired seeded Monte Carlo, covariance support, matched baseline comparison and multi-resolution stability | Global optimum or measured tolerance distributions |
| CLI/reporting | test_cli.py, test_reporting.py, test_virtual_workflows.py | Argument parsing, synthetic workflows, hashes and reports | Reproducibility of external instruments or laboratory procedures |
| Resource planning and batching | test_resources.py | Heuristic workload estimates, surface-batch invariance and input guards | Actual peak RAM, wall-clock speed or laptop thermal behavior |
| External FEM orchestration and sampling | test_fem_backend.py | Mock-process ordering, timeout/error handling, path safety, mesh-size guard, deck generation, strict SimpleTable parsing and artifact hashes | A real GetDP solve or physical validation |
| FEM mesh-refinement evaluator | test_fem_validation.py | Three-level ordering, coordinate registration, per-point mesh-change gate, analytic benchmark gate and invalid-input rejection | Actual external solver execution or real-magnet accuracy |
| Local browser API | test_local_platform.py | Loopback-only bind, Host/Origin checks, strict JSON parsing, body limits/length, allow-listed jobs, bounded queue/history/artifact retention, atomic result writes, response headers and error-path disclosure | Authentication against local processes, LAN/public safety, process isolation, cancellation/restart recovery or penetration-test assurance |
| Target-machine benchmark harness | benchmark_target_machine.py; benchmark-harness-smoke.yml | Isolated pilot workloads, process-tree RSS sampling, branch/commit and worktree state, exclusive evidence creation; Ubuntu and Windows hosted-runner smoke | Actual target laptop performance, thermal/power telemetry or FEM performance when toolchain is missing |
| Target Windows laptop and local platform | `docs/evidence/target-machine-benchmark-2026-11-29.json`; full `unittest` suite; loopback API smoke | Six pilot workloads completed on the attached Windows machine; 254 tests passed on commit `3d0f491`; health and bounded analytic Halbach job completed with result identity | No hardware-specific thresholds, thermal/power measurement or FEM result; Gmsh/GetDP were unavailable; no physical validation |
| Dependency and static security audit | local-platform-security-audit.yml | pip-audit on declared dependency sets, Bandit scan of src/scripts, compile check and complete unittest suite | Zero-day vulnerability absence, full secret scanning, fuzzing, DAST or OS hardening |
| Learning and repository governance | Markdown review and Git history | Presence of acceptance contract, agent rules, learning protocol and knowledge index | Autonomous continuous operation or proof of scientific completion |

The FEM runner removes prior mesh/output/manifest artifacts before each execution so stale files cannot satisfy a fresh run's output checks.

## CI interpretation

The CI test count is a count of automated software tests on a particular commit. Tests include deterministic synthetic cases. They are not independent experiments, and a passing test count is not a proxy for physical validity. Always report the exact commit and actual workflow run.

## Required future evidence

1. Independent sensor and fixture uncertainty budget.
2. Independently measured magnet A and magnet B data.
3. Preregistered thresholds tied to measurement uncertainty.
4. Third-party/FEM reference comparison for selected geometries.
5. Measured isolated/combined multi-magnet comparison.
6. Independent validation of optimized Halbach geometry.
7. Actual Gmsh/GetDP mesh convergence and domain sensitivity (passed for the documented idealized axis-aligned cuboid; see PROJECT_STATE and FEM learning record).
8. Clean-install, end-to-end reproduction by an independent operator.
9. Claim-to-evidence ledger linking every final conclusion to raw data and reproducible outputs.

## Evidence collection documents

- [EXPERIMENTAL_MEASUREMENT_PROTOCOL.md](EXPERIMENTAL_MEASUREMENT_PROTOCOL.md) defines how to collect and preserve A/B, multi-magnet and Halbach measurements with uncertainty and split controls.
- [CLAIM_EVIDENCE_LEDGER_TEMPLATE.md](CLAIM_EVIDENCE_LEDGER_TEMPLATE.md) defines the traceability record for every final scientific claim.
- [FINAL_RESEARCH_ACCEPTANCE.md](FINAL_RESEARCH_ACCEPTANCE.md) defines the mandatory evidence required before declaring the project complete.

These documents are protocols and templates. Their existence does not mean any corresponding physical gate has passed.


## Static completion audit

The static repository audit is recorded in [VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md](VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md). It corrects the optimizer guide and metrics dictionary, and lists the remaining execution and physical-evidence gates. The audit did not execute the Python suite or external FEM tools, so it does not change any test or FEM evidence status.


## Security evidence

The local API and dependency/static scan evidence is recorded in [SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md](SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md). The review records the latest passed Linux/Windows CI hardening baseline and remaining host-level limitations. Loopback-only must not be interpreted as authenticated or safe for remote/shared-machine deployment.


The evaluation workflow now refuses cross-specimen use of a frozen calibration artifact. Use `transfer` for B, which requires B's own geometry/configuration and records `refitting_performed: false`. This prevents a specimen mismatch from being mislabeled as ordinary held-out validation.
