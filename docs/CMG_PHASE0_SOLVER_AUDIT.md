# Phase 0.2 — Static audit of the 2-D polar gear solver

**Audit type:** source-code and equation review; not an executed numerical verification  
**Inspected branch head before this audit:** `f082cac93ea30e209a60c379c1ed05bc73ba1e5d`  
**Related implementation:** `src/mithalbach/polar_field_2d.py`, `src/mithalbach/gear_benchmarks.py`, `scripts/run_javanmardi_2024_case.py`  
**Related tests:** `tests/test_polar_field_2d.py`, `tests/test_gear_benchmarks.py`

## 1. What is mathematically consistent on static inspection

The solver declares the 2-D axial vector potential (A_z(r,\theta)), with:

[
B_r=\frac{1}{r}\frac{\partial A_z}{\partial\theta},\qquad
B_\theta=-\frac{\partial A_z}{\partial r}.
]

Under the linear recoil law (\mathbf B=\mu_0\mu_r\mathbf H+\mathbf B_{rem}) and source-free magnetostatics (\nabla\times\mathbf H=0), the implemented conservative polar PDE has the expected structure:

[
\frac{\partial}{\partial r}\left(\frac{r}{\mu_r}\frac{\partial A_z}{\partial r}\right)
+\frac{\partial}{\partial\theta}\left(\frac{1}{\mu_r r}\frac{\partial A_z}{\partial\theta}\right)
=
\frac{\partial}{\partial r}\left(-\frac{rB_{rem,\theta}}{\mu_r}\right)
+\frac{\partial}{\partial\theta}\left(\frac{B_{rem,r}}{\mu_r}\right).
]

The code's reluctivity interface coefficient (2/(\mu_{r,L}+\mu_{r,R})) is the harmonic mean of reluctivity for equal-width neighboring cells. The PCG implementation applies the negative elliptic operator and uses the correspondingly signed negative source divergence. The Maxwell-stress torque expression (T_z=Lr^2/\mu_0\int B_rB_\theta\,d\theta) is dimensionally and structurally consistent for a contour in air.

This is a static mathematical/code review. It is not proof that the discretization has achieved the correct solution for the complete gear.

## 2. Existing test coverage confirmed in source

- Manufactured axisymmetric annulus solution for (A_z).
- Zero-remanence zero-field case.
- Rotation covariance for a magnet sector and integrated radial force.
- Sector overlap and outer-boundary guards.
- Maxwell-stress contour material checks.
- Harmonic reluctivity averaging.
- Prepared-operator equivalence.
- A benchmark geometry/material-map smoke test and one solver execution test.

These are valuable numerical/software checks. They do not yet constitute gear-level validation or independent solver agreement.

## 3. Blocking gaps before this solver can select a gear design

### G0 — Exact source case reconstruction
The current benchmark builder explicitly assumes radial-alternating PM magnetization and zero initial phases. The source paper's exact magnetization pattern, angular origin, and phase convention have not yet been reconstructed. Until this is done, the run is a declared scenario, not an exact paper reproduction.

### G1 — Geometry-to-grid consistency
Material sectors are assigned by cell-centre masks. Curved and angular interfaces therefore become grid-quantized. Run a refinement sequence and report interface representation, not just the linear solver residual. Ensure the 1 mm gaps and PM widths are adequately resolved at every grid level.

### G2 — Outer boundary sensitivity
The solver imposes (A_z=0) at a finite outer radius. The current 100 mm default leaves a 50 mm air buffer outside the 50 mm yoke, but this is not evidence that the boundary is sufficiently remote. Repeat the same case with increasing outer radii while preserving comparable spatial resolution and compare air-gap fields, torque, and force.

### G3 — Field derivative and stress convergence
(B_r) and (B_\theta) are reconstructed from finite differences of cell-centred (A_z); stress fields are interpolated to the contour and integrated with a periodic trapezoidal sum. Test radial and angular refinement separately and jointly. Also move the stress contour within each air gap; torque should be approximately contour-invariant in a source-free, current-free air region when numerical error is controlled.

### G4 — Rotor-position kinematics
The runner currently accepts inner and outer rotor angles independently and evaluates one static position. For the stationary modulator and the selected working harmonic, positions must follow:

[
p_i\theta_i+p_o\theta_o=C,
\qquad
p_i\omega_i+p_o\omega_o=0.
]

For the 2/5 pole-pair benchmark, (\theta_o=-(2/5)\theta_i+C/5), and (\omega_i/\omega_o=-5/2). A torque-versus-position sweep must preserve this relation. Independent arbitrary rotor-angle sweeps are not a valid gear operating trajectory.

### G5 — Stress and power consistency
For each kinematically matched position, calculate inner and outer torque. Check signed torque action/reaction, expected ideal torque ratio, and signed mechanical power balance. Do not force the result to match the literature ratio by post-processing. Report deviations and investigate them.

### G6 — Hard-coded contour radii
The runner uses fixed 29.5 mm and 35.5 mm stress radii. These happen to be the midpoints of the current benchmark air gaps, but should be derived from the benchmark geometry and checked to lie strictly inside the air regions. This prevents silent inconsistency when candidate geometries change.

### G7 — Independent reference
The repository finite-volume solver is not the paper's composite-domain Sturm–Liouville solver. Compare air-gap (B_r(\theta)), (B_\theta(\theta)), torque and force against source-published curves/data where extractable, and against an independent FEM model on the same geometry and magnetization. A small residual in PCG is only an algebraic solve criterion.

## 4. Required verification matrix

| Test | Controlled change | Reported quantities | Pass condition |
|---|---|---|---|
| Radial grid refinement | increase (N_r) | field, torque, force | successive changes decrease and meet predeclared tolerance |
| Angular grid refinement | increase (N_\theta) | field harmonics, torque, force | successive changes decrease and meet predeclared tolerance |
| Joint refinement | increase both | field and stress metrics | stable result, not merely stable residual |
| Outer boundary | increase (r_{max}) | air-gap fields, torque, force | boundary-induced change below tolerance |
| Stress contour | move contour within each gap | torque | contour invariance within numerical tolerance |
| Rotor trajectory | vary (\theta_i), enforce gear relation | (T_i,T_o,\omega_i,\omega_o) | kinematics and signed power balance |
| Independent method | same geometry/material/phase | field and torque | discrepancy quantified and explained |

Tolerance values must be selected before inspecting the final comparison results. Do not tune thresholds to make a result pass.

## 5. Phase decision

**Current status: NOT ACCEPTED FOR DESIGN SELECTION.**

The implementation is a useful low-cost 2-D linear magnetostatic solver and the governing formulation appears structurally consistent on static inspection. It is not yet a validated coaxial magnetic gear performance model.

The next implementation work should close G0–G6 and prepare G7. Only after these gates are met may the solver be used to rank pole-count candidates. The 2-D model remains a screening model; final claims must account for nonlinear steel, eddy currents, and 3-D end effects through higher-fidelity analysis or explicit uncertainty bounds.
