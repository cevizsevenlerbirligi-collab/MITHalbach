# Numerical stress-test strategy

## Purpose

This suite probes numerical/software behavior of the uniformly magnetized rectangular-prism solvers before downstream analysis modules depend on them. It does not establish that a real permanent magnet has uniform magnetization.

## Test dimensions

| Test family | Property under test | Why it matters |
|---|---|---|
| High aspect ratio | Finite exterior field and stable geometry tensor | Prevents validation being limited to near-cubic specimens |
| Near-face exterior points | Finite field outside, without accepting the unsupported surface itself | Detects boundary classification and cancellation problems |
| Geometric scale covariance | Scaling all lengths and coordinates by the same positive factor leaves the dimensionless geometry tensor and field unchanged for fixed M | Detects unit-scale-dependent tolerances |
| Far-field limit | Rectangular-prism field approaches the dipole field with m = M V | Checks consistency between finite-volume and point-dipole regimes |
| Inversion symmetry | B(r) = B(-r) for a centered inversion-symmetric prism with fixed uniform M | Checks parity and corner-sum signs |
| Zero magnetization | B = 0 | Checks linearity and degenerate physical input |
| Invalid geometry | Non-positive or non-finite dimensions are rejected | Prevents meaningless solver output |
| Surface edges/corners | Finite face rectangles, including edges and corners, are rejected explicitly | Defines the unsupported surface boundary instead of relying on singular arithmetic |
| Exterior Maxwell consistency | Central finite differences show divergence and curl approaching zero outside a prism | Adds a documented numerical consistency check, not a physical proof |
| Assembly rigid transforms | Whole-assembly rotation and translation preserve vector and point covariance | Checks that global-frame composition agrees across multi-magnet superposition |

## Numerical boundary policy

The analytic and quadrature solvers reject points on the finite prism surface. They support exterior points only in the analytic path. The boundary tolerance is relative to the prism's characteristic length and floating-point precision:

`tol = 64 * eps(float64) * max(dimensions)`

An absolute metre-scale tolerance would break geometric similarity for sufficiently small specimens.

This tolerance is a numerical classification threshold, not a physical sensor resolution and not a measurement uncertainty.

For the actual finite-prism formulation, a point is treated by the exterior
closed-form solver only when it is outside the prism volume. Interior points
and the finite surface, including face edges and vertices, are rejected as
unsupported. This is distinct from a physical constitutive inside-magnet
solution: the repository currently models exterior fixed-uniform-magnetization
fields only and does not implement `B = mu0(H + M)` for interior observations.

An executed far-field sweep for the documented 10 x 12 x 8 mm prism with
`M = (1e5, -2e5, 6e5) A/m` measured relative prism-versus-dipole errors of
`1.16525e-4`, `2.91288e-5`, and `7.28218e-6` at distances `0.5`, `1.0`, and
`2.0 m`, respectively. This is an asymptotic software consistency check, not
experimental evidence.

## Evidence interpretation

- A passing unit test establishes only the tested software property.
- Agreement between the analytic and surface-quadrature solvers is a numerical implementation cross-check. Both use the same uniform surface-charge physical formulation, so this is not an independent physical model validation.
- The far-field dipole comparison is an asymptotic consistency check, not an experiment.
- Near-edge and extreme-aspect-ratio limits still require broader parameter sweeps and, ultimately, a genuinely independent solver such as a separately implemented FEM/BEM reference.

## Exit criteria for this stage

1. All existing and new unit tests pass in CI.
2. No stress test is silently skipped.
3. Failure messages identify the tested geometry and property.
4. The known unsupported boundary/singularity cases remain explicit.
5. Roadmap status is updated only after observing the CI result.
