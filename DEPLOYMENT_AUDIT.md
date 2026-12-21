# MITHalbach Deployment Audit

Status date: 2026-12-21

## Verified facts

- Active sprint checkout: `[local path]`
- Branch: `s12-platform-redesign-20261220`
- HEAD: `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`
- Origin: `https://github.com/[original repository owner]/MITHalbach.git`
- Protected primary checkout: `[local path]`
- Primary branch: `virtual-lab-development`
- Primary HEAD: `efbe12c95d17d573f48ef792c06768ceb44a1738`
- The primary worktree was read only; it was not edited or reconciled by file copy.
- Sprint status contains pre-existing modified tracked files and untracked files. No reset, clean, commit, push, branch switch or protected-worktree edit was performed.
- Fresh full unittest discovery reported 496 tests, 0 failures, 0 errors, 0 skips.
- The previous 62-entry recovery archive exists and was readable.
- `git diff --check` passed.
- `python -m pip check` passed.
- `node --check public\app.js` passed.
- The public frontend exists under `public/` and calls `/api/v1/field` and `/api/v1/halbach`.
- Both public calculation handlers call `mithalbach.web_laboratory`, which calls the canonical finite-prism and Halbach engine implementations.
- No browser executable was found on the audited PATH.
- Vercel CLI 69.6.1 was available through `npx.cmd`; no existing Vercel credentials or `.vercel/project.json` were present.
- GitHub CLI is authenticated to `[authenticated GitHub account]`, but `gh repo view [original repository owner]/MITHalbach` could not resolve the repository.
- No public HTTPS URL, external smoke test, deployed result, GitHub commit or Vercel deployment exists.

## Agent-reported historical facts

- The previous agent reported 494 tests, later verified as 496 in the actual discovery of the current checkout.
- The previous recovery archive contained 62 entries and was readable; it is only a preserve/recovery artifact, not scientific evidence.
- Historical reports of a Vercel project name `[existing Vercel project]` are unverified. No project settings or deployments could be found.

## Unverified assumptions

- Whether the intended GitHub repository exists but is inaccessible to the active account.
- Whether the Vercel project/account associated with `[existing Vercel project]` is still available to the owner.
- Whether an existing Vercel project has a deployment history or a safe Preview branch.
- Whether Vercel function cold-start and runtime behavior remain within the configured 15-second limit.
- Whether the static CSP and WAF configuration work in the hosted environment.

## Identified defects and mitigations

- No current project link exists; deployment cannot proceed without owner login/project authorization.
- The public service has no in-function per-IP rate counter. A Vercel WAF rule must be separately configured and verified before public abuse exposure.
- The Halbach public search is a bounded local heuristic, not a global optimum or experimentally verified design.
- The UI's field plane correctly rejects points inside or on finite prisms.
- The generated artifacts remain `NOT_YET_REVIEWED`; hashes do not prove scientific correctness.
- Bandit reported:
  - B404/B603 in the existing FEM subprocess runner. The runner uses `subprocess.run` with `shell=False`, a resolved executable, timeout and case-directory working directory. It is an external FEM tool boundary, not an exposed web route.
  - B110 in the existing local loopback HTTP oversized-body drain. This broad `except` was narrowed to connection-related exceptions for clearer error handling.
- `pip-audit --local --skip-editable` found no known vulnerabilities in audited installed distributions. The editable project was skipped.

## Owner actions required

1. Supply/authorize Vercel login for the account that owns or is authorized to view the intended project.
2. Identify the existing project by account/team/project identity; do not create a guess-named project.
3. Confirm repository access and the exact intended GitHub owner/repository, or grant the authenticated account access.
4. Supply the intended Git author name and email before any commit.
5. Authorize a Preview deployment only after existing project history, production branch and WAF/plan limits are reviewed.

GitHub and Vercel deployment operations remain blocked by external authentication/identity. Independent local work is allowed to continue.

## Classification

- GitHub publication: **BLOCKED BY OWNER ACTION**
- Vercel project/deployment: **BLOCKED BY OWNER ACTION**
- Local scientific/software work: **NOT BLOCKED**
- External browser verification: **BLOCKED BY PLATFORM** (no authenticated project or public URL)
- Physical scientific validation: **BLOCKED BY SCIENTIFIC VALIDATION**
