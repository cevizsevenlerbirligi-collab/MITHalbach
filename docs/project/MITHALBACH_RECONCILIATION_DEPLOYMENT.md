# MITHalbach Worktree Reconciliation Record

Status date: 2026-12-21

## Sprint checkout

- Path: `[local path]`
- Branch: `s12-platform-redesign-20261220`
- HEAD: `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`
- State: dirty; pre-existing tracked and untracked work preserved
- Repository remote: `https://github.com/[original repository owner]/MITHalbach.git`

## Protected primary checkout

- Path: `[local path]`
- Branch: `virtual-lab-development`
- HEAD: `efbe12c95d17d573f48ef792c06768ceb44a1738`
- State: dirty
- Repository remote: `https://github.com/[original repository owner]/MITHalbach.git`
- Access: read-only inspection only

## Four overlapping files

The two worktrees have different content for:

- `src/mithalbach/local_platform.py`
- `src/mithalbach/multimagnet.py`
- `tests/test_halbach.py`
- `tests/test_local_platform.py`

No file was copied between worktrees. The sprint versions remain authoritative for this deployment effort because the owner directed this isolated sprint clone as the integration/deployment worktree. The primary worktree's separate work remains deferred rather than silently imported.

## Preservation decision

Pre-existing sprint modifications and untracked files remain present. No reset, clean, branch switch, commit or publication occurred. The recovery archive is kept outside the repository and contains the 62 changed/untracked paths observed during the audit.
