# Prediction Uncertainty Engine

## Purpose

The engine propagates available parameter and probe-position covariance to the predicted magnetic-field vector at each observation point. It uses central finite-difference Jacobians and a first-order covariance approximation.

For the default evaluation workflow with independent parameter and position sources:

[
\Sigma_B \approx J_\theta\Sigma_\theta J_\theta^T +
J_x\Sigma_xJ_x^T
]

The default workflow integrates fitted-parameter covariance and optional probe-position uncertainty as independent sources. Measurement component standard uncertainties remain available to residual/chi-square diagnostics; they are not silently added to model-prediction covariance.

## Supported covariance inputs

- Parameter covariance: from weighted dipole or uniform-prism calibration, conditional on supplied independent component uncertainties or optional full field covariance.
- Position covariance: optional CSV columns `sigma_x_m`, `sigma_y_m`, `sigma_z_m`; currently interpreted as independent axis uncertainties, hence diagonal covariance.
- Measurement component standard uncertainties: used by residual/chi-square diagnostics, but not included in prediction covariance.

The default workflow treats parameter and position covariance sources as independent. The optional joint held-out evaluation described below supports cross-covariance terms and correlated coordinates.

## Output

For each point, the engine returns a 3x3 field covariance matrix, component standard uncertainties, and marginal ±1σ and ±2σ intervals. These are local linearized intervals, not guaranteed coverage intervals.

## Transfer

For strict/shared A-to-B transfer, the source fitted-vector covariance is mapped through the exact magnitude-preserving rule used by the workflow. This mapping treats B direction and volume as exact inputs. Their uncertainty, B dimensions, center registration and coordinate-frame uncertainty are not included yet.

## Correlated calibration covariance

The `fit` workflow optionally accepts `--measurement-covariance <json>` for full correlated covariance of calibration B-field samples. The model design is linear in the fitted three-component moment or magnetization when geometry is held fixed, so the implementation whitens the stacked field design matrix with a Cholesky factor of the known positive-definite covariance, then performs least squares. The reported parameter covariance is conditional on that covariance and exact geometry; it is not scaled by reduced chi-square. Singular covariance matrices are rejected rather than regularized silently.

The schema is version 1 and binds `source_data_sha256`, the exact selected calibration `measurement_ids`, exact `measured_B_T` values and component order `["bx_T", "by_T", "bz_T"]`. `covariance_T2` is ordered row-major by measurement, then Bx/By/Bz. The source record has ID `field_measurements`; `source` and `provenance` must identify the evidence. When the CSV also contains `sigma_bx_T`/`sigma_by_T`/`sigma_bz_T`, the covariance diagonal must agree with their squared values. The workflow rejects duplicate JSON keys, non-finite data, wrong data hashes/order/values, non-positive-definite covariance, specifications larger than 4 MiB, and calibration sets above 64 rows.

The fit artifact retains the covariance-spec SHA-256, source, provenance, ordered fit IDs and correlated chi-square/degrees of freedom. Existing `calibration_fit_metrics` remain component-wise diagnostics under the independent-error interpretation; use the separate covariance-aware GLS diagnostics for the correlated fit objective. This optional path does not model uncertain positions, geometry, sensor calibration or model discrepancy. Only synthetic software fixtures exercise it; no real correlated measurement covariance is available in this repository.

## Latent-position errors-in-variables calibration

The `fit` workflow also accepts `--eiv-covariance <json>` for a full joint covariance of observed XYZ positions and Bx/By/Bz values, ordered row-major as `x_m,y_m,z_m,bx_T,by_T,bz_T`. It is mutually exclusive with `--measurement-covariance`. For latent true positions `x_i`, model parameters `theta`, nominal fixed geometry `g_0`, observations `z_i=(x_i_obs,B_i_obs)`, and fixed joint covariance `C_z`, the fit minimizes `r(theta,x)^T C_z^-1 r(theta,x)`, where `r_i=(x_i_obs-x_i, B_i_obs-f(x_i,theta;g_0))`. The Gaussian log determinant is constant because `C_z` is fixed. Full position/field, cross-axis and cross-row correlations are retained.

The implementation uses covariance-standardized Cholesky whitening and line-searched, scaled Gauss-Newton; parameter derivatives use the existing exact design matrix and position derivatives use centered finite differences. It verifies full-state Jacobian rank, reports covariance/Jacobian conditioning, and fails explicitly for singular covariance, unidentifiability, failed line search or non-convergence. The reported parameter covariance is the parameter block of the inverse local whitened information matrix, recovered by QR. This is conditional/local, not a global uncertainty result.

The versioned covariance specification binds the exact CSV SHA-256, calibration IDs/order, observed positions/fields, row component order, source/provenance and covariance marginals. If CSV position/field sigmas are present, their squared values must match the corresponding covariance diagonal. Geometry dimensions/orientation, center/fixture registration, sensor-to-magnet transform, sensor-axis calibration and their correlations remain fixed/unmodeled: current metadata does not supply characterized priors or covariance, and unconstrained fitting risks confounding with magnetization. Effective-covariance GLS was considered but not selected because the parameter-dependent covariance requires its log-determinant term. The EIV test fixtures are synthetic and do not establish covariance authenticity or experimental accuracy.

## Limitations and next upgrades

- Central finite-difference Jacobians are local approximations and require step-size sensitivity checks for strongly nonlinear or near-boundary cases.
- Non-Gaussian and nonlinear uncertainty may require Monte Carlo propagation.
- Correlated position/field uncertainty in calibration is supported only through the EIV joint covariance. Geometry, registration, sensor-frame and their correlations require characterized uncertainty data and an identifiable nuisance model.
- The current fit covariance is conditional on fixed model geometry and the supplied field covariance; it does not include model discrepancy or uncertainty in magnet dimensions.
- A small propagated covariance does not prove that the physical model is correct.

## Nonlinear Monte Carlo propagation

The low-level API `propagate_monte_carlo` samples fitted parameters, per-point position vectors and optional field-measurement noise from the supplied covariance matrices. It returns sample mean/covariance, component standard deviations and 95% empirical intervals. A fixed seed makes the calculation reproducible.

Invalid model evaluations are counted. If the valid-sample fraction falls below the declared minimum, the status becomes `INSUFFICIENT_VALID_MONTE_CARLO_SAMPLES`; invalid samples are not silently discarded from the accounting.

The evaluation and transfer workflows expose both methods:

~~~powershell
mithalbach evaluate --data data/raw/measurements.csv --params results/A-prism.json --magnet-id A --split validation --uncertainty-method monte_carlo --uncertainty-samples 2000 --uncertainty-seed 2026 --out results/A-validation-mc.json
~~~

Monte Carlo removes the first-order linearization of the output mapping, but it does not make unjustified input distributions correct. Current workflow position uncertainties are diagonal per-axis standard uncertainties; the low-level API can accept full correlated 3x3 covariance matrices.


## Full joint correlated uncertainty

The module `mithalbach.joint_uncertainty` adds a generic ordered state vector and a single full covariance matrix. Each variable declares its role, value, unit, coordinate frame, characteristic finite-difference scale and source ID. Source records declare source kind, evidence status and provenance reference. The covariance matrix follows the exact variable-list order and is checked for symmetry, positive semidefiniteness and zero-variance consistency.

The predictor receives the numeric state vector in the declared variable order and returns an (N,3) B-field array. The engine propagates the complete covariance through central finite-difference Jacobians, retaining cross-source terms and the full output covariance across observation points. Seeded multivariate Monte Carlo samples the same full input covariance and reports invalid samples and empirical intervals.

End-to-end synthetic verification [#46165007455](https://github.com/[original repository owner]/MITHalbach/actions/runs/46165007455) passed with 12 variables, four source groups, 5,000/5,000 valid Monte Carlo samples, 1.6144% maximum linearized-vs-Monte-Carlo standard-deviation difference (limit 8%), and non-zero cross-point covariance. Evidence and hashes are recorded in [the joint uncertainty learning record](LEARNING_LOG_JOINT_UNCERTAINTY_2026-11-28.md).

### Frozen held-out evaluation integration

`mithalbach evaluate` accepts `--joint-uncertainty <json>` for same-specimen validation or test rows. The joint specification is bound to the exact frozen parameter vector and selected measurement coordinates; values and variable order must match exactly. It must contain only:

1. The three global model-parameter components first: `parameter:moment_x/y/z` in `A m^2` for a point dipole, or `parameter:magnetization_x/y/z` in `A/m` for a uniform prism. Their covariance marginal must match the fitted covariance saved in the parameter artifact.
2. The selected held-out coordinates in CSV selection order, with x/y/z components per measurement: `position:<measurement_id>:x_m`, `:y_m`, `:z_m`, in metres. If CSV position sigmas exist, each per-point diagonal marginal must match their squared values. Cross-axis, cross-point and parameter-position covariances may be supplied if justified by source records.

The source IDs are `fitted_parameters` and `observation_positions`; exactly these source records are required. The result records the input-spec SHA-256, IDs and provenance. The reader rejects duplicate JSON keys, non-finite constants and specs larger than 4 MiB. Evaluation is limited to 64 points and 10,000 Monte Carlo samples per joint run to bound covariance, output size and computation. The CLI's existing `--uncertainty-method`, sample count and seed select linearized or joint Monte Carlo propagation.

This is propagation of an already-fitted parameter covariance. Calibration fitting retains the independent component-error path by default; the separate optional correlated GLS path above requires its own bound B-field covariance file. Joint held-out evaluation is not enabled for `transfer`, and its schema does not yet include measurement noise beyond the fitted-parameter marginal, sensor calibration, magnet dimensions/orientation, or model discrepancy. Source evidence labels and provenance references are caller-supplied; hashes establish file identity, not measurement authenticity. The integration tests use synthetic fixtures and do not provide physical validation.

**Important limitations:** the end-to-end source values and correlations are synthetic, not measured. The predictor must receive values converted to the units it expects; this module records units and frames but does not automatically convert them. Actual probe calibration, sensor-axis alignment, specimen dimensions/orientation and their data-derived covariance remain to be supplied and validated. The synthetic software gate is passed; physical uncertainty characterization is not.
