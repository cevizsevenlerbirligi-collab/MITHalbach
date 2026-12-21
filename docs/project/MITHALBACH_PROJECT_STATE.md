# MITHALBACH Persistent Project State

> **Latest web-laboratory checkpoint (2026-12-20):** Full unittest discovery ran 494 tests: all passed, no failures/errors/skips; two additional public-page asset checks passed in a separate targeted run. See `MITHALBACH_TEST_REPORT.md`. A responsive homepage, finite-prism field workspace and bounded Halbach workspace now call the canonical engine through strict POST APIs. The web app is local source only and is not deployed; GitHub/Vercel identity and safe Preview blockers remain. Wind, PMSG, MPPT and single-node thermal formula modules are not complete or experimentally validated subsystems. No physical experiment or full-system validation is claimed.

## Repository
- Isolated repository: `[local path]`
- Branch: `s12-platform-redesign-20261220`
- Starting commit: `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`
- Protected primary worktree: `[local path]` - untouched

## Verified Phase 1
- Working changes are present in the isolated branch and are not committed.
- 448 tests rechecked on 2026-12-20: 446 passing, 2 skipped, 0 failures.
- Optional `verification` extra was installed; 10 Newell tests passed, including 2 former skips.
- Existing untracked `artifacts/` directory is preserved.
- Added typed contract/configuration read endpoints without changing the fixed Halbach solver path.
- Added actual target/leakage spatial B-vector samples to the Halbach result contract.
- Full suite rechecked with verification extra: 449 tests passed, no skips.
- Added source-table-only wind operating-point equations.
- Added linear PMSG dq equations and optimal-torque MPPT references.
- Added single-node lumped thermal equations.
- Full suite rechecked: 466 tests passed, no skips.

## Current evidence
- Public field and Halbach calculation contracts, adapters and browser UI: implemented and software-tested locally; no hosted runtime or external browser verification.
- Finite-prism and Halbach code: implemented.
- CMG 2D polar solver: implemented.
- CMG load-angle sweep: screening only.
- Idealized axis-aligned cuboid FEM: executed in earlier evidence; not gear-level validation.
- Wind available-power/Cp-table, linear PMSG dq, MPPT reference and single-node thermal formula modules: implemented and software-tested; no turbine map, generator parameter set, converter, closed-loop control, coupled dynamics or subsystem validation.
- Spatial browser field visualization: implemented in the public field workspace; no rendered browser or hosted verification.
- Experimental measurements: unavailable.

## Current decision
Keep the public calculation routes bounded and undeployed until the intended Vercel project and prior deployment history are verified, owner-approved WAF rate limiting is configured, and safe Preview eligibility is proven. GitHub publication is blocked by repository access and missing author identity. Next scientific work requires source-backed turbine, gear and PMSG reference parameters; do not jump to BEM, power electronics or integrated dynamics with missing inputs.
