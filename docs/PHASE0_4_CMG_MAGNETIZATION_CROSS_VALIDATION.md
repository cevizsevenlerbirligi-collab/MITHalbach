# Phase 0.4 — CMG magnetization reconstruction and independent model cross-validation

**Status: PARTIALLY VERIFIED**  
**Research branch:** `research/cmg-source-reconciliation-20261222`  
**Scope:** read-only with respect to `main`, production deployment, and divergent model integration.

## 1. Research question

Do the Fourier magnetization representation (`magnetization_fourier.py`) and the sector-based remanence map consumed by the 2D polar finite-volume solver (`gear_benchmarks.py`, `polar_field_2d.py`) represent the same physical vector field?

This is separated into three questions:

1. Is the Fourier transform/reconstruction mathematically equivalent to a *specified* sector distribution?
2. Does the current default sector distribution correspond to the source paper's actual PM magnetization pattern?
3. How much do finite Fourier truncation and grid resolution change the resulting field when both representations use the same numerical field solver?

The harmonic torque interface in `coaxial_gear.py` is a different model. It evaluates odd torque harmonics from externally supplied torque amplitudes; it neither constructs PM magnetization nor solves the field. It is not treated as the Fourier magnetization implementation.

## 2. Source evidence

### 2.1 Javanmardi & Rahideh (2024)

Javanmardi, M.H. and Rahideh, A., “An analytical fast field solver for surface permanent magnet co-axial magnetic gears,” *IET Electric Power Applications*, 18(8), 859–871 (2024), DOI: [10.1049/elp2.12438](https://doi.org/10.1049/elp2.12438).

Table 3 supports the following benchmark inputs:

| Quantity | Source value | Evidence |
|---|---:|---|
| Shaft outer radius | 15 mm | SOURCE-CONFIRMED |
| Inner back-iron outer radius | 25 mm | SOURCE-CONFIRMED |
| Inner PM outer radius | 29 mm | SOURCE-CONFIRMED |
| Inner air-gap outer radius | 30 mm | SOURCE-CONFIRMED |
| Modulator outer radius | 35 mm | SOURCE-CONFIRMED |
| Outer air-gap outer radius | 36 mm | SOURCE-CONFIRMED |
| Outer PM outer radius | 40 mm | SOURCE-CONFIRMED |
| Outer back-iron outer radius | 50 mm | SOURCE-CONFIRMED |
| Inner rotor poles | 4 (2 pole pairs) | SOURCE-CONFIRMED |
| Outer rotor poles | 10 (5 pole pairs) | SOURCE-CONFIRMED |
| Modulator teeth | 7 | SOURCE-CONFIRMED |
| PM width / pole pitch | 0.8, both rotors | SOURCE-CONFIRMED |
| Slot span / tooth pitch | 0.55 | SOURCE-CONFIRMED |
| Ferromagnetic relative permeability | 2000 | SOURCE-CONFIRMED |
| PM recoil relative permeability | 1 | SOURCE-CONFIRMED |
| PM remanence | 1 T | SOURCE-CONFIRMED |
| Active axial length | Not specified in Table 3 | SOURCE-CONFIRMED |

The article describes radial or Halbach magnetization as general SPMCMT options, but Table 3 does not identify which exact PM magnetization pattern was used for this case. Its zero rotor positions are reported for the published field-map case; an absolute angular origin and modulator phase convention are not fully specified in the parameter table. The exact case-specific magnetization and phase therefore remain **UNRESOLVED**.

The paper's modelling assumptions are homogeneous, isotropic and linear magnetic materials, a static magnetostatic field at a selected instant, neglected axial end effects, and interfaces conformal to polar coordinates. Its proposed field method is a composite-domain separation-of-variables / Sturm–Liouville spectral method; the present MITHalbach solver is not an implementation of that method.

### 2.2 Magnetization-pattern literature

Rahideh, A., Vahaj, A.A., Mardaneh, M. and Lubin, T., “Two-dimensional analytical investigation of the parameters and the effects of magnetisation patterns on the performance of coaxial magnetic gears,” *IET Electrical Systems in Transportation*, DOI: [10.1049/iet-est.2016.0070](https://doi.org/10.1049/iet-est.2016.0070).

This paper distinguishes radial, parallel, ideal Halbach and two-segment Halbach patterns, and gives separate radial/tangential magnetization expressions. It establishes that these are different physical inputs with different torque/ripple/force outcomes. It does not, by itself, prove which pattern was used in the 2024 case.

## 3. Reconstructed geometry and magnet identity

The current sector generator produces 24 cross-sectional material sectors: shaft (1), inner back iron (1), inner PMs (4), modulator teeth (7), outer PMs (10), and outer back iron (1).

For inner PM index (j=0,ldots,3):

[
p_i=2,quad N_i=4,quad
	heta_{i,j}=	heta_i+jrac{2pi}{4},quad
Delta	heta_i=0.8rac{2pi}{4}=72^circ.
]

For outer PM index (j=0,ldots,9):

[
p_o=5,quad N_o=10,quad
	heta_{o,j}=	heta_o+jrac{2pi}{10},quad
Delta	heta_o=0.8rac{2pi}{10}=28.8^circ.
]

PM annuli are (25)–(29) mm (inner) and (36)–(40) mm (outer). Each PM has (B_{rem}=1) T and (mu_{r,PM}=1). The modulator has 7 teeth, each occupying (1-0.55=0.45) of a tooth pitch; the tooth angular width is approximately (23.1429^circ).

The code's global coordinate convention is (+x) at angle zero, (+y) counter-clockwise, and (+z) axial. Polar basis vectors are:

[
mathbf e_r=(cos	heta,sin	heta),qquad
mathbf e_	heta=(-sin	heta,cos	heta).
]

## 4. Two distinct magnetization interpretations

The previous single label “radial-alternating” concealed a physical ambiguity. Two explicit scenarios are now represented separately. Neither is declared to be the exact 2024 case.

### 4.1 Piecewise global-fixed vector (current default)

Each individual PM has a uniform Cartesian magnetization vector aligned with the radial direction at that PM's centre, alternating polarity:

[
alpha_j=	heta_j+pi(jmod 2),qquad
mathbf M_j=M(cosalpha_j,sinalpha_j).
]

Within the PM's angular interval:

[
M_r(	heta)=Mcos(alpha_j-	heta),qquad
M_	heta(	heta)=Msin(alpha_j-	heta).
]

This corresponds to a fixed vector in each individual magnet. It is not a continuously radial vector field over the whole arc.

### 4.2 Local-polar radial magnetization

The local components remain constant over each PM arc:

[
M_r(	heta)=(-1)^j M,qquad M_	heta(	heta)=0.
]

The global vector direction follows the local radial basis as (	heta) varies. This is the mathematical interpretation of a radial magnetization pattern.

The distinction is not cosmetic. At a PM arc edge, the global-fixed vector's projection into the local polar basis has a tangential component; the local-radial pattern has none. The PM half-span is (36^circ) for inner PMs and (14.4^circ) for outer PMs. The maximum directional difference from the centre-radial vector is therefore 36° and 14.4°, respectively, at the arc edges. These angles are **ANALYTICALLY-DERIVED** from the Table 3 width ratios and pole counts. The angularly weighted RMS vector difference between these two unit-magnitude distributions over a PM arc is M*sqrt(2*(1-sin(h)/h)), where h is the PM half-span: 35.92% of M for inner PMs and 14.49% for outer PMs. These are **ANALYTICALLY-DERIVED** geometry-only discrepancies, not field or torque errors.

### 4.3 Explicit magnet-by-magnet reconstruction at the declared zero-phase scenario

The following table makes the assumed magnet inventory explicit. Angles are measured counter-clockwise from global +x. The tabulated center-vector angle applies to the global-fixed scenario and is also the local-radial vector angle at each magnet's center. The local-radial vector then follows the local polar basis across the magnet arc.

| Magnet ID | Rotor | Center angle | Angular interval | Width | Center vector angle | Unit vector \(\mathbf M/M\) |
|---|---|---:|---:|---:|---:|---|
| inner_pm_00 | Inner | 0° | −36°…36° | 72° | 0° | (1, 0) |
| inner_pm_01 | Inner | 90° | 54°…126° | 72° | 270° | (0, −1) |
| inner_pm_02 | Inner | 180° | 144°…216° | 72° | 180° | (−1, 0) |
| inner_pm_03 | Inner | 270° | 234°…306° | 72° | 90° | (0, 1) |
| outer_pm_00 | Outer | 0° | −14.4°…14.4° | 28.8° | 0° | (1, 0) |
| outer_pm_01 | Outer | 36° | 21.6°…50.4° | 28.8° | 216° | (−0.809017, −0.587785) |
| outer_pm_02 | Outer | 72° | 57.6°…86.4° | 28.8° | 72° | (0.309017, 0.951057) |
| outer_pm_03 | Outer | 108° | 93.6°…122.4° | 28.8° | 288° | (0.309017, −0.951057) |
| outer_pm_04 | Outer | 144° | 129.6°…158.4° | 28.8° | 144° | (−0.809017, 0.587785) |
| outer_pm_05 | Outer | 180° | 165.6°…194.4° | 28.8° | 0° | (1, 0) |
| outer_pm_06 | Outer | 216° | 201.6°…230.4° | 28.8° | 216° | (−0.809017, −0.587785) |
| outer_pm_07 | Outer | 252° | 237.6°…266.4° | 28.8° | 72° | (0.309017, 0.951057) |
| outer_pm_08 | Outer | 288° | 273.6°…302.4° | 28.8° | 288° | (0.309017, −0.951057) |
| outer_pm_09 | Outer | 324° | 309.6°…338.4° | 28.8° | 144° | (−0.809017, 0.587785) |

For every magnet, \(M=B_{rem}/(\mu_0\mu_{r,PM})=795,774.715\;\mathrm{A/m}\). Multiply the unit-vector entries by this value to obtain \(M_x,M_y\). For nonzero rotor phase, add \(\phi_i\) or \(\phi_o\) to the center angle and, in the global-fixed case, to the vector angle. The angular interval rotates rigidly with its rotor. In the local-radial case, \(M_r=(-1)^jM\), \(M_\theta=0\) throughout the arc; in the global-fixed case, \(\mathbf M\) is constant in Cartesian coordinates throughout the arc.

**Evidence:** magnet counts and widths are SOURCE-CONFIRMED from the reference Table 3; the phase-zero coordinates and alternating directions are ASSUMED scenario definitions; the vector components and equivalent magnetization magnitude are ANALYTICALLY-DERIVED. They are not claimed as source-confirmed magnetization directions.

## 5. Governing equations and units

The Fourier module represents (M_r) and (M_\theta) in A/m:

[
M_r(\theta)=\frac{a_0}{2}+\sum_{n=1}^{N}
(a_n\cos n\theta+b_n\sin n\theta),
]

[
M_\theta(\theta)=\frac{d_0}{2}+\sum_{n=1}^{N}
(d_n\cos n\theta+e_n\sin n\theta).
]

The coefficient convention is (a_n,b_n,d_n,e_n=(1/\pi)\int_0^{2\pi}(\cdot)\,d\theta), with the zero-order term represented as (a_0/2,d_0/2). The Fourier module now supports the DC term (n=0) explicitly.

For the benchmark's (mu_{r,PM}=1), the remanence and equivalent magnetization magnitudes are related by:

[
M=\frac{B_{rem}}{\mu_0}
=\frac{1}{4\pi\times10^{-7}}
\approx 795,774.715\;\mathrm{A/m}.
]

The local-polar projections of a global-fixed vector are:

[
M_r=M_x\cos\theta+M_y\sin\theta,
\qquad
M_\theta=-M_x\sin\theta+M_y\cos\theta.
]

The sector solver stores remanence in tesla. The cross-validation bridge converts Fourier (M_r,M_\theta) back to remanence using (B_{rem,r}=\mu_0M_r) and (B_{rem,\theta}=\mu_0M_\theta), preserving units.

The polar field solver uses:

[
B_r=\frac{1}{r}\frac{\partial A_z}{\partial\theta},
\qquad
B_\theta=-\frac{\partial A_z}{\partial r},
]

and solves its stated linear magnetostatic finite-volume problem for (A_z), with (A_z=0) on the outer radial boundary and a remanence-free outer air buffer. It uses a cell-centred polar grid and Jacobi-preconditioned conjugate gradients.

## 6. Coordinate, rotor and phase conventions

- Global angle: counter-clockwise from (+x), radians.
- Global-fixed PM vector: both its sector centre and vector angle rotate by the same mechanical angle (delta).
- Local-polar PM vector: its sector centre rotates by (delta), while its local radial/tangential components remain invariant.
- Sector gaps have zero remanence.
- The default source-case phase is zero as a scenario input. It is not presented as a source-confirmed absolute phase.
- The stationary-modulator speed relation is (p_i\omega_i+p_o\omega_o=N_s\omega_s). This is kinematic and does not establish field coupling or torque capacity.

## 7. Numerical cross-validation method

The new `magnetization_cross_validation.py` bridge performs the following reproducible steps:

1. Build the same benchmark sectors for one explicitly named magnetization pattern.
2. Build the sector material map on a specified (N_r\times N_\theta) grid.
3. Convert each PM sector to a Fourier segment using the *same* angular interval, remanence magnitude, and frame convention.
4. Integrate Fourier coefficients analytically over those intervals, including DC.
5. Reconstruct (M_r,M_\theta) at the same angular cell centres and apply them to the same PM radial bands.
6. Compare vector components and magnitude before solving the field.
7. Optionally solve both remanence maps with the same permeability map, finite-volume operator, outer boundary, grid, and PCG tolerance.
8. Compare (B_r,B_\theta,B_x,B_y,|B|) in the inner and outer air gaps.

Error metrics are absolute RMS, absolute maximum, relative RMS (normalised by reference RMS), and relative maximum (normalised by reference maximum).

This field comparison is deliberately **not** called independent solver validation: the two runs share the same material map, mesh, discrete operator, solver implementation, boundary condition, and post-processing. It isolates the effect of Fourier truncation in the remanence representation only.

## 8. Numerical results and resolution sensitivity

The reproducible CI study is implemented in `scripts/run_cmg_magnetization_cross_validation.py`. It sweeps harmonic order and angular resolution, and runs paired sector/Fourier field solves at two radial/angular grids. Its JSON output is archived by the CI workflow as `cmg-magnetization-cross-validation`.

### 8.1 Factorial numerical study (CI run #50)

- Workflow run: `51132463699`
- Tested commit: `e0b63b982713d73d37c1123dbc3c309e436d7e78`
- Unit tests: **617 passed, 2 skipped** in 68.059 s.
- Dashboard JavaScript syntax check: passed.
- Cross-validation script: passed.
- Uploaded artifact ID: `17579665415`; SHA-256 digest: `006969ab64bc25313fe48b3371ee0779263cc871d98ea805c898e8d6aebcfcab`.

#### Fourier reconstruction convergence

Vector RMS error is normalised by the exact sector-vector RMS over the full polar map.

| Magnetization scenario | Angular cells | Maximum harmonic | Relative RMS vector error |
|---|---:|---:|---:|
| Piecewise global-fixed | 128 | 16 | 19.332% |
| Piecewise global-fixed | 128 | 32 | 16.583% |
| Piecewise global-fixed | 256 | 32 | 17.368% |
| Piecewise global-fixed | 256 | 64 | 11.794% |
| Piecewise global-fixed | 512 | 128 | 8.287% |
| Piecewise global-fixed | 512 | 192 | 6.714% |
| Local-radial | 128 | 16 | 19.805% |
| Local-radial | 128 | 32 | 16.674% |
| Local-radial | 256 | 32 | 17.492% |
| Local-radial | 256 | 64 | 11.737% |
| Local-radial | 512 | 128 | 8.315% |
| Local-radial | 512 | 192 | 6.752% |

At fixed angular resolution, increasing harmonic order consistently reduces the vector RMS reconstruction error. At fixed order 32, increasing the angular sampling from 128 to 256 cells increases the sampled error slightly. This is not evidence of Fourier divergence: the finer grid resolves the sector-edge discontinuities differently while the truncation order remains unchanged. The harmonic sweep is the meaningful convergence direction.

For local-radial magnetization, exact M_theta is zero. The reconstructed absolute M_theta RMS is at numerical roundoff (about 10^-12 A/m); a relative error normalised by this near-zero reference is not meaningful.

#### Field sensitivity: radial-only, angular-only and joint refinement

The paired field solutions use identical material permeability, outer boundary, finite-volume operator and PCG solver. The entries are relative RMS differences between sector-source and truncated-Fourier-source field solutions.

| Scenario | Grid Nr×Ntheta | Harmonic order | Inner gap |B| | Outer gap |B| | Inner gap Btheta | Outer gap Btheta |
|---|---:|---:|---:|---:|---:|---:|
| Global-fixed | 200×128 baseline | 32 | 3.849% | 5.500% | 6.576% | 10.172% |
| Global-fixed | 240×128 radial-only | 32 | 4.005% | 5.569% | 6.659% | 10.019% |
| Global-fixed | 200×256 angular-only | 32 | 4.752% | 5.852% | 7.514% | 12.612% |
| Global-fixed | 240×256 joint refinement | 64 | 2.602% | 3.373% | 4.647% | 6.533% |
| Local-radial | 200×128 baseline | 32 | 3.487% | 5.870% | 5.785% | 10.828% |
| Local-radial | 240×128 radial-only | 32 | 3.566% | 5.970% | 5.739% | 10.672% |
| Local-radial | 200×256 angular-only | 32 | 4.360% | 6.252% | 7.420% | 13.438% |
| Local-radial | 240×256 joint refinement | 64 | 3.022% | 3.119% | 4.959% | 6.335% |

Radial-only refinement changes these field discrepancies by at most about 0.16 percentage points in the reported RMS measures. Angular-only refinement at fixed harmonic order 32 increases the measured field difference, especially in Btheta; the higher angular grid resolves more of the discontinuity error without adding harmonics. Joint refinement with harmonic order 64 reduces the discrepancy.

All paired PCG solves converged. Reported relative residuals range from approximately 9.25×10^-8 to 9.95×10^-8. This confirms solver convergence to its specified residual target, not physical correctness.

**Interpretation:** the sector and Fourier representations are analytically equivalent only in the infinite-harmonic limit when they use the same segment intervals, remanence and frame convention. At finite order, the discrepancy is material: even at order 192 the magnetization-vector RMS error is about 6.7%. At order 64, air-gap |B| RMS differences are about 2.6–3.4% on the jointly refined grid, while Btheta differences are about 4.6–6.5%. No project-approved physical acceptance tolerance exists, so these values are quantified numerical discrepancies, not an engineering pass.

The artifact is reproducible from `scripts/run_cmg_magnetization_cross_validation.py` and archived under workflow run #50. The next extension adds an order-192 field solve to test whether the field discrepancy continues to fall at high spectral order.

### 8.2 High-order field comparison (CI run #53)

- Workflow run: `51132899633`
- Tested code commit: `43031b12e546526ddaf89b4f018f11eb6f60d597`
- Unit tests: **617 passed, 2 skipped** in 62.645 s.
- Dashboard JavaScript syntax check: passed.
- Factorial/high-order cross-validation script: passed.
- Uploaded artifact ID: `17579621091`; SHA-256 digest: `525d1e16ce26fe7e4672c6875c58b1cad352b866a215fdeb03e494c08c3b1e97`.

At (N_r=240), (N_\theta=512), and maximum harmonic order 192, the field differences fall further:

| Scenario | Inner gap |B| RMS relative error | Outer gap |B| RMS relative error | Inner gap Btheta | Outer gap Btheta |
|---|---:|---:|---:|---:|---:|
| Piecewise global-fixed | 0.658% | 1.943% | 1.427% | 3.526% |
| Local-radial | 0.835% | 1.862% | 1.545% | 3.551% |

Both sector-source and Fourier-source PCG solves converged, with relative residuals from approximately (9.62\times10^{-8}\) to (9.98\times10^{-8}\). The magnetization-vector RMS truncation error remains about 6.71% (global-fixed) and 6.75% (local-radial) at order 192. The smaller field discrepancy is consistent with spatial smoothing by the elliptic field operator; it does not make the magnetization vectors themselves equivalent at this finite order.

A separate CI run #52 (commit `b529f0fac824670ca89962ade6fb4cc1f9b4962c`) failed one unrelated HTTP integration test, `test_inverse_design_http_route_returns_bounded_simulation_result`, because its local server request timed out after 3 seconds. The FEM benchmark gate passed in that run. The same 617-test suite passed in runs #53, #54 and #56. Run #55 showed the same unrelated 3-second HTTP timeout. These failures are retained as transient local-platform integration-test failures, not hidden or reclassified as CMG test failures.

## 9. Discrepancies and unresolved questions

1. **Source pattern:** the 2024 Table 3 does not identify the exact PM pattern. The global-fixed and local-radial scenarios must remain separate until the source case is confirmed. — UNRESOLVED.
2. **Absolute phase:** the 2024 parameter table does not completely establish the absolute PM/tooth angular origin. — UNRESOLVED.
3. **Global-fixed versus local-polar:** these are analytically different magnetization distributions, not two numerical methods for one distribution. — ANALYTICALLY-DERIVED.
4. **Fourier truncation:** finite-order Fourier series smooths the discontinuous PM/gap boundaries and can introduce Gibbs oscillations. Its quantitative impact is reported in the CI artifact. — NUMERICALLY-VERIFIED.
5. **Field solver independence:** both representations use the same polar PCG solver. No independent analytical SVM or FEM field solver is included in this comparison. — UNRESOLVED.
6. **3D and experiment:** this phase is 2D magnetostatic. It does not validate axial end effects, dynamic eddy currents, nonlinear saturation, physical tolerances, or an experimental machine. — UNRESOLVED.

## 10. Evidence classification

| Conclusion | Classification |
|---|---|
| Table 3 radii, pole counts, widths, material values | SOURCE-CONFIRMED |
| 2024 source does not specify active axial length in Table 3 | SOURCE-CONFIRMED |
| Two magnetization frames are mathematically different | ANALYTICALLY-DERIVED |
| Analytic Fourier coefficients against independent dense quadrature | INDEPENDENTLY-CROSS-CHECKED (CI run #48) |
| Fourier truncation and sector/Fourier field comparisons with shared PCG solver | NUMERICALLY-VERIFIED (CI run #50); not independent field-solver validation |
| Agreement against an independent analytical SVM or FEM field solver | UNRESOLVED |
| Physical experimental validation | UNRESOLVED |
| Exact magnetization pattern and absolute phase of the 2024 case | UNRESOLVED |

No conclusion in this phase is EXPERIMENTALLY-VALIDATED. The dense-quadrature check independently verifies the Fourier coefficient formulas, but the two field runs still share one PDE solver.

## 11. Independent 2D FEM cross-solver implementation

A separate Gmsh/GetDP 2D FEM path is now implemented in `cmg_fem_case.py` and `run_cmg_2d_fem_cross_validation.py`. It builds a conformal shared-curve polar mesh, labels each of the 14 PMs and seven modulator teeth separately, aggregates PM/tooth slot regions into explicit physical groups, applies the two distinct magnetization scenarios, and samples both air gaps at the same 48 Cartesian points used by the polar-solver comparison. The FEM model uses the same finite outer boundary at 100 mm and the same linear isotropic material assumptions as the polar solver.

A region-ID mismatch between Gmsh physical groups and GetDP region declarations was found and corrected: slot groups are single physical tags (220, 320, 420), not fictitious per-sector tag ranges. The research-branch regression test now asserts this mapping.

**Execution status at this report revision:** unit and representation CI completed successfully on commit `76d26258a6be3088dd1760b13abd6f25d34525ab` (workflow run #83, 624 tests passed, 2 skipped; Fourier cross-validation artifact uploaded). The independent FEM workflow run #16 (`51137330412`) was still executing its Gmsh/GetDP comparison when this report revision was prepared. No FEM agreement numbers are claimed until that run and its artifact are inspected.

## 12. Next research task — outer-boundary sensitivity and field-to-torque validation

The FEM implementation is now present; its numerical execution and artifact review are the active gate. Once the two declared magnetization scenarios pass the independent FVM/FEM field comparison, continue in this order:

1. **Outer-boundary sensitivity:** repeat both solvers at outer radii 100, 150 and 200 mm, keeping identical sample coordinates in both air gaps. Report changes in \(B_r\), \(B_\theta\), \(B_x\), \(B_y\), \(|B|\), solver residuals and mesh convergence separately. The finite \(A_z=0\) boundary at 100 mm is a matched numerical condition, not proof that the open-domain approximation is adequate.
2. **Field-to-torque validation:** implement Maxwell-stress torque and force post-processing from both independent field solutions on the same air-gap contours. Check contour-radius invariance, action/reaction, and torque signs. Keep the 2D result per unit axial length; do not silently assign it a finite stack length.
3. **Published reference comparison:** Javanmardi–Rahideh (2024) report 2D/infinite-axial-length FEM torque values of 56 and 140 N·m per metre for inner and outer rotors (ratio 0.4), and 3D FEM values for finite axial lengths 0.05, 0.10, 0.15 and 0.20 m. These are reference targets, not acceptance values until the source magnetization pattern, relative phase, torque sign convention and contour definitions are reconciled. Compare both explicitly declared magnetization scenarios without tuning either to force a match.
4. **Phase-coupled operating map:** calculate torque over independent inner-rotor, outer-rotor and modulator phase coordinates; then evaluate the torque-position periodicity and ripple under the prescribed gear kinematics. Ideal speed relationships remain a separate kinematic check, not evidence of electromagnetic coupling or torque capacity.
5. **Source interpretation:** retain the exact 2024 magnetization pattern and absolute phase as UNRESOLVED unless primary-source evidence establishes them. A good numerical match to one assumed scenario does not convert that assumption into a source fact.

The 2024 article's Table 3 supplies the geometry/material inputs, while its Table 6 explicitly distinguishes finite-length 3D results from the 2D infinite-length result. The article also identifies saturation, eddy-current reaction and axial end effects as limitations of its analytical treatment. This MITHalbach phase currently addresses only linear, isotropic, static 2D magnetostatics; it does not claim those effects are validated.


## References

1. Javanmardi, M.H. and Rahideh, A. (2024), DOI: 10.1049/elp2.12438.
2. Rahideh, A., Vahaj, A.A., Mardaneh, M. and Lubin, T. (2017), DOI: 10.1049/iet-est.2016.0070.
