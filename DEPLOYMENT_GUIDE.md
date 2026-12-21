# MITHalbach Deployment Guide

Status date: 2026-12-21

## Current deployment state

No deployment exists. The repository has not been published or committed for publication, no Vercel project is linked, no Vercel account is logged in, and no public URL exists.

## Local source structure

- Static UI: `public/index.html`, `public/styles.css`, `public/app.js`
- Field API: `api/v1/field.py`
- Halbach API: `api/v1/halbach.py`
- Fixed preview compatibility route: `api/v1/preview.py`
- Health route: `api/health.py`
- Shared contracts/calculations: `src/mithalbach/web_laboratory.py`
- Canonical physics: `src/mithalbach/multimagnet.py` and `src/mithalbach/halbach.py`
- Vercel configuration: `vercel.json`
- Python runtime selection: `.python-version`

The frontend has no framework build. Vercel should serve `public/` directly and execute Python functions under `api/`.

## Owner prerequisites

1. Log in to Vercel through the authorized owner account from a browser or CLI.
2. Identify the existing intended project and team/account. Do not create a similarly named project.
3. Confirm its linked GitHub repository, production branch, existing deployments and Preview behavior.
4. Confirm that adding the account's first project deployment cannot unexpectedly replace or publish Production.
5. Review Hobby usage and ensure no paid plan/service is activated.
6. Configure and verify a route-specific WAF rate limit for `/api/v1/field` and `/api/v1/halbach`.
7. Confirm GitHub repository access and supply an intended Git author identity.

## Safe build sequence

1. `Set-Location [local path]`
2. `.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v`
3. `node --check public\app.js`
4. `git diff --check`
5. `.\\.venv\\Scripts\\python.exe -m pip check`
6. Review `git status`, secrets and generated artifacts.
7. Commit only after repository access and author identity are verified.
8. Push only the verified sprint branch or deployment branch; never push to `main` without authorization.
9. Link or use the existing Vercel project without changing production settings.
10. Deploy a Preview and capture the exact returned URL.

Do not run `vercel deploy --prod`, change the production branch or run the temporary deployment claim flow until explicit owner authorization and project verification are complete.

## API smoke payload

A representative field payload is in `tests/test_web_laboratory.py`. It contains one finite prism and a 5 × 5 plane. It should execute locally and should match the deployed result within the recorded floating-point tolerance.

Invalid payload checks include malformed JSON, duplicate JSON keys, `NaN`, `Infinity`, interior/surface sample points, overlapping prisms, oversized bodies and unsupported methods.

## Recovery

The sprint recovery archive is:
`[local path]`

Do not reset or clean the checkout. Restore individual files only after reviewing the archive and current source.
