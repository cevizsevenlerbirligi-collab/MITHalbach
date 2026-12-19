# Variable-Angle Halbach Geometry and Metrics

## Geometry convention

A ring lies in the global XY plane with its axis along global +Z. For magnet index \(i\), define the local index azimuth in the ring reference frame:

\[
\phi_{i,0}=\frac{2\pi i}{N}.
\]

The global placement azimuth is:

\[
\phi_{pos,i}^{W}=\phi_{i,0}+\gamma_R,
\]

where \(\gamma_R\) is the rigid rotor mechanical phase about global +Z_W. It rotates the complete ring, including each magnet's global magnetization vector.

Each prism's local x-axis is radial, local y-axis tangential and local z-axis axial. The local magnetization angle \(\alpha_{mag,i}^{(R)}\) is measured from local +e_r toward local +e_phi:

\[
\mathbf M_i^W=M_i\left(
\cos\alpha_{mag,i}^{(R)}\,\hat{\mathbf e}_{r,i}^{W}
+\sin\alpha_{mag,i}^{(R)}\,\hat{\mathbf e}_{\phi,i}^{W}
\right).
\]

For the ideal dipole-order Halbach baseline:

\[
\alpha_{mag,i}^{(R)}=\phi_{i,0}+\delta_{pattern},
\]

where \(\delta_{pattern}\) is the magnetization-pattern phase. It changes local magnetization directions without moving magnet centers. The old overloaded phase_rad field is rejected; schema version 2 requires rotor_phase_rad and magnetization_pattern_phase_rad separately.

Custom magnetization_angles_rad are per-magnet local angles measured from +e_r toward +e_phi. The optimizer varies these local angles, not the rotor phase. The ideal pattern is only a starting geometry, not a guaranteed optimum for finite discrete magnets or a two-ring system.

## Multi-ring systems

`generate_system` combines independently specified rings and checks unique IDs and oriented-box overlap. The two-ring example is purely illustrative and contains no measured magnet properties.

## Cylindrical region quadrature

`cylindrical_grid` uses Gauss-Legendre quadrature in radius and axial position, and uniform azimuthal sampling. The volume element is (dV=r\,dr\,d\phi\,dz). Returned weights sum to the exact cylindrical/annular region volume.

`evaluate_regions` calculates field vectors in explicitly defined target and leakage regions, then calls the existing volume-weighted metrics:
- target and leakage mean field magnitude;
- integrated focus ratio (eta);
- target relative magnitude inhomogeneity (H_{rel});
- target mean direction deviation.

Target and leakage volumes are explicit inputs. The focus ratio is not a scale-free field-strength metric unless the two region volumes are held fixed.

## Limitations

- Prescribed uniform magnetization; no mutual demagnetization or nonlinear recoil-line response.
- No temperature dependence, manufacturing tolerance, fixture error or probe uncertainty in this geometry layer.
- No optimization is performed here.
- Metrics depend on declared target/leakage regions and quadrature resolution.
- The design preflight now checks conservative continuous radial/axial projection bounds between each oriented cuboid and the full cylindrical/annular target and leakage regions, in addition to sampled quadrature points. The interval test is designed to avoid false negatives but can reject some non-intersecting layouts; it is not an exact 3D intersection certificate.
- The ideal Halbach pattern is only a baseline; variable-angle finite-array optimization is a later stage.

## Field-gradient diagnostics

When an explicit finite-difference step is supplied, `evaluate_regions` also estimates the tensor (G_{ij}=\partial B_i/\partial x_j) at each target quadrature point. It reports the mean, 95th percentile and maximum Frobenius norm, plus axial (|\partial B_z/\partial z|) summaries.

The step must be small relative to the local field-variation scale but large enough to avoid floating-point cancellation. Every perturbed point must remain outside every magnet. Near boundaries, choose a smaller safe region or a justified step; the engine rejects unsupported interior/surface evaluations.

Gradient outputs are numerical diagnostics, not yet an independently calibrated physical observable.


## Explicit angle semantics (schema version 2)

The former `phase_rad` field was overloaded. In the ideal pattern it changed both magnet placement azimuth and local magnetization angle, so a nominal rigid rotor rotation could rotate the global magnetization direction by twice the requested phase. In the custom pattern it only rotated geometry and the local basis. Its meaning therefore depended on the pattern type and was rejected as ambiguous.

Schema version 2 requires two independent fields:
- `rotor_phase_rad` (γ_R): mechanical rotation of the complete ring in global frame W, positive counter-clockwise about +Z_W.
- `magnetization_pattern_phase_rad` (δ_pattern): offset of magnetization direction in each magnet's local radial/tangential frame. It changes magnetization vectors without moving centers.

The per-magnet optimization variable `magnetization_angles_rad` is the local angle from +e_r toward +e_phi. It is not the rotor phase or the pattern phase. Optimizer output now includes the explicit `optimized_magnetization_angles_from_radial_rad_by_ring` field.
