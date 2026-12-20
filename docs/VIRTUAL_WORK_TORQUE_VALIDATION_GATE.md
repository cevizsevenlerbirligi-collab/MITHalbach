# Virtual-work torque: derivation requirements and verification gate

**Status:** THEORY REVIEWED / IMPLEMENTATION BLOCKED PENDING A CONSISTENT HARD-MAGNET ENERGY FUNCTIONAL

## 1. Why the second torque method is not a one-line addition

For a conservative magnetostatic system, virtual work relates torque to the derivative of stored magnetic energy or co-energy with respect to mechanical position, with the appropriate electrical state held fixed. The choice between energy and co-energy and the held-fixed state are part of the formulation, not interchangeable bookkeeping.

A permanent-magnet machine contains at least three materially different energy regions: air, soft magnetic material and hard magnetic permanent magnets. The hard-magnet energy/co-energy term cannot be replaced by the soft-material linear expression everywhere. ANSYS Motor-CAD explicitly treats the hard-magnet term separately and warns that errors in the B-H curve are integrated into torque error:

- https://ansyshelp.ansys.com/public/Views/Secured/MotorCAD/v252/en/Motor-CAD_UG/MotorCAD/topics/torque_calculation_methods.html

A 2025 Journal of Magnetics paper derives a virtual-work formulation for systems containing permanent magnets and nonlinear cores, compares the resulting force against Maxwell stress, and studies the virtual-displacement size required for accuracy:

- https://doi.org/10.4283/JMAG.2025.30.1.84

## 2. Required formulation before coding

1. Freeze the constitutive convention for the permanent magnet. Distinguish recoil permeability, remanence, coercivity and the selected reversible/hysteretic branch.
2. Define energy and co-energy density separately for air, soft magnetic steel and hard permanent-magnet material.
3. State the independent mechanical coordinate and electrical/current/flux constraints.
4. Define the virtual displacement while preserving geometry, material identity and boundary conditions.
5. Integrate the appropriate density over the complete computational domain, not just the air gap.
6. Demonstrate convergence with respect to virtual angular displacement and spatial discretization.
7. Compare virtual-work torque against Maxwell-stress torque at identical rotor positions, contours and material assumptions.

## 3. Numerical comparison protocol

For rotor position theta and virtual displacement delta-theta, compute the energy/co-energy at theta plus and minus delta-theta using the same frozen geometry/material model. Evaluate the centered derivative and repeat over a decreasing sequence of delta-theta values. The derivative must show a stable plateau before it is compared with the Maxwell-stress contour result.

Record at every point: rotor angle, delta-theta, mesh dimensions, PCG residual, total energy/co-energy and its regional decomposition, virtual-work torque, Maxwell-stress torque, contour radius, relative difference and run hash.

Do not use a single arbitrary delta-theta. Too-large displacement incurs truncation error; too-small displacement amplifies solver and floating-point error. Do not accept agreement obtained by tuning the virtual displacement to one geometry only.

## 4. Current implementation boundary

The present 2D polar solver is linear and uses prescribed remanence plus fixed scalar relative permeability. It does not yet implement a complete hard-magnet energy/co-energy functional or nonlinear B-H steel. Therefore a second torque method cannot responsibly be added by integrating B-squared over the whole domain. The Maxwell-stress torque and its exact fixed-permeability sector-angle derivative remain the current implemented route.

**Gate:** virtual-work torque remains NOT IMPLEMENTED until the material-specific energy functional is derived, documented and tested against an independent published formulation. This is a deliberate physics gate, not a missing convenience function.