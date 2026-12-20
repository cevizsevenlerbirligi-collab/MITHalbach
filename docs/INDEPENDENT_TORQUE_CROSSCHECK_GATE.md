# Independent Maxwell-stress torque cross-check

**Status:** METHOD IMPLEMENTED / WINDOWS RUNTIME OPEN / NUMERICAL AGREEMENT NOT YET REVIEWED

## Purpose

The primary post-processing path currently reconstructs:
- (B_r=(1/r)\,\partial A_z/\partial\theta) with a centred second-order periodic difference;
- (B_\theta=-\partial A_z/\partial r) with `numpy.gradient`;
- contour values with linear radial interpolation;
- the angular integral with a periodic rectangular sum.

The cross-check uses the same converged (A_z) field but a different post-processing path:
1. Fourier spectral differentiation in the periodic angular coordinate;
2. a centred fourth-order five-point radial derivative;
3. local five-node Lagrange polynomial evaluation at the contour radius;
4. a separately written Maxwell-stress integral.

The second path does not call the production torque helper.

## Physical expression

For a circular contour in homogeneous source-free air:

[
T_z(r)=\frac{L_zr^2}{\mu_0}\int_0^{2\pi}B_r(r,\theta)B_\theta(r,\theta)\,d\theta.
]

Both methods use the same discrete (A_z) solution. Therefore this is an independent **field reconstruction and torque post-processing** check, not an independent solution of the governing PDE.

## Reproducible runner

From the repository root:

```powershell
python scripts/run_independent_torque_crosscheck.py
```

The runner evaluates all three contours on all three mesh levels and writes:
`artifacts/independent_torque_crosscheck.json`.

It records:
- exact runner and solver SHA-256 hashes;
- PCG convergence, residual and iteration count;
- production and independent torque at every contour;
- absolute and scale-aware relative differences;
- method descriptions.

## Review criteria

Do not set a pass tolerance after seeing the results. Review:
1. whether both methods retain the same torque sign and physical scale;
2. whether the difference decreases under mesh refinement;
3. whether the maximum relative difference is small compared with the observed mesh error;
4. whether all nine contour comparisons are finite;
5. whether the spectral Nyquist treatment and five-point radial stencil are applicable at the selected contours;
6. whether the source hashes match the checked-out commit.

A small difference is evidence of post-processing consistency only. It does not establish PDE-solver correctness, 3D gear accuracy, nonlinear material behaviour, demagnetization, loss prediction, or experimental performance.

## Gate

Do not start rotor-phase maps or angle optimization until this output has been run on Windows and reviewed. If the cross-check disagrees materially, diagnose the derivative/interpolation path before changing the physical model.
