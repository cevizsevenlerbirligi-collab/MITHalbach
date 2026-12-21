# MITHalbach Local Virtual Laboratory

## Scope of this first platform release

The local platform is a browser interface to a deliberately small subset of the existing analysis engine. It is a local engineering interface, not a production multi-user service.

It currently supports:
- a geometry/evaluation-domain preflight using the repository's fixed example Halbach and region configurations;
- a bounded analytic Halbach evaluation using those same fixed examples;
- bounded spatial-field samples from the canonical 16-magnet geometry at `POST /api/v1/field/samples` (the former `/api/field/samples` route remains a compatibility alias);
- versioned read-only canonical geometry at `GET /api/v1/geometry/reference` and strict user-geometry validation at `POST /api/v1/geometry/validate`;
- a browser XY field view for |B|, Bx, By and Bz, with a virtual probe selectable at returned grid points;
- job status polling and JSON result display;
- SHA-256 identity for the saved result artifact.

It does not yet persist or calculate arbitrary user geometries, accept file uploads, ingest raw measurements, expose calibration/transfer workflows or optimization, execute FEM, manage user accounts, provide remote access, or support multi-user collaboration.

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
- Job and spatial-field request bodies are limited to 8 KiB; geometry validation is limited to 65,536 bytes. Bodies must match their declared Content-Length exactly and are parsed with duplicate-key and non-finite-number rejection.
- Only two operation names and three bounded integer resolution values are accepted.
- Configuration paths are fixed to repository example files and resolved paths must remain inside the repository.
- The API accepts no filesystem paths, shell commands, executable names, uploads, or arbitrary Python.
- The solver is fixed to the analytic backend in this release.
- Spatial field requests are limited to 4096 points, return global Cartesian coordinates in metres and B components in tesla, and include stable configuration/calculation hashes plus simulation provenance. The field endpoint is synchronous and does not create a job.
- Geometry validation is limited to 64 magnets and a 65,536-byte request. It checks SI units, global frame, identifier shape, finite/bounded vectors, proper rotations, unique IDs and non-overlapping prisms. It does not persist geometries or change the fixed-geometry field endpoint.
- One worker executes jobs; at most one additional job can wait in the queue.
- In-memory job history is bounded to 100 entries; the dedicated results directory retains at most the newest 100 generated UUID JSON artifacts.
- HTTP responses include `no-store`, `nosniff`, a restrictive Content Security Policy and `no-referrer`.
- Socket read timeouts limit slow local request handling.

## Threat model and limitations

Loopback binding prevents direct access through the machine's external network interfaces, but it is not authentication. Other processes or users with access to the same computer may be able to connect to the local port. Do not run this prototype on a shared or untrusted machine. Do not tunnel or proxy the port to another device. Do not change the bind address to `0.0.0.0`.

The service uses plain HTTP because traffic is confined to loopback. It is not suitable for public hosting. Before adding remote access, uploads, arbitrary configurations or multiple users, the platform needs authentication, authorization, CSRF/session design, TLS termination, rate limits, per-user storage isolation, audit logging, job cancellation and a stronger deployment threat model.

The current job worker is intentionally simple. Job metadata lives in memory and is lost when the server stops; up to 100 newest generated JSON artifacts remain on disk across restarts. Older generated artifacts are pruned at server startup and again before a new result is written. Closing the browser does not cancel a running job. On server shutdown, the worker is signaled to stop: an active bounded analytic job may finish during the five-second shutdown wait, while a queued job may be discarded. If an active calculation exceeds that wait, process exit can interrupt it. Stop the server with Ctrl+C.

## Verification

The current target runner executes the complete repository suite, including focused platform coverage for payload allow-listing, resolution bounds, strict JSON parsing, Host/Origin checks, bounded artifact retention, job handling, the spatial API and direct-engine equality. Platform tests close rejected HTTP response bodies; the non-JSON and same-origin rejection tests each passed 10 consecutive repetitions after this cleanup. The Field Explorer slice and grid-point probe were exercised in a live local browser. These checks establish software integration only; they are not a penetration test or evidence of physical measurement accuracy. The cause of the earlier intermittent Windows `WinError 10053` remains unproven.

Run:

~~~powershell
python -m unittest discover -s tests -p "test_local_platform.py" -v
python -m unittest discover -s tests -v
mithalbach --help
~~~

## Planned expansion gates

1. Complete the separate local Windows laptop validation; hosted Windows CI has passed but is not the target laptop.
2. Add read-only browsing of generated result artifacts with strict result schema validation.
3. Add safe configuration editing through typed forms, validation and immutable run snapshots.
4. Add bounded cancellation, timeout, cleanup and restart-recovery semantics.
5. Add calibration, evaluation and transfer jobs without exposing arbitrary paths.
6. Add FEM job orchestration only after a real local or dedicated Linux worker is available and its resource envelope is measured.
7. Extend the initial z=0 XY field slice with exact XZ/YZ cross-sections and line profiles, retaining explicit sampling limits and reproducible metadata; see [SPATIAL_FIELD_API_V1.md](SPATIAL_FIELD_API_V1.md).
8. Complete an independent security review and threat-model update before considering any networked deployment.
