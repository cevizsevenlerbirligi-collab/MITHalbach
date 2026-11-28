# Frozen Model Comparison Engine

## Purpose

Compare two previously calibrated field models on exactly the same validation or test measurements. The comparison workflow never refits either model.

The workflow enforces:
- both artifacts refer to the same calibrated magnet;
- both artifacts originate from the same calibration data file;
- evaluation is on validation or test, never calibration;
- calibration measurement IDs do not overlap the held-out comparison rows;
- both models use the same measurement IDs and measured field vectors.

## Metrics

Both models receive the same vector-field metrics. The paired summary reports the difference in vector RMSE, relative RMSE improvement, mean per-reading error-norm difference, and counts of readings on which each model has lower error.

## Information criteria

When all three component standard uncertainties are supplied, the engine computes Gaussian log-likelihood, AIC, AICc and BIC using the component residuals and supplied standard deviations.

This calculation assumes independent Gaussian component errors and treats supplied standard uncertainties as known. It does not model correlated components or repeated-reading dependence. Without supplied uncertainties, information criteria are not computed and the result is explicitly marked descriptive-only.

For the current dipole and uniform-prism fits, each model has three fitted vector parameters. The model comparison is not a proof that either physical model is correct.

## CLI

```powershell
mithalbach compare --data data/raw/measurements.csv --params-a results/dipole_A.json --params-b results/prism_A.json --magnet-id A --split validation --out results/model_comparison_A_validation.json
```

Use `--split test` only after model and decision criteria are fixed using calibration/validation work.

## Evidence boundary

A lower validation error is evidence of better prediction on that validation set, not universal superiority. AIC/AICc/BIC rankings are conditional on the stated likelihood assumptions. Independent A-to-B transfer and the later multi-magnet gates remain separate requirements.
