# Phase 0.3 — CMG 3D virtual laboratory and ideal operating-state animation

## Implemented research branch scope

Branch: `research/cmg-source-reconciliation-20261222`

The current increment adds:
- `mithalbach.cmg_assembly.build_cmg_3d_assembly`: renderer-neutral annular-sector extrusion records derived from the same 2D benchmark sectors.
- `GET /api/v1/cmg/assembly`: provenance-tagged assembly endpoint. Requires explicit `axial_length_m`; returns benchmark and assembly SHA-256 digests.
- `mithalbach.cmg_operating_state.build_cmg_operating_state`: ideal modulation-harmonic position/speed calculation.
- `GET /api/v1/cmg/operating-state`: returns 101 sampled states over a requested duration and a content digest.
- Local dashboard tab `CMG 3D Lab`: SVG-based orbit/zoom/pan inspection, component selection, PM magnetization arrows, layer visibility, transparent back-iron inspection, exploded view, and an x≥0 half-section cutaway.
- An animation control that applies the backend-computed ideal kinematic trajectory to the 3D geometry. It does not independently choose rotor speeds.

## Kinematic model

For inner and outer rotor pole-pair counts (p_i,p_o), modulator tooth count (N_s), and signed angular velocities:

[
p_iomega_i+p_oomega_o=N_somega_s
]

Therefore:

[
omega_o=(N_somega_s-p_iomega_i)/p_o
]

With reference phase ((	heta_{i0},	heta_{o0},	heta_{s0})), the outer rotor angle is:

[
	heta_o=	heta_{o0}+
rac{N_s(	heta_s-	heta_{s0})-p_i(	heta_i-	heta_{i0})}{p_o}
]

The state calculator returns the signed phase residual:

[
r_phi=p_i(	heta_i-	heta_{i0})+
p_o(	heta_o-	heta_{o0})-N_s(	heta_s-	heta_{s0})
]

For the Javanmardi–Rahideh 2024 topology, (p_i=2), (p_o=5), (N_s=7), giving (omega_i/omega_o=-2.5), equivalently (omega_o/omega_i=-0.4), when the modulator is stationary.

This is an ideal synchronous kinematic constraint. It is not a field-coupled dynamic model. It does not establish that a real magnetic gear will remain synchronized under a given load, nor does it predict torque, slip, pull-out torque, inertia, friction, losses, vibration, or efficiency.

## Geometry-to-rendering relationship

The renderer reads the API's component records. It does not generate dimensions from screen-space constants. Each sector extrusion carries its 2D solver radii and angles, explicit axial length, material permeability, remanence, magnetization direction, source-sector identity, and kinematic group.

Kinematic groups:
- Shaft and inner back iron: inner rotor.
- Inner PM segments: inner rotor.
- Outer PM segments and outer back iron: outer rotor.
- Modulator teeth: stationary modulator (in the current benchmark configuration).

For each backend trajectory sample, the UI applies the corresponding rotor-group angular displacement to geometry and rotates the PM global magnetization vector by the same rigid-body angle. This preserves the distinction between rotor motion and local/global magnetization frames.

The exploded view deliberately offsets inner/outer rotor groups along the axial display axis. It is an assembly inspection mode, not a physical operating state. Half-section mode clips each angular component interval to the x≥0 half-plane, including the shaft and continuous back-iron rings; radial cut faces are rendered at the section plane. Transparent-yoke mode reduces opacity only for shaft/back-iron solids so internal PM sectors can be inspected.

## Evidence and acceptance status

- Geometry data model: **PARTIALLY VERIFIED** — automated tests check 24 component records, 14 PMs, 7 modulator teeth, extrusion length, magnetization vector norm, rotor-group mapping, and angular propagation.
- Geometry API: **PARTIALLY VERIFIED** — HTTP tests check required axial length, invalid query rejection, provenance status, and content digests.
- Ideal kinematic state: **PARTIALLY VERIFIED** — tests check stationary and moving modulator cases, phase offsets, speed ratio, and residual closure.
- UI 3D rendering: **IN PROGRESS** — code is present, but browser-level interaction/performance review has not yet been completed.
- Animation: **IN PROGRESS** — the dashboard consumes backend-generated ideal kinematic states; browser timing, state continuity, and visual rigid-body rotation still require manual and automated UI verification.
- Electromagnetic coupling during animation: **NOT STARTED** — no field solve is performed for each animated frame.
- 3D electromagnetic field solution: **NOT STARTED** — extrusion is visual geometry only.
- Physical validation: **BLOCKED BY EXTERNAL DEPENDENCY** — requires a defined physical machine, source magnetization confirmation, material data, and accessible measurement or independent 3D FEM resources.

## Published finite-length end-effect evidence

Javanmardi & Rahideh (2024), Table 6, reports separate 3D FEM torque-per-axial-length values:
- 50 mm active length: inner 44.8 Nm/m, outer 119.2 Nm/m.
- 100 mm: inner 48.4 Nm/m, outer 128.2 Nm/m.
- 150 mm: inner 49.9 Nm/m, outer 130.8 Nm/m.
- 200 mm: inner 50.4 Nm/m, outer 132.6 Nm/m.
- Infinite-length 2D FEM reference: inner 56 Nm/m, outer 140 Nm/m.

At 50 mm, the finite-length 3D values are about 20.0% lower for the inner rotor and 14.9% lower for the outer rotor than the infinite-length 2D reference. At 200 mm they remain about 10.0% and 5.3% lower, respectively. This directly demonstrates that an axial extrusion of 2D geometry is not a torque-valid 3D model. In particular, the 20 mm geometry test fixture must never be used to scale the 2D torque result into a claimed machine torque. A finite-length 3D field solution or a separately validated end-effect correction is required.

Source: Javanmardi & Rahideh (2024), DOI 10.1049/elp2.12438, Table 6 and the modelling assumptions in Table 1. The article assumes homogeneous, isotropic, linear materials and a static magnetostatic field, and explicitly neglects end effects in its 2D model.

## Known assumptions and missing physics

1. Active axial length is not specified in the 2024 source; caller must supply it.
2. PM magnetization pattern remains radial-alternating and source-unconfirmed.
3. The model uses linear, isotropic relative permeability; saturation and temperature-dependent properties are absent.
4. Rotor and modulator angles are kinematically prescribed; dynamic electromagnetic torque coupling is absent.
5. Bearing, windage, seal, eddy-current, hysteresis, structural, and thermal losses are absent.
6. Manufacturing tolerances, clearances, retaining sleeves, housing, bearings, and support structures are not represented.
7. No 3D end effects or axial field variation are computed.

## Persistent checkpoint — 2026-12-22

- Research branch: `research/cmg-source-reconciliation-20261222`.
- Draft review: PR #1, targeting `main`; no merge or production deployment has occurred.
- Validated CI revision: `0eddf51b7c068ecbf73110dbca392745ea9efb9a`.
- CI run #27: **606 tests passed, 2 skipped**, total 61.397 s; dashboard inline JavaScript `node --check` passed.
- The CI log also reports `FEM benchmark gate: PASS`; this is the repository's existing cuboid FEM benchmark gate, not CMG 3D validation.
- A preceding test run failed because a new assertion reversed the ratio direction. The correct stationary-modulator convention is (omega_i/omega_o=-2.5), equivalently (omega_o/omega_i=-0.4). The implementation equation was correct; the assertion was corrected and the later CI passed.
- Subsequent changes after the validated revision added finite-length Table 6 evidence to this document and explicitly labelled the dashboard's 20 mm / 100 rpm / 0 rpm defaults as demonstration values. CI for the current latest head must be checked before claiming the latest revision fully passes.

## Next acceptance tasks

1. Run CI on the latest branch head and resolve any regression or test failure.
2. Validate dashboard JavaScript and UI behavior in a browser, including selection, orbit, zoom, layer toggles, exploded mode, and animation pause/scrub.
3. Add field-solver-backed 2D cross-section overlays to the 3D geometry only with explicit plane/coordinate metadata; do not label extruded 2D fields as 3D.
4. Complete G0 source magnetization reconstruction and G1 geometry/grid checks before torque animation is presented as an electromagnetic operating result.
5. Implement synchronous torque-position sampling and G4 contour invariance, then G6 signed power balance from independently computed rotor torques.
6. Only after 2D verification, decide whether a 3D FEM workflow is justified and reproducible.
