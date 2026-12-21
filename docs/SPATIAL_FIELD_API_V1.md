# Spatial Field API v1

## Status and scope

`POST /api/v1/field/samples` is the versioned, bounded interface for sampling
the fixed canonical 16-magnet reference geometry by default. A same-origin
request may also include the full version-1 `geometry` object described in
`GEOMETRY_API_V1.md`; when present, it is strictly validated and sent directly
to Python's analytic multi-magnet engine. It does not persist geometry, choose
another solver, perform FEM, or represent a physical sensor reading.

The original `POST /api/field/samples` remains a compatibility alias and
returns the same v1 response. New clients should use the versioned path.
Both routes retain the exact loopback Host and same-origin POST checks.

## Request

Content type is `application/json`. The existing 8 KiB request-body cap applies.
Unknown or missing fields are rejected.

```json
{
  "x_range_m": [-0.02, 0.02],
  "y_range_m": [-0.02, 0.02],
  "z_range_m": [-0.001, 0.001],
  "nx": 3,
  "ny": 3,
  "nz": 2
}
```

| Field | Type and constraint | Meaning |
|---|---|---|
| `x_range_m`, `y_range_m`, `z_range_m` | two finite numbers, strictly increasing | Inclusive sampling bounds in global Cartesian metres |
| `nx`, `ny`, `nz` | integer from 2 through 32 | Number of samples on each axis |
| `geometry` | optional version-1 geometry object | Validated stateless user assembly; omitted means the canonical 16-magnet reference |

The product `nx * ny * nz` must not exceed 4096. Bounds must be finite and
strictly increasing. Invalid JSON, coordinates, counts, or oversized grids
return HTTP 400 with `error_code: INVALID_FIELD_REQUEST`; invalid content type
returns 415; invalid/missing/oversized Content-Length returns 411/413.

## Response

Successful requests return HTTP 200:

```json
{
  "api_version": "v1",
  "coordinate_frame": "global_cartesian",
  "sample_order": "y-major,x-middle,z-fastest",
  "evidence_status": "SIMULATED_SPATIAL_FIELD",
  "units": {"coordinate": "m", "field": "T", "magnitude": "T"},
  "solver": "analytic",
  "geometry_id": "mithalbach-reference-2x8",
  "geometry_sha256": "<canonical geometry file SHA-256>",
  "regions_sha256": "<region definitions SHA-256; informational>",
  "configuration_sha256": "<geometry + solver + engine + assumption SHA-256>",
  "configuration_evidence_status": "PLANNED_PLACEHOLDER",
  "grid": {
    "nx": 3, "ny": 3, "nz": 2, "point_count": 18,
    "max_point_count": 4096,
    "x_range_m": [-0.02, 0.02],
    "y_range_m": [-0.02, 0.02],
    "z_range_m": [-0.001, 0.001]
  },
  "provenance": {
    "evidence_status": "SIMULATED_SPATIAL_FIELD",
    "engine": "mithalbach.multimagnet.field",
    "engine_sha256": "<multi-magnet and analytic prism source digest>",
    "solver": "analytic",
    "configuration_sha256": "<same configuration digest>",
    "calculation_sha256": "<configuration + normalized request digest>",
    "computed_at_utc": "2026-11-29T12:00:00.000Z",
    "elapsed_ms": 1.0
  },
  "samples": ["one computed sample object per grid point"]
}
```

The `samples` value above describes the response shape, not a literal API
payload. Each actual sample object has numeric `x_m`, `y_m`, `z_m`, `Bx_T`,
`By_T`, `Bz_T`, and `B_magnitude_T` fields computed by the Python engine.
`regions_sha256` is provided for compatibility/provenance context; the
target/leakage regions do not participate in this point-field calculation.

Samples are flattened with z varying fastest, x next, and y slowest. Coordinates
and field vectors are expressed in the global Cartesian frame. `configuration`
hashes the canonical geometry file identity, selected solver, engine source
digest, and stated uniform-magnetization/no-demagnetization assumption.
`calculation_sha256` additionally binds the normalized ranges and grid counts;
it is stable for the same exact inputs. The UTC timestamp and elapsed time are
per-execution metadata and are intentionally excluded from those hashes.

The response retains previous top-level fields (`evidence_status`, `units`,
`solver`, geometry/region hashes, `grid`, `samples`) so existing clients can
continue using them.

## Resource and scientific limits

- At most 4096 points per request; each axis is at most 32 samples.
- One synchronous analytic calculation; no background job, cancellation,
  pagination, cache, or streaming is provided by this endpoint.
- The response materializes at most 4096 sample objects in memory.
- The target Windows host (7.70 GiB RAM; Intel i5-1135G7, 8 logical
  processors) returned a maximum 4096-point `16×16×16` grid in 154.95 ms
  wall time, with an 860,624-byte JSON response. Process peak working set was
  46.15 MiB, 7.55 MiB above the pre-request peak. These are one-host,
  single-request measurements, not guaranteed capacity limits.
- The solver field is fixed to `analytic`.
- The existing analytic prism solver is exterior-only. If any requested grid
  point lies inside or on a magnet, the complete request is rejected with
  HTTP 400; the endpoint does not mask, interpolate, or fabricate an interior
  field.
- The engine assumes each prism has prescribed uniform magnetization.
  Mutual material interaction/demagnetization, nonlinear material behavior,
  temperature, sensor averaging, and sensor noise are not modeled.
- Output is simulation evidence, not calibrated or experimentally validated
  measurement data.

## Compatibility, errors, and tests

The unversioned route is retained as an alias without changing its request or
security behavior. Clients should migrate to `/api/v1/field/samples`.

Automated coverage in `tests/test_local_platform.py` checks the v1 metadata,
hash shape and stability, flattening declaration, exact route compatibility,
point cap, and response values against direct calls to the existing analytic
multi-magnet engine at the same points. Direct-engine equality demonstrates API
integration, not independent validation of the prism equations; independent
numerical-method evidence is recorded separately in the research audit.

The maximum-grid profile exposed a scalar Python loop over 65,536
point/magnet geometry tensors. `prism_analytic.field` now evaluates the same
vertex sums in bounded NumPy batches, while the scalar `geometry_tensor`
reference remains available. The same 4096-point HTTP workload previously
took 12,082.98 ms; it now takes 154.95 ms (about 78× faster). At 128
deterministically selected points across all 16 magnets, the batched result
matched the retained scalar tensor path exactly (maximum component difference
0 T). A focused regression test compares rotated batched fields with the
scalar geometry-tensor formulation. This is an implementation/vectorization
change; no physical equation or assumption changed.

No mutation or geometry-editing endpoint is part of v1. The next geometry/API
stage must preserve the fixed example as an immutable reference and give edited
configurations independent IDs and hashes.
