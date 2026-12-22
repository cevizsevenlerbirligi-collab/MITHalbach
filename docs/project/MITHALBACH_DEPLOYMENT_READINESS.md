# MITHalbach Web Deployment Readiness

Status date: 2026-12-21  
Deployment status: NOT_DEPLOYED  
Public URL: none

> **Latest audit:** The existing project `mit-halbach-z97x` remains inaccessible. With the user's authorization, a new Hobby project `mithalbach` was created and configured with `public` as its output directory. GitHub linking is blocked until a GitHub Login Connection is added, and local Vercel builds are blocked by a Windows symlink-cache `EPERM`. No deployment was made. See [the deployment completion report](MITHALBACH_VERCEL_DEPLOYMENT_COMPLETION_REPORT.md) for exact evidence and the remaining Production-approval gate.

## Locally implemented and published

- `public/` provides the responsive homepage, magnetic-field workspace, bounded Halbach comparison, and model/evidence explanation.
- `POST /api/v1/field` and `POST /api/v1/halbach` use the canonical Python calculation engine and enforce request/resource bounds.
- `api/health.py`, the fixed preview route, `vercel.json`, and `.python-version` provide the bounded Vercel adapter/configuration.
- Source is public at https://github.com/cevizsevenlerbirligi-collab/MITHalbach; `main` is the default branch.
- A fresh clone installed documented dependencies and passed all 572 tests with no skips.

## Remaining deployment gates

- The new Hobby project `mithalbach` exists, but its GitHub repository is not connected because the Vercel account needs a GitHub Login Connection. The owner-designated old project is not visible.
- The new project has no deployments. Its root directory is the repository root, framework is unset, output directory is `public`, and no environment variables are configured.
- Configure and verify a Vercel WAF rate limit for both calculation routes before exposing public compute.
- Vercel requires a new project's first deployment to be Production, even when requesting Preview. That Production deployment is not authorized.
- A hosted build, public HTTPS URL, external browser/security-header check, rate-limit check, and local/deployed numerical comparison remain unperformed.

## Evidence boundary

The local suite and calculations establish software behavior only. No physical experiment, full-system validation, or hosted runtime result is claimed.
