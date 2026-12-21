# MITHalbach evidence ledger

## Ledger metadata

- **Ledger ID:** `MITH-virtual-lab-foundation`
- **Milestone:** P0 closure and first versioned spatial-field contract
- **Branch:** `virtual-lab-development`
- **Worktree:** `[local path]`
- **Baseline HEAD:** `efbe12c95d17d573f48ef792c06768ceb44a1738`
- **Date:** 2026-12-06
- **Scope:** Software and numerical-method evidence only; no physical
  experimental claim is approved by this ledger.

## Claim register

| Claim ID | Exact claim | Evidence label | Evidence | Limitations | Status |
|---|---|---|---|---|---|
| C-001 | The target worktree imports its own `mithalbach` package under the target runner | UNIT_TESTED | `tests/test_environment.py`; `scripts/run_target_tests.py` prints executable and module path | A different checkout's `src` exists later on ambient `sys.path`, but current discovered modules resolved to target worktree | PASS |
| C-002 | The canonical fixed example produces 16 unique magnets across two eight-magnet rings | UNIT_TESTED | `canonical_geometry.py`; `LocalPlatformHTTPTests.test_geometry_endpoint_returns_canonical_16_magnet_snapshot` | Fixed example snapshot only; not an editable geometry store | PASS |
| C-003 | The recorded default η and Hrel follow the implemented weighted definitions | NUMERICALLY_CROSS_CHECKED | `halbach_metrics.py`; independent scalar-formula test; canonical config replay with order 8 and `(2,8,2)` resolution | Depends on the declared target/leakage regions and prescribed uniform magnetization | PASS |
| C-004 | Central finite differences converge to the independent point-dipole Jacobian on the documented reference point | NUMERICALLY_CROSS_CHECKED | `tests/test_halbach.py::test_dipole_finite_difference_gradient_converges_to_reference_formula`; `docs/P0_STABILIZATION.md` convergence table | Numerical test point and analytical dipole only; not experimental accuracy | PASS |
| C-005 | The spatial sampling endpoint returns values from the existing analytic multi-magnet field engine | UNIT_TESTED | `tests/test_local_platform.py::test_spatial_field_endpoint_returns_backend_calculated_components`; prior 18-point direct engine comparison | Direct API-to-engine agreement is an integration check, not an independent prism-equation validation | PASS |
| C-006 | `/api/v1/field/samples` adds version and provenance metadata while preserving `/api/field/samples` | UNIT_TESTED | v1 response, repeatable calculation digest, and compatibility-route regression tests; full target runner | Local fixed-configuration endpoint; no user geometry, persistence or asynchronous job | PASS |
| C-007 | The bounded spatial API supports no more than 4096 field samples per response | UNIT_TESTED | `validate_field_payload`; API rejection test for 32×32×32 | A maximum-allowed request still requires runtime/working-set profiling on target hardware | PASS |
| C-008 | HTTP rejection and oversized-body lifecycle no longer reproduce WinError 10053 in focused or repeated stress runs | UNIT_TESTED | Repeated same-origin/geometry rejection tests passed 100/100 runs; full suite passed 325 tests after bounded body draining and `Connection: close` lifecycle changes | It does not prove that all future Windows socket failures are impossible or identify every OS/network trigger | PASS (SOFTWARE LIFECYCLE) |
| C-009 | The stated idealized single-cuboid FEM mesh/domain convergence evidence exists | FEM_CONVERGED (documented prior evidence) | Historical artifact/run details in `docs/VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md` and `docs/VIRTUAL_LAB_COMPLETION_SCORECARD.md` | Evidence is for one axis-aligned idealized cube and an earlier assessed revision; this session did not re-download/reinspect solver artifacts | NOT REVERIFIED HERE |
| C-010 | MITHalbach predictions are experimentally validated for real magnets or a Halbach assembly | EXPERIMENTALLY_VALIDATED | No qualifying data or artifact | Requires real characterized specimens, sensor calibration, held-out acquisition and analysis | BLOCKED / EXPERIMENT REQUIRED |
| C-011 | The browser field view renders field values returned by the bounded Python spatial API and reports a selected sample's components | BROWSER_INTEGRATION_TESTED | Local loopback browser: 25×25 XY display plus later XY/XZ/YZ 625-cell plane checks; evidence shown as `SIMULATED_SPATIAL_FIELD` | Discrete grid and fixed exterior planes; manual browser verification, no persisted browser automation; simulation only | PASS (SOFTWARE INTEGRATION) |
| C-012 | Platform tests release every rejected HTTP response after status verification | UNIT_TESTED | `tests/test_local_platform.py`; 10 repeats each of non-JSON and same-origin rejection tests; final `python scripts/run_target_tests.py` passed 301 tests | Does not prove the exact OS-level cause of the earlier intermittent `WinError 10053` | PASS (TEST RESOURCE CLEANUP) |
| C-013 | Geometry API v1 validates user configurations, persists immutable snapshots and round-trips field calculations | UNIT_TESTED | `tests/test_local_platform.py` geometry contract, snapshot save/load and field integration route tests | No browser add/remove/rotation or persistent undo/redo across reload | PASS (SOFTWARE CONTRACT) |
| C-014 | Fixed-magnetization pairwise interaction analysis distinguishes all canonical directed source/affected pairs | UNIT_TESTED | `tests/test_multimagnet.py` canonical 240-record count and direct source-field equality; `/api/v1/interaction/analysis` HTTP tests | Fixed prescribed magnetization, no demagnetization, torque, interaction energy or nonlinear material response | PASS (SOFTWARE CONTRACT) |
| C-015 | Field Explorer renders backend XY/XZ/YZ exact-plane samples and keeps component/provenance labels | BROWSER_INTEGRATION_TESTED | Live loopback browser: XY, XZ and YZ each returned 625 rendered cells; no JavaScript/page errors; no mock field values | Exterior fixed planes only; no arbitrary line profile, cross-plane difference or real sensor evidence | PASS (SOFTWARE INTEGRATION) |
| C-016 | Target-vector inverse design computes a reproducible 16-angle finite-prism result | UNIT_TESTED / BROWSER_INTEGRATION_TESTED | `tests/test_inverse_design.py`, async `/api/v1/inverse-design/*` test and live browser result; vector RMSE is reported as a software metric | Heuristic coordinate/DE search, fixed uniform magnetization, no calibration, global-optimum proof or experimental validation | PASS (SOFTWARE CONTRACT) |

## Run records

### R-2026-11-29-P0 — target Windows suite

- **Command:** `python scripts/run_target_tests.py`
- **Result:** 297 tests passed in 52.977 s (P0 closure before v1 API additions).
- **Python:** `[local path]`
- **Package:** `[local path]`
- **Evidence:** target-worktree output in the P0 closure session; exact current
  source at HEAD plus local P0 modifications.
- **Limit:** This run did not include the two new v1 API regression tests.

### R-2026-11-29-SPATIAL-V1-INITIAL — API regression and full suite before vectorization

- **Command:** `python scripts/run_target_tests.py --help` (the repository
  runner does not parse command-line flags and therefore ran the full suite).
- **Result:** 299 tests passed in 55.901 s; 0 failures, 0 errors.
- **Python:** `[local path]`
- **Repository/test root:** `[local path]` and its `tests`.
- **Imported module:** `[local path]`
- **Limit:** The command was invoked with an unnecessary `--help`; it was
  ignored by the current runner. This run preceded the analytic solver
  vectorization; the clean post-vectorization suite is recorded below.

### R-2026-11-29-GRADIENT — independent dipole derivative

| h (m) | Absolute Frobenius error (T/m) | Relative Frobenius error |
|---:|---:|---:|
| 1e-3 | 1.910971503518e-9 | 6.671634932047e-4 |
| 3e-4 | 1.720147679350e-10 | 6.005425682539e-5 |
| 1e-4 | 1.911301899676e-11 | 6.672788419968e-6 |
| 3e-5 | 1.720174505421e-12 | 6.005519338441e-7 |
| 1e-5 | 1.911319617707e-13 | 6.672850277634e-8 |
| 3e-6 | 1.719864525500e-14 | 6.004437128232e-9 |
| 1e-6 | 1.907506294702e-15 | 6.659537102150e-10 |
| 3e-7 | 1.698079891088e-16 | 5.928382028688e-11 |
| 1e-7 | 2.451945792698e-16 | 8.560298869939e-11 |

The decreasing-step error bottoms around `3e-7 m`; the increase at `1e-7 m` is
consistent with roundoff/cancellation. This is a mathematical/numerical check,
not measured field accuracy.

### R-2026-11-29-API-METRICS

- API/direct engine comparison: 18 points; x and y each span `[-0.02,0.02] m`
  with 3 samples, z spans `[-0.001,0.001] m` with 2 samples. Bx, By, Bz and
  |B| each had maximum absolute difference `0 T` and relative-to-peak
  difference `0`.
- Default metric replay: target and leakage means were respectively
  `0.025484655102276262 T` and `0.0036519379356393824 T`; volumes were
  `1.0053096491487338e-5 m³` and `7.037167544041139e-5 m³`; integrals were
  `2.5619969679545837e-7` and `2.569929911353406e-7 T·m³`; η was
  `0.9969131674121632`; Hrel was `0.0308732189765423`.
- The mean ratio is `6.97839217`; multiplying by target/leakage volume ratio
  gives η. Hrel implies weighted target magnitude standard deviation
  `7.86793337514231e-4 T`.
- Limit: fixed illustrative configuration, no experimental interpretation.

### R-2026-11-29-SPATIAL-MAX-GRID — target Windows profile

- **Host:** Windows, 7.70 GiB RAM, Intel Core i5-1135G7, 8 logical processors.
- **Request:** v1 API, fixed canonical geometry, 16×16×16 = 4096 samples;
  x/y ranges [-0.02,0.02] m and z range [-0.002,0.002] m.
- **After vectorization:** 154.95 ms wall time (109.14 ms engine calculation),
  860,624-byte response, 46.148 MiB process peak working set and 7.551 MiB
  increase over the pre-request peak.
- **Before vectorization:** same grid took 12,082.98 ms wall time
  (12,035.91 ms engine), 860,623-byte response, 46.449 MiB peak working set,
  7.699 MiB above the pre-request peak.
- **Observed change:** about 78× end-to-end speed improvement, with no material
  increase in measured working set. `cProfile` attributed 14.057 s of a
  16.727 s profiled direct-engine call to 65,536 scalar `geometry_tensor`
  evaluations.
- **Scalar comparison:** at 128 deterministic grid points across all 16
  magnets, vectorized outputs matched the retained scalar tensor sum exactly:
  maximum absolute component difference `0 T`, relative-to-peak `0`.
- **Limit:** one local machine and one request; not a concurrency, thermal,
  battery, or full application benchmark.

### R-2026-11-29-SPATIAL-OPT-FOCUSED

- **Command:** `python -m unittest tests.test_prism_analytic
  tests.test_prism_stress tests.test_multimagnet tests.test_local_platform -v`
- **Result:** 51 tests passed in 7.954 s after vectorization.
- **Coverage:** scalar-tensor comparison, rotation, surface/exterior limits,
  scale/far-field checks, superposition, API v1 route/hash/bound/equality and
  local-platform security/job regressions.

### R-2026-11-29-SPATIAL-OPT-FULL

- **Command:** `python scripts/run_target_tests.py`
- **Result:** pending final post-vectorization full-suite execution.

## Assumption and external-dependency register

| ID | Assumption / dependency | Status |
|---|---|---|
| A-001 | Prism magnets have prescribed uniform magnetization; mutual demagnetization is outside the multi-magnet model | Documented model assumption |
| A-002 | Default Halbach config dimensions and magnetization values are planned/example values, not measured specimen properties | Explicitly labeled `PLANNED_PLACEHOLDER` |
| A-003 | GLS/EIV and robustness synthetic covariance tests do not represent measured instrument uncertainty | No real covariance supplied |
| D-001 | Physical held-out and no-refit transfer require characterized real magnets and traceable measurements | External experiment required |
| D-002 | Rotated/multi-magnet FEM and target-hardware performance need new evidence | Not inferred from historic single-cuboid FEM or small-grid API checks |

## Contradictions and failures

| ID | Finding | Competing explanation / evidence | Resolution |
|---|---|---|---|
| F-001 | One earlier same-origin request failed with Windows `WinError 10053`; three then 10 focused repetitions passed | Test previously left `HTTPError` response streams unclosed; closing both is a minimal resource cleanup. OS-level trigger was not captured | Regression test keeps exact 403 checks, closes both response objects; retain uncertainty about the original OS event |

## Review rule

Evidence labels are scoped to the claim and exact code/input. Passing software
tests never promotes a simulated field to calibrated, held-out-validated,
FEM-verified beyond its declared case, or experimentally validated evidence.
