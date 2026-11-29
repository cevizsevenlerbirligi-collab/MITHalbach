# MITHalbach Local Virtual Laboratory

## Scope of this platform increment

The loopback-only browser workstation now connects to the existing Python scientific engine for three explicitly bounded capabilities:

- `GET /api/geometry` loads and validates the illustrative repository Halbach geometry; `POST /api/geometry` accepts inline ring parameters, applies the existing ring generator and oriented-box overlap validation, and returns generated magnet centres, dimensions, rotations and magnetization vectors.
- `POST /api/field` samples the existing analytic finite-rectangular-prism superposition engine on a requested XY, XZ or YZ plane. The response includes coordinates, Bx, By, Bz, |B|, units, solver and evidence/assumption metadata.
- `POST /api/probe` returns the same engine's vector field at one requested XYZ position. This is a virtual simulation probe, not an instrument reading.

The dashboard includes a native Canvas2D projected-cuboid assembly viewer with orbit and selection/inspection, editable ring-level dimensions and phase, a sampled-field heatmap/profile, and the virtual probe. It adds no browser package or remote asset. Python remains authoritative for geometry generation, validation and all field calculations.

The pre-existing asynchronous `/api/jobs` operations remain fixed to the example configuration; the overview labels this limitation. New geometry edits exist only in the browser's in-memory state and are not saved to disk. Per-magnet arbitrary transforms, persistent configuration/history, optimization, calibration/transfer, FEM execution, report export and experimental measurement comparison are not part of this increment.

## API contract

All lengths and positions are SI metres; magnetization is A/m; returned fields are tesla. Geometry requests have this shape:

~~~json
{"rings":[{"ring_id":"R1","count":8,"radius_m":0.04,"z_center_m":0.0,"dimensions_m":[0.01,0.01,0.01],"magnetization_magnitude_Am":800000,"pattern":"ideal_dipole_halbach","phase_rad":0.0}]}
~~~

`GET /api/geometry` returns the validated default; `POST /api/geometry` returns normalized `rings`, generated `magnets` (global `center_m`, `dimensions_m`, `rotation_global_from_local`, `magnetization_global_Am`), coordinate-frame information, evidence status and warning. Supported ring patterns are `ideal_dipole_halbach` and `custom`; custom patterns require exactly one `magnetization_angles_rad` value per magnet.

`POST /api/field` adds `plane`, `coordinate_m`, `u_min_m`, `u_max_m`, `v_min_m`, `v_max_m`, `n_u` and `n_v` to the ring request. For `xy`, u/v are x/y and coordinate is z; for `xz`, u/v are x/z and coordinate is y; for `yz`, u/v are y/z and coordinate is x. Each returned `samples` item has `position_m`, `Bx_T`, `By_T`, `Bz_T` and `magnitude_T`, plus solver/evidence/warning metadata.

`POST /api/probe` accepts `{"rings":[...],"position_m":[x,y,z]}` and returns those same field components, magnitude and simulation evidence metadata for that point. Overlap, unsupported interior/surface points, invalid units/ranges and resource-limit violations are rejected rather than approximated.

## Install and launch on Windows

From the repository root, activate the existing Python 3.12 virtual environment and install the package in editable mode if it has not already been installed:

~~~powershell
python -m pip install -e .
mithalbach serve-local
~~~

Open only this address in the browser:

~~~text
http://127.0.0.1:8765
~~~

Stop the server with `Ctrl+C` in the PowerShell window. The service is bound to IPv4 loopback (`127.0.0.1`) and does not expose a host or network-interface option. A different local port can be selected with `mithalbach serve-local --port 8766`.

No WSL2, cloud account, paid API, third-party browser package, or external solver is needed for these analytic workflows. This does not enable actual Gmsh/GetDP FEM on Windows.

## Install and launch on Windows

From the repository root, activate the existing Python 3.12 virtual environment and install the package in editable mode if it has not already been installed:

~~~powershell
python -m pip install -e .
mithalbach serve-local
~~~

Open only this address in the browser:

~~~text
http://127.0.0.1:8765
~~~

Stop the server with `Ctrl+C` in the PowerShell window. The service is bound to IPv4 loopback (`127.0.0.1`) and does not expose a host or network-interface option. A different local port can be selected with `mithalbach serve-local --port 8766`.

No WSL2, cloud account, paid API, or external solver is needed for these initial analytic jobs. This does not enable actual Gmsh/GetDP FEM on Windows.

## Security design

- Bind address is hard-coded to `127.0.0.1`; non-loopback binds are rejected.
- HTTP Host is checked against the exact loopback address and selected port.
- POST requests require an exact same-origin `Origin` header.
- No CORS headers are emitted.
- The legacy `/api/jobs` body remains limited to 8 KiB. Inline geometry/field/probe requests are limited to 32 KiB. All must match Content-Length exactly and use strict JSON parsing that rejects duplicate keys and NaN/Infinity.
- Ring payloads are allow-listed and bounded to 8 rings / 64 magnets total, 3-32 magnets per ring, dimensions 2-200 mm and finite bounded SI parameters; generated boxes are checked for overlap by the existing engine.
- Field planes are limited to 1024 requested points, with per-axis resolution 2-40 and coordinates/ranges bounded to +/-0.5 m. No requested solver is accepted: field and probe endpoints use the existing analytic rectangular-prism engine only.
- The API accepts no filesystem paths, shell commands, executable names, uploads or arbitrary Python. User geometry is an inline JSON object and is not persisted.
- One worker executes jobs; at most one additional job can wait in the queue.
- In-memory job history is bounded to 100 entries; the dedicated results directory retains at most the newest 100 generated UUID JSON artifacts.
- HTTP responses include `no-store`, `nosniff`, a restrictive Content Security Policy and `no-referrer`.
- Socket read timeouts limit slow local request handling.

## Threat model and limitations

Loopback binding prevents direct access through the machine's external network interfaces, but it is not authentication. Other processes or users with access to the same computer may be able to connect to the local port. Do not run this prototype on a shared or untrusted machine. Do not tunnel or proxy the port to another device. Do not change the bind address to `0.0.0.0`.

The service uses plain HTTP because traffic is confined to loopback. It is not suitable for public hosting. Before adding remote access, uploads, arbitrary configurations or multiple users, the platform needs authentication, authorization, CSRF/session design, TLS termination, rate limits, per-user storage isolation, audit logging, job cancellation and a stronger deployment threat model.

The current job worker is intentionally simple. Job metadata lives in memory and is lost when the server stops; up to 100 newest generated JSON artifacts remain on disk across restarts. Older generated artifacts are pruned at server startup and again before a new result is written. Closing the browser does not cancel a running job. On server shutdown, the worker is signaled to stop: an active bounded analytic job may finish during the five-second shutdown wait, while a queued job may be discarded. If an active calculation exceeds that wait, process exit can interrupt it. Stop the server with Ctrl+C.

## Verification

The current focused local-platform suite has 26 tests, including ring validation, geometry/field/probe HTTP integration, shared-engine probe/sample agreement and resource bounds. The full local suite passed 260 tests during this increment. A live local browser check returned 16 default backend-generated magnets, rendered a 625-point field slice from the analytic engine and read a probe at XYZ; changing one ring from 8 to 9 magnets returned a backend-accepted 17-magnet assembly. The observed probe result was simulation-only. This is not a substitute for target-laptop profiling or independent security review. Passing tests establishes software behavior only; it is not a penetration test or a guarantee that the host operating system is secure.

Run:

~~~powershell
python -m unittest discover -s tests -p "test_local_platform.py" -v
python -m unittest discover -s tests -v
mithalbach --help
~~~

## Planned expansion gates

1. Add safe persistence and reload for validated geometry plus immutable run snapshots and provenance.
2. Add per-magnet translate/rotate controls backed by a validated explicit-prism geometry contract.
3. Connect configurable geometry to the existing bounded aggregate evaluation job, then add gradient sampling with explicit cost controls.
4. Add cancellation, timeout, cleanup and restart-recovery semantics before long-running optimization or FEM work.
5. Add calibration, independent validation and no-refit transfer jobs without exposing arbitrary paths.
6. Add FEM orchestration only after a real local or dedicated Linux worker is available and its resource envelope is measured.
7. Complete an independent security review and threat-model update before considering networked deployment.
