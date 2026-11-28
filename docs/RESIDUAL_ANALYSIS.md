# Residual Analysis Engine

## Purpose

The Residual Analysis Engine produces an auditable row-level account of the difference between a measured field and a frozen model prediction. It is integrated into the `evaluate` and `transfer` workflows.

## Sign convention

For every measurement row (i):

[
\mathbf r_i = \mathbf B_{\mathrm{measured},i} -
               \mathbf B_{\mathrm{predicted},i}
]

A positive component means the measurement is larger than the prediction in that component. The existing aggregate metrics module reports prediction-minus-measurement component bias; do not compare the signs of these two fields without accounting for this convention.

## Report contents

- Original `measurement_id` for traceability.
- Three-component residual vector and residual norm.
- Aggregate metrics from the established metrics module.
- Optional standardized residual components when all three component standard uncertainties are supplied.
- Optional distance from the configured magnet center.
- Optional distance-bin summaries: vector RMSE, mean residual norm, signed component means and component-wise uncertainty coverage.

## Explicit distance bins

Bins are never guessed automatically. Supply increasing edges in metres. Intervals are left-closed/right-open, except the final interval which includes its upper edge. Points outside the supplied edge range are counted separately and excluded from bin summaries.

Example:

```powershell
mithalbach evaluate --data data/raw/measurements.csv --params results/magnet_A_fit.json --magnet-id A --split validation --out results/A_validation.json --distance-bin-edges-m 0 0.02 0.04 0.08 0.16
```

Without `--distance-bin-edges-m`, per-measurement residuals are still produced, but no distance-bin aggregation is returned.

## Interpretation limits

A spatial residual trend is a diagnostic clue, not a causal diagnosis. Similar patterns can arise from model inadequacy, probe-position error, coordinate-frame error, background-field subtraction, sensor calibration, specimen inhomogeneity or temperature effects.

Standardized residual coverage is meaningful only when the supplied component uncertainties are justified and the dependence structure is understood. The current implementation treats component standard uncertainties as marginal scales; it does not yet model a full correlated covariance matrix.

No residual plot or spatial interpolation is claimed by this module. Those belong to a later visualization layer and must preserve the original sample locations.

## Spatial bins

Spatial residual bins can be requested independently of distance bins by supplying increasing x, y and z edge arrays. Each occupied cell preserves its bounds, original measurement IDs, count, mean residual vector, mean residual norm and vector RMSE. Points outside the grid are counted separately. Empty cells are omitted and no interpolation is performed.

CLI example:

~~~powershell
mithalbach evaluate --data data/raw/measurements.csv --params results/A_fit.json --magnet-id A --split validation --out results/A_validation.json --spatial-bin-edges-x-m -0.02 0 0.02 --spatial-bin-edges-y-m -0.02 0 0.02 --spatial-bin-edges-z-m -0.01 0 0.01
~~~

These are spatially registered summaries, not rendered plots. Plotting is a separate visualization layer.

## SVG residual maps

The dependency-free `plot-residuals` command renders a 2D projection of the recorded measurement locations, colored by residual norm or one residual component. It preserves discrete sample locations and measurement IDs in SVG tooltips; it does not interpolate unsampled field values.

~~~powershell
mithalbach plot-residuals --input results/A-validation.json --out results/A-residual-map.svg --plane xy --component norm
~~~

Choose `xy`, `xz` or `yz` explicitly. The generated SVG is hashed and its evidence status is reported.
