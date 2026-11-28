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

GetDP's official elasticity template includes a 6-point rule for `Triangle2` and a 15-point rule for `Tetrahedron2`. The case-local refinement runner now adds both rules to a **copy** of the official magnetostatics library when element order 2 is requested. The installed system library is never modified. Both the original library hash and patched runtime-copy hash are recorded.

## 3. Current refinement design

- Gmsh second-order tetrahedra (P2).
- GetDP H1 nodal space on the quadratic mesh.
- Case-local `Tetrahedron2` integration rule with 15 Gauss points.
- Distance-based refinement near magnet faces.
- Box-based fine mesh around the magnet and all sample points.
- Coarser far-field mesh.
- Large fixed air domain for mesh refinement, followed by a separate larger-domain sensitivity case.
- Independent closed-form rectangular-prism B reference; the existing test suite cross-checks this analytic implementation against surface-charge quadrature.

## 4. First successful quadratic-element refinement result

Run [#46162684988](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46162684988) executed the three P2 levels plus the larger-domain case. The case-local Triangle2/Tetrahedron2 integration extension worked. Results:
- finest adjacent mesh change: **4.6585%**, failing the preregistered 3% threshold;
- maximum analytic vector error: **1.4816%**, passing the 10% threshold;
- air-domain sensitivity: **1.6753%**, passing the 2% threshold.

The analytic and air-domain checks now pass. Only mesh convergence remains. The threshold is unchanged. A fourth `ultra_fine` level has been added with 0.75 mm magnet mesh and 1.5 mm near-air mesh, retaining the same 30 mm far-air mesh, 300 mm air padding and quadratic elements. This tests whether the 4.66% adjacent-level difference falls below 3% without relaxing the acceptance criteria.

A passing P2 run would still be a numerical validation of the idealized uniform-remanence, linear-isotropic cuboid model, not experimental validation of a real magnet.
