# Linear response basis and quadratic Maxwell-stress objectives

**Module:** src/mithalbach/linear_response_quadratic.py  
**Tests:** tests/test_linear_response_quadratic.py  
**Status:** Algebraic response-basis objective implementation; physical basis generation and direct-solver comparison remain open.

For fixed geometry and fixed linear permeability, the discretized magnetostatic field problem is linear in the permanent-magnet remanence sources. If the x/y response field for each magnet segment is available, any independent magnetization-angle vector can be composed by linear superposition.

The module accepts radial and tangential air-gap field responses for each unit x/y magnet basis. It builds symmetric matrices for torque and radial force:

\[
T_z(c)=c^TQ_Tc,\qquad F_x(c)=c^TQ_xc,\qquad F_y(c)=c^TQ_yc.
\]

The coefficient vector interleaves the per-magnet components:

\[
c=(B_{r,1}\cos\alpha_1,B_{r,1}\sin\alpha_1,\ldots).
\]

The torque/force forms are algebraically equivalent to direct Maxwell-stress integration of the combined fields. The module also returns the exact angle gradient from \(2Qc\), which can feed a constrained gradient-based optimizer.

## Tests

- Random response bases: quadratic torque and force exactly match direct stress integrals.
- Analytic angle gradient matches central finite differences.
- Response matrices are symmetric.
- Per-magnet coefficients remain independent.
- Invalid basis shapes and nonuniform angular grids are rejected.

## Validity limits

The method is exact only when geometry and permeability are fixed and the magnetostatic PDE is linear. It is not exact with nonlinear steel saturation, hysteresis, field-dependent permeability or coupled eddy-current dynamics. It also does not generate the x/y response basis itself yet. The next task is to generate those basis fields from the 2D polar solver and verify their superposition against direct full solves at random angle vectors.
