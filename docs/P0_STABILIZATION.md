# P0 Scientific and System Stabilization

## η and Hrel

For each target/leakage point \(p\), \(B(p)\) is the sum of the configured prism
fields in tesla. The point magnitudes are \(|B(p)|\).

For normalized quadrature weights \(w_i\):

\[
\overline{|B|}_t=\sum_i w_{t,i}|B(p_{t,i})|
\]

\[
\overline{|B|}_l=\sum_i w_{l,i}|B(p_{l,i})|
\]

The integrated focus ratio is:

\[
\eta=\frac{\overline{|B|}_t V_t}
          {\overline{|B|}_l V_l}
\]

It is dimensionless. Target and leakage volumes come from the exact cylindrical
region volume formula \(\pi(r_{\max}^2-r_{\min}^2)(z_{\max}-z_{\min})\).
Within each region, weights are normalized before use. The quadrature points and
weights come from Gauss-Legendre radial/axial rules and uniform azimuth rules.
Thus a simple target/leakage mean ratio differs from eta because eta additionally
multiplies by the two region volumes.

Relative magnitude inhomogeneity is:

\[
H_{\mathrm{rel}}
=\frac{\sqrt{\sum_i w_{t,i}(|B_i|-\overline{|B|}_t)^2}}
       {\overline{|B|}_t}
\]

It is dimensionless. It is not the coefficient of variation of a vector or of
the direction. If the target mean is not positive, homogeneity is undefined and
the region metric fails validation. If the leakage mean is not positive, eta is
reported as `null` instead of dividing by zero.

The live default values are aggregate simulation metrics, not measured fields:

- target mean \(=0.0254846551\) T
- leakage mean \(=0.0036519379\) T
- `V_t=1.0053096491487338e-5 m^3`
- `V_l=7.0371675440411387e-5 m^3`
- eta \(=(0.0254846551 V_t)/(0.0036519379 V_l)=0.9969131674\)
- Hrel \(=0.030873219\)

The simple mean ratio is 6.979, while eta is near 1 because the leakage volume
is approximately 7 times the target volume.

## Gradient method

The gradient is \(G_{ij}=\partial B_i/\partial x_j\), estimated with a central
finite difference:

\[
G_{ij}\approx\frac{B_i(x+h e_j)-B_i(x-h e_j)}{2h}.
\]

The implementation reports Frobenius norm and selected components in T/m.
For this P0 work, the independent reference is the analytic dipole gradient.
A convergence ladder of 1e-3, 3e-4, 1e-4 and 3e-5 m is used for numerical
characterization. Final acceptance is relative to the known dipole expression
and requires the 3e-5 m result to converge below 1e-8 T/m vector error for the
documented reference point. These limits are numerical test gates, not
experimental accuracy claims.

## Resolution and API rules

The public API, UI and grid engine require:

- `n_r >= 2`
- `n_phi >= 4`
- `n_z >= 2`

Grid requests use 400-series validation responses and never create a job for
invalid resolution.

## Spatial field API

`POST /api/field/samples` accepts bounded x/y/z ranges and 2–32 samples per axis.
The complete grid is limited to 4096 points. It returns:

- x/y/z in metres
- Bx/By/Bz in tesla
- \(|B|\) in tesla
- solver, geometry ID/hash, region hash and evidence status

The implementation calculates these samples through the existing
`mithalbach.multimagnet.field` analytic prism superposition.

## Final verification evidence

The same-origin rejection test was run 10 consecutive times after explicitly
closing both `HTTPError` response bodies. All 10 runs returned the expected 403
for missing and cross-origin `Origin` headers. The security checks were not
changed. This removes the test's unclosed-response resource leak; the earlier
Windows `WinError 10053` was not reproduced, so its exact OS-level trigger is
not proven.

The API was compared against `mithalbach.multimagnet.field(...,
solver="analytic")` at the same 18 points on the grid
`x,y=[-0.02,0.02] m` (`3` each) and `z=[-0.001,0.001] m` (`2`). Maximum
absolute differences were exactly `0 T` for Bx, By, Bz, and |B|; each
component's maximum difference relative to its direct-engine peak was `0`.

The central-difference Jacobian was compared with the analytic point-dipole
Jacobian at the independent reference point documented by the regression test.
The Frobenius errors are:

| h (m) | Absolute error (T/m) | Relative error |
|---:|---:|---:|
| 1e-3 | 1.910971503518e-9 | 6.671634932047e-4 |
| 3e-4 | 1.720147679350e-10 | 6.005425682539e-5 |
| 1e-4 | 1.911301899676e-11 | 6.672788419968e-6 |
| 3e-5 | 1.720174505421e-12 | 6.005519338441e-7 |
| 1e-5 | 1.911319617707e-13 | 6.672850277634e-8 |
| 3e-6 | 1.719864525500e-14 | 6.004437128232e-9 |
| 1e-6 | 1.907506294702e-15 | 6.659537102150e-10 |
| 3e-7 | 1.698079891088e-16 | 5.928382028688e-11 |
| 1e-7 | 2.451945792698e-16 | 8.560298869939e-11 |

The requested range remains in the second-order truncation-convergence regime.
At smaller steps, the error bottoms near `3e-7 m` and rises at `1e-7 m`,
consistent with floating-point cancellation becoming material. The documented
`1e-8 T/m` acceptance threshold at `3e-5 m` is met by a factor of about 5,800;
this is a numerical comparison, not experimental accuracy.

The live default was replayed from the canonical config and region files with
the platform's actual `order=8` and `(n_r,n_phi,n_z)=(2,8,2)` for both regions.
It reproduced the recorded target/leakage means, integrated values, eta, and
Hrel exactly at the reported precision. Each region uses 32 quadrature points.
The target weighted standard deviation is `7.86793337514231e-4 T`
(`Hrel * target_mean`); the independent scalar-formula regression test verifies
the weighted population-variance computation.

The final target runner completed 297 tests in 52.977 s. It used
`[local path]` and imported
`mithalbach` from this worktree's `src` directory. The ambient `sys.path` also
contained another checkout's `src` later in the search path; discovery loaded
33 `mithalbach` modules, all from the target worktree, and none from that other
checkout. Test categories are detailed in the final handoff.
