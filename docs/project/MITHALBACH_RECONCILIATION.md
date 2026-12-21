# MITHalbach Source Reconciliation

Status date: 2026-12-21

## Integrated sources

The standard scientific base, isolated sprint checkout, and protected primary scientific worktree were inspected independently. Their histories share the verified base `5520237f3918415467308470e1338df24cfd990c`.

- The standard checkout supplied the common scientific history.
- The sprint checkout supplied the public UI, bounded Vercel APIs, and its local changes.
- The protected primary worktree supplied scientific modules and its local changes; the worktree itself was not modified.

No single source was selected as complete by timestamp. The public integration combines the valuable source trees and preserves the source commit histories.

## Conflict resolution

Six overlapping files were reconciled using both source versions and their tests. The result retains the local/public API contracts, canonical geometry and interaction endpoints, exact angle gradients, bounded request handling, both test sets, and both roadmap tracks. Stale inverse-design test fixtures were updated to use the current explicit rotor and magnetization phase fields.

## Verification and preservation

- Integrated source is published at https://github.com/cevizsevenlerbirligi-collab/MITHalbach; `main` is the default branch.
- Fresh independent clone matched the approved Git tree and passed all 572 tests with no skips.
- The original candidate directories remain unchanged.
- Source-only archive and manifest, plus complete standard/primary/sprint Git bundles, remain outside the repository.
- No force-push, reset, history deletion, or source-worktree replacement was used.
- Numerical-study artifacts remain `NOT_YET_REVIEWED`; software verification does not imply experimental validation.
