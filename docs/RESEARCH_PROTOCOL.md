# Research protocol and decision rules

## Primary question
Can a low-parameter physical model calibrated on a real reference magnet A predict held-out positions of A and transfer to a second magnet B, without refitting, with error compatible with independently characterized measurement uncertainty? Can validated single-magnet predictions then be combined to predict multi-magnet fields?

## Primary hypothesis (H1)
A physically interpretable field model calibrated only on A's calibration subset will predict A's untouched validation subset and B's untouched test subset without parameter refitting, within a pre-registered uncertainty-aware criterion.

## Null hypothesis (H0)
The frozen model fails the pre-registered criterion on one or more independent evaluation stages.

## Conditional application hypothesis (H2)
After H1 and the two-magnet gate are supported, variable-angle Halbach optimization can improve a predeclared trade-off among target field, leakage, target-region homogeneity and tolerance robustness relative to a specified baseline with identical geometry and constraints.

## Subquestions
- AS1: How does dipole-model error vary with distance and geometry, and where does a finite-size model become necessary?
- AS2: How well do A-calibrated parameters transfer to B under strict and shared-physical-input protocols?
- AS3: How closely does measured two-magnet field agree with the vector sum of single-magnet fields?
- AS4: How do sensor, position, orientation, temperature and specimen uncertainties affect parameter estimates and predictions?
- AS5: How sensitive are Halbach field objectives and selected angles to geometric and angular tolerances?

## Mandatory sequence
1. Characterize magnets and measurement system.
2. Define coordinate frames, background-field procedure and measurement grid.
3. Separate calibration, validation and test locations before fitting.
4. Calibrate on A calibration data only.
5. Freeze parameters and evaluate A validation data.
6. If Gate 3 is acceptable, transfer to B with no refitting.
7. If transfer is characterized, test two-magnet vector superposition.
8. Only then model and optimize Halbach configurations.
9. Validate optimized predictions experimentally and report uncertainty.

Do not advance a gate because a software command ran successfully. Gate passage requires evidence and predeclared criteria.

## Magnet transfer protocols
### Strict moment transfer
Keep the fitted moment magnitude from A unchanged. Use B's independently measured center and magnetization direction as known geometric inputs. Do not estimate any parameter from B's field measurements.

### Shared-model physical-input transfer
Keep the effective magnetization estimated from A, M_eff = |m_A| / V_A. Predict B's moment as M_eff times B's independently measured volume, directed along B's independently measured magnetization direction. Do not fit B's field data.

The distinction is intentional: strict transfer tests specimen-to-specimen moment portability; shared-input transfer tests model portability when actual physical geometry is supplied.

## Measurement protocol
- Record raw Bx, By, Bz, units, point coordinates and repeat number.
- Record sensor make/model, serial identifier if appropriate, range, resolution, calibration status/date, accuracy specification and probe effective sensing location.
- Record magnet dimensions, mass, magnetization axis, temperature and specimen identity.
- Record fixture geometry, coordinate transforms, sensor orientation, position uncertainty and repeatability.
- Measure background field under the same setup when scientifically appropriate. State exactly how any background correction is performed.
- Take repeated measurements at each point and preserve individual readings, not only averages.
- Select spatially distributed calibration and validation points before examining model residuals.
- Avoid extrapolating outside measured distances without clearly labeling it.

## Data split rules
- `calibration`: parameter estimation only.
- `validation`: held-out evaluation of the same specimen.
- `test`: held-out transfer or later-stage evaluation.
- A measurement location must not appear in more than one split.
- Do not move rows between splits after seeing the results. If a protocol changes, create a new version and document the reason.

## Uncertainty and acceptance
The instrument and fixture uncertainty budget must be based on actual specifications and repeat measurements. Do not use example uncertainty numbers as if they were measured properties. Define acceptance limits before final evaluation. Report uncertainty-normalized residuals and coverage diagnostics alongside dimensional errors. If the measurement system is too uncertain to discriminate between candidate models, state that the experiment is inconclusive rather than claiming model success.

## Negative outcomes
A model failing transfer, a finite-size model not improving independent prediction, or an optimizer being sensitive to small assembly errors are valid results. Do not conceal failures or alter thresholds after seeing them.
