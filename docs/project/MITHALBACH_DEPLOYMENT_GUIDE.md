# MITHalbach Vercel Deployment Guide

Status date: 2026-12-21  
Current status: source is public in GitHub; no Vercel project linked and no deployment made.

## Project shape

- Repository root: https://github.com/cevizsevenlerbirligi-collab/MITHalbach; default branch `main`.
- Framework preset: Other (`framework: null`).
- Static output directory: `public`.
- Python version: 3.12 via `.python-version`.
- Functions: `/api/health`, `/api/v1/preview`, `/api/v1/field`, `/api/v1/halbach`, with per-function `maxDuration` and explicit source/config file inclusion in `vercel.json`.
- Runtime dependencies: declared by `pyproject.toml`; the frontend has no npm dependencies or build step.
- Environment variables/secrets: none required by the current implementation.
- Storage/jobs: none.

## Required safe sequence

1. An authorized project owner identifies the **existing intended Vercel project** and confirms its linked repository, team/account, prior deployment history, production branch, plan and function settings. Do not create or link a second project by guess.
2. Check that the project already has at least one deployment. Official Vercel documentation states the first deployment is Production even with `--target=preview`, a non-production branch, or a failed first deployment. Do not make a first deployment from this checkout.
3. Inspect the project's root directory, framework, output directory, Python runtime, production branch, preview environment and existing deployment protection. Make no settings changes without explicit authorization.
4. Review usage and billing. The current functions are bounded, but a worst-case six-magnet Halbach request took 6.461 seconds locally. Hobby's published CPU allowance is 4 hours/month, with 1 million invocations and 360 GB-hours memory; Pro CPU/memory usage can incur charges. The account plan and current usage are unknown.
5. Before exposing the POST endpoints, configure and verify a Vercel WAF rate-limit rule for both `/api/v1/field` and `/api/v1/halbach`. WAF rate limiting is documented for all plans; Hobby has one rate-limit rule per project and uses fixed-window limits. Choose the request threshold with the project owner. Do not enable a paid tier or add storage.
6. Publish only a Preview deployment from the existing project and intended feature branch, after checking repository and project identities. Do not deploy from `main`, promote to Production, change the production branch, or bypass deployment protection.
7. Record the generated Preview URL and exact deployment identity, then complete every check in `MITHALBACH_EXTERNAL_VERIFICATION.md`. A successful local test is not a deployment.

## Current blockers

- The Vercel CLI is authenticated, but the available Hobby team lists no projects or deployments. The owner-designated existing project is not visible in that team.
- No `.vercel/project.json` is present, and no project-specific deployment history/settings have been verified.
- The first-deployment Production risk cannot be ruled out.
- No WAF rule or external URL exists. Hosted runtime and local/deployed numerical parity remain unverified.

## Current official platform references

- [Python runtime](https://vercel.com/docs/functions/runtimes/python), updated 2026-12-15: Python 3.12 is the default; dependencies can be declared in `pyproject.toml`; Python function bundle limit is 500 MB; relative file reads use the project-root working directory.
- [Python `/api` functions](https://vercel.com/docs/functions/runtimes/python/api-directory), updated 2026-08-12: file-based Python functions map from `/api/` and can use a `BaseHTTPRequestHandler` subclass; a detected framework preset takes precedence, so this repository sets `framework: null`.
- [Environments](https://vercel.com/docs/deployments/environments), updated 2026-12-16: first deployment of a new project is Production, even when targeting Preview; existing-project branch deployments can be Preview subject to project settings.
- [Function limits](https://vercel.com/docs/functions/limitations), updated 2026-12-11: limits vary by plan/runtime; the standard Python bundle limit is 500 MB.
- [Vercel configuration](https://vercel.com/docs/project-configuration/vercel-json), updated 2026-10-06: `framework`, `outputDirectory`, `headers`, `functions`, `includeFiles` and `maxDuration` are supported configuration properties.
- [Hobby plan](https://vercel.com/docs/plans/hobby), updated 2026-11-12: Hobby allowances and current pause behavior.
- [Functions usage/pricing](https://vercel.com/docs/functions/usage-and-pricing), updated 2026-12-16: Fluid compute uses Active CPU, provisioned memory and invocation accounting.
- [WAF rate limiting](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting), updated 2026-11-20: rate limiting is available on all plans; counters are per-region; Hobby permits one rate-limit rule per project and uses fixed-window limits.

These references describe platform behavior. No Vercel build or project-specific setting has been verified.
