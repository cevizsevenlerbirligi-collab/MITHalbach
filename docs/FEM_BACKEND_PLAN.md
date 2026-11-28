# Third-party 3D FEM backend: integration contract

## Status

**Not implemented and not physically validated.** The current Python solvers are not finite-element solvers. The analytic rectangular-prism model, surface-charge quadrature and volume-integral quadrature all assume prescribed uniform magnetization.

The project requires a genuine 3D FEM cross-check because the specimens are finite cubes and the FEM result must be independent of the current uniform-magnetization integral implementations.

## Why an external 3D solver is preferred

A full magnetostatic FEM implementation requires mesh generation, material constitutive laws, permanent-magnet remanence/coercivity representation, boundary conditions, sparse linear algebra, convergence checks and field export. Reimplementing all of that in NumPy would be a false economy and would risk producing a solver that is difficult to verify.

The target laptop has 8 GB RAM and an Intel Iris Xe integrated GPU. The FEM backend must therefore be optional and externally executable, not a mandatory import or hidden high-memory process inside the main Python workflow.

## Required physics contract

The backend must support:
- 3D cuboid geometry with measured dimensions and orientation.
- Magnetostatic formulation with permanent-magnet remanence or an equivalent documented constitutive model.
- Explicit relative permeability / B-H model and remanent magnetization direction.
- Explicit air domain and outer boundary condition.
- Mesh-size controls and mesh-quality diagnostics.
- Field sampling at exact requested global coordinates.
- Export of vector components Bx, By, Bz in tesla.
- Solver version, mesh hash, input-deck hash, material assumptions and convergence metadata.

## Required verification before acceptance

1. Uniformly magnetized cuboid benchmark against the analytical prism solution at exterior points.
2. Mesh-refinement study with at least three mesh levels.
3. Domain-size / boundary-condition sensitivity study.
4. Rotation-covariance test.
5. Far-field dipole-limit test.
6. Field-component and coordinate-frame convention checks.
7. Reproducible export and parser tests.
8. Comparison on identical points, with identical geometry and magnetization assumptions.

Agreement with the analytic prism solution validates numerical implementation for that benchmark only. It does not establish that a real magnet has uniform magnetization.

## Resource policy for the 8 GB laptop

- Do not run a 3D FEM solve as part of ordinary unit tests or CI.
- Begin with a single cube and a coarse mesh; record degrees of freedom and peak memory.
- Refine one level at a time and stop if memory pressure or solver convergence deteriorates.
- Use the analytic prism solver for routine sweeps and the FEM backend for selected independent checkpoints.
- Never reduce mesh resolution silently. Every mesh level is an explicit, recorded input.
- The FEM backend must fail clearly when the executable is missing; it must not silently substitute an analytic solver.

## Acceptance gate

The FEM layer is complete only when an actual supported 3D solver has been invoked on a documented benchmark, its mesh-refinement study passes declared tolerances, and the exported field is parsed and compared automatically. A placeholder adapter or written plan alone does not satisfy this gate.
