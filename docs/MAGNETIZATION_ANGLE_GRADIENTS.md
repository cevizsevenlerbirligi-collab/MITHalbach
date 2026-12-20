# Exact magnetization-angle field derivatives

**Status:** IMPLEMENTED ON FEATURE BRANCH / ANALYTIC DERIVATIVE DERIVED / REPOSITORY RUNTIME OPEN  
**Code:** src/mithalbach/multimagnet.py

## 1. Physical and mathematical assumption

For each finite prism, magnetization is prescribed and uniform. The external field operator is linear in the magnetization vector:
\[
\mathbf B_i(\mathbf x;\mathbf M_i)=\mathcal L_i(\mathbf x)\mathbf M_i.
\]
The system field is the vector sum:
\[
\mathbf B(\mathbf x)=\sum_i\mathbf B_i(\mathbf x).
\]
No mutual demagnetization, nonlinear recoil, hysteresis or induced steel magnetization is included in this derivative.

## 2. Local angle derivative

Let \(R_i\) map the magnet's local frame to the global frame, and let
\[
\mathbf M_{i,local}=R_i^T\mathbf M_{i,global}
=(M_x,M_y,M_z)^T.
\]
The angle parameter rotates only the local transverse component while preserving its magnitude and the local axial component:
\[
\mathbf M_{i,local}(\theta_i)
=(M_\perp\cos\theta_i,M_\perp\sin\theta_i,M_z)^T.
\]
Therefore:
\[
\frac{\partial\mathbf M_{i,local}}{\partial\theta_i}
=(-M_y,M_x,0)^T,
\qquad
\frac{\partial\mathbf M_{i,global}}{\partial\theta_i}
=R_i(-M_y,M_x,0)^T.
\]
By linearity:
\[
\frac{\partial\mathbf B}{\partial\theta_i}
=\mathcal L_i(\mathbf x)
\frac{\partial\mathbf M_{i,global}}{\partial\theta_i}.
\]
The implementation evaluates this derivative with the selected prism field solver. It is exact for the prescribed-uniform-magnetization model and avoids finite differencing the angle.

## 3. Scope

- Angle is measured in the magnet's local XY plane from local +x toward local +y.
- A local axial magnetization component is held fixed.
- A magnet with zero transverse magnetization has no defined local in-plane angle and is rejected.
- Geometry, rotor phase, center and dimensions remain fixed while the angle varies.
- This derivative does not include angle-dependent changes in mutual demagnetization or material state.
- It is a field sensitivity, not yet an optimizer or a torque gradient.

## 4. Regression

The new test compares the exact per-magnet derivative against a central finite-difference perturbation of each magnet's local transverse magnetization, using two rotated prisms and multiple observation points. A separate test rejects zero-transverse magnetization. Exact repository runtime remains pending.
