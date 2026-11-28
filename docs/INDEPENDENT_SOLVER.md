# Independent Numerical Solver Cross-Check

## Purpose

`prism_volume.py` provides a second numerical route to the exterior field of a uniformly magnetized rectangular prism. Instead of integrating magnetic surface charge over six faces, it integrates the dipole field of differential volume elements throughout the magnet.

[
\mathbf B(\mathbf r)=\frac{\mu_0}{4\pi}
\int_V \left[
\frac{3(\mathbf M\cdot\mathbf R)\mathbf R}{R^5}
-\frac{\mathbf M}{R^3}
\right]dV'
\]

where (\mathbf R=\mathbf r-\mathbf r'). The observation point must be exterior to the prism.

## Why this is a useful cross-check

The analytic and surface-quadrature implementations are both based on the magnetic surface-charge formulation. The volume-integral solver uses a different integral representation and a tensor-product Gauss-Legendre discretization. Agreement therefore gives stronger numerical cross-checking than two implementations of the same face-corner sums.

## What it does not establish

All three solvers still assume uniform magnetization throughout the prism. Agreement among them does not prove that a real permanent magnet is uniformly magnetized, nor does it replace a physical measurement. It is an independent numerical formulation, not an independent physical assumption.

## Convergence

The `convergence_report` function compares successive quadrature orders. A user must define a numerical tolerance appropriate to the geometry and observation points. Near-surface points can converge more slowly and require dedicated order-sensitivity studies.

Computational cost scales approximately with the cube of quadrature order per observation point. This solver is intended as a verification reference for modest point sets, not yet as the main large-grid production engine.

## Stage exit requirements

- Compare the volume integral with the analytic prism solver over multiple aspect ratios and distances.
- Demonstrate quadrature-order convergence at every declared test geometry.
- Check rotation covariance and far-field dipole consistency.
- Keep the shared uniform-magnetization limitation explicit.
