# Periodic torque and ripple metrics

**Status:** IMPLEMENTED ON FEATURE BRANCH / REGRESSION TESTS ADDED / RUNTIME OPEN

## Definitions

For a sampled torque trace over one mechanical period P, the implementation wraps and sorts angles, then uses periodic piecewise-linear interpolation.

\[ \bar T=\frac{1}{P}\int_0^P T(\theta)\,d\theta,\qquad T_{pp}=T_{max}-T_{min}. \]

\[ T_{rms,ripple}=\sqrt{\frac{1}{P}\int_0^P(T(\theta)-\bar T)^2\,d\theta},\qquad r_{pp}=\frac{T_{pp}}{|\bar T|}. \]

The mean uses exact segment trapezoids for the piecewise-linear interpolant. The RMS integral uses the exact integral of the square of a linear segment. The normalized ripple is reported as null when the mean is numerically indistinguishable from zero, because the ratio is then undefined or ill-conditioned.

## Input and diagnostics

- Input angles may be unordered or outside the nominal period; they are wrapped and sorted.
- Duplicate wrapped positions are rejected, including a duplicated 0 and 2*pi endpoint.
- At least three finite real samples are required.
- The maximum angular gap and its fraction of the period are returned as a sampling-resolution diagnostic.
- No automatic claim of adequate angular resolution is made.

## Evidence boundary

This is a data-reduction utility only. It does not calculate torque, rotor trajectories, or gear dynamics. Its result is only as trustworthy as the supplied torque samples. It must be used after torque-versus-rotor-position has been generated and independently verified.