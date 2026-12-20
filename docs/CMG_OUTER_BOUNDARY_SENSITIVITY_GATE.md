# CMG outer Dirichlet boundary sensitivity gate

## Purpose

The 2-D polar solver imposes (A_z=0) at the outer computational radius. The 100 mm radius used by the initial CMG case is not a source parameter. This study tests whether moving that artificial boundary changes air-gap Maxwell-stress torque.

## Controlled comparisons

Radial cell size and angular resolution are held fixed within each family. All published radial interfaces remain cell-face aligned. Angular resolution is 1400 cells, which aligns the finite sector edges for the declared diagnostic phase.

| Family | Outer radius | Radial cells | Angular cells | Radial spacing | Air buffer beyond 50 mm yoke |
|---|---:|---:|---:|---:|---:|
| Fine | 100 mm | 400 | 1400 | 0.25 mm | 50 mm |
| Fine | 120 mm | 480 | 1400 | 0.25 mm | 70 mm |
| Coarse diagnostic | 100 mm | 200 | 1400 | 0.50 mm | 50 mm |
| Coarse diagnostic | 150 mm | 300 | 1400 | 0.50 mm | 100 mm |
| Coarse diagnostic | 200 mm | 400 | 1400 | 0.50 mm | 150 mm |

The coarse family is included to probe a wider range of outer boundaries without changing its radial cell size. Its torque values are not accepted as performance estimates: coarse radial resolution can produce large stress-contour spreads.

For every run the script:
- checks radial-interface and angular-sector cell-face alignment;
- checks all radial-gradient cells used by each Maxwell-stress contour are air (μ_r=1) and remanence-free;
- requires PCG convergence at relative residual no greater than (10^{-8});
- records the three signed torque values in each air gap, contour spread, cancellation fraction, and outermost-cell (A_z) magnitude;
- compares torque contour-by-contour only within the same fixed-resolution family.

## Independent source-equivalent reproduction performed

The assistant independently reimplemented the repository's sector geometry, polar finite-volume operator, Jacobi-PCG iteration, field reconstruction and Maxwell-stress integration in Python 3.13.5 / NumPy 2.3.5 / Numba. The 100 mm fine-grid result reproduced the previously reported 400×1400 baseline:

- PCG: 4,965 iterations; relative residual (9.9996\times10^{-9}).
- Inner-gap mean torque: (-15.0735188\,\mathrm{Nm}) for 1 m normalized length.
- Outer-gap mean torque: (+37.5644789\,\mathrm{Nm}) for 1 m normalized length.

At fixed fine resolution (0.25 mm radial spacing, 1400 angular cells), moving the boundary from 100 mm to 120 mm returned bitwise-identical six contour torque values in this reproduction.

At fixed coarse resolution (0.50 mm radial spacing, 1400 angular cells), the 100 mm, 150 mm and 200 mm cases converged independently. Maximum pointwise torque changes relative to the 100 mm coarse case were:
- 150 mm boundary: (2.384\times10^{-7}) relative.
- 200 mm boundary: (3.496\times10^{-7}) relative.

These changes are far below the coarse-grid contour discretization error. The coarse inner and outer contour spreads were approximately 9.55% and 22.19%, respectively, so those coarse torque values must not be used for design performance claims.

**Interpretation:** within this declared linear 2-D scenario, the 100 mm outer (A_z=0) boundary appears numerically remote enough that increasing the air buffer to 120 mm does not measurably change the fine-grid torque. The coarse wider-domain checks are consistent with that conclusion but do not replace the fine-grid comparison.

## Limits and acceptance conditions

This is a numerical boundary-condition sensitivity study, not an experimental validation or an independent FEM comparison. The PM magnetization pattern is still radial-alternating by assumption, the inner-rotor phase (about 0.098736 rad) is a diagnostic scenario, the active axial length is normalized to 1 m, and the model remains 2-D, linear and isotropic. No conclusion about a real magnetic gear's rated torque follows from these values.

The committed script output must still be executed and reviewed on Windows or a functioning hosted runner. The assistant-side reproduction is independent source-equivalent evidence, not a claim that the repository runner or its unit tests have passed.

## Execution

```powershell
python scripts/run_cmg_outer_boundary_sensitivity.py
```

Expected artifact: `artifacts/cmg_outer_boundary_sensitivity.json`.
