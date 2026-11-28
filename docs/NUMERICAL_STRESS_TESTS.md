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

## Numerical boundary policy

The analytic and quadrature solvers reject points on the finite prism surface. They support exterior points only in the analytic path. The boundary tolerance is relative to the prism's characteristic length and floating-point precision:

`tol = 64 * eps(float64) * max(dimensions)`

An absolute metre-scale tolerance would break geometric similarity for sufficiently small specimens.

This tolerance is a numerical classification threshold, not a physical sensor resolution and not a measurement uncertainty.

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
