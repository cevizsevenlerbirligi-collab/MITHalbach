# MITHALBACH Project Changelog

## 2026-12-20 - Recovery, scientific boundaries and deployment adapter
- Preserved the pre-existing sprint and artifact inventory; left the primary worktree unchanged.
- Hardened wind Cp-table domain handling and zero-speed torque status, PMSG finite dq power balance, and explicit-Euler thermal stability.
- Added finite-input/overflow guards for the MPPT reference equations and bounded, bodyless HTTP handling for the Vercel adapter.
- Added fixed-magnetization multi-magnet interaction reporting with preserved ring metadata and a 64-magnet cap.
- Added the loss registry/duplicate-safe watt ledger; unimplemented mechanisms and M270 W/kg data remain explicit.
- Added a Vercel GET-only health/preview adapter with bounded fixed computation, input hashes, runtime metadata, response cap and no persistence; deployment remains blocked pending project identity/history.
- Added execution, reconciliation, scientific verification, deployment and loss-registry records. The four generated evidence artifacts remain unreviewed.
- Re-ran the complete suite after implementation: 485 passed, no failures/errors/skips (64.780 s unittest duration).

## 2026-12-20 - Master control records
- Verified isolated branch and Phase 1 diff.
- Rechecked 448 tests: 446 passing, 2 optional-`mpmath` skips, 0 failures/errors.
- Added master roadmap, project state, scientific decisions, bibliography, validation matrix and next-action record.
- Installed declared `verification` extra and ran 10 Newell tests: all passed, including former 70-digit/far-field skips.
- Added versioned `/api/contracts` and `/api/configuration` endpoints and fixed oversized-body handling.
- Added actual Halbach target/leakage B-vector spatial fields and 449-test full-suite pass.
- Added wind, PMSG dq, optimal-torque MPPT and lumped thermal formula units.
- Full suite rechecked: 466 tests passed, no skips.

## 2026-12-20 - Teacher-facing web laboratory implementation
- Added a responsive static homepage, magnetic field workspace, bounded Halbach comparison workspace and methods/evidence presentation; no external frontend dependency or fabricated calculation output.
- Added strict POST APIs for finite-prism field maps and single-ring Halbach evaluation/search, reusing the canonical engine with request, response, geometry, sample and compute bounds.
- Updated Vercel static/function configuration and security headers; preserved the local loopback server and its API behavior.
- Added web architecture, API contracts, security, deployment and external verification records. Deployment remains blocked pending intended project identity/history, WAF rate-limit configuration and safe Preview eligibility.
- Fresh full suite: 494 passed with no failures/errors/skips; two additional static web asset/navigation tests passed separately. `pip-audit` found no known vulnerabilities in audited installed distributions; Bandit reported three Low findings in pre-existing non-web code.
