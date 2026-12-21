# MITHalbach Deployment Audit

Status date: 2026-12-21

## Verified GitHub transfer

- Public repository: https://github.com/cevizsevenlerbirligi-collab/MITHalbach
- Default branch: `main`
- Integrated revision: `a3df75199a79f6ca6b8542c738b70204d2ab1354`
- Thirteen branches were published without force-pushing; no tags existed in the inspected source repositories.
- Source histories and local changes are represented in the integrated tree. Original worktrees were not modified.
- A fresh clone matched the approved Git tree, installed documented dependencies, and passed all 572 tests with no skips; the latest unittest-reported duration was 104.837 seconds.

## Verified source and software

- The public UI and API use the shared Python calculation engine; no physics implementation was rewritten in JavaScript.
- The integrated suite passed 572 tests with 2 explicitly skipped in 103.922 seconds using Python 3.12.10.
- The source ZIP and manifest verified: 614 files, with all recorded hashes and sizes matching. Three Git bundles verified as complete.
- Imported numerical-study artifacts retain `NOT_YET_REVIEWED` evidence labels; their recorded source hashes match tracked files.
- Software tests and numerical simulations do not establish physical or experimental validation.

## Current Vercel state

- The Vercel CLI is authenticated and reports a Hobby account with one available team.
- The accessible team has no listed projects or deployments; no project link is present in the repository.
- No project settings were changed and no deployment was made.
- The user-designated existing project is not visible in the currently accessible team. This is a project/team access or linkage issue, not a Vercel login failure.

## Remaining deployment gates

1. Identify or grant access to the existing Vercel project and confirm its linked repository/team.
2. Verify prior deployment history and a safe Preview workflow. Do not create a replacement project or risk a first Production deployment without explicit authorization.
3. Configure and verify rate limits for public calculation routes.
4. Run independent HTTPS/browser checks and compare deployed finite-magnet and Halbach outputs with local results.
5. Keep all scientific claims within their documented evidence limits; no physical validation is claimed.
