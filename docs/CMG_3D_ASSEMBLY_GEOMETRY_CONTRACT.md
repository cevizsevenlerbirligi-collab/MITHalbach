# CMG 3D assembly geometry contract — Phase 0.3

## Purpose and boundary

`mithalbach.cmg_assembly.build_cmg_3d_assembly` converts the existing Javanmardi–Rahideh 2024 2D cross-section sectors into renderer-neutral annular-sector extrusions. It provides inspectable geometry data for a future 3D viewer.

This is **not** a 3D electromagnetic solver, manufacturing CAD, structural model, or experimental model. The magnetic field and torque remain those of the 2D magnetostatic solver. Extrusion is a visualization/geometry representation only.

## Source and model traceability

- Benchmark: Javanmardi & Rahideh (2024), IET Electric Power Applications 18(8), 859–871, DOI 10.1049/elp2.12438.
- Input case: `data/javanmardi_2024_reference_case.json`.
- Cross-section generator: `mithalbach.gear_benchmarks.build_javanmardi_2024_sectors`.
- Field solver: `mithalbach.polar_field_2d`.
- 3D geometry adapter: `mithalbach.cmg_assembly`.
- Test: `tests/test_cmg_assembly.py`.

The 3D geometry is generated from the same sector records used to create the 2D material map. The 2D model uses polar coordinates in the global x-y plane, positive counter-clockwise angles, and z as the axial direction. Each sector is extruded from z=-L/2 to z=+L/2.

## Geometry and components

The current reference topology contains 24 records:
- 1 shaft annulus,
- 1 inner back-iron annulus,
- 4 inner permanent-magnet sectors,
- 7 stationary modulator teeth,
- 10 outer permanent-magnet sectors,
- 1 outer back-iron annulus.

Each component record carries:
- stable component ID and component type,
- inner/outer radius,
- angular centre and angular width,
- axial start/end and axial length,
- relative permeability and remanence,
- magnetization global angle and unit vector for PM sectors,
- kinematic group and source-sector ID.

These are annular-sector extrusions of the 2D solver's idealized sector representation. They are not rectangular cuboid magnets, bearing races, shaft shoulders, retaining sleeves, or a full mechanical assembly.

## Governing equations represented by the parent 2D model

The field solver models the axial vector potential A_z in a linear, isotropic, magnetostatic cross-section:

[

abla_{2D}cdotleft(rac{1}{mu_r}
abla_{2D} A_zight)
=	ext{remanence source}
]

with (mathbf B=
abla	imes(A_zhat{mathbf z})), hence
(B_r=(1/r)partial A_z/partial	heta) and
(B_	heta=-partial A_z/partial r).

The outer boundary uses A_z=0 and must be in remanence-free air. The numerical method is finite-volume with Jacobi-preconditioned conjugate gradients. Maxwell stress is evaluated on an air-gap contour using
(T_{r	heta}=B_rB_	heta/mu_0).

The 3D adapter does not solve a 3D PDE and does not apply axial end corrections. The extrusion does not turn the 2D field solution into a 3D field solution.

## Axial length and units

The cited reference case does not specify active axial length. Therefore the API requires the caller to provide a positive finite `axial_length_m`. The output provenance is always
`EXPLICIT_CALLER_ASSUMPTION_NOT_SPECIFIED_BY_2024_SOURCE`.

The 20 mm length in unit tests is a test fixture, not a source fact or recommended design dimension. No torque scaling from the 2D model should be interpreted as a validated finite-length machine result until the length convention is reconciled with the source.

## Magnetization and rotor state

The parent geometry builder currently uses a radial-alternating PM magnetization scenario. The repository explicitly marks this as
`radial_alternating_assumed_not_source_confirmed`. The source figure-level magnetization vectors, absolute angular origin, and phase are not fully reconstructed. The adapter faithfully carries this scenario; it does not resolve the uncertainty.

The adapter accepts inner-rotor, outer-rotor and modulator angles and propagates them to the sector generator. It does not independently calculate dynamic motion. A future animation must obtain speeds and positions from the kinematic/dynamic operating-state model, not invent them in the renderer.

## Material properties

The adapter passes through the benchmark's scalar relative permeability and remanence values. It does not implement temperature dependence, nonlinear B-H saturation, coercivity variation, demagnetization, conductivity, eddy currents, mechanical stress, or manufacturing tolerances.

## Acceptance tests

The current automated tests check:
1. Expected component and magnet counts.
2. Positive radial thickness and consistent axial extrusion.
3. Unit-length magnetization direction vectors.
4. Explicit axial-length assumption provenance.
5. Rotor-angle propagation to PM geometry and magnetization.
6. Rejection of non-positive and non-finite axial lengths.

These tests are software/geometry contract checks. They do not validate the source geometry experimentally, prove physical torque, or validate a 3D electromagnetic field.

## Remaining work

1. Reconstruct source PM vectors and phase from primary figures/model data (G0).
2. Decide whether the visualization geometry should remain sector-based or use explicit cuboid magnet solids and mechanical clearances.
3. Add an inspectable renderer with orbit, zoom, selection, sectioning, exploded view and layer controls.
4. Connect renderer inputs to this geometry contract and to the authoritative operating-state model.
5. Add a calculation-backed 3D field path only when a validated 3D solver is available; until then label all field displays as 2D cross-section/extruded visualization.
6. Add bearings, shafts, supports, housing and interfaces only from dimensioned engineering inputs; never infer dimensions from the 2D magnetic benchmark.
