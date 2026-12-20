# CMG static load-angle screening sweep

## Why this is separate from the convergence study

A single static phase snapshot cannot establish a gear's torque-angle characteristic, pull-out region, mean torque or torque ripple. The generalized load angle for the 4-pole / 10-pole / 7-tooth topology with a stationary modulator is

\[
\delta=2\theta_i+5\theta_o-7\theta_m.
\]

The synchronous speed relation is \(2\omega_i+5\omega_o-7\omega_m=0\). With a stationary modulator, \(\omega_i/\omega_o=-2.5\), and \(\delta\) remains constant during synchronous operation. A load-angle sweep therefore varies the static phase relation between the rotors; it is not a time-domain trajectory.

## Sampling design

The screening runner uses:
- \(R_{max}=100\,\mathrm{mm}\), 400 radial cells, 1400 angular cells;
- 0.25 mm radial spacing;
- 14 equally spaced generalized load-angle samples over \(2\pi\);
- inner PM phase-cell indices 22, 72, 122, ..., 672;
- outer rotor and modulator phases held at zero.

Each step shifts the inner rotor by 50 angular cells. Since the generalized load angle contains \(2\theta_i\), the load-angle increment is

\[
\Delta\delta=2\left(50\frac{2\pi}{1400}\right)=\frac{2\pi}{14}.
\]

Independent arithmetic preflight confirmed that all 42 finite PM/tooth sector boundaries remain exactly aligned with angular cell faces for all 14 phase samples. The permeability map is expected to remain unchanged because the PM recoil permeability equals air (μ_r=1); the script checks this before reusing one prepared linear operator.

For each phase, the runner solves the magnetostatic field, checks PCG convergence and air-only stress stencils, and records the three contour values in both air gaps. Nested contours are converted to rotor torques using:
\[
T_i=\tau_i,\qquad T_o=-\tau_o,\qquad T_m=\tau_o-\tau_i.
\]

The existing periodic torque-metrics implementation then calculates piecewise-linear mean torque, peak-to-peak ripple, RMS ripple, normalized ripple and maximum angular gap for each torque channel.

## Resolution warning

Fourteen samples imply a maximum generalized-load-angle gap of 25.714 degrees. This is a screening sweep, not a certified ripple spectrum. It may under-resolve higher spatial harmonics or narrow extrema. If the curve contains strong higher harmonics, refine to 28 or 56 phase samples before reporting final ripple or pull-out limits.

## Scope

- Static 2-D linear isotropic magnetostatic solves; no transient rotor motion.
- Radial-alternating PM magnetization remains an unconfirmed scenario.
- Inner phase sweep is diagnostic; source load-angle origin and exact PM magnetization pattern remain unresolved.
- Axial length normalized to 1 m; no nonlinear B-H, recoil coupling, 3-D end effects, eddy currents, mechanical losses or experimental validation.
- No efficiency or real-machine performance claim follows from the screening curve.

## Execution

```powershell
python scripts/run_cmg_load_angle_sweep.py
```

Expected artifact: `artifacts/cmg_load_angle_sweep.json`.
