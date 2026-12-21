# Technical decisions

## 2026-11-29 — Preserve the Python scientific engine and expand the local platform incrementally

**Decision:** Keep Python as the authoritative physics and metric implementation. Preserve the existing loopback-only service and strict request validation while adding research-workbench capability in bounded steps. Do not duplicate magnetic-field formulas in the browser or start a frontend framework migration before a stable spatial-data API and workload limits are established.

**Rationale:** The repository already has tested analytical, quadrature, calibration, uncertainty, multi-magnet, Halbach, optimization, and FEM support. The current local API is intentionally fixed-config and resource-bounded. A wholesale rewrite before establishing the field-data contract would increase compatibility and validation risk without adding scientific evidence.

**Revisit when:** The typed API and bounded spatial sampling contract are implemented, and the UI complexity demonstrates a concrete maintainability or interaction need that justifies a bundled frontend toolchain. Any frontend remains a visualization client; Python stays the scientific source of truth.

## 2026-11-29 — Integrate joint covariance at frozen held-out evaluation first

**Decision:** Expose the generic joint-covariance engine only through same-specimen `evaluate` for now. Bind the input state exactly to the frozen model-parameter artifact and selected validation/test coordinates, require the fitted parameter marginal to match the artifact, and require any supplied CSV position-sigma marginal to match the data. Keep calibration fitting and A-to-B transfer on their existing paths.

**Rationale:** This adds correlated parameter/position prediction uncertainty without changing the estimator, split boundaries, or no-refit transfer semantics. A hard 64-point cap and 16 MiB specification-file cap bound the covariance computation and persisted output. The schema can accept cross-source terms only with caller-provided source/provenance records; synthetic software tests do not establish measurement validity.

**Revisit when:** Real sensor/specimen covariance can verify the software-only paths, and transfer inputs can include independently supported target-geometry and registration uncertainty.

## 2026-11-29 — Use explicit GLS for supplied correlated calibration-field covariance

**Decision:** Add optional generalized least squares to the dipole and uniform-prism calibrators when given a full positive-definite covariance matrix for stacked calibration B components. Bind the input to the exact source CSV hash, selected calibration row IDs/order, measured values and Bx/By/Bz order. Preserve existing independent-component behavior when the optional input is absent.

**Rationale:** Both fitted models are linear in their three field parameters for fixed geometry, so Cholesky whitening provides the appropriate GLS solution and conditional parameter covariance without adding a solver dependency. Reject singular covariance instead of silently regularizing it. Keep componentwise residual metrics distinct from the correlated GLS chi-square.

**Revisit when:** Real covariance budgets are available, or when position/geometry uncertainty must be incorporated jointly in the estimator. This implementation neither authenticates caller-supplied evidence nor establishes physical validity.

## 2026-11-29 — Use latent positions for the first EIV calibration path

**Decision:** Add an optional EIV fit for dipole and uniform-prism calibration that treats each true sensor position as latent and uses a full, fixed covariance over observed XYZ and Bx/By/Bz. Keep magnet geometry fixed; do not infer dimensions, orientation, registration or sensor-axis uncertainty without characterized covariance/priors. Require positive-definite covariance and fail on unidentifiability/non-convergence; report ill-conditioning without automatic regularization.

**Rationale:** These models are linear in their three fitted field parameters but nonlinear in probe positions. The latent-position Mahalanobis objective handles correlated position/field observations and avoids approximating them as independent effective residual errors. Geometry nuisance terms are not identifiable or supported by current measurement metadata. Independent linear-manifold, covariance, objective and correlation tests provide software evidence only.

**Revisit when:** Traceable sensor and geometry uncertainty budgets are available; test identifiability and the joint likelihood, including required nuisance priors and cross-covariance, before adding those quantities. No experimental validation is claimed.

## 2026-11-29 — Treat target-laptop timings as descriptive pilot evidence

**Decision:** Record measured workload time and sampled process-tree RSS, but assign no performance PASS/FAIL threshold from this single pilot.

**Rationale:** The harness has no preregistered hardware-specific limits, samples RSS every 50 ms, and has no thermal/power telemetry. FEM was skipped because its external toolchain was absent. The report is useful for planning but cannot justify capacity, thermal, FEM, or physical-validity claims.

## 2026-11-29 — Version the spatial-sample endpoint without breaking the local client

**Decision:** Add `/api/v1/field/samples` as the supported path while retaining
`/api/field/samples` as an alias returning the same response contract. Add
explicit API version, global Cartesian frame, units, sample ordering, bounded
grid metadata, and stable hashes over the canonical geometry, solver, engine
source, physical assumption, and normalized request. Keep timestamps and
elapsed time as per-execution metadata outside stable hashes.

**Rationale:** A versioned contract and reproducible calculation identity are
prerequisites for connecting field views and probes without duplicating physics
or silently changing coordinate semantics. Hashing the analytic engine source
also distinguishes calculations when the implementation changes. Region-file
identity remains visible for provenance compatibility, but is not part of the
spatial calculation hash because those target/leakage regions are not sampled
by this endpoint.

**Compatibility:** Existing clients retain the old URL and response fields;
the new fields are additive. Host/Origin checks, request body limits,
resolution bounds, and the 4096-point ceiling are unchanged.

**Alternatives considered:** Replacing the old path would break existing
clients. Including time in calculation identity would make identical
calculations appear different. Hashing unrelated region files as field inputs
would misstate the calculation's dependency graph.

**Approval:** No physical definition or scientific formula changes; no user
approval required.

**Revisit when:** User-defined immutable geometry records or additional solver
choices are introduced; those inputs must become explicit fields in a
subsequent versioned contract.

## 2026-11-29 — Validate user geometry separately from the fixed reference

**Decision:** Expose the canonical reference through `GET
/api/v1/geometry/reference` and accept version-1 user geometry only through
`POST /api/v1/geometry/validate`. Keep the existing reference snapshot and
fixed-geometry field API unchanged. Generate user geometry identity from the
SHA-256 of its ordered, normalized schema; reject unsupported fields, invalid
rotations, duplicate IDs, out-of-bound values and overlapping prisms.

**Rationale:** Geometry editing must not silently mutate the scientific
reference or allow the frontend to become the source of physical geometry.
Stateless validation establishes the contract and deterministic identity
before persistence, editing controls, or user-geometry field calculations are
added. The 64-magnet and 65,536-byte caps bound request size and pairwise
overlap validation for the local service.

**Limitations:** The API does not persist geometries and validated user
geometries are not yet accepted by the field engine. The configured bounds are
software resource/validation limits, not asserted physical design limits.
Validation does not establish material properties or experimental validity.

**Revisit when:** Implementing immutable geometry save/load and the backend
driven 3D assembly; preserve the canonical reference and bind field results to
the exact geometry hash.
