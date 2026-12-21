# MITHalbach master system audit

**Audit date:** 2026-11-29  
**Worktree:** `[local path]`  
**Branch / HEAD:** `virtual-lab-development` / `efbe12c95d17d573f48ef792c06768ceb44a1738`  
**Scope:** Current repository source, tests, project documentation, local platform and UI.  
**Method:** Source/document inspection plus recorded P0 evidence and target-Windows execution for the v1 API/performance work. Current worktree contains uncommitted P0 and current-cycle changes; no user changes were reset or overwritten.

This is the living requirement-to-evidence map. Status applies only to the
declared software capability and evidence below; it does not imply that
simulation agrees with a physical magnet.

## Executive assessment

MITHalbach has a comparatively broad Python research engine: finite-magnet
solvers, calibration and transfer workflows, residual/uncertainty analyses,
multi-magnet superposition, Halbach metrics and heuristic optimizers, and a
staged FEM pipeline. The latest P0 work adds a canonical fixed geometry
snapshot and a bounded analytic spatial-field endpoint.

The local browser application is still a fixed-example research dashboard, not
a complete virtual laboratory. It now includes a read-only perspective SVG
assembly loaded from the versioned backend geometry endpoint and a bounded XY
field view. It has no user-editable or persistent geometry, user-geometry field
calculations, non-XY cross-sections, arbitrary point queries, or scan history.
The job worker has bounded execution and safe errors but is in-memory and lacks
cancellation/restart recovery. Research data, generated result artifacts, and
reports are file-based rather than a unified experiment/workspace database.

**Next high-value foundation:** add immutable user-geometry save/load and
editing on top of the validated contract, then connect those geometries to the
authoritative bounded field engine while preserving the canonical reference.
Extend the fixed-config XY view to other cross-sections and profiles without
claiming experimental validation.

## Requirement audit

| Requirement | Status | Current implementation and evidence | Gap / risk | Priority and completion criterion |
|---|---|---|---|---|
| Dipole model and far-field baseline | PARTIAL | `dipole.py`; `tests/test_engine.py`, `tests/test_prism.py`; CLI workflows | Validated software model but no real specimen accuracy claim; domain and singular-point behavior need remain explicit | P2: independent checks cover axes, scaling, singularity, and far-field against the prism |
| Uniformly magnetized finite-prism analytic solver | PARTIAL | `prism_analytic.py`; `tests/test_prism_analytic.py`, stress tests | Exterior uniform-M model does not model nonlinear material response or real-magnet demagnetization | P1: preserve documented assumptions and independent convergence matrix |
| Surface and volume numerical formulations | PARTIAL | `prism.py`, `prism_volume.py`; solver cross-check docs and tests | Numerical agreement is only for declared methods/cases; shared physical assumptions remain | P1: maintain numerical gates and add cases only with independent reference |
| Coordinate transforms and magnet geometry | PARTIAL | `multimagnet.py`, `halbach.py`, `canonical_geometry.py`; 16-magnet/two-ring regression | Canonical snapshot serves the fixed reference only; user-editable immutable geometry records and round-trip API are absent | P1: editable geometry schema, round-trip and equal-field regression |
| Multi-magnet superposition | PARTIAL | `multimagnet.field`, `field_contributions`, overlap guard; `tests/test_multimagnet.py` | Mutual demagnetization/material interaction is explicitly absent; no measured combined-field evidence | P1: selected multi-magnet FEM and physical comparisons; retain model limitation |
| Pairwise fixed-magnetization interaction | IMPLEMENTED / UNIT_TESTED | `multimagnet.interaction_analysis` and `/api/v1/interaction/analysis` return 240 directed canonical pair records, individual external fields and parallel/transverse projections; browser inspection tab | Torque, interaction energy, material response and mutual demagnetization are not modeled; no experimental or FEM pair validation | P1: add sensitivity and torque/energy only after a documented constitutive model is available |
| Halbach regions and metrics | PARTIAL | `halbach.py`, `halbach_metrics.py`; independent scalar-formula test and P0 live replay | η/Hrel are reproducible; physical target/leakage interpretation still depends on chosen region definitions | P1: user-editable region config only after API/model validation |
| Halbach optimization and robustness | PARTIAL | `optimization.py`; `tests/test_optimization.py`; documented coordinate/multistart/differential-evolution and Monte Carlo | Algorithms are heuristics, not certified global optimization; tolerance distributions are assumptions absent measured data | P2: fixed budgets, multiple seeds, Pareto retention and higher-resolution finalist checks |
| Calibration and parameter estimation | PARTIAL | `data.py`, `linear_fit.py`, `prism_fit.py`, `workflow.py`, `cli.py`; engine/CLI tests | CLI workflows exist; browser integration and measured uncertainty/covariance inputs are incomplete | P1: connect provenance-bound data selection to an analysis workspace |
| GLS and EIV | PARTIAL | `linear_fit.py`, `errors_in_variables.py`; `tests/test_linear_fit.py`, `tests/test_errors_in_variables.py` | Software mathematics tested with synthetic covariance; no characterized sensor/geometry covariance from experiment | P1 / EXPERIMENT REQUIRED for real covariance claims |
| Held-out validation and no-refit transfer | PARTIAL | `workflow.py`, specimen/split guards, `model_comparison.py`; virtual workflow tests | Workflow exists; no physical A/B dataset or experimentally supported transfer result | EXPERIMENT REQUIRED: frozen A model evaluated on separately characterized B data |
| Residual and uncertainty analysis | PARTIAL | `residuals.py`, `uncertainty.py`, `joint_uncertainty.py`, plotting modules | Supported numerical propagation and synthetic correlations; real source distributions and model discrepancy are incomplete | P1: measured source schema when data arrives; retain synthetic labeling |
| FEM pipeline | PARTIAL | `fem_case.py`, `fem_backend.py`, `fem_validation.py`; docs record actual Gmsh/GetDP and four-level evidence for one axis-aligned cube | Current audit did not rerun or inspect those artifacts; no rotated, multi-magnet or target-laptop FEM evidence | P1: reproduce evidence at current code and extend only to selected justified cases |
| Canonical geometry API | PARTIAL | `GET /api/v1/geometry/reference`, `POST /api/v1/geometry/validate`, immutable SHA-256 snapshot save/load and field/interaction integration; schema v1 strict checks | No browser magnet add/remove/full rotation/persistent undo; no material record | P1: complete geometry editor and export/migration history |
| Spatial field backend | PARTIAL | `/api/v1/field/samples` plus legacy alias; direct engine equality; deterministic request/config hashes; engine source hash; max 4096 | Synchronous fixed geometry; no streaming/cache/jobs; profile is one request on one Windows machine | P0 current: preserve contract; later add chunked/job API only if workload and UI require it |
| Calculation jobs and persistence | PARTIAL | `local_platform.py`: single worker, one waiting slot, 100 in-memory job entries and 100 retained result JSON files; UI distinguishes failed/404/timeout | Job history metadata lost at restart; no cancellation or resumability; no durable indexed result retrieval | P1: persistent job state, cancellation semantics and bounded restart recovery |
| 3D Assembly Lab | PARTIAL | `dashboard.html` renders the versioned reference and validated editable revisions as a perspective SVG scene with dimensions, rotations, arrows, selection, orbit/pan/zoom, undo/redo/reset and immutable snapshot save/load | No browser magnet add/remove/full rotation; persistent undo/redo history and migration/export remain incomplete | P1: complete numeric/axis editing and snapshot reload history |
| Field Explorer UI | PARTIAL | `dashboard.html` requests bounded v1 XY/XZ/YZ samples for |B|, Bx, By and Bz; browser verified 625 cells on each canonical exterior plane | No XZ/YZ difference maps, line profiles, arbitrary probe endpoint or persisted browser automation | P1: profiles, arbitrary probe and scan history |
| Virtual Hall probe | PARTIAL | Click selection reports the exact coordinates and B components of a backend grid sample; output is explicitly simulated | Probe is discrete to the current grid; no arbitrary point endpoint, orientation, or scan history | P1: add bounded point-query API with calculation provenance and editable probe coordinates |
| Measurement ingestion and provenance | PARTIAL | CSV schemas/loaders, metadata validation and SHA-256 manifests in `data.py` / `provenance.py` | No interactive ingestion, immutable dataset registry, or complete sensor identity/calibration model | P1: versioned ingestion package with raw-file hashes and validation report |
| Research history / reproducibility | PARTIAL | CLI reports, manifests, fixed-job JSON result artifacts, configs and provenance docs | No searchable workspace, comparisons, replay UI, or durable relationships between runs/data/geometry | P2: local indexed research store with immutable run inputs and export |
| Frontend quality/accessibility | NOT VERIFIED | Live local browser verified Field Analysis loading, 625-cell rendering, and click-to-read at (0,0,0) m | No systematic keyboard, screen-reader, browser compatibility, or visual test evidence | P2: add repeatable browser E2E and accessibility checks |
| Local security | PARTIAL | Loopback bind, strict Host/Origin checks, bounded JSON, fixed paths, CSP and regression tests in `local_platform.py` | Prototype is not authentication; shared local machine threat remains; no independent current security review of new v1 route | P1 before uploads, arbitrary geometry storage, remote access or multi-user use |
| Packaging / offline install | PARTIAL | `pyproject.toml` exposes NumPy-only core and `mithalbach` CLI; installation docs support Windows | This session verified source import, not clean install from a fresh environment; UI is inline and fixed | P2: exact-head clean install and reproducible local application launch |
| Resource limits / 8 GB operation | PARTIAL | API max grid 4096; analytic grid request profiled at 154.95 ms, 860,624-byte response, 46.15 MiB peak working set on 7.70 GiB Windows host; vectorized prism evaluation | One workload/host only; no thermal/power sampling, concurrency or broader solver profile; no cancellation | P1: measure broader representative workloads and set preregistered operational limits |
| Tests / CI / evidence | PARTIAL | Target runner import pinning; P0 baseline 297 tests; v1 added route/hash/equivalence tests; current-cycle full-suite result is recorded in `AGENT_STATE.md` | No current exact-head CI evidence; not all browser/restart/long-job flows have integration coverage | P2: E2E and evidence-ledger population; preserve exact local runner evidence |

## Prioritized dependency plan

| Order | Work package | Why / dependency | Exit criteria |
|---:|---|---|---|
| 1 | Spatial API v1 and measurement | The engine and sampling cap already exist; a stable contract is prerequisite to any real visualization | Versioned schema, backward-compatible route, deterministic config/calculation hashes, explicit frame/order/units/provenance, direct engine tests, max-grid resource measurement |
| 2 | Geometry serialization/edit API | A validated schema now separates user geometry from the canonical reference | Add immutable save/load and UI editing; validate actual field calculations against the same geometry |
| 3 | Backend-driven 3D Assembly Lab | Depends on geometry schema | Read-only perspective scene is implemented against the versioned API; extend with immutable user snapshots and guarded editing without mutating the reference |
| 4 | Field Explorer | Initial fixed XY slice is connected to v1 API | XY/XZ/YZ slices, values/units, component/magnitude layers, profiles and bounded resolution controls |
| 5 | Virtual probe and scan history | Discrete grid-sample selection is available | Arbitrary bounded point queries, probe orientation/scan history, provenance and no “real sensor” label |
| 6 | Halbach/optimization and analysis integration | Existing CLI engines must be surfaced without changing scientific definitions | Real backend jobs, constraints, reproducibility, failure state, uncertainty/model limitations |
| 7 | Research workspace | Depends on stable geometry/job/data identities | Durable indexed records, run replay, comparisons, report export and provenance |
| 8 | Experimental readiness | Software cannot generate missing measurements | Ingestion/protocol complete; measured calibration, held-out, transfer, combined magnet and Halbach evidence from real sources |

## Audit boundaries

- The P0 closure record in `docs/P0_STABILIZATION.md` is reused for η/Hrel,
  gradient, Python import, Origin repeat and prior API equality; it is not
  silently presented as new evidence.
- The displayed browser tab at `127.0.0.1:8766` timed out during page inspection.
  UI findings above therefore come from current checked-in/uncommitted HTML
  source, not a live-browser screenshot.
- Historical FEM reports are scoped to their documented commit, mesh case and
  physical assumptions. This audit did not infer new FEM execution.
- No real experimental validation, measured covariance, or no-refit transfer
  success is claimed.
