# Variable-Angle Halbach Geometry and Metrics

## Geometry convention

A ring lies in the global XY plane with its axis along global Z. Magnet centers are placed at azimuths

[
\phi_i = \frac{2\pi i}{N} + \phi_0.
]

Each prism's local x-axis is radial, local y-axis tangential and local z-axis axial. The magnetization angle (	heta_i) is measured from the radial direction toward the tangential direction:

[
\mathbf M_i = M_i(\cos\theta_i\,\hat{\mathbf e}_{r,i}
+\sin\theta_i\,\hat{\mathbf e}_{\phi,i}).
]

Custom (	heta_i) values support variable-angle designs. The ideal dipole-order Halbach-cylinder starting pattern uses (	heta_i=\phi_i) under this radial/tangential convention. It is a starting geometry, not a guaranteed optimum for finite discrete magnets or a two-ring system.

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
