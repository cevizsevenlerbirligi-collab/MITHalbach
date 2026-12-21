# MITHalbach Repository Reconciliation

Status date: 2026-12-21

## Source histories

The standard, sprint, and primary scientific histories share the verified base `5520237f3918415467308470e1338df24cfd990c`. The sprint source head is `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`; the primary scientific source head is `efbe12c95d17d573f48ef792c06768ceb44a1738`.

The final integration preserves both source histories and includes the locally modified and untracked source in the reconciled tree. No source branch was reset, force-updated, or replaced. Conflicting code and documentation were reviewed and merged; details are recorded in `LOCAL_SOURCE_RECOVERY.md`.

## Preservation

- Original working copies remain unchanged.
- Source ZIP/manifest and three complete Git bundles are retained outside the repository.
- Sensitive local paths and transient authentication details were excluded from public documentation.
- Source refs and tags were inventoried; the candidate repositories contained no tags.
- The integrated suite passed 572 tests with 2 explicit skips; an independent clean clone with documented dependencies passed 572 tests with no skips. This is software verification, not physical validation.

## Transfer safety

The new repository is created separately from the original source histories. Only audited source branches and the verified integrated `main` are published. No existing remote repository or history is overwritten, and no force-push is used.
