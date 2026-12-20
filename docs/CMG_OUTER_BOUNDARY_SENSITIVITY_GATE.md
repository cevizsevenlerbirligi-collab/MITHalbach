# CMG outer Dirichlet boundary sensitivity gate

## Purpose

The 2-D polar solver imposes Az = 0 at the outer computational radius. The initial 100 mm radius is not a source parameter. This study tests whether moving that artificial boundary changes air-gap Maxwell-stress torque.

## Controlled comparison matrix

Radial cell size and angular resolution are held fixed across all cases. All published radial interfaces and all finite sector edges remain cell-face aligned.

| Outer radius | Radial cells | Angular cells | Radial spacing | Air buffer beyond 50 mm yoke |
|---|---:|---:|---:|---:|
| 100 mm | 400 | 1400 | 0.25 mm | 50 mm |
| 120 mm | 480 | 1400 | 0.25 mm | 70 mm |
| 150 mm | 600 | 1400 | 0.25 mm | 100 mm |
| 200 mm | 800 | 1400 | 0.25 mm | 150 mm |

**Why coarse grids were removed:** a 0.50 mm radial mesh cannot contain the full radial-gradient stencil inside the 1 mm air gap. The stencil would cross into the modulator or PM material, so a coarse-grid torque comparison would violate the Maxwell-stress contour precondition. Those coarse calculations are withdrawn and must not be used.

For every valid run the script:
- checks radial-interface and angular-sector cell-face alignment;
- checks every radial-gradient cell used by each Maxwell-stress contour is air (mu_r=1) and remanence-free;
- requires PCG convergence at relative residual no greater than 1e-8;
- records the three signed torque values in each air gap, contour spread, cancellation fraction, and outermost-cell Az magnitude;
- compares torque contour-by-contour across the fixed-resolution matrix.

## Independent source-equivalent reproduction

The assistant independently reimplemented the repository's sector geometry, polar finite-volume operator, Jacobi-PCG iteration, field reconstruction and Maxwell-stress integration in Python 3.13.5 / NumPy 2.3.5 / Numba.

The 100 mm baseline reproduced the 400x1400 result:
- PCG: 4,965 iterations; relative residual 9.9996e-9.
- Inner-gap mean torque: -15.0735188 Nm for 1 m normalized length.
- Outer-gap mean torque: +37.5644789 Nm for 1 m normalized length.

At fixed fine resolution (0.25 mm radial spacing, 1400 angular cells), moving the boundary from 100 mm to 120 mm returned bitwise-identical six contour torque values in this reproduction.

The 150 mm and 200 mm fixed-spacing cases are included in the committed runner but have not yet been independently executed. Their results must be reviewed before making a broader boundary-independence statement.

## Limits and acceptance conditions

This is a numerical boundary-condition sensitivity study, not experimental validation or an independent FEM comparison. The PM magnetization pattern is still radial-alternating by assumption, the inner-rotor phase (about 0.098736 rad) is a diagnostic scenario, the active axial length is normalized to 1 m, and the model remains 2-D, linear and isotropic. No conclusion about a real magnetic gear's rated torque follows from these values.

The committed script output must still be executed and reviewed on Windows or a functioning hosted runner. The assistant-side reproduction is independent source-equivalent evidence, not a claim that the repository runner or its unit tests have passed.

## Execution

Run: python scripts/run_cmg_outer_boundary_sensitivity.py

Expected artifact: artifacts/cmg_outer_boundary_sensitivity.json
