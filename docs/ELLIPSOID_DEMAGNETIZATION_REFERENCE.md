# Ellipsoid demagnetization reference model

The module `mithalbach.demagnetization` implements the SI principal demagnetizing factors of a homogeneous ellipsoid and a closed-form uniform linear-recoil operating point.

## Exact geometry class

For ellipsoid semiaxes (a,b,c), the principal factors are:

[
N_i=\frac{abc}{2}\int_0^\infty
\frac{ds}{(s+a_i^2)\sqrt{(s+a^2)(s+b^2)(s+c^2)}}.
]

They are dimensionless and satisfy (N_a+N_b+N_c=1) in SI. The integral is evaluated with an adaptive Gauss-Legendre rule after a rationalized map of the infinite interval. The implementation rejects axis ratios above 100 rather than silently accepting an unverified quadrature regime.

## Self-consistent linear recoil solution

For magnetization along one ellipsoid principal axis:

[
H_{int}=H_{ext}-NM,
\qquad
M=\frac{B_r}{\mu_0}+(\mu_{rec}-1)H_{int}.
]

Therefore:

[
M=\frac{B_r/\mu_0+(\mu_{rec}-1)H_{ext}}
{1+(\mu_{rec}-1)N}.
]

The implementation checks the equivalent induction identities:

[
B=\mu_0(H_{int}+M)=B_r+\mu_0\mu_{rec}H_{int}.
]

An optional reverse-field-to-(H_{cJ,min}) ratio is only a screening indicator. It is not an irreversible-demagnetization prediction.

## Verification

Tests cover the sphere (N_i=1/3), factor sum, axis permutation, scale invariance, thin/long limiting shapes, invalid inputs, closed-form self-consistency, external reverse field and temperature validity.

## Critical limitation

The ellipsoid is the unique finite second-degree body with a spatially uniform demagnetizing field under uniform magnetization. A cuboid is not an ellipsoid; its internal demagnetizing field is spatially nonuniform. This module is a reference/verification case and must not be used as an exact cuboid correction or as a substitute for a spatially resolved prism model.

## Primary source

J. A. Osborn, “Demagnetizing Factors of the General Ellipsoid,” *Physical Review* 67, 351–357 (1945), DOI: 10.1103/PhysRev.67.351.
