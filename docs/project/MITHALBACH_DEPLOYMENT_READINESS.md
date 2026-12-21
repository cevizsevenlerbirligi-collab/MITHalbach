# MITHalbach Web Deployment Readiness

Status date: 2026-12-20  
Deployment status: NOT_DEPLOYED  
Public URL: none

## Locally implemented

- `public/` provides a responsive homepage, magnetic field workspace, bounded Halbach comparison and model/evidence explanation.
- `POST /api/v1/field` calls the canonical finite-prism engine with strict input, geometry, sample, request and response bounds.
- `POST /api/v1/halbach` calls the canonical ring and metric functions with a single bounded local coordinate-search pass.
- `GET /api/health` is liveness-only; `/api/v1/preview` remains a fixed, parameterless illustrative compatibility endpoint.
- `vercel.json` configures static output, Python function duration/includes and security headers. `.python-version` selects Python 3.12.
- The local application remains loopback-only and unchanged. No secrets, durable storage, paid database, browser storage or external frontend dependency was added.

## Unverified or blocking

- No Vercel CLI executable, `.vercel/project.json`, authenticated project identity, deployment history or Preview URL is available in this checkout.
- Official Vercel documentation states the first deployment of a new project is Production even when targeting Preview. The intended existing project must be identified and its deployment history/branch settings confirmed before any deployment.
- The calculation API is unauthenticated. Configure and verify a Vercel WAF rate limit for both calculation routes before public use; do not guess the threshold or mutate project settings without owner authorization.
- The intended project's plan, current resource consumption and billing state are unknown. Worst-case local Halbach execution took 6.461 seconds; actual cloud CPU, cold start and cost are unverified. Review account usage before enabling public compute.
- No browser is available for a rendered desktop/mobile inspection. No Vercel function build, hosted calculation parity, external security-header check or rate-limit smoke test was performed.
- No commit or push was made. The intended GitHub repository is not resolvable by the current authenticated CLI identity; Git author name/email are unset.

## Platform research

Current official sources, dates, links and applicability are in `MITHALBACH_DEPLOYMENT_GUIDE.md` and `MITHALBACH_RESEARCH_BIBLIOGRAPHY.md`. The configuration is based on current Vercel Python runtime, file-based `/api` functions, `vercel.json`, deployment-environment, function-limit, Hobby usage and WAF documentation. These sources do not verify a specific account or project.

## Release gate

Do not deploy until the existing project and safe Preview path are verified, owner approves the WAF threshold and resource use, source/tests/build pass, and the deployment is authorized. Do not deploy to Production, change the production branch, add paid services, or claim a public URL. After Preview deployment, complete `MITHALBACH_EXTERNAL_VERIFICATION.md`; any failed check blocks a claim of public readiness.
