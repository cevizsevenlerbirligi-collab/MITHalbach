# MITHalbach learning and failure record

Copy this file for each investigated failure or important verification result. Keep the original record immutable after review; append a superseding record if later evidence changes the conclusion.

## Record identity

- Record ID:
- Date/time and timezone:
- Branch:
- Git commit:
- Investigator / agent:
- Related issue or task:
- Evidence status: OBSERVED / REPRODUCED / ROOT_CAUSE_IDENTIFIED / FIXED / REGRESSION_TESTED / INDEPENDENTLY_VERIFIED / INCONCLUSIVE

## Reproducibility context

- Operating system:
- Python version:
- NumPy version:
- External solver and version:
- Hardware / RAM:
- Input file paths and SHA-256:
- Configuration and SHA-256:
- Random seed:
- Exact command:

## Observation

- Expected behavior:
- Actual behavior:
- Error message / numerical discrepancy:
- Reproduction rate:
- Smallest failing input:
- Related test(s):

## Classification

- Primary category:
- Secondary categories:
- Affected module(s):
- Affected scientific evidence gate:

## Hypotheses

| Hypothesis | Predicted observation | Discriminating test | Result |
|---|---|---|---|
| H1 | | | |
| H2 | | | |

## Root cause

- Confirmed cause or why cause remains unknown:
- Evidence supporting this conclusion:
- Alternative explanations ruled out:
- Shared assumptions / remaining ambiguity:

## Correction

- Code or protocol changed:
- Why this is the minimal justified correction:
- Files changed:
- Commit:
- Any behavior intentionally not changed:

## Regression and verification

- Regression test added:
- Proof the test fails before the fix:
- Proof the test passes after the fix:
- Related module test result:
- Full suite result:
- End-to-end workflow result:
- Independent verification method:
- Numerical tolerance and its justification:
- Skipped / unavailable checks:
- Runtime, peak RAM and warnings:

## Scientific interpretation

- What does this establish?
- What does it explicitly not establish?
- Did a physical assumption change?
- Was any acceptance threshold changed? If yes, who approved it and why?
- Does this alter the validation matrix or downstream dependency gates?

## Learning retained

- Preventive rule for future work:
- New adversarial test idea:
- Documentation updated:
- Follow-up task:
- Reviewer / approval:
