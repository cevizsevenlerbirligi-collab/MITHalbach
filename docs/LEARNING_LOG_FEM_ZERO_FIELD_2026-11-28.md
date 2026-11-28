# Learning Record: Real FEM Zero-Field Failure

**Date:** 2026-11-28  
**Affected subsystem:** Gmsh geometry generation / GetDP scalar-potential FEM  
**First real-solver run:** [run #46160726209](https://github.com/salihdursun127-fesdpr/MITHalbach/actions/runs/46160726209)  
**Initial commit:** `cf7e920753574d5d73fe2f35a7817ea52337d619`  
**Failure classification:** CONFIRMED GEOMETRY/PHYSICAL-GROUP SELECTION DEFECT

## 1. Observation

Gmsh 4.14.0 and GetDP 3.5.0 both installed and returned success. The mesh and GetDP solution artifacts were created. The three requested exterior sample points nevertheless returned:

`Bx = By = Bz = 0 T`

The GetDP process returned exit code 0. This demonstrated that a successful process exit and non-empty output files are insufficient evidence of a valid magnetic solve.

## 2. Evidence examined

The retained artifact is attached to workflow run #46160726209:
- `case/case.msh`
- `case/cuboid.geo`
- `case/cuboid_samples.pro`
- `case/cuboid_samples.pre`
- `case/cuboid_samples.res`
- `case/getdp.stdout.log`
- `case/fem_samples/point_00000.txt` through `point_00002.txt`

Inspection of the MSH4 `$Entities` section showed:
- the magnet volume entity had physical group tag 2 instead of magnet tag 1;
- the air volume entity also had physical group tag 2;
- no exterior surface entity carried physical group tag 3.

Thus `Vol_M_Mag = Region[1]` and `Sur_Dir_Mag = Region[3]` were empty in the generated GetDP problem. The scalar-potential source and boundary-condition regions were therefore not the regions intended by the model.

The generated geometry used a bounding-box selection tolerance of approximately (3\times10^{-9}\,m). OpenCASCADE BooleanFragments expanded the actual magnet bounds to approximately (\pm0.0050001\,m), outside the selector's (\pm0.005000003\,m) interval. The selector silently returned an empty magnet region. The same too-small tolerance caused the exterior-surface bounding-box queries to select no surfaces.

GetDP consequently assembled a trivial zero solution with a zero residual. The successful exit code did not indicate that the intended physical groups were present.

## 3. Confirmed root cause

The geometry generator used a selection tolerance smaller than the geometric bounding-box expansion introduced by the OpenCASCADE BooleanFragments operation. The generated mesh therefore did not associate the intended magnet and exterior boundary entities with their declared physical groups.

This is a geometry/region-selection defect, not evidence that GetDP's magnetostatic formulation itself is incorrect.

## 4. Corrective changes

1. Increase the selector tolerance to `max(scale * 1e-4, 1e-7)`, with an explanatory code comment tied to the observed OpenCASCADE expansion.
2. Replace fragile six-face exterior bounding-box selection with a topological construction:
   - take the boundary of the air volume;
   - subtract the boundary of the magnet volume;
   - assign the remaining exterior surfaces to physical group 3.
3. Add a regression assertion for the topology-based outer-boundary selection and the OCC-safe selector tolerance.
4. Add an MSH4 entity parser to the real FEM smoke runner. It requires non-empty physical groups for magnet volume 1, air volume 2 and outer boundary surface 3 before the run can be promoted.
5. Keep the non-zero field assertion. A zero field at all selected points remains a hard failure.

## 5. Verification status

The corrective code is committed to `virtual-lab-development`. It is **not yet verified** until a subsequent real Gmsh/GetDP run shows:
- magnet volume entities associated with physical tag 1;
- air volume entities associated with physical tag 2;
- exterior surface entities associated with physical tag 3;
- non-zero finite B vectors at the exact sample points;
- no unexpected GetDP warnings affecting the model.

Even after this smoke test passes, mesh convergence, air-domain sensitivity and analytical benchmark agreement remain separate gates.

## 6. General engineering lesson

A geometry generator must validate the semantic contents of the mesh, not merely trust successful Gmsh exit status or the existence of a mesh file. For every physical group, inspect actual entity membership and verify expected non-empty volume/surface counts before solving. FEM execution status must be based on mesh semantics, solver output and field sanity checks together.
