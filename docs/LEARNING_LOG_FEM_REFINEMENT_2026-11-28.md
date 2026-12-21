# Learning Record: FEM Mesh Convergence and Quadratic Elements

**Date:** 2026-11-28  
**Subsystem:** GetDP scalar-potential FEM discretization and mesh refinement  
**First failed refinement:** [run #46162192737](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162192737)  
**Quadratic-element integration failure:** [run #46162450859](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162450859)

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

Run [#46162684988](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162684988) executed the three P2 levels plus the larger-domain case. The case-local Triangle2/Tetrahedron2 integration extension worked. Results:
- finest adjacent mesh change: **4.6585%**, failing the preregistered 3% threshold;
- maximum analytic vector error: **1.4816%**, passing the 10% threshold;
- air-domain sensitivity: **1.6753%**, passing the 2% threshold.

The analytic and air-domain checks now pass. Only mesh convergence remains. The threshold is unchanged. A fourth `ultra_fine` level has been added with 0.75 mm magnet mesh and 1.5 mm near-air mesh, retaining the same 30 mm far-air mesh, 300 mm air padding and quadratic elements. This tests whether the 4.66% adjacent-level difference falls below 3% without relaxing the acceptance criteria.

A passing P2 run would still be a numerical validation of the idealized uniform-remanence, linear-isotropic cuboid model, not experimental validation of a real magnet.


## 5. Four-level P2 convergence: successful resolution

**Successful run:** [#46162983215](https://github.com/[original repository owner]/MITHalbach/actions/runs/46162983215)  
**Exact commit:** `db590f11ad1454dd5e635c813741647cb52062be`  
**Artifact:** `mithalbach-fem-refinement`, artifact ID `15271030830`  
**Artifact SHA-256:** `ed80f0af9f9a0d33dea12cbbbdcdb33650c797d71cb25637a518544a84e8b521`

The artifact JSON and per-level manifests were inspected, not merely the Actions conclusion. Four real Gmsh/GetDP P2 cases completed successfully, with identical physical sample coordinates and fixed physical inputs:

| Level | Near-air characteristic size | Magnet mesh size | Mesh file size | GetDP solve time |
|---|---:|---:|---:|---:|
| Coarse | 10.0 mm | 5.0 mm | 6.28 MB | 7.68 s |
| Medium | 5.0 mm | 2.5 mm | 7.15 MB | 8.04 s |
| Fine | 2.5 mm | 1.25 mm | 12.73 MB | 19.76 s |
| Ultra-fine | 1.5 mm | 0.75 mm | 35.05 MB | 258.98 s |

Acceptance evidence:
- Finest adjacent-level maximum relative vector change: **1.651327%**, below the preregistered **3%** limit.
- Finest adjacent-level maximum absolute vector change: **2.1903265e-4 T**.
- Maximum analytic prism vector error: **0.582760%**, below the preregistered **10%** limit; vector RMSE: **8.48572e-5 T**.
- Air-domain sensitivity from 0.30 m to 0.35 m padding: **1.054578%**, below the preregistered **2%** limit.
- The aggregate FEM refinement gate is **PASS**.

The four-level study did not relax any preregistered threshold. The earlier 4.6585% three-level failure remains in this record as a failed attempt; the fourth level resolves that numerical convergence blocker for this case.

### Interpretation boundary

This result establishes numerical convergence and agreement with the analytic uniform-prism solution for one idealized, axis-aligned cuboid under the recorded linear material law and finite-air-domain boundary conditions. It does **not** establish that the material law describes a real N52 magnet, does not validate a rotated magnet, and does not validate multi-magnet or Halbach predictions. The analytic benchmark and FEM solve are different numerical formulations, but both share the stated idealized physical constitutive assumptions.

The ultra-fine solve required about 259 s and a 35.05 MB mesh on a hosted GitHub runner. Peak RAM was not recorded, and no performance claim is made for the user's Windows laptop.

The next engineering gate is now **independent numerical verification and the unified correlated uncertainty system**, followed by rotated/multi-magnet FEM, clean-install reproducibility and measured target-laptop profiling. The FEM convergence gate itself is no longer blocking.


## 6. Executed independent volume-integral verification

**Workflow:** [independent-volume-integral-verification #46164618944](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618944)  
**Commit:** `fdcb19463dad9c924ffa10bbd1ad44f78ecc7d68`  
**Artifact:** `mithalbach-independent-volume-verification`, ID `15270817847`  
**Artifact ZIP SHA-256:** `f668f5c5885e025fafc836fda76def865c6548ac8dd780d75b615f6d391a8b41`  
**Evidence JSON SHA-256:** `a8ba53c91322aea656b45753732e55e297ee83d92a5582a9ae397d7db05c46e6`

A dedicated executable study evaluated the 3D tensor-product Gauss-Legendre volume integral of the dipole kernel at orders 12, 20, 32 and 48. This integration is over the magnet volume and is independently formulated from the six-face surface-charge quadrature. The exact evidence JSON was downloaded and inspected.

| Case | Maximum order-48 relative vector error vs closed form | Order-32 to order-48 maximum relative change | Result |
|---|---:|---:|---|
| Generic cuboid | 7.08e-14 | 1.23e-14 | PASS |
| High-aspect-ratio cuboid | 4.98e-13 | 1.37e-14 | PASS |
| Rotated cuboid | 8.19e-14 | 1.17e-14 | PASS |
| Geometrically scaled micro-cuboid | 2.70e-13 | 1.22e-14 | PASS |

Preregistered limits were 1e-4 maximum relative error against the closed-form reference and 2e-5 maximum relative change from order 32 to 48. All four cases passed both criteria. This establishes numerical agreement between a volume-integral formulation and the closed-form prism solution across the tested geometries. It does not validate real-magnet magnetization uniformity or material properties. The independent numerical-method gate is now **PASSED for this declared test matrix**; the uncertainty gate remains open.
