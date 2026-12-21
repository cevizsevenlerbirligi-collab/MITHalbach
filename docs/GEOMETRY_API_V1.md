# Geometry API v1

## Status and scope

This contract exposes the canonical reference geometry and validates a
user-supplied finite-prism geometry without modifying the reference files.
Geometry validation is not yet a persistence API and does not change the fixed
geometry used by `/api/v1/field/samples`.

## Read-only reference

`GET /api/v1/geometry/reference` returns the canonical configuration with
`api_version`, `schema_version`, global Cartesian frame, SI units, stable
magnet IDs, ring IDs, centers, dimensions, magnetization vectors and
local-to-global rotations. The existing `GET /api/geometry` response remains
available unchanged for current clients.

## Geometry validation

`POST /api/v1/geometry/validate` accepts JSON only, requires the existing
loopback Host and same-origin checks, and limits the request body to 65,536
bytes. Unknown or missing fields are rejected.

```json
{
  "schema_version": 1,
  "coordinate_frame": "global_cartesian",
  "units": {"length": "m", "magnetization": "A/m"},
  "magnets": [
    {
      "magnet_id": "ring-a-00",
      "ring_id": "ring-a",
      "center_m": [0.04, 0.0, -0.012],
      "dimensions_m": [0.01, 0.01, 0.01],
      "magnetization_global_Am": [800000.0, 0.0, 0.0],
      "rotation_global_from_local": [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0]
      ]
    }
  ]
}
```

The magnet list must contain 1–64 elements. IDs must match
`[A-Za-z0-9][A-Za-z0-9._-]{0,63}` and be unique per magnet. Each center,
dimension and magnetization is a finite three-vector. Center coordinates are
bounded by ±1 m, dimensions must be positive and no greater than 1 m, and the
magnetization-vector norm must not exceed 10^7 A/m. Rotation matrices must be
proper orthonormal matrices within absolute tolerance 10^-8. The existing
multi-magnet validator rejects overlapping oriented prisms; touching remains
permitted according to its established tolerance.

The success response returns the normalized geometry, ring/magnet counts, a
deterministic SHA-256 over the ordered normalized schema, and an ID derived
from that digest (`user-` plus its first 16 hexadecimal characters). Its
evidence status is `USER_DEFINED_SIMULATION_CONFIGURATION`; this does not
assert measured material properties or experimental validation.

Errors use HTTP 400 `INVALID_GEOMETRY`, 411 `CONTENT_LENGTH_REQUIRED`, 413
`GEOMETRY_BODY_LIMIT`, 415 `UNSUPPORTED_MEDIA_TYPE`, and 403 for failed local
Host/Origin checks. Malformed or short request bodies are rejected without
writing files.

## Verification and limitations

The contract is covered by schema/identifier rejection tests, a canonical
16-magnet/two-ring round-trip, deterministic identity checks, and a field
equality check against the same authoritative analytic engine. HTTP tests
cover the versioned reference and validation paths.

No user geometry is persisted, editable through the browser, or accepted by
the spatial field calculation endpoint yet. Those capabilities require the
next geometry-to-field integration stage; the canonical reference remains
immutable.
