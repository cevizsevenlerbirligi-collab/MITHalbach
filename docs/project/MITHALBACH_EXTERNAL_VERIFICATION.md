# MITHalbach External Verification Record

Status date: 2026-12-21  
Deployment: NOT_DEPLOYED  
Public URL: none  
External smoke test: NOT_PERFORMED

The Vercel CLI is authenticated, but the available team lists no projects or deployments. The owner-designated existing project and its history are not visible in that team. This record contains no placeholder URL or fabricated test result.

| Required check | Status | Evidence required |
|---|---|---|
| HTTPS URL resolves externally | NOT_RUN | Actual Preview URL and external request |
| Public homepage loads without developer machine | NOT_RUN | Clean browser session on a separate network/device |
| Field lab page and static assets load | NOT_RUN | Browser navigation and network panel |
| `GET /api/health` is liveness-only | NOT_RUN | Response reports `scientific_engine: not_executed` |
| Valid `POST /api/v1/field` returns finite vector results and units | NOT_RUN | Representative payload and JSON response |
| Invalid field geometry is rejected safely | NOT_RUN | Interior/surface or overlapping-prism case returns 400 without traceback |
| Valid `POST /api/v1/halbach` returns baseline/candidate metrics | NOT_RUN | Bounded representative request and response |
| Invalid Halbach request is rejected safely | NOT_RUN | Over-limit request returns 400 without traceback |
| API output matches local engine | NOT_RUN | Same normalized inputs; compare field arrays within declared floating-point tolerance |
| Content Security Policy and security headers apply | NOT_RUN | Inspect deployed response headers |
| WAF rate limit blocks excess compute calls | NOT_RUN | Project rule configuration plus controlled 429 test |
| Preview environment and intended branch confirmed | NOT_RUN | Vercel project settings and deployment metadata |
| Production remains unchanged | NOT_RUN | Compare production deployment identity before/after Preview |

Local handler, input-validation, engine-parity and static-source checks are documented in `MITHALBACH_TEST_REPORT.md`; they do not satisfy any external check above.
