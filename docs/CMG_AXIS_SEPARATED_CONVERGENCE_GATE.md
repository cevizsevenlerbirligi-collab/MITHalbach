# CMG axis-separated convergence gate

**Runner:** `scripts/run_cmg_axis_separated_convergence.py`  
**Output:** `artifacts/cmg_axis_separated_convergence.json`  
**Status:** IMPLEMENTED / WINDOWS EXECUTION REQUIRED

## Purpose

The Day 2 synthetic study doubled radial and angular grid dimensions together. It could not identify which direction dominated the discretization error. This study separates those effects on the literature-anchored CMG geometry candidate.

## Grid matrix

| Label | Radial cells | Angular cells | Interpretation |
|---|---:|---:|---|
| Baseline | 400 | 512 | reference |
| Radial only | 800 | 512 | halve radial spacing only |
| Angular only | 400 | 1024 | halve angular spacing only |
| Joint refined | 800 | 1024 | halve both spacings |

The largest grid is 800×1024 (819,200 cells), intentionally capped for the user's 8 GB Windows laptop. All published radial interfaces align with radial cell faces on all four grids. Angular sector boundaries are cell-centre rasterized; the angular-only refinement measures that representation's sensitivity.

## Torque contours

Three contours are evaluated inside each nominal 1 mm air gap, away from material interfaces so the radial derivative stencil and contour interpolation remain in air:
- Inner: 29.400, 29.500, 29.600 mm.
- Outer: 35.400, 35.500, 35.600 mm.

Before solving, the runner checks every radial cell used by both contour interpolation and the `numpy.gradient` stencil for B_theta. All such cells must be homogeneous air with zero remanence. The production Maxwell-stress routine then independently checks its two interpolation cells. The script records signed torque, contour spread, PCG residual/iterations and inner-to-outer absolute torque ratio.

The axial length is set to 1 m solely as a unit-length normalization because the reference source does not specify the active axial length. Absolute torque values are therefore normalized values, not a finite-machine rating.

## Strict interpretation

- Radial-only and angular-only changes are separate numerical sensitivities.
- Joint refinement is a consistency check, not a substitute for either separate study.
- A torque ratio near 0.4 is a diagnostic only. It is **not** a pass criterion at the current assumed zero phase and unconfirmed radial-alternating PM pattern.
- Do not infer efficiency, power rating or optimized gear performance.
- The outer (A_z=0) boundary at 100 mm still requires a separate expansion study.
- The exact source magnetization pattern, angular origin and load-angle convention remain unresolved.

## Windows execution

Run from the clean sprint clone after checking out branch `s11-cmg-axis-separated-convergence`:

```powershell
python scripts/run_cmg_axis_separated_convergence.py
Get-Content artifacts\cmg_axis_separated_convergence.json -Raw
```

If the laptop becomes hot or unresponsive, stop the process. Do not increase the grid sizes.

## Acceptance review

Review all four solver statuses, all six torque contours per grid, contour spreads, radial-only changes, angular-only changes, joint changes, signed torque values and torque ratio. The output is not a pass merely because the script generated JSON.
