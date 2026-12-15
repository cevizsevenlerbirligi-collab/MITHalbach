# Periodic Sturm-Liouville angular eigenmodes

**Module:** src/mithalbach/sturm_liouville_modes.py  
**Tests:** tests/test_sturm_liouville_modes.py  
**Status:** Angular eigenbasis implementation; complete magnetic-gear spectral solver not yet implemented.

Javanmardi & Rahideh (2024) model the stationary modulator as a composite angular domain and solve:

\[
-\frac{d}{d\theta}\left(\mu_r^{-1}(\theta)\frac{d\Theta}{d\theta}\right)
=\lambda^2\mu_r^{-1}(\theta)\Theta
\]

with periodicity in Theta and weighted derivative flux. This yields a generalized spectral basis that represents tooth/slot interfaces more faithfully than a truncated ordinary Fourier basis. The source describes a nonlinear eigenvalue/eigenvector problem solved semi-analytically; its 300-eigenpair case study is then used to build the radial subdomain solution.

The MITHalbach implementation discretizes the periodic Sturm-Liouville operator conservatively on a cell-centred angular grid. It forms a symmetric generalized eigenproblem:

\[
K\Theta=\lambda^2 M\Theta,\qquad M=\operatorname{diag}(\mu_r^{-1})
\]

and transforms it to a standard symmetric eigenproblem for numpy.linalg.eigh. Eigenfunctions are normalized with the weight mu_r^-1.

## Verification

- Uniform permeability reproduces the discrete periodic Fourier eigenvalues exactly, including the expected sine/cosine degeneracy.
- Piecewise 7-tooth/slot permeability produces nonnegative eigenvalues and weighted-orthonormal eigenfunctions.
- Multiplying all permeabilities by the same constant leaves the eigenvalues unchanged.
- Invalid material and truncation inputs are rejected.

## Limitations

This is only the angular eigenbasis. It does not yet solve radial Cauchy-Euler equations, magnetization-source projections, radial subdomain interface matching, the coupled coefficient matrix, rotor-position sweeps or torque. The dense eigensolver has cubic cost in angular cell count; do not use very large angular grids on the local 8 GB laptop. The full spectral model must be compared against the conservative finite-volume solver before being accepted.
