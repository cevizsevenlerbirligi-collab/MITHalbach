# Learning Record: Real FEM Zero-Field Failure

**Date:** 2026-11-28  
**Affected subsystem:** Gmsh geometry generation / GetDP scalar-potential FEM  
**First real-solver run:** [run #46160726209](https://github.com/[original repository owner]/MITHalbach/actions/runs/46160726209)  
**Initial commit:** `cf7e920753574d5d73fe2f35a7817ea52337d619`  
**Failure classification:** TWO CONFIRMED GMSH REGION-SELECTION DEFECTS; FINAL REPAIR AWAITS RERUN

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

## 3. Confirmed defects

**Defect A: undersized OpenCASCADE selector tolerance.** The original tolerance was about 3e-9 m while BooleanFragments expanded the magnet bounding box by about 1e-7 m. The magnet selector returned an empty set; the air group consequently included both volumes. The first MSH4 artifact proves this: both volume entities carried physical group tag 2 and no entity carried magnet tag 1.

**Defect B: signed topological-boundary subtraction retained magnet interfaces.** After Defect A was repaired, the next mesh correctly assigned magnet volume tag 1 and air volume tag 2, but the topological expression `Boundary{ Volume{air()}; }` minus `Boundary{ Volume{magnet()}; }` still assigned the outer-boundary group to all 12 surfaces, including the six magnet-air interfaces. The MSH4 surface entities showed physical group 3 with signed tags on both inner and outer surfaces.

The GetDP diagnostics explain the zero exterior field: `hc.pos` contains the expected non-zero coercive-field vector in the magnet, and `b.pos` contains 1.2 T inside the magnet, but `phi.pos` is approximately zero and the air-region B field is zero. The Dirichlet condition was therefore also applied to the magnet-air interface, forcing the scalar potential to zero there and suppressing the external field. This is the immediate cause of the second zero-field result.

The source function itself is present. The next repair is to select only the six external air-box faces using tolerance-aware geometric face queries. This is safe now that the selector tolerance is larger than the observed OpenCASCADE expansion. The smoke runner will require exactly six positive outer-boundary physical surfaces and reject negative/signed surface-group records.

## 4. Corrective changes

1. Increase the selector tolerance to `max(scale * 1e-4, 1e-7)`, with an explanatory code comment tied to the observed OpenCASCADE expansion.
2. Replace fragile six-face exterior bounding-box selection with a topological construction:
   - take the boundary of the air volume;
   - subtract the boundary of the magnet volume;
   - assign the remaining exterior surfaces to physical group 3.
3. Add a regression assertion for the topology-based outer-boundary selection and the OCC-safe selector tolerance.
4. Add an MSH4 entity parser to the real FEM smoke runner. It requires non-empty physical groups for magnet volume 1, air volume 2 and outer boundary surface 3 before the run can be promoted.
5. Keep the non-zero field assertion. A zero field at all selected points remains a hard failure.

## 5. Verification status after the two diagnoses

Rerun [#46161027456](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161027456) verifies Defect A's repair but exposes Defect B. Its diagnostic artifact [#46161175889](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161175889) contains:
- non-zero `hc.pos` in the magnet, matching the requested -954929.6586 A/m x-component;
- `b.pos` equal to 1.2 T inside the magnet;
- approximately zero `phi.pos` and zero B in the air region;
- physical group 3 assigned to all 12 surfaces, including magnet-air interfaces.

Defect B was repaired by selecting the six external air-box faces with bounding-box queries using the larger OCC-safe tolerance. The smoke validator requires exactly six positive group-3 surface entities and rejects signed negative group-3 records.

**Successful real-solver smoke:** [run #46161387207](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161387207), on branch commit `ad3f36c615bac0d4d4ad58bd0eb6e2d7747d7d8a`.
- Gmsh 4.14.0 and GetDP 3.5.0 completed successfully.
- Physical-group validation passed with magnet volume tag 1, air volume tag 2 and exactly six exterior surfaces tag 3.
- Three exact-point B vectors were parsed and were finite/non-zero: `[0.0129495660, 0.0029629397, 0.0089556572] T`, `[0.0259039098, 0.0118409083, 0.0030624320] T`, `[-0.0018378242, 0.0087160295, 0.0023164819] T`.
- Mesh SHA-256: `96efa4d40b86830fac22f5b5766562914ef819a0efe3f54ca741b063ab57df47`.
- GetDP library SHA-256: `a23ad8ddf888c0c1728b7a369c8b8e2f92a0de2aaca6dd10ba19b5f77b61d639`.
- The ordinary CI suite passed 219 tests on the same commit.

This passes the single-run actual FEM execution smoke gate only. It does not pass mesh convergence, analytic agreement or air-domain sensitivity. The next workflow runs three mesh levels and one larger-air-domain case with preregistered thresholds.

## 6. General engineering lesson

A geometry generator must validate the semantic contents of the mesh, not merely trust successful Gmsh exit status or the existence of a mesh file. For every physical group, inspect actual entity membership and verify expected non-empty volume/surface counts before solving. FEM execution status must be based on mesh semantics, solver output and field sanity checks together.
