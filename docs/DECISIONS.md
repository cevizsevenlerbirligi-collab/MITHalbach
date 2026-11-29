# Technical decisions

## 2026-11-29 — Preserve the Python scientific engine and expand the local platform incrementally

**Decision:** Keep Python as the authoritative physics and metric implementation. Preserve the existing loopback-only service and strict request validation while adding research-workbench capability in bounded steps. Do not duplicate magnetic-field formulas in the browser or start a frontend framework migration before a stable spatial-data API and workload limits are established.

**Rationale:** The repository already has tested analytical, quadrature, calibration, uncertainty, multi-magnet, Halbach, optimization, and FEM support. The current local API is intentionally fixed-config and resource-bounded. A wholesale rewrite before establishing the field-data contract would increase compatibility and validation risk without adding scientific evidence.

**Revisit when:** The typed API and bounded spatial sampling contract are implemented, and the UI complexity demonstrates a concrete maintainability or interaction need that justifies a bundled frontend toolchain. Any frontend remains a visualization client; Python stays the scientific source of truth.

## 2026-11-29 — Treat target-laptop timings as descriptive pilot evidence

**Decision:** Record measured workload time and sampled process-tree RSS, but assign no performance PASS/FAIL threshold from this single pilot.

**Rationale:** The harness has no preregistered hardware-specific limits, samples RSS every 50 ms, and has no thermal/power telemetry. FEM was skipped because its external toolchain was absent. The report is useful for planning but cannot justify capacity, thermal, FEM, or physical-validity claims.
