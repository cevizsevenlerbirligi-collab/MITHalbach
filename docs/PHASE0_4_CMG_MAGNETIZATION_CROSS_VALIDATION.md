# Phase 0.4 — CMG magnetization reconstruction and independent model cross-validation

**Status: IN PROGRESS**  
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

### 8.1 First completed numerical study (CI run #46)

- Workflow run: `51131832084`
- Tested commit: `bb3f136f6f1eb7792444aeb943a6907787a93f42`
- Unit tests: **616 passed, 2 skipped** in 64.167 s.
- Dashboard JavaScript syntax check: passed.
- Cross-validation script: passed.
- Uploaded artifact ID: `17578341604`; SHA-256 digest: `f010dda30ecd3548a2ab9d7ae9058b34b23eeeab8af34ebdf17ce4952b5a3bf7`.

Fourier magnetization-vector relative RMS errors:

| Scenario | Angular cells | Max harmonic | Relative RMS vector error |
|---|---:|---:|---:|
| Piecewise global-fixed | 128 | 16 | 19.33% |
| Piecewise global-fixed | 128 | 32 | 16.58% |
| Piecewise global-fixed | 256 | 32 | 17.37% |
| Piecewise global-fixed | 256 | 64 | 11.79% |
| Local-radial | 128 | 16 | 19.81% |
| Local-radial | 128 | 32 | 16.67% |
| Local-radial | 256 | 32 | 17.49% |
| Local-radial | 256 | 64 | 11.74% |

At fixed angular resolution, increasing the truncation order reduces the vector RMS error. Increasing angular cell count at fixed order did not monotonically reduce this sampled error; the grid alignment with sector edges changes the discrete norm. For the local-radial case, exact (M_\theta=0); the computed absolute (M_\theta) RMS is approximately (2.1\times10^{-12}\) to (4.8\times10^{-12}\) A/m, so its relative error is not meaningful.

Air-gap field relative RMS errors from paired runs (same finite-volume solver for both sources):

| Scenario | Grid (N_r\times N_\theta) | Harmonic order | Inner (|B|) | Outer (|B|) | Inner (B_\theta) | Outer (B_\theta) |
|---|---:|---:|---:|---:|---:|---:|
| Piecewise global-fixed | 200×128 | 32 | 3.85% | 5.50% | 6.58% | 10.17% |
| Piecewise global-fixed | 240×256 | 64 | 2.60% | 3.37% | 4.65% | 6.53% |
| Local-radial | 200×128 | 32 | 3.49% | 5.87% | 5.78% | 10.83% |
| Local-radial | 240×256 | 64 | 3.02% | 3.12% | 4.96% | 6.33% |

Both PCG solutions converged in all paired runs, with reported relative residuals approximately (9.5\times10^{-8}\) to (9.9\times10^{-8}\). The air-gap differences are the effect of finite Fourier truncation propagated through the same field solver. They do not constitute an independent solver benchmark.

**Interpretation:** at the tested truncation order 64, the Fourier approximation is not pointwise or RMS-equivalent to the sector remanence map; the vector RMS discrepancy remains about 11.7%. The field discrepancy is smaller but non-negligible (roughly 2.6–5.9% in (|B|) RMS, and up to about 10.8% in (B_\theta) RMS). No predeclared engineering acceptance tolerance exists for these errors, so this is a quantified result, not a pass/fail physical acceptance.

The run #46 grid pairs changed radial resolution, angular resolution, and harmonic order together. A follow-up factorial sweep has been added to isolate radial-only and angular-only effects and to extend the Fourier order to 128 and 192. Its results must supersede this first study for the final resolution-sensitivity conclusion.



## 9. Discrepancies and unresolved questions

1. **Source pattern:** the 2024 Table 3 does not identify the exact PM pattern. The global-fixed and local-radial scenarios must remain separate until the source case is confirmed. — UNRESOLVED.
2. **Absolute phase:** the 2024 parameter table does not completely establish the absolute PM/tooth angular origin. — UNRESOLVED.
3. **Global-fixed versus local-polar:** these are analytically different magnetization distributions, not two numerical methods for one distribution. — ANALYTICALLY-DERIVED.
4. **Fourier truncation:** finite-order Fourier series smooths the discontinuous PM/gap boundaries and can introduce Gibbs oscillations. Its quantitative impact is reported in the CI artifact. — NUMERICALLY-VERIFIED when artifact is available.
5. **Field solver independence:** both representations use the same polar PCG solver. No independent analytical SVM or FEM field solver is included in this comparison. — SOURCE-CONFIRMED / NOT CLAIMED.
6. **3D and experiment:** this phase is 2D magnetostatic. It does not validate axial end effects, dynamic eddy currents, nonlinear saturation, physical tolerances, or an experimental machine. — NOT VALIDATED.

## 10. Evidence classification

| Conclusion | Classification |
|---|---|
| Table 3 radii, pole counts, widths, material values | SOURCE-CONFIRMED |
| 2024 source does not specify active axial length in Table 3 | SOURCE-CONFIRMED |
| Two magnetization frames are mathematically different | ANALYTICALLY-DERIVED |
| Fourier coefficient and reconstruction implementation | NUMERICALLY-VERIFIED after CI |
| Sector/Fourier field comparison with shared PCG solver | NUMERICALLY-VERIFIED after CI; not independent solver validation |
| Agreement against independent analytical SVM/FEM | UNRESOLVED / not performed |
| Physical experimental validation | Not performed |
| Exact magnetization pattern and absolute phase of the 2024 case | UNRESOLVED |

No conclusion in this phase is EXPERIMENTALLY-VALIDATED.

## 11. Next research task

After the CI artifact is reviewed, the next independent check should be an external field solution for the *same explicitly declared magnetization pattern*:

- Prefer a reproducible 2D FEM benchmark with matching sector geometry, (\mu_r), (B_{rem}), phase, air boundary, and air-gap sample locations.
- Compare the polar solver against FEM for both the global-fixed and local-radial scenarios separately.
- Only after independent field agreement should the project use the field solution for Maxwell-stress torque/force and CMG phase/torque-position studies.
- Obtain primary-source clarification or reconstruct the 2024 case's magnetization from its complete figures/formulations before calling either scenario a paper reproduction.

The source-pattern ambiguity does not block the independent solver benchmark: both clearly labelled scenarios can be cross-checked without claiming either is the 2024 paper's exact configuration.

## References

1. Javanmardi, M.H. and Rahideh, A. (2024), DOI: 10.1049/elp2.12438.
2. Rahideh, A., Vahaj, A.A., Mardaneh, M. and Lubin, T. (2017), DOI: 10.1049/iet-est.2016.0070.
