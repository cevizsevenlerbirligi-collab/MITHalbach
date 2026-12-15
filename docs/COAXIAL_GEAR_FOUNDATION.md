# Coaxial magnetic gear physics foundation

Status: first physics layer implemented; not a complete magnetic-gear field solver.

## 1. Topology and kinematics

For an ideal coaxial magnetic gear with inner rotor pole-pair count \(p_i\), outer rotor pole-pair count \(p_o\), and a stationary ferromagnetic modulator:

\[
N_s=p_i+p_o,
\qquad
p_i\omega_i+p_o\omega_o=0,
\qquad
\frac{\omega_i}{\omega_o}=-\frac{p_o}{p_i}.
\]

The negative sign denotes counter-rotation. The input/output ratio depends on which rotor is driven:
- inner input, outer output: \(\omega_o/\omega_i=-p_i/p_o\);
- outer input, inner output: \(\omega_i/\omega_o=-p_o/p_i\).

For a lumped gear efficiency \(\eta_g\), the operating-point power balance is:

\[
P_{in}=|T_{in}\omega_{in}|,
\quad
P_{out}=\eta_g P_{in},
\quad
|T_{out}|=\frac{P_{out}}{|\omega_{out}|}
=\frac{\eta_g |T_{in}|}{|\omega_{out}/\omega_{in}|}.
\]

This is a kinematic and energy-balance layer only. It does not predict torque capacity or efficiency.

## 2. Published harmonic torque interface

Tzouganakis et al. (2024) express the inner/outer rotor torque as odd spatial-harmonic series. The implementation evaluates:

\[
M_i=\sum_{k=1}^{K}\xi_{(2k-1)p_i,i}
\sin\left[(2k-1)(p_i\theta_i+p_o\theta_o)\right],
\]

\[
M_o=\sum_{k=1}^{K}\xi_{(2k-1)p_o,o}
\sin\left[(2k-1)(p_i\theta_i+p_o\theta_o)\right].
\]

The harmonic amplitudes \(\xi\) are inputs. The current code does not calculate them. They must come from an analytical field solver or an independently verified FEM solution.

The function returns torques in the source equation's convention; rotor reaction/load signs must be handled consistently when assembling the full dynamic equations.

## 3. Per-segment magnetization Fourier coefficients

For each 2D angular PM segment, the code accepts:
- angular interval \([\theta_a,\theta_b]\);
- magnetization magnitude \(M\) in A/m;
- orientation angle;
- a frame convention.

The radial and tangential magnetization components are expanded as:

\[
M_r(\theta)=\sum_n[a_n\cos(n\theta)+b_n\sin(n\theta)],
\]

\[
M_\theta(\theta)=\sum_n[d_n\cos(n\theta)+e_n\sin(n\theta)].
\]

The coefficients are calculated by exact integration over each segment. Two conventions are explicit:

1. `local_components_constant`: \(M_r\) and \(M_\theta\) are constant within each segment. This matches the piecewise local-component approximation used in analytical Halbach CMG models.
2. `global_vector_fixed`: each magnet has one fixed global magnetization vector, and its radial/tangential projections vary with angular position. This is the closer 2D projection of the existing 3D prism magnetization vector.

`ring_magnets_to_segments()` maps the current 3D ring-prism records into 2D angular segments using the centre-radius tangent-plane approximation:

\[
\Delta\theta/2=\tan^{-1}\left(\frac{w_t}{2R_c}\right).
\]

This projection is not an exact representation of the radial corners or axial end effects of a rectangular prism. It is a screening bridge only.

## 4. Implemented modules

- `src/mithalbach/coaxial_gear.py`
  - topology validation;
  - modulator pole-piece count;
  - signed synchronous speed ratio;
  - input/output rotor assignment;
  - lumped-efficiency operating point and power balance;
  - published odd-harmonic torque waveform evaluation.

- `src/mithalbach/magnetization_fourier.py`
  - piecewise segment magnetization;
  - local-component and fixed-global-vector frames;
  - exact Fourier coefficient integration;
  - rotor-phase rotation of segments with frame-dependent magnetization-vector updates;
  - conversion from existing ring-prism records to a 2D angular approximation.

## 5. Verification status

Tests cover:
- \(N_s=p_i+p_o\);
- signed speed ratios and counter-rotation;
- the 2026 4:2:6 prior-art ratio;
- input/output power and torque balance;
- synchronous phase-rate residual;
- evaluation of the 2024 published torque-harmonic form;
- exact segment Fourier coefficients in simple analytic cases;
- independent segment-angle perturbation;
- conversion and wrap-around handling for ring prisms;
- overlap and unsupported axial-magnetization rejection.

These tests validate equations and software behavior, not a physical gear's torque capacity.

## 6. Explicitly not implemented yet

- magnetic field solution with a ferromagnetic modulator;
- finite/nonlinear steel B-H response;
- PM-to-modulator mutual interaction and leakage;
- calculation of \(\xi\) torque harmonics from geometry and material data;
- Maxwell-stress surface integration;
- virtual-work/co-energy torque;
- torque ripple and pull-out torque from a solved field;
- unbalanced radial/axial force;
- iron and PM eddy-current losses;
- temperature-dependent irreversible demagnetization;
- 3D axial end effects and rotating 3D FEM;
- generator and converter load map.

The next development step is to derive and implement a source-backed analytical field evaluator that generates the torque harmonic coefficients from geometry and magnetization Fourier coefficients. Maxwell-stress and virtual-work torque must then be compared independently.

## References

- Tzouganakis et al. (2024), “Analytical model for coaxial magnetic gears with Halbach arrays,” *Computers*, 13(5), 88. DOI: https://doi.org/10.3390/computers13050088.
- Mafi et al. (2021), “Design of coaxial magnetic gear utilising a novel permanent magnet Halbach array structure.” DOI: https://doi.org/10.1049/elp2.12021.
- Zhang et al. (2026), “A Novel Self-Adaptive Marine Current Turbine with a Magnetically Driven Speed-Increasing Seal.” DOI: https://doi.org/10.3390/jmse14060585.
