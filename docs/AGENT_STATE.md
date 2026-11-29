# Agent state

**Snapshot date:** 2026-11-29
**Authorized branch:** `virtual-lab-development`
**Protected branch:** `main`
**Verified starting commit:** `0098bf6e679a3716d9d9b57aecb4e4a022baba17`
**Verified implementation commit:** `6c6d0c33b185446c043d63696523d729cf46aec1`

## Completed this cycle

- Integrated optional full joint-covariance propagation into same-specimen held-out evaluation. Input variables bind exactly to the frozen three-component parameter vector and selected validation/test coordinates; fitted covariance and supplied CSV position-sigma marginals are checked.
- Added optional fixed-geometry generalized least squares to dipole and uniform-prism calibration. Cholesky whitening uses a supplied positive-definite full B-field covariance, and the fit artifact records the covariance file hash, source, provenance, ordered calibration IDs and correlated chi-square diagnostics.
- Bound calibration covariance specifications to the source CSV hash, exact calibration row IDs/order, exact field values and Bx/By/Bz ordering. Existing diagonal-sigma behavior is unchanged when the option is not supplied.
- Bounded both covariance JSON inputs to 4 MiB; bounded joint evaluation and GLS calibration to 64 points/rows; bounded joint Monte Carlo to 10,000 samples.
- Updated the uncertainty, assumptions, project-state, roadmap, validation, decision, README and changelog records. The implementation and technical-document updates are committed at `6c6d0c33b185446c043d63696523d729cf46aec1`.
- Full Windows suite: 269 tests passed in 54.698 s. Focused engine (24), prism-fit (4), CLI (17) suites also passed. `git diff --check` passed.
- All new workflow inputs and assertions use synthetic software fixtures. No real measurement covariance, A/B transfer evidence, laboratory validation or new FEM result was produced.

## Changed implementation and evidence paths

- `src/mithalbach/linear_fit.py`
- `src/mithalbach/dipole.py`
- `src/mithalbach/prism_fit.py`
- `src/mithalbach/workflow.py`
- `src/mithalbach/cli.py`
- `tests/test_engine.py`
- `tests/test_cli.py`
- `README.md`
- `CHANGELOG.md`
- `docs/DECISIONS.md`
- `docs/PROJECT_STATE.md`
- `docs/ROADMAP.md`
- `docs/SCIENTIFIC_ASSUMPTIONS.md`
- `docs/UNCERTAINTY_ENGINE.md`
- `docs/VALIDATION_MATRIX.md`
- `docs/AGENT_STATE.md` (this checkpoint update)

## Commands and results

- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_engine.py` — 24 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_prism_fit.py` — 4 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_cli.py` — 17 passed.
- `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` — 269 passed in 54.698 s.
- `git diff --check` — passed before commit.
- The target-laptop pilot remains the separate evidence artifact `docs/evidence/target-machine-benchmark-2026-11-29.json`, recorded on its own prior commit. It completed six non-FEM workloads; FEM was explicitly skipped because Gmsh/GetDP were unavailable.

## Scientific scope and limitations

- The GLS estimator assumes a field model linear in its three fitted parameters, fixed geometry, and a known positive-definite covariance. It rejects singular covariance rather than silently regularizing it. The parameter covariance is conditional on those inputs and is not rescaled by reduced chi-square.
- Existing `calibration_fit_metrics` remain component-wise diagnostics; the correlated GLS chi-square is reported separately. Neither fitting path includes uncertain probe positions, geometry, sensor calibration or model discrepancy.
- Joint prediction propagation is not enabled for A-to-B transfer. Caller-provided source labels and provenance references are not independently authenticated.
- All new covariance examples are synthetic; experimental-validation criteria remain pending real measurements and traceable uncertainty budgets.
- The local browser API remains fixed-config and aggregate-metric-only; spatial field maps are not implemented.

## Next highest-priority task

Design and independently test a justified errors-in-variables calibration method before adding position/geometry uncertainty to the fit. In parallel, obtain traceable real calibration/validation and sensor-covariance inputs when laboratory access is available. Preserve the existing split protections and do not present synthetic covariance as measured evidence.

At resume, check `git branch --show-current`, `git rev-parse HEAD`, and `git status --short --branch`; the state-record commit may be a metadata-only descendant of the implementation commit above.
