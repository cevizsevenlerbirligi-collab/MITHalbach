# Maxwell-stress air-gap contour and mesh-convergence gate

**Status:** ANALYTICAL INVARIANT DERIVED / NUMERICAL STUDY SPECIFIED / RUNTIME OPEN

## 1. Physical invariant

In a source-free, homogeneous air annulus, the magnetostatic Maxwell stress tensor is divergence-free when the field satisfies the source-free Maxwell equations. The torque transmitted across two coaxial circular contours enclosing the same rotor is therefore invariant in the continuum problem:

\[
T_z(r)=\frac{L_zr^2}{\mu_0}\int_0^{2\pi}B_r(r,\theta)B_\theta(r,\theta)\,d\theta,
\qquad \frac{dT_z}{dr}=0
\]

provided the annulus contains no current, magnetization, material interface, or other source and the field is sufficiently regular.

This is a physical conservation check, not an assumption that a discrete result is exactly radius-independent.

## 2. Why the current implementation needs this gate

The current 2D polar solver reconstructs field components at cell centres, obtains radial contour values by linear interpolation, and integrates the angular product using a periodic rectangular sum. Radial interpolation, angular sampling, finite-volume discretization, and the finite computational boundary can all create contour-dependent torque error.

The current check that the two cells adjacent to a requested contour are air is necessary but not sufficient: the entire radial interval between compared contours must remain homogeneous, source-free air.

## 3. Required synthetic geometry

Use a fixed two-sector or multi-sector magnet arrangement with:
- every material/remanence sector wholly inside the innermost contour or wholly outside the outermost contour;
- no material interface, magnetization, or current source in the comparison annulus;
- a continuous homogeneous air annulus covering every comparison contour;
- a remanence-free outer boundary buffer;
- identical physical geometry, material parameters, axial length, and solver tolerance across meshes.

For the current synthetic geometry, the inner rotor sector lies inside the innermost contour, while the outer stator sector lies outside the outermost contour. Neither sector intersects the comparison annulus.

At each mesh resolution, evaluate at least three radii in the same air annulus. Never compare contours separated by a magnet, steel region, material interface, or current-carrying region.

## 4. Numerical study

Run a refinement sequence in both dimensions:
- coarse: 64 radial × 128 angular cells;
- medium: 128 × 256;
- fine: 256 × 512.

The sequence is a proposed study, not a claim that these resolutions are already converged. The physical sector boundaries must coincide with cell faces on every mesh so refinement does not silently change the represented geometry. The runner checks this condition before solving.

Record for every run:
- grid dimensions and physical cell sizes;
- PCG relative residual and iteration count;
- contour radii and their minimum radial clearance from sector boundaries;
- torque at each contour;
- absolute contour spread in N·m;
- relative contour spread, defined as (max(T)-min(T))/max_i(|T_i|), or null if every torque is exactly zero;
- change in each contour torque between successive meshes;
- angular and radial field interpolation details;
- input hash and SHA-256 hashes of the runner and solver source files.

The relative spread is scale-aware and does not divide by the mean, which may be close to zero. A torque sign change remains visible in the numerator and must be reported explicitly; never interpret a small normalized value as proof of physical correctness.

## 5. Reproducible runner

The deterministic synthetic study runner is `scripts/run_airgap_contour_convergence.py`. From the repository root, run `python scripts/run_airgap_contour_convergence.py`. It evaluates the same two-sector geometry at three contour radii and three radial/angular mesh resolutions, verifies grid-face alignment and the common air annulus, records PCG diagnostics and contour clearances, computes contour spread and successive-mesh changes, and writes `artifacts/airgap_contour_convergence.json`.

The JSON includes an input SHA-256 plus SHA-256 hashes of the runner and field-solver source. Its evidence status remains unreviewed until the artifact has actually been generated, inspected and independently reviewed.

## 6. Acceptance criteria

Do not choose a tolerance after seeing a preferred result. First run the study and establish the observed convergence order. Then freeze tolerances based on:
1. decreasing contour spread under refinement;
2. decreasing change in torque between successive meshes;
3. stable torque sign and physical scale;
4. PCG residual comfortably below the discretization error;
5. repeatability under a second angular sampling or independent field reconstruction.

A single fine mesh, a small solver residual, or agreement at one contour is not sufficient.

## 7. Failure interpretation

- Contour spread that does not decrease: inspect field reconstruction, source-free annulus, boundary effects, and angular quadrature.
- Torque changes with contour but field residual is small: likely discretization/reconstruction error, not proof of a solver failure.
- Torque changes materially with mesh: no torque optimization is permitted yet.
- Sector boundaries do not align with all mesh cell faces: the study is not a fixed-geometry refinement and must not proceed.
- No clean source-free annulus: revise the geometry or do not apply this invariant.

## 8. Scope boundary

This gate verifies numerical consistency of the present 2D linear fixed-permeability magnetostatic model. Passing it does not validate a 3D magnetic gear, nonlinear steel, permanent-magnet recoil/demagnetization, eddy-current loss, mechanical synchronism, or experimental performance.

**Gate:** rotor-phase torque maps and torque-angle optimization remain blocked until contour-shift and radial/angular mesh-convergence evidence is produced.
