# MITHalbach Next Action

Status date: 2026-12-20

## Highest-priority remaining task

Have the project owner identify the intended **existing Vercel project** and confirm its prior deployment history, linked repository/branch, account plan and current Production identity. Deployment must remain blocked until a safe Preview is confirmed and a rate-limit policy for both public compute routes is approved and configured.

The current public site and calculation API are implemented locally, but no Vercel CLI, project link, hosted URL or external smoke test is available. The first deployment of a new Vercel project can become Production. See `MITHALBACH_DEPLOYMENT_GUIDE.md` for the minimum safe sequence.

## Additional blockers and scientific work

- GitHub: authenticated account `[authenticated GitHub account]` cannot resolve `[original repository owner]/MITHalbach`; author identity is unset. Do not commit or push until repository access and the intended author name/email are supplied or corrected.
- Scientific Stage 0: establish source-backed canonical reference geometry and operating parameters before attempting integrated turbine/gear/generator calculations.
- No complete integrated energy-system model or physical experimental validation exists.
- Run external Preview parity, rate-limit and security-header checks only after safe project access and deployment authorization.

## Reproduction

```powershell
Set-Location [local path]
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The latest complete suite result is in `MITHALBACH_TEST_REPORT.md`.
