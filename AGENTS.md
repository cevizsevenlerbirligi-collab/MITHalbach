# MITHalbach Agent Instructions

- Work only on `virtual-lab-development`; never modify `main`.
- Preserve existing user commits and uncommitted work.
- Do not push or force-push unless the user explicitly requests it.
- Treat `src/mithalbach/halbach.py`, prism engines and fixed example configuration
  as scientific sources of truth until an evidence-backed scientific decision
  is approved.
- Do not replace analytical/dipole/prism equations to make UI development easier.
- Synthetic, mock and simulated outputs must remain explicitly labeled.
- Run tests with this worktree's `src` pinned first in `sys.path`.
- Update `docs/AGENT_STATE.md` after meaningful implementation cycles.
