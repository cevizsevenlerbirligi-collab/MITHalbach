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
- Joint prediction propagation remains unavailable for A-to-B transfer. The local spatial-field API and first backend-connected XY field view use only the fixed canonical configuration; editable geometry and 3D assembly remain unimplemented.

## Next highest-priority task

Obtain traceable real calibration/validation data and characterized covariance for sensor coordinates and field components. In parallel, independently review FEM-backed rotated/multi-magnet cross-checks. Add geometry, registration, orientation, or sensor-frame nuisance variables only after independent uncertainty inputs and identifiability support exist; preserve the no-refit transfer boundary.

At resume, verify `git branch --show-current`, `git rev-parse HEAD`, and `git status --short --branch`.

## P0 stabilization state

**Verified branch and head:** `virtual-lab-development` at
`efbe12c95d17d573f48ef792c06768ceb44a1738` before P0 edits.

### Implemented foundations

- Added canonical 16-magnet/2-ring geometry snapshot loading in
  `src/mithalbach/canonical_geometry.py`.
- Aligned API and grid resolution to `n_r>=2`, `n_phi>=4`, `n_z>=2`.
- Added bounded `POST /api/field/samples` and `GET /api/geometry`.
- Spatial samples use existing analytic multi-magnet prism superposition.
- Added safe job error codes and HTTP 404/error handling support in the dashboard.
- Added test-worktree import pinning and an environment regression test.
- Documented eta/Hrel and gradient formulas in `docs/P0_STABILIZATION.md`.

### Evidence and tests

- Target suite runner: `python scripts/run_target_tests.py`
- Python executable: `[local path]`
- Imported scientific package: `[local path]`
- Full suite: 297 tests passed in 51.488 s.
- Focused local-platform suite: 24 tests passed in 7.143 s.
- Focused Halbach suite: 12 tests passed in 1.808 s.
- Live default `(2,8,2)` Run analysis: completed.
- Live `n_r=1` and `n_z=1` requests: HTTP 400, no job created.
- Live spatial field probe: 18-point bounded sample grid returned
  `SIMULATED_SPATIAL_FIELD` through analytic prism superposition.
- Live server working set: approximately 38.8 MB RSS.
- Live default result SHA-256:
  `46205be162c43b2b2d8204d177bf51887c5746bb72e886d04302464bf05b9a60`

### Remaining limitations

- Spatial field API is analytic/simulation output only.
- No real measurement or experimental validation evidence exists.
- FEM, calibration and no-refit transfer evidence remains separate.
- The dashboard now has a read-only, backend-driven perspective assembly view;
  user geometry is not yet editable, persistent, or connected to field sampling.

### Final closure evidence

- Fixed the Origin regression test's unclosed `HTTPError` response bodies by
  closing both rejected responses after verifying their 403 status.
- Repeated `test_post_requires_same_origin` 10 times: 10 passed, 0 failures,
  0 errors. The previous Windows `WinError 10053` did not recur; its precise
  OS-level trigger is not conclusively established.
- Final `python scripts/run_target_tests.py`: 297 passed, 0 failures, 0 errors
  in 52.977 s. Test areas: core fields/geometry (74), API/runtime (35),
  design/optimization (24), calibration/inference (46), validation/FEM (50),
  metrics/reporting/provenance/CLI (68).
- Python executable:
  `[local path]`.
  Repository root: `[local path]`. Imported package:
  `[local path]`.
  Another checkout's `src` appears later on ambient `sys.path`, but all 33
  discovered `mithalbach` modules resolved to this target worktree.
- Independent analytic dipole Jacobian check: relative Frobenius errors for
  h = 1e-3, 3e-4, 1e-4, 3e-5 m were 6.6716e-4, 6.0054e-5, 6.6728e-6,
  6.0055e-7 respectively. Error continued decreasing to 3e-7 m, then rose at
  1e-7 m as cancellation became material. Full values are in
  `docs/P0_STABILIZATION.md`.
- Independent spatial API comparison: 18 points, x/y in [-0.02, 0.02] m and
  z in [-0.001, 0.001] m; maximum absolute API/direct-engine differences for
  Bx, By, Bz, and |B| were all 0 T.
- Replayed the live default metrics using canonical config/region files,
  `order=8`, and `(n_r,n_phi,n_z)=(2,8,2)`: all reported means, integrals,
  eta, and Hrel matched exactly at reported precision over 32 points per
  region. Target weighted standard deviation was `7.86793337514231e-4 T`.
- No physics equations or canonical geometry parameters were changed during
  closure. No push or commit was made. P0 software checks pass; experimental
  validation remains unverified because no sourced measurement data was used.

### Next implementation stage

Extend the validated geometry contract to editable, immutable snapshots and
connect user geometry to field sampling. Extend field sampling to exact
cross-sections and profiles; the current UI plots the z=0 plane from bounded v1
samples and moves its virtual probe only among those sampled positions.
Preserve provenance, sample/resource limits, and simulation-only evidence
labels. Defer FEM comparison and experimental validation until real, sourced
data and executable FEM dependencies are available.

### 2026-11-29 — First Field Explorer UI integration

- Connected the Field Analysis tab to `POST /api/v1/field/samples` using a
  25×25 XY grid at z=0 (two z samples are sent because the API requires at
  least two samples per axis; only the exact z=0 layer is rendered).
- Added backend-value color maps for |B|, Bx, By, and Bz, component readouts,
  and click-to-select probe readouts at the exact selected grid sample.
- The displayed color range is normalized per slice and explicitly is not a
  calibrated field scale. Output remains `SIMULATED_SPATIAL_FIELD` from the
  analytic solver; no measured sensor or field is represented.
- Browser verification on local loopback returned 625 rendered z=0 cells and
  1,250 total bounded backend samples; clicking the center sample displayed
  position (0,0,0) m and Bx=2.4177e-2 T. Full target runner passed 301 tests.
- A later full-suite run reproduced the intermittent Windows `WinError 10053`
  in the non-JSON HTTP rejection test. Closed all remaining `HTTPError`
  response streams in platform tests; repeated both that test and the
  same-origin rejection test 10 times each with no failures. The OS-level
  trigger is not conclusively established. Final full suite: 301 passed.
- Validation commands: `python scripts/run_target_tests.py` (301 passed),
  inline dashboard JavaScript `node --check` (passed), live browser slice and
  probe interaction (passed), and 10 repetitions each of both HTTP rejection
  tests (passed).
- Remaining: this is a single fixed XY slice; no XZ/YZ planes, line profiles,
  arbitrary point query, user geometry, editable 3D assembly, persistence, or
  experimental validation are implemented.

### 2026-11-29 — Geometry API v1 validation foundation

- Added `GET /api/v1/geometry/reference` with version/frame/units metadata;
  the legacy `GET /api/geometry` response is unchanged.
- Added `POST /api/v1/geometry/validate`, which validates and normalizes 1–64
  finite-prism magnets, unique IDs, global-frame vectors, bounded coordinates
  and dimensions, proper rotation matrices, and non-overlap using the existing
  multi-magnet validator. Requests are same-origin and limited to 65,536 bytes.
- User geometry identity is a deterministic SHA-256 over the ordered,
  normalized schema. The reference geometry/configuration is not modified.
- Regression tests verify canonical 16-magnet/two-ring serialization round
  trip, stable identity, exact analytic field equality at two points, invalid
  IDs/fields, overlap and bounds errors, local Origin enforcement and body cap.
- Focused geometry contract tests: 6 passed. Final
  `python scripts/run_target_tests.py`: 307 passed in 28.084 s; target source
  import path verified by the runner. `py_compile` and `git diff --check`
  passed.
- Limits: validation is stateless; arbitrary geometry is not persisted,
  editable in the browser, or accepted by the field-sampling engine yet.

### 2026-11-29 — Backend-driven perspective assembly viewer

- Replaced the static geometry schematic with a perspective SVG scene
  populated only from `GET /api/v1/geometry/reference`. The view renders
  backend magnet dimensions, positions, rotations, ring colors, global
  magnetization vectors and axes; the 16 reference magnets remain explicitly
  planned/example configuration and read-only.
- Added magnet selection in the scene and geometry selector, orbit by drag,
  pan by Shift+drag, wheel zoom, and reset. Fixed pointer-capture behavior so
  short clicks select magnets without breaking camera dragging.
- Browser verified 16 magnets, 16 magnetization arrows, successful selection,
  orbit, zoom, pan and camera reset. The scene reports `PLANNED_PLACEHOLDER`
  provenance; it does not imply measured properties or experimental evidence.
- `python scripts/run_target_tests.py`: 308 passed in 37.585 s; target source
  path was pinned by the runner. Inline dashboard JavaScript `node --check`,
  browser interaction checks and `git diff --check` passed.
- One preceding full-suite run hit the previously intermittent Windows
  `WinError 10053` in a rejected HTTP request. The focused test passed on
  rerun, followed by the complete 308-test suite passing; the OS-level trigger
  remains unconfirmed.
- Next: immutable user-geometry save/load and editing, then connect validated
  user geometries to bounded field calculations. No analytical/prism equation,
  fixed example configuration, or canonical reference was changed.

### 2026-12-01 — Stage 0 scientific trust foundation expansion

- Added focused software regressions for surface edge/corner rejection,
  measured far-field convergence, exterior finite-difference divergence/curl,
  and rigid assembly rotation/translation covariance.
- No analytical or prism equation was changed; the fixed 16-magnet canonical
  geometry and metric definitions were unchanged.
- Far-field sweep for the 10 x 12 x 8 mm prism with
  `M = (1e5, -2e5, 6e5) A/m` measured relative prism-versus-dipole errors of
  `1.16525e-4`, `2.91288e-5`, and `7.28218e-6` at `0.5`, `1.0`, and `2.0 m`.
  This establishes asymptotic software consistency only.
- The exterior finite-difference divergence/curl test passed, and edge/corner
  observations remain explicitly unsupported. The engine still has no
  constitutive interior `B = mu0(H + M)` formulation.
- `python scripts/run_target_tests.py`: 312 passed in 41.164 s.
- `python -m unittest tests.test_multimagnet.MultiMagnetTests.test_assembly_rotation_and_translation_covariance tests.test_prism_stress -v`:
  13 passed.
- Remaining Stage 0 claims require independent reference execution and
  real measurement/FEM evidence; existing numerical cross-checks remain
  classified as software agreement under the shared uniform-magnetization
  assumption.

### 2026-12-01 — Stage 1 unified field result and geometry-to-field integration

- Added `mithalbach.simulation_engine.evaluate_field` as a thin result-contract
  wrapper over the existing `multimagnet.field` engine. It returns `Bx_T`,
  `By_T`, `Bz_T`, and `B_magnitude_T` without introducing frontend or Python
  field equations.
- Added optional version-1 `geometry` support to `POST
  /api/v1/field/samples`. Omitted geometry retains the canonical 16-magnet
  reference; supplied geometry is statically validated and passed to the
  authoritative analytic multi-magnet engine.
- Preserved `/api/field/samples` compatibility and separated field/geometry
  body limits from the 8 KiB jobs limit. Oversized HTTP bodies are drained
  before a structured 413 response to reduce Windows socket-reset risk.
- Focused engine tests and five canonical/user-field route tests passed.
- The full 319-test suite encountered the previously recorded intermittent
  Windows `WinError 10053` in the geometry Origin/size HTTP test; the
  focused test passed in isolation and in route-limit checks. This OS-level
  trigger remains unconfirmed and is not treated as a software PASS until
  the complete suite passes without error.

### 2026-12-01 — HTTP reliability root-cause investigation

- Reproduced `WinError 10053` under a 100-run stress of the same-origin
  geometry/jobs rejection tests: 10 failures in the first stress batch and
  13 failures in the trace-capture batch. Failures occurred on both
  missing/invalid Origin and oversized/normal POST request paths.
- Root-cause candidate confirmed as incomplete HTTP lifecycle handling:
  rejected POST handlers returned JSON over HTTP/1.0 while leaving
  unread request bodies and connection reuse semantics implicit.
- Added bounded request-body draining for early POST rejection and set every
  JSON response to `Connection: close`/`close_connection=True`.
- Repeat verification: 100/100 runs of the two rejection tests passed.
- Focused local-platform suite: 37 tests passed in 11.657 s.
- Full target suite: 319 tests passed in 38.060 s.
- This evidence demonstrates application-level lifecycle reproducibility and
  repair, but it does not claim an OS/kernel absence of future socket errors;
  continued 100-run repetitions and production-like long-lived load remain
  appropriate.

### 2026-12-01 — Geometry Core first vertical workflow

- Added duplicate-to-edit controls to the read-only assembly inspector.
  Editing is numeric for selected-magnet center, dimensions, and global
  magnetization. The canonical reference remains immutable.
- Added revision undo/redo/reset and validation through
  `POST /api/v1/geometry/validate`. Only the backend-validated revision becomes
  active display and field geometry.
- Field Explorer requests now include the active working geometry; omitting
  it retains the canonical fixed geometry. The browser does not implement
  magnetic field equations.
- Live browser verification passed: editor displayed, geometry validation
  returned `user-21b9108e2ee01f31`, undo/redo state changed, reset restored
  the canonical reference, the XY field returned 625 cells, and no
  JavaScript console/page errors occurred.
- Browser save/load, persistent snapshots, magnet add/remove, rotation editor,
  and redo history across reload are not implemented yet.

### 2026-12-01 — Immutable geometry snapshot save/load

- Added content-addressed `POST /api/v1/geometry/snapshots` and
  `GET /api/v1/geometry/snapshots/{sha256}` routes. Saved payloads are strict
  canonical schema JSON, stored by validated geometry SHA-256, and atomically
  written inside `results/geometry-snapshots`.
- Snapshot save/load is immutable: loading a hash verifies the filename and
  stored geometry SHA-256 before activation. The canonical reference remains
  separate and unchanged.
- Added browser Save snapshot and Load snapshot controls. Live verification
  saved digest `663639cd25aef232da50a0998c1b94b0ab1faacd7408056c4fe71f65ed3f464e`,
  reloaded it after reset, calculated 625 XY field cells, and produced no
  JavaScript or page errors.
- Focused snapshot/helper/HTTP tests passed. Full target suite: 321 tests.
- Figma integration was not found in the repository or available tool state;
  no Figma claims or integration were implemented.
- Remaining Phase 1 items: magnet add/remove/duplicate-at-record level,
  full 3D orientation/axis editing, persistent undo/redo history, and export
  migration/version controls.

### 2026-12-06 — Coupled pairwise interaction and cross-plane field UI

- Added `interaction_analysis` to the Python multi-magnet engine and
  `GET/POST /api/v1/interaction/analysis` local routes. The canonical assembly
  produces 240 directed pair records for 16 affected/source combinations.
- Individual records expose external field, magnitude, projected parallel
  field and transverse field at each magnet center. Pair records expose source
  magnet, affected magnet, exact center location, status and source field.
- Explicit evidence boundary: no torque, interaction energy, mutual
  demagnetization or magnetization response is modeled. Unsupported surface/
  interior source observations are returned as explicit status, never NaN.
- Added a live Magnet Interactions browser tab backed only by the API.
- Added XY/XZ/YZ plane selection to Field Explorer. XY at z=0 and exterior
  XZ/YZ fixed planes at x/y=0.020 m were browser-verified at 625 rendered
  cells each; no JavaScript/page errors occurred.
- Final target suite: 325 tests passed in 37.115 s.
- Remaining first-research blockers: real measurements, real receiving-magnet
  transfer data, experimental uncertainty, real FEM/multi-magnet comparison,
  and magnetization-response evidence.

### 2026-12-06 — Target-field inverse-design workflow

- Added `inverse_design.py` with a vector-target objective and one-angle-per-
  magnet coordinate/differential-evolution solvers for the canonical ring
  parameterization. The objective uses actual finite-prism superposition and
  reports RMSE, relative metric only for nonzero targets, magnitude error,
  residual vectors and the 16 angle mapping.
- Added bounded async `POST /api/v1/inverse-design/solve` and
  `GET /api/v1/inverse-design/jobs/{job_id}` routes. The local 202 job pattern
  prevents HTTP timeout/disconnect for the 16-magnet solver.
- Added browser Inverse Design controls for target Bx/By/Bz, method and seed.
  Browser verification returned 16 angle cards and a simulated result with
  vector RMSE `2.928285341751551e-4 T`; no console/page errors occurred.
- Relative vector errors are `null` for target magnitudes below `1e-12 T`;
  they are not fabricated or extrapolated through a zero-target division.
- Calibration, real transfer, independent measurement validation, nonlinear
  material response and real experimental inverse-design success remain
  BLOCKED/UNVALIDATED. This implementation is numerical simulation only.


### 2026-12-23 — Final virtual laboratory UI integration

- Created the user-authorized working branch `ui/final-virtual-laboratory-20261223`
  from mechanical geometry HEAD `07776ef1c1e9a55e696a87a813614759e4c5fecb`.
- Kept the existing static HTML/CSS/JavaScript + Three.js + Vercel Python API
  architecture; no framework migration or scientific engine replacement.
- Added navigable Magnetic Gear, Fluid Dynamics, Mechanical/Thermal, Materials/
  Quantum, Electrical/Control, System Integration and Calculation Trace workspaces.
- Added transparent IMPLEMENTED / CONNECTED / DESIGN PREVIEW / UNAVAILABLE
  states. Only the existing field and Halbach endpoints are marked connected.
- Added auditable equation-only browser calculators for incident wind power,
  rotational mechanical power, DC terminal power and ideal CMG kinematics.
  These calculators do not claim BEM, CFD, FEM, torque, converter, MPPT or
  coupled system solutions. System efficiency remains withheld.
- Added browser smoke assertions for navigation, module presence and the four
  equation calculators. Test execution and responsive screenshots remain to be
  verified in a browser-capable runner; GitHub API access alone cannot report a
  local working-tree status or produce screenshots.
