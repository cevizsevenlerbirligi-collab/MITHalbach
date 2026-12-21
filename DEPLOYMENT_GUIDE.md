# MITHalbach Deployment Guide

Status date: 2026-12-21

## Current state

The source is public at https://github.com/cevizsevenlerbirligi-collab/MITHalbach. The repository default branch is `main`. Vercel CLI authentication is available, but the currently accessible team lists no projects or deployments. The existing project identified by the owner is not visible in that team, so no project has been linked and no deployment has been made.

## Runtime structure

- Static UI: `public/index.html`, `public/styles.css`, `public/app.js`
- Field API: `api/v1/field.py`
- Halbach API: `api/v1/halbach.py`
- Fixed preview compatibility route: `api/v1/preview.py`
- Health route: `api/health.py`
- Shared calculation contracts: `src/mithalbach/web_laboratory.py`
- Canonical physics: `src/mithalbach/multimagnet.py` and `src/mithalbach/halbach.py`
- Vercel configuration: `vercel.json`
- Python runtime selection: `.python-version`

The frontend has no framework build. Vercel serves `public/` and runs the Python functions under `api/`; calculations use the canonical Python engine.

## Required project checks

1. Identify or obtain access to the existing Vercel project and confirm its team and linked GitHub repository.
2. Inspect prior deployment history and verify that Preview deployment cannot replace or publish Production.
3. Confirm Hobby usage and ensure no paid plan or service is activated.
4. Configure and verify route-specific rate limits for `/api/v1/field` and `/api/v1/halbach`.
5. Deploy only a Preview after the existing project is verified; do not create a substitute project or run a Production deployment without explicit authorization.

Vercel documentation describes a first deployment as Production. If the existing project has no prior deployment, stop for explicit owner approval before deploying.

## Local verification

From the repository root, run:

```powershell
python -m unittest discover
node --check public\app.js
git diff --check
python -m pip check
```

The latest integrated suite passed 572 tests with 2 explicitly skipped. This is software verification only.

## Post-deployment checks

Use the real HTTPS URL returned by Vercel. Test finite-prism and Halbach calculation workflows externally, verify the evidence labels and response bounds, and compare deployed numerical results with the same local requests. Do not claim parity until values have been compared.
