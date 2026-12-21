# MITHalbach Web Deployment Readiness

Status date: 2026-12-21  
Deployment status: NOT_DEPLOYED  
Public URL: none

> **Latest audit:** The existing project `mit-halbach-z97x` is not visible in the authenticated account's only accessible Hobby team. No project was linked or changed. See [the deployment completion report](MITHALBACH_VERCEL_DEPLOYMENT_COMPLETION_REPORT.md) for the Vercel discovery, configuration audit, exact test results, and required owner action.

## Locally implemented and published

- `public/` provides the responsive homepage, magnetic-field workspace, bounded Halbach comparison, and model/evidence explanation.
- `POST /api/v1/field` and `POST /api/v1/halbach` use the canonical Python calculation engine and enforce request/resource bounds.
- `api/health.py`, the fixed preview route, `vercel.json`, and `.python-version` provide the bounded Vercel adapter/configuration.
- Source is public at https://github.com/cevizsevenlerbirligi-collab/MITHalbach; `main` is the default branch.
- A fresh clone installed documented dependencies and passed all 572 tests with no skips.

## Remaining deployment gates

- The Vercel CLI is authenticated, but the available Hobby team lists no projects or deployments. The owner-designated existing project is not visible in that team.
- Identify or grant access to the existing project and verify its repository link and prior deployment history.
- Configure and verify a Vercel WAF rate limit for both calculation routes before exposing public compute.
- Confirm that Preview deployment will not publish or replace Production. Do not make a first Production deployment or create a substitute project without explicit owner authorization.
- A hosted build, public HTTPS URL, external browser/security-header check, rate-limit check, and local/deployed numerical comparison remain unperformed.

## Evidence boundary

The local suite and calculations establish software behavior only. No physical experiment, full-system validation, or hosted runtime result is claimed.
