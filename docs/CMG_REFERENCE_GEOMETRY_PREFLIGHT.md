# CMG reference geometry preflight

**Purpose:** freeze and audit the literature-anchored 2-D coaxial magnetic-gear reference before field sweeps.  
**Runner:** `scripts/run_cmg_reference_geometry_audit.py`  
**Reference case:** Javanmardi & Rahideh (2024), DOI 10.1049/elp2.12438  
**Status:** IMPLEMENTED / WINDOWS EXECUTION REQUIRED

## Why this is separate from the Day 4 synthetic torque test

The Day 4 torque cross-check used two idealized 90-degree annular sectors. It is a numerical post-processing fixture, not the 4-pole / 10-pole / 7-tooth coaxial magnetic-gear topology. Its 0.022277 Nm result is not a gear torque rating.

This preflight uses the repository's literature-anchored case JSON and geometry builder. It does not solve the field or calculate torque.

## What the runner checks

- Ordered, contiguous radial stack from shaft to outer back iron.
- Positive thickness for every radial layer.
- Pole-count / pole-pair consistency.
- Stationary-modulator relation (N_s=p_i+p_o).
- Stored signed speed ratio against (omega_i/omega_o=-p_o/p_i).
- Tooth fill fraction against the declared slot-span fraction.
- Exact radial interface alignment on a declared 0.5 mm radial grid.
- Expected number of inner PM sectors, outer PM sectors and modulator teeth.
- Non-empty occupancy of every generated sector on the audit grid.
- Both stress-contour interpolation stencils lie entirely in air and contain zero remanence.
- Kinematic constraint residual along a deterministic 101-point trajectory.

It writes `artifacts/cmg_reference_geometry_audit.json` with source hashes, case hash, layer dimensions, sector occupancy, contour checks and explicit limitations.

## Reproduce on Windows

From the clean sprint clone, on branch `s10-cmg-reference-geometry-audit`:

```powershell
python scripts/run_cmg_reference_geometry_audit.py
```

Then inspect:

```powershell
Get-Content artifacts/cmg_reference_geometry_audit.json -Raw
```

## Acceptance boundary

A successful run qualifies only the geometry/schema preflight on the exact case and code hashes. It does **not** qualify:
- exact reproduction of the paper's segment magnetization vectors or absolute phases;
- field-solver accuracy, mesh convergence or outer-boundary independence;
- torque ratio or mechanical power balance;
- nonlinear steel, 3-D end effects, eddy-current losses or transient motion;
- experimental performance.

The case currently labels radial-alternating PM magnetization as an assumed scenario. Keep that status visible. Do not tune the unknown phases to force agreement with a published torque ratio.

## Next numerical gates

After this preflight is reviewed:
1. radial-only refinement at fixed angular resolution;
2. angular-only refinement at fixed radial resolution;
3. joint refinement confirmation;
4. outer-boundary sensitivity at fixed physical grid spacing;
5. multiple stress contours within each air gap;
6. synchronous rotor trajectory with signed inner/outer torque and power balance.

Do not skip directly to optimization.
