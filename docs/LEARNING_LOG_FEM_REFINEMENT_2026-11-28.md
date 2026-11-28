# Learning Record: FEM Mesh Convergence and Quadratic Elements

**Date:** 2026-11-28  
**Subsystem:** GetDP scalar-potential FEM discretization and mesh refinement  
**First failed refinement:** [run #46162192737](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46162192737)  
**Quadratic-element integration failure:** [run #46162450859](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46162450859)

## 1. First-order refinement evidence

The first three-level study used Gmsh distance/box mesh fields and a finite air box. It failed all preregistered criteria:
- maximum adjacent-level field change: 52.75%;
- maximum analytic prism vector error: 15.17%;
- air-domain sensitivity between 0.30 m and 0.35 m padding: 29.63%.

This is not acceptable convergence. The thresholds were not relaxed.

The official GetDP scalar-potential library uses the nodal `BF_Node` H1 space. With a first-order tetrahedral mesh, the scalar potential is piecewise linear and its gradient-derived B field is piecewise constant per tetrahedron. Point samples can therefore be sensitive to local tetrahedron placement and mesh changes.

## 2. Quadratic-element attempt and exact failure

The refinement runner was changed to request Gmsh second-order tetrahedra (`Mesh.ElementOrder = 2`). Gmsh generated 10-node quadratic tetrahedra, but GetDP stopped before assembly with:

`Unknown type of Element (Tetrahedron2) for Integration method (Int)`

The installed official `Lib_Magnetostatics_a_phi.pro` integration block declared `Tetrahedron` but not `Tetrahedron2`. This is a compatibility gap in the integration definition, not a failed physical solve.

GetDP's official elasticity template includes:
`{ GeoElement Tetrahedron2; NumberOfPoints 15; }`
The case-local refinement runner now adds this exact 15-point Gauss rule to a **copy** of the official magnetostatics library when element order 2 is requested. The installed system library is never modified. Both the original library hash and patched runtime-copy hash are recorded.

## 3. Current refinement design

- Gmsh second-order tetrahedra (P2).
- GetDP H1 nodal space on the quadratic mesh.
- Case-local `Tetrahedron2` integration rule with 15 Gauss points.
- Distance-based refinement near magnet faces.
- Box-based fine mesh around the magnet and all sample points.
- Coarser far-field mesh.
- Large fixed air domain for mesh refinement, followed by a separate larger-domain sensitivity case.
- Independent closed-form rectangular-prism B reference; the existing test suite cross-checks this analytic implementation against surface-charge quadrature.

## 4. Verification status

The new quadratic-element refinement run is pending. Do not promote the P2 approach until:
1. GetDP accepts the `Tetrahedron2` integration rule;
2. all three mesh levels solve and produce finite non-zero fields;
3. mesh change is below 3%;
4. analytic vector error is below 10%;
5. air-domain sensitivity is below 2%.

A successful P2 run would still be a numerical validation of the idealized uniform-remanence, linear-isotropic cuboid model, not experimental validation of a real magnet.
