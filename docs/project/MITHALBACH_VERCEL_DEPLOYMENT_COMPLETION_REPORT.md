# MITHALBACH Vercel Deployment Readiness and Verification

Status date: 2026-12-21
Outcome: BLOCKED — the existing Vercel project is not visible in the authenticated account's only accessible team. No project was linked or changed, and no deployment was made.

## Repository and revision audited

- Repository: https://github.com/cevizsevenlerbirligi-collab/MITHalbach
- Audited branch and source revision: `main`, `47808f223cea5e4e595e1f7e5d0ffe4d322285d7`
- GitHub default branch: `main`
- The independent clone was clean before this documentation report was added.

## Vercel identity and project discovery

Read-only inspection used Vercel CLI 69.6.1. `whoami` returned `cevizsevenlerbirligi-3398`. The only accessible team was `cevizsevenlerbirligi-3398` on the Hobby plan.

| Read-only check | Result |
|---|---|
| `vercel teams ls` | One accessible Hobby team |
| `vercel project ls` | No projects |
| `vercel project inspect mit-halbach-z97x` | `project_not_found` |
| `vercel ls` | No deployments |
| Repository-local `.vercel/project.json` | Absent |

The project’s linked repository, Production branch, deployment history, environment-variable names, and project-level configuration therefore could not be inspected. The CLI result does not distinguish an account/team mismatch from missing team or project permissions; it is not evidence that the project was deleted or does not exist elsewhere. No project settings were changed.

## Repository deployment configuration audit

| Area | Finding |
|---|---|
| `vercel.json` | Valid JSON; `framework: null` keeps file-based Python functions distinct from framework routing; `outputDirectory` is `public`; static security headers and a restrictive same-origin CSP are configured. |
| Python runtime | `.python-version` selects Python 3.12. `pyproject.toml` supports Python >=3.10 and declares NumPy as the runtime dependency. |
| Python handlers | Four `/api` files use Vercel-supported `BaseHTTPRequestHandler` handlers: `/api/health`, `/api/v1/preview`, `/api/v1/field`, and `/api/v1/halbach`. |
| Function files | `vercel.json` declares per-function `maxDuration` values of 1, 10, or 15 seconds. The preview, field, and Halbach functions explicitly include the required `src/mithalbach/**` and configuration files. All include patterns resolve to tracked repository content. |
| Static assets | `public/index.html`, `public/app.js`, and `public/styles.css` are present; no npm build or npm runtime dependencies are declared. |
| Canonical calculations | Field and Halbach handlers call `mithalbach.web_laboratory`, which routes calculations to the Python scientific engine. Tests compare results to canonical engine behavior; these are not mock responses. |
| Environment variables | The audited handlers and calculation modules do not read environment variables. Existing Vercel project variables could not be inspected because the project is not visible. |
| Project build/package | Source configuration and package inclusion declarations were checked, but a Vercel project build and actual function-bundle inspection were not possible without project access. |

The source enforces a 32 KiB JSON request limit and a 256 KiB calculation-response limit. Field calculations accept at most 12 magnets and a 25-by-25 grid. Halbach evaluation accepts at most six magnets and one optimizer sweep. Methods, paths, input shapes, numeric bounds, and content type are validated. The preview route evaluates a fixed, labeled analytic case; the finite-prism and Halbach POST routes perform request-derived calculations through the canonical engine.

No WAF rate-limit rule can be verified from repository files. A public compute API should not be exposed until the project owner verifies a rate-limit rule for the calculation routes and approves any associated usage/pricing prompt. Vercel documents one fixed-window rate-limit rule per Hobby project.

## Tests and checks

The full and focused test commands were run from the root of a clean independent clone of the published repository, on Python 3.12.10 with NumPy 2.5.5 and `mpmath` 1.4.1 installed. Static checks targeted the same clone.

| Check | Result |
|---|---|
| `python -m unittest discover -v` | 572 run; 572 passed; 0 failures; 0 errors; 0 skipped; exit 0; unittest duration 157.116 s |
| API, contract, finite-prism, Halbach, validation and boundary selectors | 87 run; 87 passed; 0 failures; 0 errors; 0 skipped; exit 0; unittest duration 38.388 s |
| `python -m pip check` | No broken requirements |
| `node --check public/app.js` | Passed |
| Deployment-config structural check | Passed: JSON, Python version, runtime dependency, function mappings, durations, include-file globs, API files, config data and static assets |

The earlier staging report of two skips is consistent with the optional verification dependency being absent in that environment. The two skipped tests are the `NewellHighPrecisionTests` methods guarded by `mpmath`; the clean clone installed the `.[verification]` extra, so both ran and passed. No tests were disabled or weakened.

## Deployment and external checks

No project was available to link, so no Preview or Production deployment was attempted. There is no HTTPS deployment URL to test. The static site, `/api/health`, finite-prism endpoint, Halbach evaluation/optimization, live security headers, serverless runtime, response timing, and deployed-versus-local numerical parity remain unverified. No Production deployment was made, and no experimental or physical validation is claimed.

## Owner action required

Have the owner/admin of the existing Vercel project invite `cevizsevenlerbirligi-3398` to the team or project with access sufficient to inspect settings and create a Preview deployment, or identify the correct Vercel account/team and authenticate through the official interface. The available evidence cannot determine whether the cause is a wrong account/team or missing permission. If the project has no prior deployment, do not create its first deployment without explicit owner approval because it may become Production.

## Official Vercel references checked

- [Python runtime](https://vercel.com/docs/functions/runtimes/python): Python 3.12 support, `pyproject.toml` dependencies, and function packaging.
- [Python functions in `/api`](https://vercel.com/docs/functions/runtimes/python/api-directory): file-based route mapping and `BaseHTTPRequestHandler` support.
- [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json): `framework`, `outputDirectory`, `headers`, `functions`, `includeFiles`, and `maxDuration`.
- [Function duration limits](https://vercel.com/docs/functions/configuring-functions/duration) and [Hobby plan](https://vercel.com/docs/plans/hobby): Hobby maximum function duration is 300 seconds.
- [WAF rate limiting](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting): rate limiting is available on Hobby; one rule per project, fixed-window strategy.
