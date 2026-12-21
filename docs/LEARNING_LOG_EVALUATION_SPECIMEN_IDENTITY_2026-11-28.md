# Learning Record: Evaluation Specimen Identity and Split Integrity

**Date:** 2026-11-28  
**Affected code:** `src/mithalbach/workflow.py`, `src/mithalbach/data.py`  
**Regression tests:** `tests/test_engine.py`, `tests/test_data.py`  
**Implementation commit:** `b747e701149fdc29c36f246eb35c7a5653af4fd7`

## Defect found

Static workflow review found that `evaluate(data_path, params_path, magnet_id, split)` rejected the calibration split but did not require the requested `magnet_id` to equal the parameter artifact's `calibrated_magnet_id`. It also did not independently check that the selected held-out measurement IDs were disjoint from the artifact's `fit_measurement_ids`.

This allowed a caller to accidentally pass A-calibrated parameters while asking `evaluate` to score B rows. The function would use A's frozen center/dimensions/rotation, which is not the intended B transfer procedure. The dedicated `transfer` workflow exists to apply A's frozen model under B's independently supplied geometry and an explicit strict/shared transfer rule.

A second data-ingestion defect was found: duplicate CSV header names were accepted by `csv.DictReader`, which can silently shadow one column with another. Whitespace-padded headers could also create confusing schema behavior.

## Root cause

- The evaluation gate checked only the requested split name, not the specimen identity carried by the fitted parameter artifact.
- The calibration fit IDs were recorded in the artifact but not rechecked at evaluation time.
- CSV ingestion checked for required names but did not enforce header uniqueness or canonical whitespace.

## Correction

1. Require `params.calibrated_magnet_id == requested magnet_id`; otherwise direct the caller to the no-refit transfer workflow.
2. Require a non-empty, unique list of calibration fit IDs.
3. Reject any overlap between calibration fit IDs and selected validation/test measurement IDs.
4. Reject duplicate CSV header names and leading/trailing whitespace in header fields.
5. Add regression tests for cross-specimen evaluation, fit/held-out overlap, duplicate headers and whitespace-padded headers.

## Verification

- [Scientific engine tests #46177408847](https://github.com/[original repository owner]/MITHalbach/actions/runs/46177408847): PASS.
- [Security/full test suite #46177408930](https://github.com/[original repository owner]/MITHalbach/actions/runs/46177408930): PASS, 253 tests in 26.020 s.
- Windows-focused local-platform suite in the same workflow: PASS, 19 tests in 5.247 s.

## Evidence boundary

This correction protects workflow semantics and dataset split integrity. It does not prove that the calibration measurements are physically accurate, that B was independently characterized, or that no-refit transfer succeeds experimentally. Those remain separate evidence gates.
