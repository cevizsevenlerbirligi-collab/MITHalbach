# MITHalbach self-improvement and evidence-driven learning loop

## Purpose

This protocol makes development cumulative without allowing the software to learn the wrong lesson from a failed test, a synthetic dataset, or a convenient optimization result.

The loop improves the research software and its documented methods. It does **not** autonomously change physical parameters, measurement labels, acceptance thresholds, or held-out data to make a result pass.

## Non-negotiable rules

1. Preserve raw measurements as immutable inputs. Derived data receives a new file and checksum.
2. Never fit, tune, select thresholds, or optimize against the final test/transfer split.
3. Never convert missing uncertainty into zero uncertainty.
4. Never silently weaken tolerances, reduce quadrature order, discard failed Monte Carlo samples, or change physical assumptions after seeing a result.
5. Keep software evidence, numerical evidence, FEM evidence, and experimental evidence distinct.
6. A failure is information, not permission to relabel the test.
7. Every fix must add a regression test that would fail before the fix.
8. Every scientific claim must identify the data, model, configuration, code revision, and evidence gate supporting it.
9. The agent may propose changes, but destructive operations, changes to main, changes to PR #1, and scientific acceptance-threshold changes require explicit human approval.
10. If the cause is ambiguous, record the result as inconclusive and design a discriminating test. Do not guess.

## Closed-loop workflow

### Step 0: Establish a reproducible baseline

Before changing code:

- record branch and exact Git commit;
- record Python, NumPy, operating system and installed external solver versions;
- run the existing unit suite and capture the complete output;
- capture current validation-matrix status;
- preserve relevant input files and SHA-256 hashes;
- record known failures and unavailable dependencies.

If a test cannot be run, mark it NOT_RUN with the reason. Do not mark it passed.

### Step 1: Detect and classify the failure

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
| SCIENTIFIC_DESIGN | leakage between splits, post-hoc threshold, non-independent validation |

Record the exact symptom, expected behavior, observed behavior, reproducibility rate and smallest failing input.

### Step 2: Form competing explanations

For every non-trivial failure, write:

- observation (what was measured or returned);
- expected behavior;
- at least one plausible root cause;
- an alternative explanation;
- a discriminating test;
- predicted outcomes under each explanation.

Do not edit the implementation until a minimal reproducer exists, unless the failure is an immediate safety or data-integrity defect.

### Step 3: Reproduce and isolate

- reduce the input while preserving the failure;
- fix random seeds where stochastic behavior is involved;
- separate solver, parser, workflow and environment effects;
- verify units and coordinate conventions;
- compare against an independently computed limiting case where possible;
- retain the original failing fixture.

A flaky failure must be repeated and its frequency reported. One successful retry does not erase it.

### Step 4: Correct the root cause

Prefer the smallest change that fixes the identified cause.

Do not:
- add broad exception handling to hide failure;
- replace missing FEM output with an analytic fallback;
- silently clip invalid physical inputs;
- tune a tolerance only until the current fixture passes;
- modify the expected output without independent justification.

If the physical model is insufficient, add a limitation or a new model layer rather than disguising the mismatch as a software bug.

### Step 5: Add regression and adversarial tests

The new test must fail on the pre-fix behavior and pass on the corrected behavior.

Include, as applicable:

- nominal case;
- boundary and near-singular cases;
- invalid units and malformed inputs;
- symmetry and dimensional-scaling checks;
- zero/near-zero field handling;
- rotated and high-aspect-ratio geometry;
- stale artifact and partial-output cases;
- timeouts and missing executables;
- deterministic stochastic tests;
- resource exhaustion and cancellation behavior.

Do not use only the original failing example. Add at least one nearby adversarial case.

### Step 6: Independent verification

Choose a verification method that does not merely repeat the same implementation:

- analytic identity or limiting behavior;
- a second numerical formulation;
- exact coordinate-matched FEM output;
- independently generated synthetic fixture;
- held-out real measurement;
- repeated instrument measurement.

Document shared assumptions. Two implementations that share the same physical assumption are not independent physical validation.

### Step 7: Check for regressions and side effects

Run, in order:

1. the new regression test;
2. the directly affected test module;
3. the complete unit suite;
4. the end-to-end synthetic workflow;
5. relevant numerical stress tests;
6. the applicable scientific evidence gate.

Record failures, skipped tests, warnings and resource use. A partial suite is not a full pass.

### Step 8: Update the learning record and project state

For each investigated failure, create a record using LEARNING_LOG_TEMPLATE.md.

Update:
- source code and tests;
- relevant technical documentation;
- PROJECT_STATE.md;
- ROADMAP.md;
- VALIDATION_MATRIX.md;
- provenance or experiment records where applicable.

The learning record must state what changed in the development method so the same class of failure is less likely to recur.

### Step 9: Promote evidence conservatively

Allowed evidence progression:

CODED -> UNIT_TESTED -> NUMERICALLY_CROSS_CHECKED -> SYNTHETICALLY_WORKFLOW_TESTED -> HELD_OUT_PREDICTION_EVALUATED -> CROSS_SPECIMEN_TRANSFER_EVALUATED -> EXPERIMENTALLY_VALIDATED

This is not an automatic ladder. A layer can remain at an earlier status indefinitely if required evidence is unavailable. FEM has its own explicit execution and convergence gate.

### Step 10: Decide whether to continue, stop or escalate

- **Continue:** cause understood, regression fixed, relevant checks pass.
- **Escalate:** physical assumptions, external solver behavior or instrument behavior require expert review.
- **Inconclusive:** evidence cannot distinguish explanations.
- **Block downstream claims:** an upstream scientific gate fails.
- **Rollback:** fix introduces a regression or corrupts provenance.

Do not continue downstream optimization when a required upstream gate is blocked.

## Learning memory: what the system should retain

Retain only verified engineering lessons, not guesses:

- failure signature and root cause;
- affected versions and input conditions;
- minimal reproducer;
- correction and regression test;
- independent verification evidence;
- known residual limitations;
- preventive rule for future work.

A previous failure is not automatically a universal rule. Record its scope and conditions.

## Agent operating policy

An automated development agent should operate in a bounded cycle:

1. Read the current state, roadmap, validation matrix and latest learning records.
2. Select the highest-priority unblocked task with a testable acceptance criterion.
3. Inspect the relevant source and tests before editing.
4. Make one coherent change at a time.
5. Run the smallest useful test, then expand to the full suite.
6. Inspect the diff for unrelated changes, weakened assertions and accidental data edits.
7. Update evidence and learning records.
8. Commit only to the authorized development branch.
9. Re-read the updated state before selecting the next task.

The agent must not claim it is continuously running or learning between sessions. Each cycle begins from repository evidence and ends with a recorded state.

## Current MITHalbach priority queue

1. Obtain a real Gmsh/GetDP coarse single-cuboid run on the target Windows laptop.
2. Validate exact-point B-vector parsing against actual GetDP output.
3. Execute at least three mesh levels and test air-domain sensitivity.
4. Extend uncertainty handling to joint sensor, position and geometry covariance.
5. Benchmark memory, wall time and thermal behavior on the 8 GB target laptop.
6. Complete clean-install end-to-end reproducibility.
7. Acquire independent real A and B measurement datasets and preregister acceptance thresholds.
8. Validate isolated/combined multi-magnet fields.
9. Validate a selected robust Halbach design experimentally.

The ordering may change only when a documented dependency or a new failure provides evidence for reprioritization.

## Definition of a successful learning cycle

A cycle is successful only when it leaves behind:
- a reproducible observation;
- a documented cause or an explicit inconclusive status;
- a correction or a justified decision not to change code;
- a regression test or a discriminating experiment;
- updated evidence status;
- a durable lesson that improves the next cycle.

More commits are not the success metric. Fewer unresolved failure modes and stronger independent evidence are.
