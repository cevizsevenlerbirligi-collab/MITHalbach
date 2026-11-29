# Agent State: Virtual Laboratory Foundation

Date: 2026-11-29

## Capability audit (source-grounded)

- **Frontend:** `src/mithalbach/dashboard.html` is a single static HTML/CSS/JavaScript page served by `local_platform.py`. Before this increment its viewport was hard-coded SVG, geometry facts were fixed strings, field-map content stated that spatial samples were unavailable, and the existing run controls submitted only resolution/action values.
- **HTTP API:** `src/mithalbach/local_platform.py` provides an IPv4-loopback-only `HTTPServer`, strict JSON parsing, exact Host/Origin validation, request-size limits, a one-worker/one-queued-job pipeline and bounded result retention. Before this increment `/api/jobs` supported only fixed repository example config and bounded aggregate Halbach metrics.
- **Geometry/scientific engine:** `halbach.py` generates ring magnets including centres, orientation matrices and magnetization vectors; `multimagnet.py` validates oriented cuboids, rejects overlaps and superposes the existing prism solvers. `prism_analytic.py` is the analytic exterior field solver. `workflow.py`, optimization/FEM/calibration/residual/uncertainty modules provide research capabilities, but they were not exposed through the browser API.
- **Evidence/data:** `config/halbach.example.json` marks its values `PLANNED_PLACEHOLDER`; repository data folders contain templates but no sourced experimental measurements. No experimental validation may be inferred.

## Implemented foundation

- Added strict ring-geometry validation and `GET/POST /api/geometry`; the API calls the existing Python generator and overlap validation and returns JSON SI geometry/magnetization vectors.
- Added `POST /api/field` for XY/XZ/YZ point grids and `POST /api/probe` for point Bx/By/Bz/|B| readings. Both call the existing analytic finite-prism superposition engine. Sampling is capped at 1024 points; requested solver selection is not exposed.
- Replaced the schematic viewport with a native, offline Canvas2D projected-cuboid view that consumes backend geometry, draws the returned magnetization vectors, supports orbiting and selection/inspection. Added ring-level editor, backend-sampled |B| heatmap/profile and a virtual XYZ probe.
- Preserved the legacy `/api/jobs` operation and its 8 KiB input cap; its aggregate metrics still use fixed example config. Geometry edits are browser-memory only.

## Exact files changed

- `src/mithalbach/local_platform.py`
- `src/mithalbach/dashboard.html`
- `tests/test_local_platform.py`
- `docs/LOCAL_PLATFORM.md`
- `docs/ROADMAP.md`
- `docs/PROJECT_STATE.md`
- `docs/AGENT_STATE.md`

## Verification evidence

- `python -m pip install -e .` ? passed; installed the declared NumPy runtime dependency after the environment initially lacked it.
- `$env:PYTHONPATH='src'; python -m unittest discover -s tests -p test_local_platform.py -v` ? 26 tests passed, including HTTP geometry/field/probe integration and probe-vs-grid engine agreement.
- `$env:PYTHONPATH='src'; python -m unittest discover -s tests -v` ? 260 tests passed in 49.525 seconds.
- `python -m py_compile src\mithalbach\local_platform.py tests\test_local_platform.py` ? passed.
- Extracted inline script passed `node --check`; all dashboard DOM IDs were unique.
- Live browser run against `http://127.0.0.1:8766/`: `/api/health` returned 200; initial geometry showed 16 generated magnets; a 25x25 XY grid returned 625 backend samples with actual |B| range 1.5489e-4 to 9.2409e-2 T; the virtual probe at origin returned Bx 2.4176828e-2 T, By -5.4210109e-20 T, Bz 0 T; changing one ring count from 8 to 9 was accepted and returned 17 magnets. These are software-generated simulation outputs, not measurements.
- `git diff --check` ? passed.

## Limitations and next gates

- Editable parameters are ring-level. Per-magnet arbitrary translation/rotation, persistent save/reload, history/provenance, workspace comparison and exports are not implemented.
- Canvas2D provides a lightweight projected-cuboid renderer and orbit/selection, not a full CAD/WebGL engine or Boolean solids.
- Existing aggregate job metrics remain tied to the fixed example config; user geometry currently affects geometry visualization, field grids and probe readings, not that legacy job.
- Field and probe are analytic, assume prescribed uniform magnetization and do not model mutual demagnetization/material nonlinearity. No FEM or experimental comparison was performed.
- Next foundation work: immutable configuration/run persistence, explicit per-magnet transform contract, and route the validated configuration through aggregate metrics without weakening resource limits.
- Commit `1bb828e96acc52b6805ef7ba93159b22560025b4` contains the implementation and project records on worktree branch `salihdursun127-fesdpr-virtual-laboratory-foundation`. This is not `virtual-lab-development`: the assigned worktree branch diverges from the current `virtual-lab-development` ref at merge base `3d0f491bb9766ef52792fb04b77337401ac76914` (current development tip `efbe12c95d17d573f48ef792c06768ceb44a1738`). The development branch is checked out in the protected main checkout, which this session may not access. No push was made. Directly committing this work to the requested existing branch is blocked by the worktree isolation boundary; do not cherry-pick or merge without explicit authorization.
