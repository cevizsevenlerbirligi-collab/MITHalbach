# Development roadmap

## Current release: v0.1 foundation
- [x] Research question, hypotheses and staged validation logic documented.
- [x] Dipole baseline implementation.
- [x] Weighted/unweighted linear calibration of dipole moment vector.
- [x] Held-out evaluation and uncertainty diagnostics.
- [x] Strict and shared-input no-refit transfer.
- [x] Synthetic unit tests.
- [ ] Run tests in the user's local Python environment / CI and record result.

## v0.2: measurement integrity
- [ ] Measurement metadata schema: instrument, calibration, repeat group, temperature, background, fixture, coordinate transform.
- [ ] Raw-to-processed transformation manifest and immutable raw-data checksums.
- [ ] Repeated-reading aggregation with propagated standard uncertainty.
- [ ] Full covariance support and uncertainty budget.

## v0.3: finite-size physics
- [ ] Implement uniformly magnetized rectangular-prism field solution or a documented equivalent.
- [ ] Cross-check against an independent implementation/reference.
- [ ] Numerical convergence tests if numerical integration is used.
- [ ] Compare dipole and finite-size models on identical calibration/validation splits.
- [ ] Residual maps and distance-dependent error analysis.

## v0.4: experimental validation
- [ ] Populate A/B magnet metadata from real measurements.
- [ ] Import actual Hall-probe measurements.
- [ ] Pre-register acceptance thresholds from actual sensor/fixture uncertainty.
- [ ] Complete A calibration and independent validation.
- [ ] Freeze model parameters and perform B transfer.
- [ ] Record limitations and failed/ambiguous outcomes.

## v0.5: multi-magnet physics
- [ ] Predict two-magnet field by vector superposition.
- [ ] Compare measured magnet 1, magnet 2 and combined measurements.
- [ ] Analyze interaction/fixture/registration discrepancies.
- [ ] Only pass this gate with evidence.

## v0.6: Halbach application
- [ ] Define final mechanical geometry and target/leakage volumes.
- [ ] Implement multi-magnet vector field engine using validated single-magnet model.
- [ ] Establish baseline angle pattern and constraints.
- [ ] Add target field, leakage, homogeneity, vector-direction and tolerance metrics.
- [ ] Compare grid search / suitable optimizer; report Pareto set.
- [ ] Run uncertainty and assembly-tolerance analysis.
- [ ] Experimentally validate selected configurations.

## Explicit non-goals for v0.1
No premature dashboard, no fabricated sample "experimental" results, no unsupported world-first claim, no Halbach optimization before single-magnet validation, and no parameter tuning on test data.
