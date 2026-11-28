# 3D FEM backend: GetDP + Gmsh integration contract

## Decision and status

**Selected candidate: Gmsh for 3D geometry/meshing + GetDP for magnetostatics.** The external process runner, point-sampling post-operation generator and SimpleTable parser are implemented and unit-tested with mocked/synthetic files. No real GetDP solve has yet been run on the target laptop.

The current Python field solvers are not FEM: analytic cuboid exterior solution, six-face surface-charge quadrature, and volume-integral quadrature. All three prescribe uniform magnetization.

## Why GetDP + Gmsh

- Gmsh is an open-source 3D finite-element mesh generator with CAD and post-processing: https://gmsh.info/
- GetDP is a general finite-element solver for 1D, 2D and 3D problems. Its manual documents magnetostatic scalar- and vector-potential formulations, coercive-field source terms, material permeability and magnetic-flux-density post-processing: https://getdp.info/doc/texinfo/getdp.html
- Official magnetostatic formulation templates: https://github.com/getdp-project/getdp/tree/master/templates
- Public 3D cuboid permanent-magnet GetDP + Gmsh software: https://doi.org/10.5281/zenodo.19173053

The choice is based on direct support for 3D magnetostatics and cuboid permanent magnets, not on an assumption that it will outperform commercial solvers. The cited implementation reports memory limitations that can constrain mesh precision. Mesh refinement must therefore be staged on the 8 GB laptop.

## Implemented orchestration and sampling

The module src/mithalbach/fem_backend.py currently provides:

1. run_getdp_case: checks case files and paths, resolves executables, runs Gmsh 3D meshing and a GetDP resolution/post-operation, applies timeouts and a mesh-file-size guard (64 MB default; this is not a RAM cap), checks expected outputs, and records SHA-256 hashes and logs.
2. write_getdp_point_sampling_deck: extends an existing GetDP model with an OnPoint post-operation at the exact requested coordinates. It generates one SimpleTable output file per measurement point.
3. parse_getdp_point_samples: strictly parses one row per point as x, y, z, Bx, By, Bz; checks finite values, coordinate correspondence and output hashes.

These modules do not yet generate the underlying magnetostatic material/geometry model. The source GetDP model must already define the physical problem, the selected PostProcessing quantity (normally vector b), and its resolution.

Mocked process tests and synthetic SimpleTable files establish software behavior only. They do not prove that a real GetDP model compiles or that FEM values are physically correct.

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

1. Generate or prepare a verified GetDP cuboid magnetostatics model.
2. Reproduce a uniformly magnetized cuboid benchmark and compare exterior field values with the analytic prism solution.
3. Use at least three mesh levels and report changes in each B component.
4. Vary air-domain size / outer boundary treatment.
5. Verify rotation covariance and coordinate transformations.
6. Verify the far-field dipole limit.
7. Compare FEM and analytic results at exactly the same off-symmetry points.
8. Only after the numerical benchmark passes, compare to real Hall-probe measurements.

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