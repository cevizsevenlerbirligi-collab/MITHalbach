# 3D FEM backend: GetDP + Gmsh integration contract

## Decision and status

**Selected candidate: Gmsh for 3D geometry/meshing + GetDP for magnetostatics.** The external process runner is implemented. The actual solver has not yet been invoked on the target laptop, and no FEM field result has been scientifically validated.

The current Python field solvers are not FEM: analytic cuboid exterior solution, six-face surface-charge quadrature, and volume-integral quadrature. All three prescribe uniform magnetization.

## Why GetDP + Gmsh

- Gmsh is an open-source 3D finite-element mesh generator with CAD and post-processing: https://gmsh.info/
- GetDP is a general finite-element solver for 1D, 2D and 3D problems. Its manual documents magnetostatic scalar- and vector-potential formulations, coercive-field source terms, material permeability and magnetic-flux-density post-processing: https://getdp.info/doc/texinfo/getdp.html
- Official magnetostatic formulation templates: https://github.com/getdp-project/getdp/tree/master/templates
- Public 3D cuboid permanent-magnet GetDP + Gmsh software: https://doi.org/10.5281/zenodo.19173053

The choice is based on direct support for 3D magnetostatics and cuboid permanent magnets, not on an assumption that it will outperform commercial solvers. The cited implementation reports memory limitations that can constrain mesh precision. Mesh refinement must therefore be staged on the 8 GB laptop.

## Implemented orchestration

The module src/mithalbach/fem_backend.py provides run_getdp_case:
1. Checks case files and prevents path traversal.
2. Resolves Gmsh and GetDP executables, or accepts explicit command prefixes.
3. Runs Gmsh in 3D and writes a MSH4 mesh.
4. Enforces a timeout and a configurable mesh-file-size guard.
5. Runs the requested GetDP resolution and post-operation.
6. Requires declared non-empty output files.
7. Writes SHA-256 provenance for geometry, model, mesh and outputs, plus separate logs and stage timings.

This is an external-process orchestrator, not a FEM solver. It does not yet generate a GetDP model deck or parse vector-field values from the output.

## Physical model contract

The initial FEM benchmark must represent:
- One 10 mm cuboid magnet, then a second cuboid benchmark.
- Measured dimensions, global center and full orientation.
- Remanence/coercive-field vector and documented sign convention.
- Explicit relative permeability or B-H constitutive law.
- Explicit surrounding air domain.
- Explicit outer boundary condition or infinite-domain treatment.
- Mesh-size controls and element-quality report.
- Exported Bx, By, Bz in tesla at requested global coordinates.
- Solver version, mesh hash, model-deck hash, material assumptions and convergence metadata.

Do not silently equate remanence Br, coercive field Hc and magnetization M. Their mapping depends on the constitutive model and sign convention.

## Verification sequence

1. Reproduce a uniformly magnetized cuboid benchmark and compare exterior field values with the analytic prism solution.
2. Use at least three mesh levels and report changes in each B component.
3. Vary air-domain size / outer boundary treatment.
4. Verify rotation covariance and coordinate transformations.
5. Verify the far-field dipole limit.
6. Compare FEM and analytic results at exactly the same off-symmetry points.
7. Only after the numerical benchmark passes, compare to real Hall-probe measurements.

Agreement with the analytic prism model verifies FEM implementation for a shared uniform-magnetization benchmark. It does not prove a physical magnet is uniformly magnetized.

## Laptop execution policy

- Do not run FEM in ordinary unit tests or hosted CI.
- Start with one cube, a modest air domain and a coarse mesh.
- Record node/element counts, degrees of freedom, solve time and peak memory for every mesh.
- Refine one mesh level at a time. Stop on memory pressure, solver failure or non-convergent refinement.
- Use analytic cuboid calculations for routine sweeps; use FEM for selected independent checkpoints.
- Do not silently reduce mesh size, solver tolerance or physical resolution.
- Missing executables must cause a clear error, never an analytic fallback.

## Completion gate

The FEM layer is complete only after an actual external solve is invoked, the cuboid benchmark and mesh-refinement study pass predeclared numerical criteria, exact-point B-vector export is parsed automatically, and the run is captured in the provenance manifest.
