# Radial Cauchy-Euler mode solutions

**Module:** src/mithalbach/radial_mode_solutions.py  
**Tests:** tests/test_radial_mode_solutions.py  
**Status:** Analytic radial basis functions implemented; full interface matching remains open.

The composite-domain method separates the radial equation for each angular eigenmode:

\[
R_n''(r)+\frac{1}{r}R_n'(r)-\frac{\lambda_n^2}{r^2}R_n(r)
=\frac{S_n}{r}.
\]

The homogeneous solutions are \(r^{\lambda_n}\) and \(r^{-\lambda_n}\) for positive eigenvalue. For the zero mode they become \(1\) and \(\ln r\). A reference radius is used to keep the basis dimensionless and numerically scaled.

For \(\lambda_n\ne1\), a particular solution is:

\[
R_{p,n}(r)=\frac{S_n r}{1-\lambda_n^2}.
\]

At the resonant mode \(\lambda_n=1\), the particular solution is:

\[
R_{p,n}(r)=\frac{S_n}{2}r\ln(r/r_{ref}).
\]

The implementation returns the basis functions, first derivatives and an analytic residual check. Tests verify the radial ODE for zero, resonant and non-resonant eigenvalues.

## Not yet implemented

- projection of each PM remanence source into the uniform/composite angular eigenbases;
- radial constants matched across shaft, yoke, PM, air-gap and modulator interfaces;
- the coupled block matrix from the composite-domain method;
- rotor-position sweeps, torque and force extraction from the spectral solution;
- comparison against the finite-volume solver and independent FEM.

This module is a mathematically verified building block only; it is not yet a magnetic-gear field solver.
