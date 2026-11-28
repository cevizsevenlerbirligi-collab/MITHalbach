# Prediction Uncertainty Engine

## Purpose

The engine propagates available parameter and probe-position covariance to the predicted magnetic-field vector at each observation point. It uses central finite-difference Jacobians and a first-order covariance approximation.

For independent input sources:

[
\Sigma_B \approx J_p\Sigma_pJ_p^T +
J_x\Sigma_xJ_x^T + \Sigma_{B,\mathrm{measurement}}
]

The current workflow integrates fitted-parameter covariance and optional probe-position uncertainty. Measurement component standard uncertainties remain available to the residual/chi-square diagnostics; they are not silently added to model-prediction covariance.

## Supported covariance inputs

- Parameter covariance: from weighted dipole or uniform-prism calibration, conditional on supplied component standard uncertainties.
- Position covariance: optional CSV columns `sigma_x_m`, `sigma_y_m`, `sigma_z_m`; currently interpreted as independent axis uncertainties, hence diagonal covariance.
- Measurement covariance: supported by the low-level propagation API, but not currently included in the workflow prediction covariance.

The parameter and position covariance sources are treated as independent. Cross-covariance terms and full correlated coordinate covariance are not yet represented.

## Output

For each point, the engine returns a 3x3 field covariance matrix, component standard uncertainties, and marginal ±1σ and ±2σ intervals. These are local linearized intervals, not guaranteed coverage intervals.

## Transfer

For strict/shared A-to-B transfer, the source fitted-vector covariance is mapped through the exact magnitude-preserving rule used by the workflow. This mapping treats B direction and volume as exact inputs. Their uncertainty, B dimensions, center registration and coordinate-frame uncertainty are not included yet.

## Limitations and next upgrades

- Central finite-difference Jacobians are local approximations and require step-size sensitivity checks for strongly nonlinear or near-boundary cases.
- Non-Gaussian and nonlinear uncertainty may require Monte Carlo propagation.
- Correlated sensor/position/geometry uncertainties require a joint covariance representation.
- The current fit covariance is conditional on the model geometry and supplied standard uncertainties; it does not include model discrepancy or uncertainty in magnet dimensions.
- A small propagated covariance does not prove that the physical model is correct.

## Nonlinear Monte Carlo propagation

The low-level API `propagate_monte_carlo` samples fitted parameters, per-point position vectors and optional field-measurement noise from the supplied covariance matrices. It returns sample mean/covariance, component standard deviations and 95% empirical intervals. A fixed seed makes the calculation reproducible.

Invalid model evaluations are counted. If the valid-sample fraction falls below the declared minimum, the status becomes `INSUFFICIENT_VALID_MONTE_CARLO_SAMPLES`; invalid samples are not silently discarded from the accounting.

The evaluation and transfer workflows expose both methods:

~~~powershell
mithalbach evaluate --data data/raw/measurements.csv --params results/A-prism.json --magnet-id A --split validation --uncertainty-method monte_carlo --uncertainty-samples 2000 --uncertainty-seed 2026 --out results/A-validation-mc.json
~~~

Monte Carlo removes the first-order linearization of the output mapping, but it does not make unjustified input distributions correct. Current workflow position uncertainties are diagonal per-axis standard uncertainties; the low-level API can accept full correlated 3x3 covariance matrices.
