# MITHalbach Claim-to-Evidence Ledger Template

Copy this Markdown file for a specific research milestone or maintain one reviewed ledger per release. Do not mark a claim CONFIRMED without linked evidence.

## Ledger metadata

- Ledger ID:
- Research milestone:
- Branch and commit:
- Date:
- Reviewer:
- Scope and operating domain:
- Protocol version:

## Claim register

| Claim ID | Exact claim | Scope | Evidence label | Evidence links / hashes | Uncertainty / assumptions | Status | Reviewer |
|---|---|---|---|---|---|---|---|
| C-001 | | | UNKNOWN | | | BLOCKED | |

## Evidence label definitions

- CODED: implementation exists.
- UNIT_TESTED: declared software tests passed on a named commit.
- NUMERICALLY_CROSS_CHECKED: compatible numerical methods agree within justified tolerance.
- SYNTHETICALLY_WORKFLOW_TESTED: workflow completed on synthetic fixtures.
- FEM_EXECUTED: actual external FEM solver executed and outputs parsed.
- FEM_CONVERGED: mesh and domain convergence criteria passed.
- HELD_OUT_PREDICTION_EVALUATED: frozen model evaluated on untouched measured data.
- CROSS_SPECIMEN_TRANSFER_EVALUATED: frozen source-specimen model evaluated on an independently characterized second specimen.
- EXPERIMENTALLY_VALIDATED: physical prediction passed the declared measurement-informed criterion.
- REPRODUCED_INDEPENDENTLY: independent operator reproduced the result.

## Evidence artifact record

For every artifact, record:
- Artifact ID and type:
- Exact repository path or external archive location:
- SHA-256:
- Code commit:
- Configuration hash:
- Input dataset hash:
- Exact command/protocol:
- Environment and tool versions:
- Date/time:
- Test/experiment operator:
- Result summary:
- Known limitations:

## Assumption register

| Assumption ID | Assumption | Why required | Evidence supporting it | Sensitivity test | Status |
|---|---|---|---|---|---|
| A-001 | | | | | ASSUMPTION |

## Contradiction and failure register

| Record ID | Conflicting claim or failure | Competing explanations | Discriminating evidence required | Resolution |
|---|---|---|---|---|

## Completion review

- [ ] Every claim is precise and bounded.
- [ ] Every claim has a correct evidence label.
- [ ] Every evidence artifact is accessible and hash-verified.
- [ ] Test and transfer splits remained untouched.
- [ ] Uncertainty and shared assumptions are disclosed.
- [ ] Negative and inconclusive results are retained.
- [ ] Independent review is complete.
- [ ] Final conclusion does not exceed the evidence.

## Final decision

- Decision: PASS / FAIL / BLOCKED / INCONCLUSIVE
- Exact scope for which decision applies:
- Claims approved:
- Claims rejected or deferred:
- Remaining blockers:
- Reviewer rationale:
- Date:

Never use an empty evidence link, unexecuted test or unmeasured input as proof.