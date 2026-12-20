# Deterministic periodic-angle optimizer

**Status:** IMPLEMENTED ON FEATURE PR / REGRESSION TESTS ADDED / REPOSITORY RUNTIME OPEN  
**Code:** src/mithalbach/angle_optimization.py

## 1. Method

The optimizer minimizes the weighted field-matching objective documented in `ANGLE_OBJECTIVE_GRADIENT.md`. It uses the exact per-magnet field-angle gradient under prescribed uniform magnetization and vector superposition.

At iteration \(k\), the gradient vector is:
\[
\mathbf g_k=\nabla_{\boldsymbol\theta}J(\boldsymbol\theta_k).
\]
A unit steepest-descent direction is selected:
\[
\mathbf d_k=-\frac{\mathbf g_k}{\|\mathbf g_k\|_2}.
\]
A backtracking Armijo line search selects a step \(s_k\) in radians satisfying:
\[
J(\boldsymbol\theta_k+s_k\mathbf d_k)
\le J(\boldsymbol\theta_k)-c_1s_k\|\mathbf g_k\|_2.
\]
Every accepted angle is wrapped to \([-\pi,\pi)\). The implementation records the objective history, accepted step lengths, iteration count, final gradient norm and explicit stop reason.

## 2. Preserved quantities

For each magnet, the update changes only its local transverse magnetization angle. It preserves:
- local transverse magnetization magnitude;
- local axial magnetization component;
- magnet centre, dimensions and local coordinate frame.

## 3. Regression tests

Tests were added for:
- strict monotonic decrease of the accepted objective history;
- angle wrapping;
- preservation of transverse magnitude and axial magnetization;
- invalid iteration and line-search controls.

These tests have not yet been confirmed by a successful exact-head repository CI run.

## 4. Limitations and next gates

- Single starting point; no global optimum guarantee.
- No discrete Halbach symmetry constraints, mechanical collision constraints beyond the unchanged geometry, or manufacturing angle tolerances.
- Objective is field matching, not Maxwell-stress torque, transmitted torque, torque ripple or efficiency.
- No mutual demagnetization, nonlinear recoil, steel saturation, temperature or rotor-phase coupling.
- The current gradient is exact only for the prescribed-uniform-magnetization linear field model.
- Before design use, add deterministic multi-start, uncertainty-aware robust objectives, physically derived angle bounds and a torque objective with independent verification.

Optimizer-control parsing is strict: booleans, malformed strings, nonfinite values and invalid line-search intervals are rejected with ValueError rather than leaking conversion exceptions. Regression coverage includes malformed numeric controls.
