# 3D FEM backend: GetDP + Gmsh integration contract

## Decision and status

**Selected candidate: Gmsh for 3D geometry/meshing + GetDP for magnetostatics. Integration is not yet implemented or executed on the target laptop.**

The current MITHalbach solvers are not FEM: analytic cuboid exterior solution, six-face surface-charge quadrature, and volume-integral quadrature. All three prescribe uniform magnetization. FEM is a separate numerical method and must remain a separately labelled evidence source.

## Why GetDP + Gmsh

- Gmsh is an open-source 3D finite-element mesh generator with CAD and post-processing capabilities: https://gmsh.info/
- GetDP is a general finite-element solver for one-, two- and three-dimensional problems. Its official manual documents magnetostatic scalar- and vector-potential formulations, coercive-field source terms, material permeability and magnetic-flux-density post-processing: https://getdp.info/doc/texinfo/getdp.html
- The official GetDP repository includes magnetostatic formulation templates: https://github.com/getdp-project/getdp/tree/master/templates
- A public 2026 GetDP + Gmsh software release specifically describes 3D cuboid permanent magnets and Maxwell-stress calculations: https://doi.org/10.5281/zenodo.19173053

The choice is based on direct support for 3D magnetostatics and cuboid permanent magnets, not on an assumption that it will outperform commercial solvers. The cited 2026 implementation also reports memory limitations that can constrain mesh precision. This reinforces the need for staged mesh refinement on the 8 GB laptop.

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

Do not silently equate remanence Br, coercive field Hc and magnetization M. The mapping depends on the material model and sign convention.

## Verification sequence

1. Reproduce a uniformly magnetized cuboid benchmark and compare exterior field values with the analytic prism solution.
2. Use at least three mesh levels and report changes in each B component.
3. Vary the air-domain size / outer boundary treatment.
4. Verify rotation covariance and coordinate transformations.
5. Verify the far-field dipole limit.
6. Compare the FEM result and the analytic solution at exactly the same off-symmetry points.
7. Only after the numerical benchmark passes, compare to real Hall-probe measurements.

Agreement with the analytic prism model verifies the FEM implementation for a shared uniform-magnetization benchmark. It does not prove that a physical magnet is uniformly magnetized.

## Laptop execution policy

- Do not run FEM in ordinary unit tests or hosted CI.
- Start with one cube, a modest air domain and a coarse mesh.
- Record node/element counts, degrees of freedom, solve time and peak memory for every mesh.
- Refine one mesh level at a time. Stop on memory pressure, solver failure or non-convergent refinement.
- Use analytic cuboid calculations for routine parameter sweeps; use FEM for selected independent checkpoints.
- Do not silently reduce mesh size, solver tolerance or physical resolution.
- Missing Gmsh/GetDP executables must cause a clear error, never an analytic fallback.

## Completion gate

The FEM layer is complete only after the actual external solver is invoked, the cuboid benchmark and mesh-refinement study pass predeclared numerical criteria, exact-point B-vector export is parsed automatically, and the run is captured in the provenance manifest. Documentation or a placeholder adapter alone does not pass this gate.