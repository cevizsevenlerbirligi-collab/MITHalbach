# GLS and joint-covariance mathematical audit

**Scope:** code committed at `6c6d0c33b185446c043d63696523d729cf46aec1` (recorded by the subsequent state commit `96b9964e40cf76627e51ae7afc774870f54c8142`), plus the audit hardening and errors-in-variables implementation described below.
**Branch:** `virtual-lab-development`.
**Evidence class:** software and numerical-reference tests; no experimental validation.

## 1. GLS calibration

For `N` calibration observations, the stacked field vector is `y ∈ R^(3N)` in CSV row order, with component order `[Bx, By, Bz]` within each row. The design matrix `A ∈ R^(3N×3)` maps the fitted global moment (dipole) or global magnetization (prism) to the field. With fixed coordinates and geometry and known covariance `C_B ∈ R^(3N×3N)`, the implementation solves

~~~text
theta_hat = argmin_theta (y - A theta)^T C_B^-1 (y - A theta)
Cov(theta_hat | A,C_B) = (A^T C_B^-1 A)^-1
chi_square = (y - A theta_hat)^T C_B^-1 (y - A theta_hat)
~~~

This is the Gaussian GLS maximum-likelihood estimator for the linear-in-parameter model; the `log(det(C_B))` term is constant because `C_B` is fixed. The parameter covariance is conditional and is not rescaled by reduced chi-square. The reported degrees of freedom are `3N-3`.

The covariance must be finite, symmetric, and positive definite (Cholesky succeeds). It is serialized in tesla-squared; covariance diagonal entries must equal squared CSV field sigmas when those sigmas exist. Configuration geometry and data order are preserved by source hashes, exact measurement IDs, and exact values. `fit_moment` and `fit_magnetization` both use the same whitening helper. Near-singular positive-definite covariance is not regularized or rejected by an arbitrary threshold; its correlation condition number is reported for interpretation.

The improved whitening uses `D = diag(sqrt(diag(C_B)))`, correlation matrix `R = D^-1 C_B D^-1`, and `C_B = D L L^T D`. It solves with the standardized Cholesky factor rather than factoring the raw mixed-scale covariance. The whitened design's least-squares rank/condition diagnostics remain explicit. Covariance is recovered by QR (`A_w=QR`, `Cov=R^-1 R^-T`) rather than explicitly inverting the normal matrix. The condition number of `R` is recorded for GLS fits; near-singular but technically positive-definite matrices are not regularized or silently accepted as well-conditioned.

Dipole covariance units are `(A m^2)^2 = A^2 m^4`; prism covariance units are `(A/m)^2`. Cross entries use the product of their component units. Without either covariance option, original unweighted or diagonal-sigma least-squares behavior is retained.

## 2. Joint prediction covariance

For `K` selected held-out observations, the bound input state is

~~~text
s = [theta_x, theta_y, theta_z, x_1,y_1,z_1, ..., x_K,y_K,z_K]
Sigma_s ∈ R^((3+3K)×(3+3K))
~~~

Variables are ordered exactly as listed, globally framed, with moments in `A m^2` or magnetizations in `A/m`, positions in metres, and covariance entries in the corresponding product units. The parameter marginal must match the frozen artifact covariance; position diagonal marginals must match squared CSV position sigmas where present. Full covariance validation checks dimensions, finite entries, relative symmetry, nonnegative variances, zero-variance consistency and positive semidefiniteness by eigenvalues of the standardized correlation matrix. Eigenvalues down to `-1e-10` are tolerated for floating-point roundoff; the code does not project the matrix to PSD. Parameter/position and cross-point correlations are retained.

The predictor returns `B(s) ∈ R^(K×3)`. Central finite differences form `J = ∂vec(B)/∂s`, then

~~~text
Cov(vec(B)) = J Sigma_s J^T
~~~

The output includes each 3×3 point marginal and the full `(3K)×(3K)` cross-point covariance. This accounts for every covariance term actually represented in the supplied parameter/position state. It does **not** include measurement-field noise, sensor calibration/axis alignment, magnet geometry, model discrepancy or transfer-to-B uncertainty. Caller-provided source labels/provenance do not authenticate the covariance. Nonlinear Monte Carlo samples the same full state covariance and reports rejected samples; it remains conditional on Gaussian input assumptions.

## 3. EIV method audit and chosen formulation

Fixed-input GLS does not account for noisy probe positions. The CSV schema provides marginal position sigmas; the covariance workflow accepts correlated field components. Neither the CSV nor magnet configuration provides an independently characterized uncertainty/correlation budget for dimensions, magnet orientation, center registration or sensor-to-magnet transform. No such uncertainty is invented.

The optional EIV path uses latent true sensor positions and the full joint observed `(XYZ,BxByBz)` covariance. For known nominal geometry `g0`, observed rows `z_i=(x_i_obs,B_i_obs)`, latent true locations `x_i`, parameter vector `theta`, and `C_z`, it solves

~~~text
r_i = (x_i_obs - x_i, B_i_obs - f(x_i,theta;g0))
(theta_hat,x_hat) = argmin r^T C_z^-1 r
~~~

The full covariance is fixed, so its Gaussian log determinant is constant. Position/B-field, cross-row and cross-axis covariance are not dropped. Parameter Jacobians use exact existing design matrices; latent-position Jacobians use centered finite differences. A line-searched Gauss-Newton solver works on covariance- and variable-scaled coordinates, checks full Jacobian rank, and fails explicitly on singular covariance, unidentifiability, failed line search or nonconvergence. The conditional local covariance is the parameter block of `(J^T C_z^-1 J)^-1`, obtained with QR.

This method treats each latent location as a nuisance parameter; it does not claim that sensor coordinates or magnet geometry are themselves accurately measured. Dimensions, orientation, center/fixture registration and sensor-frame alignment remain fixed to configured values. Adding those requires a shared nuisance-geometry model with sourced priors and cross-covariance, plus new identifiability studies. Geometry uncertainty is often confounded with magnetization and spatial coverage, so simply adding unconstrained dimensions/orientation to this 3-vector fit is not justified.

Alternatives considered: effective-covariance GLS would require a parameter-dependent residual covariance and its log-determinant; freezing it or omitting the determinant is not selected. Orthogonal-distance/latent-variable likelihood handles position and field errors with full cross-covariance. Full geometry-nuisance likelihood is deferred because the repository lacks its required uncertainty metadata.

## 4. Audit findings, fixes and verification

- The previous GLS equations and row ordering were correct, but raw-scale Cholesky whitening and normal-matrix inversion were less numerically stable than necessary. Audit hardening standardizes by covariance marginals, reports correlation condition, and uses QR parameter covariance. A direct GLS reference test independently forms the whitened solution and covariance; rescaling covariance and singular/asymmetric/marginal rejection are also covered.
- Joint propagation uses the correct full `J Sigma J^T` expression and retains cross-point output terms. Bounds of 64 observations/points and 10,000 MC samples constrain dense covariance/output growth. Finite-difference validity still depends on variable scales and local smoothness; no automatic step-size convergence study is claimed.
- Componentwise calibration metrics are not a correlated chi-square. EIV therefore suppresses their independent-sigma uncertainty diagnostics and reports the joint Mahalanobis objective separately.
- Added independent direct-matrix GLS checks, covariance-scale invariance, singular/asymmetric/marginal rejection, nonlinear analytic-Jacobian covariance reference, exact linear-manifold EIV covariance reference, cross-correlation sensitivity, a separately computed Mahalanobis objective, ill-conditioning diagnostics, dipole/prism integration and malformed-input tests.
- Verification on 2026-11-29: targeted suites passed (`test_engine.py` 28, `test_linear_fit.py` 5, `test_joint_uncertainty.py` 11, `test_cli.py` 18, `test_prism_fit.py` 4, `test_errors_in_variables.py` 8); full Windows suite passed, 289 tests in 49.828 s; `git diff --check` passed after implementation and test changes.
- All EIV and covariance source records in tests are synthetic. These tests establish implementation mathematics for fixtures only, not actual sensor covariance, permanent-magnet validity, or experimental accuracy.

## 5. Residual limitations

The GLS and EIV conditions rely on supplied covariance validity, exact SI units, source/coordinate provenance, and fixed configured geometry. Cholesky rejects non-positive-definite input; strongly ill-conditioned positive-definite matrices are diagnosed but no arbitrary regularization is applied. The EIV optimizer is local and does not establish a global optimum. Its finite-difference position Jacobian may fail near the prism model's unsupported surface/interior domain. EIV currently models position and field uncertainty only; dimensions, orientation, sensor-to-magnet geometry and their correlations remain pending a traceable measurement budget. Neither path establishes experimental validation.
