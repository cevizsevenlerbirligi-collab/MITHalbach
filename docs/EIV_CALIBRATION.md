# Errors-in-variables calibration: method and scope

## Audit outcome and chosen first step

The dipole and uniform-prism forward fields are linear in their fitted three-component moment or global magnetization when magnet geometry and observation positions are fixed. The existing GLS extension therefore solves

~~~text
theta_hat = argmin_theta (b - A theta)^T C_B^-1 (b - A theta)
Cov(theta_hat | geometry, positions, C_B) = (A^T C_B^-1 A)^-1
~~~

This is correct for known positive-definite field covariance and exact positions/geometry. It is not errors-in-variables calibration.

The measurement CSV can carry per-axis position and field standard uncertainties; the magnet configuration carries nominal center, dimensions and rotation. It does not carry a traceable uncertainty/correlation budget for magnet dimensions, orientation, fixture registration or sensor alignment. Those quantities must not be assigned guessed or independent uncertainties. The first EIV path therefore models noisy sensor coordinates and measured B together, accepts their **full joint covariance**, and explicitly holds the supplied magnet geometry fixed. Geometry uncertainty remains an identified limitation, not an implicit zero-uncertainty experimental claim.

## Considered approaches

1. **Ordinary / generalized least squares with fixed inputs.** Exact and efficient for these linear-in-parameter models, but position and geometry error can bias theta and understate uncertainty.
2. **First-order effective-covariance GLS.** Linearize `f(x,theta)` at observed positions and use `C_eff = C_B + J_x C_x J_x^T - C_Bx J_x^T - J_x C_xB`. This captures local residual variance, including cross terms, but covariance depends on theta and a likelihood requires a log-determinant term. Dropping that term or freezing the covariance gives a potentially biased feasible-GLS approximation.
3. **Latent-variable / orthogonal-distance likelihood (selected).** Treat each true probe position as a nuisance parameter and minimize the full joint Mahalanobis distance of observed position and field to the model manifold. This uses the supplied joint covariance without assuming position/B errors are independent and does not drop the determinant term: covariance is known and fixed, so its log determinant is constant with respect to the fitted state.
4. **Full nonlinear likelihood including geometry nuisance parameters.** Appropriate when there are traceable priors/covariances for dimensions, orientation, center registration, sensor-to-magnet transforms and their cross-correlation with field/position observations. Current repository metadata does not supply these priors, and fitting dimensions/orientation freely would be confounded with magnetization and limited spatial coverage.

## Implemented objective

For calibration row `i`, let the observed values be `z_i = (x_i_obs, B_i_obs)`, the latent true probe position be `x_i`, the fitted vector be `theta`, and the configured nominal geometry be `g_0`. Stack row-major residuals

~~~text
r(theta, x) = [(x_i_obs - x_i), (B_i_obs - f(x_i, theta; g_0))] for i=1..N
~~~

Given the caller-supplied full covariance `C_z` of the stacked observed XYZ and Bx/By/Bz values, solve

~~~text
(theta_hat, x_hat) = argmin_(theta,x) r(theta,x)^T C_z^-1 r(theta,x)
~~~

The implementation standardizes covariance variables, Cholesky-whitens the residual and Jacobian, and uses line-searched Gauss-Newton updates. Convergence is checked in scaled parameter/position coordinates and by relative objective reduction; an ill-conditioned positive-definite covariance is diagnosed, not regularized. The field is differentiated with respect to latent positions by centered finite differences; parameter derivatives use the existing exact linear design matrices. The reported local parameter covariance is the parameter block of `(J^T C_z^-1 J)^-1` at the solution, using a QR factorization of the whitened, scaled Jacobian. This is conditional local uncertainty under the stated model and input covariance, not model-discrepancy or geometry uncertainty.

## Input binding and covariance conditions

The EIV specification is versioned, bounded, and bound to the exact source CSV SHA-256, calibration row IDs/order, observed positions, observed fields, and row component order `x_m,y_m,z_m,bx_T,by_T,bz_T`. Its covariance uses this same row-major order and mixed SI units. It must be finite, symmetric and positive definite for the current full-dimensional Cholesky likelihood. Supplied CSV position and field sigma columns, when present, must match the corresponding covariance diagonal. Correlations (including position/field and cross-row terms) are retained; zero correlations are only present when explicitly encoded in the matrix.

The JSON fields are `schema_version: 1`, `source_data_sha256`, `measurement_ids`, `row_component_order`, `observed_positions_m`, `observed_B_T`, `covariance`, `source` (ID `joint_observations`, with `kind`, `evidence_status` and `record_ref`) and `provenance` (`record_id` and `code_revision`). The file limit is 4 MiB and the calibration limit is 64 rows. Example invocation:

~~~powershell
mithalbach fit --data data/raw/measurements.csv --magnet-config config/magnets.json --magnet-id A --model uniform_prism_exterior --eiv-covariance results/A-observation-covariance.json --out results/A-prism-eiv.json
~~~

## Identifiability, limits and failure behavior

- Require at least three identifiable field parameters and enough calibration observations; inspect the whitened full-state Jacobian rank and condition number.
- Strong field/position tradeoffs, poor spatial coverage, large position errors, near-surface prism singular behavior, or nearly singular covariance can make the local solution unstable. The covariance condition number is reported but has no universal rejection threshold. The optimizer must report non-convergence/rank failure rather than label it a calibration result.
- The Gaussian model, covariance, nominal magnet geometry and sensor coordinate frame are caller inputs. This implementation does not validate their physical provenance.
- Magnet center/registration uncertainty, magnet dimensions, magnet orientation, sensor-axis alignment, field calibration bias, temperature effects and their correlations are not part of this first EIV state. They remain fixed at nominal values; adding them requires explicit nuisance-variable parameterization, informative independent priors/covariances, and identifiability studies.
- The fit is local, first-order in the optimization Jacobian, and can converge to a local minimum. No global optimum is asserted.
- Synthetic tests establish numerical software behavior only, not the accuracy of the assumed covariance or permanent-magnet physics.

## Independent verification plan

Use an analytically solvable linear-manifold fixture to compare the latent-variable solution and covariance against a direct GLS/profile reference; compare the implementation's objective with a separately formed Mahalanobis objective; test nonzero position/field and cross-row correlations; test exact-data recovery, parameter/latent-position identifiability, covariance ordering/marginals, singular covariance rejection, ill-conditioned covariance diagnostics and optimizer failure. Retain the existing no-EIV GLS and unweighted/diagonal-sigma regression tests unchanged.
