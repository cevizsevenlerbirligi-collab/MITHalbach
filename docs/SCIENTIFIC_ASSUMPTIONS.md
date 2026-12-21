# Scientific assumptions and conventions

This file is a compact index of conventions verified in the current source and technical documents. It does not replace the detailed method documentation linked below.

## Units and frames

- Position and full prism dimensions are in metres; magnetic flux density is in tesla; magnetization is in amperes per metre.
- A magnet's `rotation_global_from_local` matrix is a proper orthonormal rotation whose columns map its local axes into global coordinates.
- For magnet center `t` and rotation `R`, point and vector conversion to the local frame is `p_local = R^T (p_global - t)` and `B_local = R^T B_global`. The row-vector implementation in the prism solver is algebraically equivalent.
- Ring geometry lies in the global XY plane with its axis along global Z. Local x is radial, local y tangential, and local z axial. Magnetization angle is measured from radial toward tangential.

See [Halbach geometry](HALBACH_GEOMETRY.md), [multi-magnet engine](MULTI_MAGNET_ENGINE.md), and `src/mithalbach/prism_analytic.py`.

## Physical and numerical model

- Rectangular-prism field models prescribe uniform magnetization. The analytic prism implementation supports exterior points only and rejects unsupported interior, face, edge and vertex evaluations. This is not an inside-magnet constitutive `B = mu0(H + M)` implementation.
- Multi-magnet field contributions are model-derived vector components for fixed source magnetizations. Superposition does not model mutual demagnetization, recoil-line changes, nonlinear material response, thermal effects, movement, or contact forces.
- Cylindrical region quadrature uses the volume element `r dr dphi dz`; region volumes are explicit.
- The Halbach integrated focus ratio remains `eta = (mean |B|_target * V_target) / (mean |B|_leakage * V_leakage)`. It depends on both declared region volumes.
- FEM evidence in the repository is limited to the documented idealized axis-aligned cuboid case and does not establish real-magnet accuracy.
- Joint held-out evaluation combines the frozen three-component global parameter vector with global validation/test coordinates. Its parameter covariance must match the fitted artifact; when CSV position sigmas exist, each point's covariance diagonal must match those sigmas squared. Cross-source terms are only as trustworthy as their documented source records. This propagation does not alter calibration fitting.
- Optional calibration GLS assumes the selected field model is linear in its three fitted parameters with geometry fixed, and that the supplied full B-field covariance is known, valid and positive definite. The covariance is stacked in calibration-row order and Bx/By/Bz component order; uncertain observation positions and geometry are not incorporated into the fit. Without this optional file, fitting retains the existing diagonal component-error assumption.
- Optional latent-position EIV calibration models each true probe XYZ as a nuisance state and minimizes the Mahalanobis residual using a caller-supplied positive-definite covariance ordered per row as XYZ then Bx/By/Bz. This retains encoded measurement correlations. Configured dimensions/orientation, magnet center, sensor-to-magnet registration and sensor axes are fixed because no traceable covariance/prior is currently available; no independence or exact-physical-knowledge claim is implied. Its parameter covariance is a local linearized conditional estimate.
- Neither path includes sensor-axis calibration, magnet dimensions/orientation uncertainty or model discrepancy; correlated calibration GLS does not propagate measurement covariance into held-out prediction uncertainty as measurement noise.

See [metrics](METRICS.md), [Halbach geometry](HALBACH_GEOMETRY.md), and [FEM backend plan](FEM_BACKEND_PLAN.md).

## Evidence boundary

Simulation, numerical cross-checks, FEM execution, calibration, independent validation, transfer evaluation, and experimental measurements are distinct evidence classes. No physical A/B validation is currently claimed. See [validation matrix](VALIDATION_MATRIX.md) and [project state](PROJECT_STATE.md).
