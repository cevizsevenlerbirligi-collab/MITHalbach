# Three-formulation prism solver cross-check

## Purpose

The virtual laboratory can compare three implementations of the exterior field of a uniformly magnetized rectangular prism:

1. Closed-form geometry-tensor solution, used as the numerical reference.
2. Six-face magnetic surface-charge Gauss-Legendre quadrature.
3. Three-dimensional volume integration of the dipole kernel using tensor-product Gauss-Legendre quadrature.

The latter two are distinct numerical formulations. All three assume uniform magnetization in the prism. Agreement cannot prove that a real magnet is uniformly magnetized.

## Python API

~~~python
import numpy as np
from mithalbach.solver_crosscheck import crosscheck_prism_solvers

center = np.zeros(3)
dimensions = np.array([0.010, 0.010, 0.010])
magnetization = np.array([0.0, 0.0, 1.0e6])
points = np.array([
    [0.0, 0.0, 0.020],
    [0.015, 0.010, 0.025],
])

report = crosscheck_prism_solvers(
    points, center, dimensions, magnetization,
    surface_orders=(8, 12, 16, 24),
    volume_orders=(8, 12, 16, 20),
    relative_tolerance=1e-5,
)
print(report["surface_final_order_gate"])
print(report["volume_final_order_gate"])
~~~

## Error definitions

At point (i), let the closed-form reference be (mathbf B_i) and the numerical result be (hat{mathbf B}_i). The vector error is

[
e_i = |hat{mathbf B}_i-mathbf B_i|_2.
]

The pointwise relative vector error is

[
e_{i,mathrm{rel}} = rac{e_i}{|mathbf B_i|_2}.
]

The final-order gate uses the maximum pointwise relative vector error. This is deliberately stricter than a global RMSE gate because it prevents a few difficult locations from being hidden by many easy points.

If the reference field is extremely close to zero, relative error becomes ill-conditioned. In that regime inspect absolute error in tesla and set a physically meaningful absolute tolerance; do not interpret a large relative ratio alone as a large field error.

## Test design

Use points spanning:
- generic exterior positions;
- multiple distances from faces;
- high-aspect-ratio prisms;
- rotated prisms and non-axis-aligned magnetization;
- near-symmetry points where one or more field components approach zero;
- scale-transformed geometries.

Increase quadrature orders until the numerical methods are stable against the analytic reference at all points relevant to the intended geometry. A single order/tolerance pair is not universally valid.

## Evidence boundary

A passed gate means only that a selected numerical integration implementation agrees with the closed-form implementation to the declared tolerance for the supplied geometry and points. It does not establish:
- the real magnet's magnetization distribution;
- material properties, temperature dependence or demagnetization;
- sensor calibration, alignment or positioning accuracy;
- agreement with an independent FEM package;
- agreement with real measured field data.

Preserve the input geometry, sample coordinates, orders, tolerance and complete report with each study.


## Executed independent volume-integral study

The separate executable study `scripts/run_independent_volume_verification.py` compares the 3D volume integral of the dipole kernel with the closed-form prism solution. It is run by [independent-volume-integral-verification](../.github/workflows/independent-volume-verification.yml).

Run [#46164618944](https://github.com/[original repository owner]/MITHalbach/actions/runs/46164618944), commit `fdcb19463dad9c924ffa10bbd1ad44f78ecc7d68`, passed on four geometry families (generic, high-aspect-ratio, rotated and geometrically scaled micro-cuboid) at Gauss-Legendre orders 12, 20, 32 and 48. The worst final relative vector error was 4.98e-13 and the worst order-32-to-48 relative change was 1.37e-14. The machine-readable evidence artifact is retained by the workflow.

This is numerical-method agreement under the shared uniform-magnetization assumption. It is not a physical validation of a real magnet.
