# Agent state

**Snapshot date:** 2026-11-29
**Authorized branch:** `virtual-lab-development`
**Protected branch:** `main`
**Verified starting commit:** `96b9964e40cf76627e51ae7afc774870f54c8142`
**Verified audit/EIV implementation commit:** `62f8b67`

## Completed this cycle

- Audited the fixed-geometry GLS calibration and joint-covariance held-out propagation in `6c6d0c33b185446c043d63696523d729cf46aec1`. GLS row ordering is measurement-major with Bx/By/Bz components; joint propagation uses the frozen parameter vector followed by selected global XYZ positions. `J Sigma J^T` retains represented cross-source and cross-point terms.
- Improved GLS covariance whitening by standardizing each observation with its marginal standard deviation before Cholesky factorization, reported correlation conditioning, and replaced normal-equation covariance inversion with QR-based recovery. Existing omitted-covariance behavior remains covered by regression tests.
- Added optional latent-position EIV calibration for dipole and uniform-prism models. It minimizes the Mahalanobis residual of observed XYZ and B components under caller-supplied full joint covariance, retaining position/field and cross-row correlations. The model geometry remains fixed.
- Bound EIV covariance input to the exact CSV hash, selected calibration IDs/order, observed positions/fields, row component order, source/provenance, and available CSV sigma marginals. The EIV option is mutually exclusive with field-only GLS.
- Documented the mathematical audit, EIV model, assumptions, identifiability, limitations, and verification plan in `docs/GLS_JOINT_COVARIANCE_AUDIT_2026-11-29.md` and `docs/EIV_CALIBRATION.md`, and reconciled project records.
- Full Windows suite: 289 tests passed in 49.828 s. Focused suites passed: engine 28, linear-fit numerics 5, joint uncertainty 11, CLI 18, prism fit 4, EIV 8. `git diff --check` passed.
- All EIV and covariance fixtures are synthetic software tests. No real measurement covariance, A/B transfer evidence, laboratory validation, or new FEM result was produced.

## Changed files

- `CHANGELOG.md`
- `README.md`
- `docs/DECISIONS.md`
- `docs/EIV_CALIBRATION.md`
- `docs/GLS_JOINT_COVARIANCE_AUDIT_2026-11-29.md`
- `docs/PROJECT_STATE.md`
- `docs/ROADMAP.md`
- `docs/SCIENTIFIC_ASSUMPTIONS.md`
- `docs/UNCERTAINTY_ENGINE.md`
- `docs/VALIDATION_MATRIX.md`
- `docs/AGENT_STATE.md` (this checkpoint update)
- `src/mithalbach/cli.py`
- `src/mithalbach/dipole.py`
- `src/mithalbach/errors_in_variables.py`
- `src/mithalbach/joint_uncertainty.py`
- `src/mithalbach/linear_fit.py`
- `src/mithalbach/prism_fit.py`
- `src/mithalbach/workflow.py`
- `tests/test_cli.py`
- `tests/test_engine.py`
- `tests/test_errors_in_variables.py`
- `tests/test_joint_uncertainty.py`
- `tests/test_linear_fit.py`

## Mathematical formulation and evidence

For fixed positions and geometry, GLS minimizes `(y - A theta)^T C_B^-1 (y - A theta)` and estimates conditional parameter covariance `(A^T C_B^-1 A)^-1`. The covariance must be finite, symmetric, and positive definite; it is not rescaled by reduced chi-square. Strong conditioning is reported, not silently regularized.

Joint held-out propagation computes `Cov(vec(B)) = J Sigma J^T` for the supplied ordered state and full covariance. The input validator permits eigenvalues down to `-1e-10` in the standardized correlation matrix for floating-point tolerance and does not project the matrix to PSD. Measurement noise, geometry, sensor alignment, model discrepancy, and A-to-B transfer uncertainty are not included unless explicitly represented in a supported workflow.

For EIV, each true position `x_i` is a latent nuisance state and the residual is `r_i = (x_i_obs - x_i, B_i_obs - f(x_i, theta; g_0))`. The fit minimizes `r^T C_z^-1 r`; the covariance is fixed so the Gaussian log determinant is constant. The returned local parameter covariance is the parameter block of `(J^T C_z^-1 J)^-1`, recovered from the whitened, scaled Jacobian by QR. Numerical position derivatives, local convergence, and full-state rank are tested. No global optimum is asserted.

## Commands and results

- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_engine.py` — 28 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_linear_fit.py` — 5 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_joint_uncertainty.py` — 11 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_cli.py` — 18 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_prism_fit.py` — 4 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_errors_in_variables.py` — 8 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests` — 289 passed in 49.828 s.
- `git diff --check` — passed.
- Implementation/audit commit `62f8b67` is on `virtual-lab-development`; no push was performed.
- Earlier target-laptop evidence remains `docs/evidence/target-machine-benchmark-2026-11-29.json`. Its FEM workload was skipped because Gmsh/GetDP were unavailable for that pilot; this cycle did not rerun FEM.

## Scientific limitations

- EIV requires an authoritative positive-definite full covariance ordered per row as XYZ then Bx/By/Bz. Ill-conditioning is diagnosed but has no universal rejection threshold; no regularization is applied.
- EIV handles only probe position and measured-field uncertainty. Magnet dimensions, orientation, center/fixture registration, sensor-to-magnet transform, sensor-axis calibration, and correlations with those quantities remain fixed because traceable covariance/prior metadata is unavailable.
- The EIV covariance is a local linearized conditional estimate. The finite-difference Jacobian and line-searched Gauss-Newton solver can fail near unsupported prism surfaces or under weak identifiability.
- Caller-provided provenance is recorded, not authenticated. Synthetic fixtures establish software mathematics only, not covariance validity or experimental accuracy.
- Joint prediction propagation remains unavailable for A-to-B transfer. The local browser API remains fixed-config and aggregate-metric-only; spatial field maps are not implemented.

## Next highest-priority task

Obtain traceable real calibration/validation data and characterized covariance for sensor coordinates and field components. In parallel, independently review FEM-backed rotated/multi-magnet cross-checks. Add geometry, registration, orientation, or sensor-frame nuisance variables only after independent uncertainty inputs and identifiability support exist; preserve the no-refit transfer boundary.

At resume, verify `git branch --show-current`, `git rev-parse HEAD`, and `git status --short --branch`.
