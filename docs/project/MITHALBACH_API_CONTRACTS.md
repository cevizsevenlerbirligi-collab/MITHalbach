# MITHalbach Public API Contracts

Status date: 2026-12-20  
API version: `v1`  
Status: implemented locally; Vercel deployment and external verification are pending.

## Shared HTTP rules

- Python function files in `api/` map to their path under `/api/`; the functions are separate from the loopback-only local HTTP server.
- JSON POST routes require `Content-Type: application/json`, one decimal `Content-Length`, and a body no larger than 32 KiB. Chunked or ambiguous framing is rejected.
- Duplicate JSON object keys and non-finite constants (`NaN`, `Infinity`) are rejected.
- Responses are finite JSON, capped at 256 KiB, marked `Cache-Control: no-store`, and include an API/schema version.
- Unknown fields, unsupported methods and unsupported paths are rejected. No route accepts a path, file, shell command, uploaded artifact, or Python source.
- Public calculations are synchronous, deterministic and stateless. There is no queue or durable storage. The functions have finite geometry, sample-count and optimization limits.

## `GET /api/health`

Liveness only. Returns `api_version: "v1"` and `scientific_engine: "not_executed"`; it performs no magnetic calculation.

## `GET /api/v1/preview`

Existing fixed, read-only illustrative case. It accepts no request parameters or body. Its result is explicitly not experimental validation. This route is retained for compatibility and is not used as a substitute for user-configurable calculations.

## `POST /api/v1/field`

Evaluates a planar grid with the analytic finite-prism engine. The grid contains 3–25 points per axis (at most 625). The request supports 1–12 non-overlapping cuboids, dimensions from 1 mm to 200 mm, centers in a ±0.5 m bound, magnetization from 1 A/m to 2 MA/m, and finite geometry and magnetization angles within ±2π radians. Grid coordinates are bounded and each span is at most 0.5 m.

Example:

```json
{
  "schema_version": "1",
  "magnets": [
    {
      "magnet_id": "M1",
      "center_m": [0.0, 0.0, 0.0],
      "dimensions_m": [0.01, 0.01, 0.01],
      "geometry_angle_rad": 0.0,
      "magnetization_magnitude_Am": 800000.0,
      "magnetization_angle_rad": 0.0
    }
  ],
  "grid": {
    "x_min_m": -0.04,
    "x_max_m": 0.04,
    "y_min_m": -0.04,
    "y_max_m": 0.04,
    "z_m": 0.025,
    "n_x": 17,
    "n_y": 17
  }
}
```

`geometry_angle_rad` rotates each cuboid's local dimensions around global Z. `magnetization_angle_rad` is the global XY magnetization direction. The response includes row-major `Bx`, `By`, `Bz` vector samples in tesla, magnitude samples, grid axes in metres, summary extrema, normalized inputs, a SHA-256 input fingerprint, solver/model identifiers, engine/Python/NumPy versions and limitations. The fingerprint establishes input identity only, not scientific validation.

There is no independent `air_gap` field: clearance is defined by magnet centers, dimensions and orientations. The browser exposes these geometry controls directly, and overlaps are rejected.

The analytic finite-prism solver is exterior-only. A sampling point inside or on any prism boundary is rejected; overlapping prisms are rejected.

## `POST /api/v1/halbach`

Evaluates one cylindrical ring with 3–6 magnets, 40–50 mm radius, 3–15 mm local dimensions, a bounded axial position, and individual local magnetization angles. The endpoint compares the submitted baseline against one deterministic coordinate-search pass. Search weights for focus ratio, target homogeneity and direction deviation are explicit and bounded from 0 to 10, with at least one positive. Geometry and sample regions are restricted to the versioned `config/regions.example.json`.

The search resolution is fixed at `[2, 8, 2]` for target and leakage regions. The endpoint reports baseline and candidate metrics at that same resolution. It caps optimizer evaluations at `1 + 2 * magnet_count`; no global-optimum, manufacturing, mechanical, demagnetization-response or experimental claim is made. The response includes the baseline/candidate angles and metrics, objective trace, fixed region parameters and hash, engine versions, and input hash.

## Error behavior

| Status | Meaning |
|---|---|
| 400 | Invalid JSON, schema, parameter, geometry, sample location or request framing |
| 411 | Missing `Content-Length` |
| 413 | Request exceeds the 32 KiB limit |
| 415 | Content type is not JSON |
| 405 | Unsupported method; `Allow: POST` is returned |
| 404 | Unknown API path |
| 500 | Calculation/runtime failure; details are not returned to the caller |

Hosting-level rate limiting is not configured in this repository. Configure and verify a Vercel WAF limit on both POST routes before public deployment.
