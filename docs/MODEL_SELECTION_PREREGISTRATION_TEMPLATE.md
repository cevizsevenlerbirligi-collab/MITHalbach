# Model Selection Pre-registration Template

> Complete and version this document before opening the final test split. Do not fill thresholds after seeing test results.

## 1. Research question

- Primary question:
- Target magnet/system:
- Physical model assumptions:
- Intended prediction domain:

## 2. Candidate models

| Field | Model A | Model B |
|---|---|---|
| Model identifier | [fill] | [fill] |
| Parameter count | [fill] | [fill] |
| Calibration data hash | [fill] | [fill] |
| Calibration measurement IDs | [fill] | [fill] |
| Geometry inputs | [fill] | [fill] |
| Frozen parameter artifact hash | [fill] | [fill] |

## 3. Data split and leakage controls

- Calibration split:
- Validation split:
- Final test split:
- Confirm calibration IDs are disjoint from validation/test IDs:
- Confirm both models use the same held-out IDs for paired comparison:
- Confirm no parameter refit, threshold change or model switch will occur after test evaluation:

## 4. Measurement uncertainty model

- Field component standard uncertainties:
- Probe position uncertainties:
- Correlated components/coordinates:
- Background-field uncertainty:
- Coordinate registration uncertainty:
- Sensor calibration and resolution:
- Known exclusions and their predeclared reasons:

If valid component standard uncertainties are unavailable, information criteria and uncertainty-normalized acceptance claims must be marked unavailable. Do not substitute arbitrary values.

## 5. Primary and secondary metrics

- Primary metric:
- Secondary metrics:
- Residual sign convention:
- Angular-error floor:
- Distance/spatial bins:
- Weighting:
- Parameter count used for AIC/AICc/BIC:

## 6. Decision rules

| Rule | Predeclared threshold | Rationale/source |
|---|---|---|
| Primary metric acceptance | [fill] | [fill] |
| Relative improvement | [fill] | [fill] |
| Reduced chi-square range | [fill] | [fill] |
| 1σ / 2σ coverage | [fill] | [fill] |
| Maximum component error | [fill] | [fill] |
| Residual spatial trend | [fill] | [fill] |
| AIC/AICc/BIC interpretation | [fill] | [fill] |

Do not use generic thresholds without linking them to the actual sensor uncertainty, intended prediction tolerance and application requirements.

## 7. Transfer hypothesis

- Transfer mode: strict / shared
- Source magnet A:
- Target magnet B:
- Independently measured B inputs:
- Parameters that remain frozen:
- Covariance transformation assumptions:
- Transfer acceptance threshold:

## 8. Execution record

- Git commit:
- Python/NumPy/package versions:
- Exact commands:
- Input file hashes:
- Parameter artifact hashes:
- Run manifest:
- Deviations from this pre-registration:
- Reason for each deviation:

## 9. Final interpretation

- What passed:
- What failed:
- What remains unknown:
- Does the result support only software behavior, numerical consistency, held-out prediction, cross-specimen transfer, or physical validation?
