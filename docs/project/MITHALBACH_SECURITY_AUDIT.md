# MITHalbach Security Audit

Status date: 2026-12-20  
Scope: new public static web surface, versioned calculation functions, Vercel configuration, and the unchanged local-only HTTP boundary. This is an implementation review, not a penetration test.

## Controls verified in source

- Request bodies are capped at 32 KiB; duplicate `Content-Length`, transfer-encoding/chunked, non-JSON content, duplicate JSON keys, non-finite JSON constants and missing length are rejected.
- Strict schema allowlists, finite numeric validation, physical bounds, 12-magnet/625-sample limits, six-magnet/one-pass Halbach limit and a 256 KiB JSON response cap bound computation and output.
- The calculation API only invokes canonical engine functions. It does not accept a file path, file upload, shell command, arbitrary Python, persistent job, or user-supplied target/leakage region.
- The Halbach evaluator reads one fixed path, `config/regions.example.json`, from the project root; user data cannot influence a filesystem path.
- API errors do not return tracebacks or filesystem paths. Request bodies are not logged. Results are not stored by the server.
- The UI uses `textContent` for server-derived values, a same-origin `fetch`, no external script/font, and no browser storage. Vercel static headers set a restrictive CSP, `X-Content-Type-Options`, `Referrer-Policy` and `X-Frame-Options`.
- The existing local application remains bound to loopback and is not exposed by the Vercel adapters.

## Residual deployment risks

1. **Public compute and usage exposure:** POST routes are intentionally unauthenticated. The application bounds one request but has no reliable per-IP rate counter; serverless in-memory state would not be a durable limiter. Vercel documents WAF rate limiting on all plans. A route-specific limit and monitoring must be configured and verified on the identified project before public deployment. The exact threshold is a project-owner decision.
2. **Plan/usage uncertainty:** Vercel documents Hobby allowances of 4 Active CPU hours, 360 GB-hours provisioned memory and 1 million function invocations monthly; exceeding some Hobby allowances can pause service. Pro usage may be billed on demand. The account plan, existing consumption and billing configuration are unknown. No plan change or paid resource was made.
3. **Runtime build unverified:** Vercel CLI and project linkage are unavailable, so Python function packaging, deployment headers, configured limits, and cold-start behavior have not been tested on the platform.
4. **No external security test:** no deployed URL exists. Browser-origin behavior, Vercel WAF behavior and real hosted rate limits remain unverified.

## Tool-based checks

- `pip-audit --local --skip-editable` reported no known vulnerabilities in audited installed distributions. The editable project distribution was explicitly skipped; this is not a full audit of every project dependency declaration.
- `bandit -r src/mithalbach api -f txt -q` reported 3 Low, 0 Medium and 0 High findings. B404/B603 are on the pre-existing FEM subprocess runner; it resolves an executable and calls `subprocess.run` without `shell=True`. B110 is on the pre-existing local-platform oversized-body best-effort drain. These are review signals; they were not introduced by the web API work and were not suppressed.
- No Bandit findings were reported in `api/` or `src/mithalbach/web_laboratory.py`.
- `node --check public/app.js`, `vercel.json` parsing, and parsing `config/regions.example.json` succeeded. The browser has no third-party JavaScript dependencies or package manifest, so `npm audit` has no applicable dependency tree.
- Dedicated hosted testing, penetration testing, Vercel WAF validation and rendered-browser checks were not performed.

## Decision

Local implementation is bounded and suitable for further review, but public deployment remains gated on a verified existing Vercel project, an active WAF rate limit on both compute routes, owner review of plan usage, hosted build success, and external smoke/security checks.
