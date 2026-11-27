# Development roadmap

## v0.1 foundation
- [x] Research question, hypotheses, dipole baseline, calibration, frozen evaluation, no-refit transfer and synthetic tests.

## v0.2 measurement integrity + finite-prism model
- [x] Raw-file SHA-256 manifest and minimum metadata validation.
- [x] Uniformly magnetized rectangular-prism surface-charge solver.
- [x] Quadrature-order convergence diagnostic.
- [x] Far-field dipole-limit regression test.
- [ ] Independent cross-check against trusted analytical/reference implementation.
- [ ] Actual sensor/fixture/specimen uncertainty budget.
- [ ] Covariance-aware fitting and prediction uncertainty.

## v0.3 calibration and model comparison
- [ ] Model-selectable calibration workflow.
- [ ] Finite-prism identifiability and covariance.
- [ ] Residual maps and distance-dependent error analysis.
- [ ] Frozen-parameter A validation and B no-refit transfer for finite-prism model.

## v0.4 experimental validation
- [ ] Real A/B specimen metadata and Hall-probe data.
- [ ] Pre-registered thresholds from actual measurement uncertainty.
- [ ] A calibration, independent validation and B no-refit transfer.

## v0.5 multi-magnet physics
- [ ] Two-magnet prediction with validated finite-prism model.
- [ ] Isolated/combined measurements at identical points.
- [ ] Diagnose registration, fixture, background and specimen-state discrepancies.

## v0.6 Halbach application
- [ ] Lock geometry and target/leakage volumes.
- [ ] Multi-magnet vector field engine.
- [ ] Baseline angle pattern and constraints.
- [ ] Target, leakage, homogeneity, direction, gradient and tolerance metrics.
- [ ] Pareto optimization and tolerance analysis.
- [ ] Experimental validation of selected configurations.

## Explicit non-goals
No invented measurements, unsupported novelty claims, Halbach optimization before single-/two-magnet gates, or tuning on test data.
