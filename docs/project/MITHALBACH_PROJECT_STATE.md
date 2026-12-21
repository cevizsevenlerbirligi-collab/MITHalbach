# MITHALBACH Persistent Project State

> **Latest integrated checkpoint (2026-12-21):** The standard scientific base, sprint web laboratory, and protected primary scientific changes are integrated in the public GitHub repository. The default branch is `main`; the integrated source commit is `a3df75199a79f6ca6b8542c738b70204d2ab1354`. An independent clean clone installed the documented dependencies and passed all 572 tests with no skips. Vercel CLI access is available, but the accessible team lists no projects or deployments; no hosted deployment exists. No physical experiment or full-system validation is claimed.

## Repository
- Public repository: https://github.com/cevizsevenlerbirligi-collab/MITHalbach
- Default branch: `main`
- Integrated source commit: `a3df75199a79f6ca6b8542c738b70204d2ab1354`
- Original candidate worktrees: preserved unchanged

## Historical sprint milestones
- The sprint changes were captured in the integrated source rather than left uncommitted.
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
Keep public calculation routes bounded and undeployed until the owner-designated Vercel project and prior deployment history are visible, route-specific WAF rate limiting is configured, and safe Preview eligibility is proven. GitHub publication is complete. Next scientific work requires source-backed turbine, gear and PMSG reference parameters; do not jump to BEM, power electronics or integrated dynamics with missing inputs.
