# Measurement data dictionary

The CSV template is `data/templates/measurements_template.csv`.

| Column | Required | Unit / allowed values | Meaning |
|---|---:|---|---|
| measurement_id | yes | unique text | Stable identifier for this reading |
| magnet_id | yes | text | Physical specimen identity, e.g. A or B |
| split | yes | calibration / validation / test | Preassigned data role |
| x_m, y_m, z_m | yes | m | Probe sensing-point coordinates in the declared global frame |
| bx_T, by_T, bz_T | yes | T | Measured field vector in the same frame |
| sigma_bx_T, sigma_by_T, sigma_bz_T | optional, all-or-none | T, positive | Standard uncertainty of each measured field component |
| sigma_x_m, sigma_y_m, sigma_z_m | optional, all-or-none | m, positive | Standard uncertainty of the effective probe sensing-point coordinates; treated as independent axis uncertainties in the current diagonal position-covariance model |

## Rules
- One row represents one reading at one position. Repeated readings have distinct measurement_id values and a shared repeat/group identifier should be added in a future schema revision if needed.
- Coordinates refer to the effective sensing location, not automatically the outside of the probe housing.
- Background subtraction must be documented and applied consistently before rows are marked ready for model comparison.
- Do not combine readings with different coordinate transforms without recording the transform.
- Empty template values are not zero-valued measurements.
- Do not put synthetic data in the raw measurement directory.
- Required field/position columns are always present. Field-component uncertainty columns and position-coordinate uncertainty columns are optional independently, but each group must be supplied all together or not at all.
