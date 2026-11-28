# MITHalbach self-improvement and evidence-driven learning loop

This document defines the repeatable learning cycle for MITHalbach. It must be used alongside [AGENT_EXECUTION_CONTRACT.md](AGENT_EXECUTION_CONTRACT.md), [FINAL_RESEARCH_ACCEPTANCE.md](FINAL_RESEARCH_ACCEPTANCE.md) and [KNOWLEDGE_BASE_INDEX.md](KNOWLEDGE_BASE_INDEX.md).

## Purpose

Make development cumulative without allowing the software to learn the wrong lesson from a failed test, synthetic data, or a convenient optimization result.

The loop improves the research software and documented methods. It does not autonomously change physical parameters, measurement labels, acceptance thresholds or held-out data to make a result pass.

## Non-negotiable rules

1. Preserve raw measurements as immutable inputs. Derived data receives a new file and checksum.
2. Never fit, tune, select thresholds or optimize against the final test/transfer split.
3. Never convert missing uncertainty into zero uncertainty.
4. Never silently weaken tolerances, reduce quadrature order, discard failed Monte Carlo samples or change physical assumptions after seeing a result.
5. Keep software evidence, numerical evidence, FEM evidence and experimental evidence distinct.
6. A failure is information, not permission to relabel the test.
7. Every software fix must add a regression test that fails before the fix.
8. Every scientific claim must identify data, model, configuration, code revision and evidence gate.
9. Destructive operations, changes to main, changes to PR #1 and scientific acceptance-threshold changes require explicit human approval.
10. If the cause is ambiguous, record INCONCLUSIVE and design a discriminating test.
11. Do not claim continuous background execution or permanent model-weight learning.
12. All project documentation, research records, plans, handoffs and learning logs are Markdown files.

## Closed-loop workflow

### Step 0: establish a reproducible baseline

Before changing anything:
- record branch and exact Git commit;
- record Python, NumPy, operating system and external solver versions;
- run the existing unit suite and capture complete output when an execution environment is available;
- capture current validation-matrix status;
- preserve relevant input files and SHA-256 hashes;
- record known failures and unavailable dependencies.

If a test cannot run, mark it NOT_RUN with the reason.

### Step 1: detect and classify

Assign one primary category and any secondary categories:

| Category | Examples |
|---|---|
| INPUT_DATA | malformed CSV, wrong units, missing metadata, duplicate IDs |
| PHYSICAL_MODEL | wrong constitutive assumption, sign convention, missing demagnetization |
| GEOMETRY | coordinate-frame mismatch, overlap, orientation error |
| NUMERICAL | cancellation, singularity, quadrature error, mesh non-convergence |
| UNCERTAINTY | invalid covariance, ignored correlation, unjustified distribution |
| SOFTWARE | exception, incorrect branch, stale artifact, parser defect |
| ENVIRONMENT | missing executable, incompatible version, memory exhaustion |
| EXPERIMENT | sensor drift, fixture movement, probe offset, background-field error |
| SCIENTIFIC_DESIGN | split leakage, post-hoc threshold, non-independent validation |

Record symptom, expected behavior, observed behavior, reproducibility rate and smallest failing input.

### Step 2: form competing explanations

For every non-trivial failure, record:
- observation;
- expected behavior;
- at least one plausible cause;
- an alternative explanation;
- a discriminating test;
- predicted outcomes under each explanation.

Do not edit implementation before a minimal reproducer exists unless the issue is an immediate safety or data-integrity defect.

### Step 3: reproduce and isolate

- reduce input while preserving the failure;
- fix random seeds for stochastic behavior;
- separate solver, parser, workflow and environment effects;
- verify units and coordinate conventions;
- compare against an independently computed limiting case where possible;
- retain the original failing fixture.

Repeat flaky failures and report their frequency. One successful retry does not erase a failure.

### Step 4: correct the root cause

Prefer the smallest change that fixes the identified cause.

Do not add broad exception handling to hide failure, replace missing FEM output with an analytic fallback, silently clip invalid physical inputs, tune a tolerance only until the current fixture passes, or modify expected output without independent justification.

If the physical model is insufficient, add a limitation or new model layer rather than disguising the mismatch as a software bug.

### Step 5: add regression and adversarial tests

The regression test must fail on pre-fix behavior and pass after the correction. Include relevant nominal, boundary, invalid-input, symmetry, dimensional-scaling, zero-field, rotated/high-aspect-ratio, stale-artifact, partial-output, timeout, missing-executable, deterministic stochastic and resource-exhaustion cases.

Do not test only the original failing example. Add at least one nearby adversarial case.

### Step 6: independently verify

Choose a method that does not merely repeat the same implementation:
- analytic identity or limiting behavior;
- second numerical formulation;
- exact-coordinate FEM output;
- independently generated synthetic fixture;
- held-out real measurement;
- repeated instrument measurement.

Document shared assumptions. Two implementations sharing the same physical assumption do not provide independent physical validation.

### Step 7: check regressions and side effects

Run in order when tools are available:
1. new regression test;
2. directly affected test module;
3. complete unit suite;
4. end-to-end synthetic workflow;
5. relevant numerical stress tests;
6. applicable scientific evidence gate.

Record failures, skipped tests, warnings and resource use. A partial suite is not a full pass.

### Step 8: update learning record and project state

For each investigated failure, create a record using [LEARNING_LOG_TEMPLATE.md](LEARNING_LOG_TEMPLATE.md).

Update source/tests where applicable, relevant technical documents, PROJECT_STATE, ROADMAP, VALIDATION_MATRIX and provenance/experiment records. State what changed in the development method so the same failure class is less likely to recur.

### Step 9: promote evidence conservatively

Evidence labels include CODED, UNIT_TESTED, NUMERICALLY_CROSS_CHECKED, SYNTHETICALLY_WORKFLOW_TESTED, FEM_EXECUTED, FEM_CONVERGED, HELD_OUT_PREDICTION_EVALUATED, CROSS_SPECIMEN_TRANSFER_EVALUATED and EXPERIMENTALLY_VALIDATED.

This is not an automatic ladder. A layer may remain at an earlier status indefinitely if evidence is unavailable. FEM execution and convergence are separate gates.

### Step 10: continue, stop or escalate

- CONTINUE: cause understood, regression fixed, relevant checks pass.
- ESCALATE: physical assumptions, external solver or instrument behavior require expert review.
- INCONCLUSIVE: evidence cannot distinguish explanations.
- BLOCK DOWNSTREAM: an upstream scientific gate fails.
- ROLLBACK: fix introduces regression or corrupts provenance.

Do not continue downstream optimization when a required upstream gate is blocked.



## Cumulative learning across sessions

The system's learning must be externalized into reviewable project artifacts. It must not depend on an assumption that the AI model changes its underlying weights during a conversation.

### Knowledge sources and precedence

Use the following evidence hierarchy:
1. Immutable raw experimental data, instrument records and independently reproducible outputs.
2. Executed tests, solver logs, benchmark results and archived run manifests.
3. Current source code, tests, Git history and reviewed project documents.
4. User corrections, decisions, constraints and explicitly supplied observations.
5. Public peer-reviewed literature, standards and official technical documentation.
6. General scientific and engineering knowledge.

When sources conflict, do not silently choose the convenient one. Record the conflict, establish which source is authoritative for the specific claim, and design a discriminating check.

### Learning from the user

Treat user feedback as requirements and project evidence only within its stated scope:
- A correction to a requirement updates the project specification and relevant tests.
- A new physical observation is a hypothesis-generating observation until its measurement conditions and uncertainty are recorded.
- A preference affects workflow and design choices but does not override physical laws or validation criteria.
- A user-provided conclusion is not automatically a verified scientific result.
- Preserve the provenance of user-supplied values and distinguish them from measured, manufacturer-specified, inferred and assumed values.

### Learning from prior failures

Before beginning a related task, search the learning records for matching failure signatures, modules, versions and input conditions. Reuse a prior fix only if the current conditions fall within its demonstrated scope. Otherwise reproduce and revalidate it.

A new lesson is considered retained only when it is encoded in at least one durable artifact: a regression test, technical rule, validated example, learning record or updated acceptance criterion approved by the project owner.

### Learning from general and external knowledge

Use general scientific knowledge to generate candidate explanations and tests. Use public literature and official solver documentation to check claims about equations, constitutive models, boundary conditions, numerical methods and instruments. Cite exact sources in research records. Do not claim access to hidden training examples, private internal reasoning, or private experiences of the model-development team.

### Knowledge quality and conflict resolution

Label every durable claim as CONFIRMED, SUPPORTED, HYPOTHESIS, ASSUMPTION, UNKNOWN or SUPERSEDED. When a newer result contradicts an older result, retain the older record and create a superseding record that explains the contradiction. Never rewrite history to make the project appear more successful.

### Session handoff

At the end of each bounded work session, update:
- the current branch and commit;
- one-paragraph project state;
- completed work and exact evidence;
- failed, skipped and unavailable checks;
- open blockers and their dependencies;
- the next single highest-priority task;
- the latest learning-record links.

At the beginning of the next session, re-read the handoff and verify it against the live repository. Do not rely on memory alone.

## Completion and claim authority

The authoritative final completion contract is [FINAL_RESEARCH_ACCEPTANCE.md](FINAL_RESEARCH_ACCEPTANCE.md). Agent permissions and limits are defined in [AGENT_EXECUTION_CONTRACT.md](AGENT_EXECUTION_CONTRACT.md). The knowledge index is [KNOWLEDGE_BASE_INDEX.md](KNOWLEDGE_BASE_INDEX.md).

A project completion claim requires passing evidence for every mandatory gate within the declared research scope. The agent cannot declare completion because its task queue is empty, because code compiles, because CI passes, or because no further ideas are immediately apparent.


## Current MITHalbach priority queue

1. Obtain a real Gmsh/GetDP coarse single-cuboid run on the target Windows laptop.
2. Validate exact-point B-vector parsing against actual GetDP output.
3. Execute at least three mesh levels and test air-domain sensitivity.
4. Extend uncertainty handling to joint sensor, position and geometry covariance.
5. Benchmark memory, wall time and thermal behavior on the target laptop.
6. Complete clean-install end-to-end reproducibility.
7. Acquire independent real A and B measurement datasets and preregister acceptance thresholds.
8. Validate isolated/combined multi-magnet fields.
9. Validate a selected robust Halbach design experimentally.

The ordering may change only when a documented dependency or new failure provides evidence for reprioritization.

## Definition of a successful learning cycle

A cycle is successful only when it leaves behind a reproducible observation, documented cause or explicit inconclusive status, correction or justified no-change decision, regression test or discriminating experiment, updated evidence status and durable lesson.

More commits are not the success metric. Fewer unresolved failure modes and stronger independent evidence are.
