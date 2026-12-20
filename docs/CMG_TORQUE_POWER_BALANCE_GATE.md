# CMG nested-contour torque and kinematic power balance

## Why the two stress-contour signs differ

For a circular Maxwell-stress contour in source-free air, the integral gives the net electromagnetic torque on everything enclosed by that contour.

- The inner air-gap contour encloses the inner rotor.
- The outer air-gap contour encloses the inner rotor plus the stationary modulator.
- The outer rotor lies outside the outer contour.

Let the signed contour integrals be \\(\tau_i\\) and \\(\tau_o\\). Then the rotor and modulator torques are

\\[
T_i=\tau_i,\qquad
T_m=\tau_o-\tau_i,\qquad
T_o=-\tau_o.
\\]

The minus sign on (T_o) is essential: the outer contour's integral is the torque on the enclosed assembly, while the outer rotor is on the exterior side of that contour.

The nested-contour action/reaction identity is

\\[
T_i+T_m+T_o=0.
\\]

This identity is algebraically guaranteed by the definitions above. It is a sign-convention and post-processing check, not an independent physical validation.

## Kinematic power check

For (p_i=2) inner pole pairs, (p_o=5) outer pole pairs, and a stationary modulator,

\\[
p_i\omega_i+p_o\omega_o=0,
\qquad
\frac{\omega_i}{\omega_o}=-\frac{p_o}{p_i}=-2.5.
\\]

With \\(\omega_o=1\,\mathrm{rad/s}\\) as a normalized speed and \\(\omega_i=-2.5\,\mathrm{rad/s}\\), the stationary modulator contributes zero mechanical power. The rotor power residual is

\\[
P_{\mathrm{res}}=T_i\omega_i+T_o\omega_o,
\\]

and the normalized residual is

\\[
\epsilon_P=
\frac{|P_{\mathrm{res}}|}
{\max(|T_i\omega_i|,|T_o\omega_o|)}.
\\]

For an ideal, lossless, synchronously operating gear, this should approach zero as the numerical torque ratio approaches (p_i/p_o=0.4). A nonzero residual is not an efficiency or loss estimate: it can include discretization error, field/phase assumptions, incomplete source reconstruction and model limitations.

## Baseline source-equivalent reproduction

Using the 400×1400 baseline of the independent source-equivalent 2-D calculation (1 m normalized axial length):

| Quantity | Value |
|---|---:|
| Inner enclosed contour torque \\(\tau_i\\) | −15.073519 Nm |
| Outer enclosed contour torque \\(\tau_o\\) | +37.564479 Nm |
| Inner rotor torque \\(T_i\\) | −15.073519 Nm |
| Outer rotor torque \\(T_o\\) | −37.564479 Nm |
| Stationary modulator reaction \\(T_m\\) | +52.637998 Nm |
| Inner rotor power at normalized speed | +37.683797 W |
| Outer rotor power at normalized speed | −37.564479 W |
| Net rotor power residual | +0.119318 W |
| Normalized power residual | 0.31663% |
| Absolute rotor torque ratio | 0.4012705 |
| Relative deviation from ideal 0.4 ratio | 0.31764% |

The power residual and torque-ratio deviation are nearly the same relative quantity because the speed ratio is fixed at −2.5. Their magnitude is comparable to the numerical sensitivity seen in the radial refinement; it is not evidence of real gear losses.

## Scope restrictions

- The phase state is a diagnostic snapshot: inner phase about 0.098736 rad, outer rotor and modulator phases zero. It is not confirmed against the source's operating/load-angle convention.
- Radial-alternating PM magnetization remains an unconfirmed scenario.
- The active axial length is normalized to 1 m because the source does not specify it. All absolute torque and power values scale with actual active length.
- The model is 2-D, linear and isotropic. It excludes nonlinear steel saturation, magnet recoil/demagnetization coupling, 3-D end effects, eddy currents, mechanical losses and transient dynamics.
- No real-machine efficiency, rated torque, or experimental performance claim is supported.

## Reproducible artifact

After running `scripts/run_cmg_axis_separated_convergence.py`, execute:

```powershell
python scripts/run_cmg_torque_power_balance.py
```

Expected artifact: `artifacts/cmg_torque_power_balance.json`.
