# Weighted target-field angle objective and gradient

**Status:** IMPLEMENTED ON FEATURE BRANCH / INDEPENDENT FINITE-DIFFERENCE REPRODUCTION / RUNTIME OPEN  
**Code:** src/mithalbach/angle_objective.py

## 1. Objective

For observation points \(\mathbf x_j\), target fields \(\mathbf B_j^*\), and nonnegative quadrature weights \(w_j\):
\[
J_B(\boldsymbol\theta)=
\frac{\sum_jw_j\|\mathbf B(\mathbf x_j;\boldsymbol\theta)-\mathbf B_j^*\|^2}
{\sum_jw_j}.
\]
Optional reference-angle regularization is:
\[
J_\theta=\lambda_\theta\sum_i
\operatorname{wrap}(\theta_i-\theta_{i,ref})^2,
\]
where \(\lambda_\theta\) has units T²/rad². The complete objective is \(J=J_B+J_\theta\).

## 2. Exact gradient under the current field model

The system field is the vector sum of each magnet's field. For each magnet, the derivative \(\partial\mathbf B/\partial\theta_i\) is obtained analytically from the linearity of the finite-prism field operator in its prescribed uniform magnetization. Therefore:
\[
\frac{\partial J_B}{\partial\theta_i}
=
\frac{2}{\sum_jw_j}
\sum_jw_j
(\mathbf B_j-\mathbf B_j^*)\cdot
\frac{\partial\mathbf B_{i,j}}{\partial\theta_i}.
\]
For a wrapped angular difference away from the \(\pm\pi\) branch cut:
\[
\frac{\partial J_\theta}{\partial\theta_i}
=2\lambda_\theta
\operatorname{wrap}(\theta_i-\theta_{i,ref}).
\]

The implementation returns the objective, per-magnet gradient, predicted field and residual field. It does not choose an optimizer. Any optimizer must respect periodic angles and any mechanical/geometry bounds.

## 3. Independent numerical reproduction

A separate Python reproduction using the same finite-prism linearity identity compared the analytic objective gradient with central finite differences for two rotated magnets and three target points:
- unregularized gradient relative agreement was better than \(10^{-9}\) for both magnet angles;
- with \(\lambda_\theta=0.02\ \mathrm{T^2/rad^2}\), the regularized gradient also agreed to better than \(10^{-10}\) relative.

These values are from an independent reproduction, not repository runtime.

## 4. Evidence boundary

- The objective matches a prescribed target vector field; it is not yet a torque-maximization objective.
- It assumes prescribed uniform magnetization and vector superposition.
- Mutual demagnetization, nonlinear recoil, hysteresis, steel saturation and temperature dependence are absent.
- The optimizer, multi-start strategy, periodic-angle handling, robustness to uncertainty and mechanical constraints remain to be developed.
- A lower field mismatch objective does not automatically mean higher magnetic-gear torque or system efficiency.

## 5. Numerical input hardening

The spatial weights are now validated as real numeric (boolean/object arrays are rejected), finite and nonnegative. Normalization first scales by the largest weight, then sums the scaled values. This avoids overflow when all individual weights are finite but their direct floating-point sum would overflow (for example, three weights of \(10^{308}\)).

Regression tests cover boolean rejection and overflow-safe normalization. These tests have been added but exact repository CI execution remains unconfirmed.

## 6. Cross-solver derivative regression coverage

The multi-magnet derivative regression now checks the analytic derivative against central finite differences for all three implemented field evaluators:
- closed-form analytic exterior prism field;
- six-face surface-charge quadrature;
- volume-integral quadrature.

The regression uses the same evaluator for the analytic derivative and the perturbed-angle finite-difference fields, so it isolates differentiation consistency from differences between the field formulations. This is test coverage only until the exact branch tests execute successfully.
