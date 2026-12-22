# MITHALBACH Vercel Deployment Readiness and Verification

Status date: 2026-12-21
Outcome: PRE-DEPLOYMENT READY, AWAITING EXPLICIT PRODUCTION APPROVAL — the authorized new project exists, application and canonical-engine checks pass, and no deployment exists. GitHub linking and local Windows Vercel build tooling remain blocked, and Vercel will classify the first project deployment as Production.

## Repository and revision audited

- Repository: https://github.com/cevizsevenlerbirligi-collab/MITHalbach
- Full test-suite revision: `baf07197e71bc69a6d4f759c458a2a716353aded`
- Vercel dry-run and live-project source: `main`, `baf07197e71bc69a6d4f759c458a2a716353aded`
- Exact runtimes: Python 3.12.10, Node.js 24.18.0, Vercel CLI 69.7.0
- GitHub default branch: `main`
- The independent clone was clean before this report update.

## Vercel identity and project discovery

Inspection used Vercel CLI 69.6.1. `whoami` returned `cevizsevenlerbirligi-3398`. The only accessible team is `cevizsevenlerbirligi-3398` on the Hobby plan. The owner-designated existing project `mit-halbach-z97x` remains invisible (`project_not_found`); it was not changed.

| Project check | Result |
|---|---|
| `vercel teams ls` | One accessible Hobby team |
| `vercel project inspect mit-halbach-z97x` | `project_not_found` |
| `vercel ls` | No deployments |
| `vercel env ls --project mithalbach` | No environment variables |
| New project | `mithalbach`, created under the Hobby team with ID `prj_WlfO7keK9WCiSLU8UWNm6fABxegX` |
| New project deployment list | Empty |

The new project settings are: repository root (`rootDirectory: null`), no framework preset (`framework: null`), `outputDirectory: public`, and no explicit build or install command. The project has no GitHub repository connection and no deployments. Its Node version setting is `26.x`; the Python functions select Python 3.12 from the repository's `.python-version`. No environment variables were added.

The GitHub connection attempt failed with HTTP 400 and `userActionRequired`: "You need to add a Login Connection to your GitHub account first." The repository remains unlinked. Vercel's account settings require the owner to add a GitHub login connection; this is separate from the public repository being readable on GitHub. No access token or credential was requested or recorded.

The previous `project_not_found` result does not distinguish a wrong Vercel account/team from missing team or project permissions. It is not evidence that the old project was deleted or does not exist elsewhere.

## Repository deployment configuration audit

| Area | Finding |
|---|---|
| `vercel.json` | Valid JSON; `framework: null` keeps file-based Python functions distinct from framework routing; `outputDirectory` is `public`; static security headers and a restrictive same-origin CSP are configured. |
| Python runtime | `.python-version` selects Python 3.12. `pyproject.toml` supports Python >=3.10 and declares NumPy as the runtime dependency. |
| Python handlers | Four `/api` files use Vercel-supported `BaseHTTPRequestHandler` handlers: `/api/health`, `/api/v1/preview`, `/api/v1/field`, and `/api/v1/halbach`. |
| Function files | `vercel.json` declares per-function `maxDuration` values of 1, 10, or 15 seconds. The preview, field, and Halbach functions explicitly include the required `src/mithalbach/**` and configuration files. All include patterns resolve to tracked repository content. |
| Static assets | `public/index.html`, `public/app.js`, and `public/styles.css` are present; no npm build or npm runtime dependencies are declared. |
| Canonical calculations | Field and Halbach handlers call `mithalbach.web_laboratory`, which routes calculations to the Python scientific engine. Tests compare results to canonical engine behavior; these are not mock responses. |
| Environment variables | The audited handlers and calculation modules do not read environment variables. The new project has none configured; variables on the inaccessible old project could not be inspected. |
| Project build/package | Source configuration, file inclusion, and the CLI dry-run inventory were checked. Local `vercel build --standalone` and normal build attempts are blocked by `EPERM` while Vercel CLI 69.7.0 creates Windows symlinks in its builder cache. Clearing the cache did not resolve it. |

`vercel deploy --dry --json --project mithalbach --scope cevizsevenlerbirligi-3398` exited 0 without uploading files or creating a deployment. It detected framework `Other` and inventoried 379 files (2,919,599 bytes), including all four API handlers, the static assets, and the Python engine. Eight ignored items included `.git`, `.venv`, and Python caches. This is a local CLI file/configuration scan, not a remote Vercel build or a measured serverless function bundle.

The source enforces a 32 KiB JSON request limit and a 256 KiB calculation-response limit. Field calculations accept at most 12 magnets and a 25-by-25 grid. Halbach evaluation accepts at most six magnets and one optimizer sweep. Methods, paths, input shapes, numeric bounds, and content type are validated. The preview route evaluates a fixed, labeled analytic case; the finite-prism and Halbach POST routes perform request-derived calculations through the canonical engine.

No WAF rate-limit rule can be verified from repository files. A public compute API should not be exposed until the project owner verifies a rate-limit rule for the calculation routes and approves any associated usage/pricing prompt. Vercel documents one fixed-window rate-limit rule per Hobby project.

## Tests and checks

The full and focused test commands were run from the root of a clean independent clone of the published repository, on Python 3.12.10 with NumPy 2.5.5 and `mpmath` 1.4.1 installed. Static checks targeted the same clone.

| Check | Result |
|---|---|
| `python -m unittest discover -v` | 572 run; 572 passed; 0 failures; 0 errors; 0 skipped; exit 0; unittest duration 213.318 s |
| API, contract, finite-prism, Halbach, validation and boundary selectors | 87 run: 87 passed (earlier run); 56 local loopback/platform checks: 56 passed |
| `python -m pip check` | No broken requirements |
| `node --check public/app.js` | Passed |
| Deployment-config structural check | Passed: JSON, Python version, runtime dependency, function mappings, durations, include-file globs, API files, config data and static assets |

The earlier staging report of two skips is consistent with the optional verification dependency being absent in that environment. The two skipped tests are the `NewellHighPrecisionTests` methods guarded by `mpmath`; the clean clone installed the `.[verification]` extra, so both ran and passed. No tests were disabled or weakened.

Local canonical-engine/HTTP parity was measured with identical JSON payloads:

| Local matrix check | Result |
|---|---|
| Finite-prism HTTP handler | 200; 75 B-field samples compared; maximum absolute error 0 T; RMS error 0 T |
| Halbach HTTP handler | 200; 100 numeric fields compared; maximum absolute error 0; RMS error 0 |
| Health route | 200 |
| Invalid field payload | 400 |
| GET/nonexistent handler route | 405 |
| POST/nonexistent route | 404 |

This proves local handler output matches direct canonical-engine output in the tested payloads. It does not establish deployed numerical parity, serverless runtime behavior, or physical validation.

## Deployment and external checks

The repository is not linked to the new project, so no Preview or Production deployment was attempted. There is no HTTPS deployment URL to test. The static site, `/api/health`, finite-prism endpoint, Halbach evaluation/optimization, live security headers, serverless runtime, response timing, and deployed-versus-local numerical parity remain unverified. No Production deployment was made, and no experimental or physical validation is claimed.

Vercel's [environment documentation](https://vercel.com/docs/deployments/environments#first-deployment) states that the first deployment of a new project is always Production, even when using `--target=preview` or a non-production branch. The first deployment rule also applies if that deployment fails. Because Production was explicitly not authorized, no CLI or Git-triggered deployment was started.

Vercel's GitHub integration automatically deploys pushes. Do not connect the repository or push a new commit to trigger a build until the owner has decided how to handle the required initial Production deployment.

## Owner action required

1. In Vercel account **Settings > Authentication**, add the GitHub Login Connection that can access `cevizsevenlerbirligi-collab/MITHalbach`. The official settings page is [vercel.com/account/authentication](https://vercel.com/account/authentication). Then the authorized repository link can be retried.
2. Explicitly approve or decline one initial Production deployment for `mithalbach`. Vercel will not create a Preview deployment first; the first deployment must be Production. If approval is declined, the project must remain undeployed. Do not share credentials in chat.

## Official Vercel references checked

- [Python runtime](https://vercel.com/docs/functions/runtimes/python): Python 3.12 support, `pyproject.toml` dependencies, and function packaging.
- [Python functions in `/api`](https://vercel.com/docs/functions/runtimes/python/api-directory): file-based route mapping and `BaseHTTPRequestHandler` support.
- [Vercel project configuration](https://vercel.com/docs/project-configuration/vercel-json): `framework`, `outputDirectory`, `headers`, `functions`, `includeFiles`, and `maxDuration`.
- [Function duration limits](https://vercel.com/docs/functions/configuring-functions/duration) and [Hobby plan](https://vercel.com/docs/plans/hobby): Hobby maximum function duration is 300 seconds.
- [WAF rate limiting](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting): rate limiting is available on Hobby; one rule per project, fixed-window strategy.
- [First-deployment behavior](https://vercel.com/docs/deployments/environments#first-deployment): a new project's first deployment is Production, including CLI `--target=preview`.
- [Vercel Git connections](https://vercel.com/docs/cli/git): `vercel git connect` links a Git repository; this project still needs the account's GitHub Login Connection.
