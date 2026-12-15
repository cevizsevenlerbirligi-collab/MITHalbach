# 2D polar vector-potential solver: implementation contract

**Module:** \`src/mithalbach/polar_field_2d.py\`  
**Tests:** \`tests/test_polar_field_2d.py\`  
**Status:** Implemented; mathematical verification and CI tests only. Not independently validated against a magnetic-gear FEM benchmark.

## Governing model

For a 2D cross-section with axial vector potential \(A_z(r,\theta)\):

\[
B_r=\frac{1}{r}\frac{\partial A_z}{\partial\theta},
\qquad
B_\theta=-\frac{\partial A_z}{\partial r}.
\]

The linear recoil constitutive model is:

\[
\mathbf B=\mu_0\mu_r\mathbf H+\mathbf B_{\rm rem},
\qquad \nabla\times\mathbf H=0.
\]

The conservative polar PDE implemented is:

\[
\frac{\partial}{\partial r}
\left(\frac{r}{\mu_r}\frac{\partial A_z}{\partial r}\right)
+
\frac{\partial}{\partial\theta}
\left(\frac{1}{\mu_r r}\frac{\partial A_z}{\partial\theta}\right)
=
\frac{\partial}{\partial r}
\left(-\frac{r B_{{\rm rem},\theta}}{\mu_r}\right)
+
\frac{\partial}{\partial\theta}
\left(\frac{B_{{\rm rem},r}}{\mu_r}\right).
\]

This follows from the 2D magnetostatic vector-potential formulation and the linear constitutive law. It is consistent with the source-term structure in Javanmardi & Rahideh (2024), while this implementation uses a conservative finite-volume discretization rather than their composite-domain Sturm–Liouville spectral method.

## Numerical method

- Cell-centred polar grid on the full disk.
- Periodic angular boundary.
- Regularity at the origin.
- \(A_z=0\) at the outer radius; the outermost radial cell must be remanence-free.
- Harmonic face averaging of reluctivity \(\nu=1/\mu_r\) across equal-width cells. At a material jump, \(\nu_f=2/(\mu_{r,L}+\mu_{r,R})\), preserving the correct series reluctance in the face-normal direction.
- Jacobi-preconditioned conjugate gradients for the symmetric positive-definite finite-volume system.
- Explicit relative-residual convergence gate.
- Independent per-sector magnetization angle. For a global Cartesian direction \(\alpha_j\), the local components are \(B_{{\rm rem},r}=B_r\cos(\alpha_j-\theta)\) and \(B_{{\rm rem},\theta}=B_r\sin(\alpha_j-\theta)\).

## Torque post-processing

For an air-gap contour in air with zero remanence:

\[
T_z=\frac{Lr^2}{\mu_0}\int_0^{2\pi}B_rB_\theta\,d\theta.
\]

The API rejects a contour whose adjacent cells are not air or contain remanence. This is a Maxwell-stress contour calculation, not a complete torque-versus-rotor-position or pull-out-torque model.

The same air-gap field can provide the net radial force resultant:

\[
F_x=\frac{Lr}{\mu_0}\int_0^{2\pi}
\left[\frac{1}{2}\cos\theta(B_r^2-B_\theta^2)-\sin\theta B_rB_\theta\right]d\theta
\]

\[
F_y=\frac{Lr}{\mu_0}\int_0^{2\pi}
\left[\frac{1}{2}\sin\theta(B_r^2-B_\theta^2)+\cos\theta B_rB_\theta\right]d\theta.
\]

The implementation is `maxwell_stress_force`. A rotational-covariance test checks that the integrated force vector rotates with the source pattern. This is a 2D radial resultant; axial force, bearing reactions, structural stress and rotor deformation remain outside the model.

## Tests

1. Exact manufactured solution for a uniformly azimuthally magnetized annulus.
2. Zero-remanence zero-field case.
3. Individual-magnet angle rotation covariance.
4. Sector overlap and outer-boundary checks.
5. Maxwell-stress contour material checks.
6. Harmonic reluctivity face averaging across high-contrast material interfaces.
7. Invalid material/tolerance inputs.

The annular test is a mathematical manufactured solution, not a physical magnetic-gear benchmark. CI success proves software/test execution only.

## Explicit limitations and next gates

- 2D only; axial end effects and leakage are omitted.
- Linear, isotropic \(\mu_r\); nonlinear steel B-H and local saturation are omitted.
- Magnetostatic; eddy currents, hysteresis, rotor motion and thermal feedback are omitted.
- Outer-boundary sensitivity has not yet been quantified.
- No independent FEM comparison has yet been run.
- No full coaxial-gear geometry has yet been instantiated.
- No rotor-angle sweep, torque ripple, pull-out behavior or optimization result is claimed.

Next: create a documented coaxial-gear cross-section; perform outer-radius and mesh convergence studies; compare the same geometry/materials/rotor positions against GetDP or another independent FEM implementation; then compare Maxwell-stress torque against virtual work/co-energy.
