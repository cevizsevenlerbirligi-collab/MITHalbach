# Exact sector-angle sensitivity of 2D Maxwell-stress torque

**Status:** IMPLEMENTED ON FEATURE BRANCH / FINITE-DIFFERENCE REGRESSION ADDED / RUNTIME OPEN  
**Code:** src/mithalbach/polar_field_2d.py

## 1. Scope

The existing polar finite-volume solver is linear in the prescribed permanent-magnet remanence source when the permeability map is fixed. The new routine uses this linearity to calculate the derivative of Maxwell-stress torque with respect to each sector's global Cartesian magnetization angle.

This is a derivative of the discretized 2D model. It is not a 3D gear torque prediction and does not include nonlinear steel saturation, mutual recoil/demagnetization, eddy-current effects or axial end leakage.

## 2. Sector remanence derivative

For a cell at polar coordinate theta, a sector with remanence magnitude Br_rem and global magnetization angle alpha_i is represented by:

\[ B_r^{rem}=B_r^{rem}\cos(\alpha_i-\theta),\qquad B_\theta^{rem}=B_r^{rem}\sin(\alpha_i-\theta). \]

Therefore:

\[ \frac{\partial B_r^{rem}}{\partial\alpha_i}=-B_\theta^{rem},\qquad \frac{\partial B_\theta^{rem}}{\partial\alpha_i}=B_r^{rem}. \]

The derivative source is nonzero only in the cell mask belonging to sector i. The permeability map and all other sectors remain fixed.

The material-map builder now returns stable sector IDs and cell masks. If no explicit sector ID is supplied, deterministic IDs sector_0, sector_1, ... are used.

## 3. Field and torque sensitivity

Let the linear discrete field operator be L_mu, with fixed permeability map mu:

\[ L_\mu A_z=f(B^{rem}),\qquad L_\mu\frac{\partial A_z}{\partial\alpha_i}=\frac{\partial f}{\partial\alpha_i}. \]

A derivative solve therefore gives partial B_r/partial alpha_i and partial B_theta/partial alpha_i using the same prepared operator.

The existing Maxwell-stress torque on an air-gap contour is:

\[ T_z=\frac{L_zr_g^2}{\mu_0}\int_0^{2\pi}B_rB_\theta\,d\theta. \]

Its exact derivative for this discrete fixed-permeability model is:

\[ \frac{\partial T_z}{\partial\alpha_i}=\frac{L_zr_g^2}{\mu_0}\int_0^{2\pi}\left(\frac{\partial B_r}{\partial\alpha_i}B_\theta+B_r\frac{\partial B_\theta}{\partial\alpha_i}\right)d\theta. \]

The implementation returns the baseline torque and one gradient value per sector. It validates that the same air-gap contour is in remanence-free air for both the base and derivative solutions.

## 4. Regression design

A two-ring, two-sector synthetic geometry is used. The derivative of inner-sector torque with respect to its magnetization angle is compared with a central finite difference that rebuilds the material map and resolves the base field at alpha_i plus/minus epsilon.

This is an independent differentiation check of the same discrete model, not an independent field solver or physical validation. The test has been added but has not yet executed successfully in repository CI.

## 5. Validity boundary

Valid under:
- fixed, linear, isotropic permeability;
- fixed sector cell masks and geometry;
- prescribed remanence magnitude;
- 2D magnetostatic formulation;
- same discrete solver and same air-gap contour for base and derivative fields.

Not valid without extending the derivative equations for:
- nonlinear or field-dependent B-H response;
- temperature-dependent material parameters;
- self/mutual magnet recoil and demagnetization;
- eddy currents and rotor motion;
- 3D axial end effects and skew.