# MITHalbach Web Architecture

Status date: 2026-12-20  
Deployment status: NOT_DEPLOYED

## Request path

```text
Browser
  ├─ GET /                  → public/index.html, CSS and dependency-free JavaScript
  ├─ GET /api/health        → liveness only; scientific engine is not executed
  ├─ POST /api/v1/field     → validate → finite-prism engine → bounded JSON field grid
  └─ POST /api/v1/halbach   → validate → canonical ring/optimizer → baseline/candidate metrics
```

The public browser UI is a static, responsive page. It uses no JavaScript framework, package installation, external font, analytics, client-side storage or remote asset. Vercel is configured with `framework: null` and `outputDirectory: public`; the Python functions remain file-based routes under `api/`. Python 3.12 is selected by `.python-version`, and dependencies are declared in `pyproject.toml`.

## Scientific calculation boundary

Both POST adapters call `mithalbach.web_laboratory`, which in turn uses the canonical `multimagnet.field`, `halbach.generate_ring`, `halbach.evaluate_regions` and `optimization.optimize_angles` implementations. The browser does not implement physics. Magnet, grid, response and optimization costs are bounded in the shared Python contract, with a 32 KiB request cap and 256 KiB response cap. The Halbach target/leakage regions are read from the one repository-owned, versioned `config/regions.example.json` file; the request cannot provide a path or region file.

Field-map samples are global Cartesian vector values on a user-selected XY plane. Cuboid geometry can rotate around global Z; the magnetization vector is set independently in the global XY plane. Interior/surface sampling and overlapping magnet geometry are rejected by the scientific engine.

The Halbach workspace models one ring, uses fixed regions and one local coordinate-search pass at 2 × 8 × 2 quadrature resolution. It is an educational design-space comparison, not a global optimizer or validated gear/system model.

## Hosting and security boundary

- Vercel's Python Functions run the bounded handlers; the `127.0.0.1` local HTTP server is not exposed or reused.
- The only file access in the calculation path is the fixed, repository-owned regions JSON. The function filesystem is not used for persistence.
- Inputs are strict JSON with duplicate-key/non-finite rejection, explicit schema allowlists, finite values and per-field bounds.
- API responses are no-store. Static responses receive a restrictive same-origin Content Security Policy and anti-framing/content-type/referrer headers from `vercel.json`.
- No CORS allowance, credential, secret, external service, database, job queue or user-upload handling is configured.
- The API is unauthenticated by design so a teacher can use the public site. Computation is bounded per request, but the code does not enforce per-IP request quotas. A Vercel WAF rate-limit rule on `/api/v1/field` and `/api/v1/halbach` is a deployment prerequisite; project identity and settings are unknown, so no rule has been applied.
- Function `maxDuration` is 15 seconds for each calculation. The worst-case six-magnet, one-pass Halbach request completed in 6.461 seconds locally on the current checkout; cloud cold-start/runtime behavior remains unverified.

## Local compatibility

The existing local `mithalbach serve-local` behavior and local-only API contract are unchanged. The public site/API is tested through its actual handler classes on loopback test servers and by calling the same shared engine contract; it is not wired into the old local dashboard. A local static preview alone cannot exercise the `/api/` routes.

## Deployment status

No Vercel project link, settings mutation, deployment or external smoke test has occurred. The intended project/history is unverified and Vercel's documented first deployment is Production even when targeting Preview. See the deployment guide and external verification record.
