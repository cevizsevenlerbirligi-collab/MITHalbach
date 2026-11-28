# Metrics Dictionary

All field components are in tesla (T), positions in metres (m), volume in cubic metres (m^3), and angles in radians internally. Let e_i = B_pred,i - B_meas,i.

## Field prediction

- Vector RMSE = sqrt(mean_i(sum_j(e_ij^2))). Units: T.
- Vector MAE = mean_i(norm(e_i)). Units: T.
- Component RMSE_j = sqrt(mean_i(e_ij^2)). Units: T.
- Component MAE_j = mean_i(abs(e_ij)). Units: T.
- Component bias_j = mean_i(e_ij). Units: T. Positive bias means systematic overprediction under the chosen residual sign.
- Maximum absolute component error = max_ij(abs(e_ij)). Units: T.
- NRMSE = vector RMSE / (max_i(|B_meas,i|) - min_i(|B_meas,i|)). Dimensionless. Undefined if denominator is zero; do not silently replace zero with epsilon.
- Magnitude RMSE = sqrt(mean_i((|B_pred,i|-|B_meas,i|)^2)). Units: T.
- Mean angular error = mean_i(arccos(clip(dot(B_pred,B_meas)/(|B_pred||B_meas|), -1, 1))). Units: radians/degrees. Points below a documented field-magnitude floor are excluded. Report the number excluded.

## Measurement uncertainty diagnostics

For component standard uncertainty sigma_ij:
- standardized residual z_ij = e_ij / sigma_ij.
- reduced chi-square = sum(z_ij^2) / dof. For the current three-parameter dipole-moment fit, calibration dof = 3N - 3 if the design matrix has full rank. For evaluation on frozen parameters, dof = number of scalar observations unless another justified parameter count is relevant.
- 1-sigma and 2-sigma coverage = fractions of |z_ij| <= 1 and <= 2.

These are diagnostic, not automatic pass/fail tests. They rely on valid uncertainty estimates, correct independence assumptions and a suitable residual model. Correlated errors require covariance treatment in the applicable fitting/evaluation path.

## Calibration identifiability

- Design-matrix rank must be 3 to estimate all three moment components.
- Condition number is reported to warn about poor geometry/parameter identifiability. A large condition number means the chosen measurement geometry weakly constrains some moment directions.
- A small calibration residual does not prove prediction quality. Held-out data are decisive.

## Transfer metrics

Report A validation and B transfer metrics separately. Also report:
- delta_vector_RMSE = RMSE_B_transfer - RMSE_A_validation (T);
- ratio_vector_RMSE = RMSE_B_transfer / RMSE_A_validation when denominator is nonzero;
- uncertainty-normalized metrics for both datasets.

Do not interpret the raw delta alone when field scale, spatial sampling or measurement uncertainty differs.

## Halbach target/leakage metrics

For target volume V_t and leakage volume V_l:
- Mean target magnitude: <|B|>_t = (1/V_t) integral_Vt |B| dV.
- Mean leakage magnitude: <|B|>_l = (1/V_l) integral_Vl |B| dV.
- Integrated focus ratio: eta = integral_Vt |B| dV / integral_Vl |B| dV. State both volumes and sampling/integration method. Because eta depends on volume definitions, also report the two mean magnitudes.
- Relative magnitude inhomogeneity: H_rel = std(|B|_t) / mean(|B|_t). This does not capture vector-direction variation.
- Target mean direction deviation: report the implementation's declared reference-direction convention and units (degrees in the workflow output).
- Field-gradient tensor: G_ij = partial B_i / partial x_j. Report finite-difference step, region quadrature resolution, and mean/95th-percentile/maximum Frobenius norm and axial dBz/dz summaries where available.
- Tolerance robustness: report distributions or lower-tail changes in objectives under documented position, angle, dimension, orientation and magnetization perturbations.

Target and leakage volumes must be explicit. The focus ratio is not a scale-free field-strength metric unless the two region volumes are held fixed.

## Optimizer diagnostics

For every Halbach search, report:
- method, seed and initialization(s);
- objective weights and hard constraints;
- field solver and quadrature settings;
- number of objective evaluations and rejected/invalid candidates;
- stopping condition and trace;
- baseline and finalist metrics;
- Pareto membership where applicable;
- multi-resolution finalist changes;
- robustness sample count, valid/invalid count and assumed covariance/distributions.

A scalar objective is a declared design preference. Preserve the underlying metrics and Pareto alternatives. A heuristic search result is not a global-optimality certificate.

## Evidence boundary

A metric computed from an idealized simulation is a simulated metric. It is not a measured field, uncertainty-aware experimental result, or proof that the assumed magnetization distribution is physically correct.
