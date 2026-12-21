# MITHalbach Cumulative Knowledge Base

This index is the entry point for accumulated, reviewable project knowledge. It is Markdown-only. Knowledge is retained through version-controlled documents, tests, immutable data and reproducible records, not by assuming an AI model permanently changes its internal weights.

## Start here

| Document | Purpose |
|---|---|
| [README.md](../README.md) | Project entry point, installation and workflows |
| [PROJECT_STATE.md](PROJECT_STATE.md) | Current implemented, missing and unvalidated structures |
| [AGENT_STATE.md](AGENT_STATE.md) | Latest verified branch state, commands, results, blockers and next task |
| [SCIENTIFIC_ASSUMPTIONS.md](SCIENTIFIC_ASSUMPTIONS.md) | Concise index of the active model, unit, coordinate and evidence assumptions |
| [DECISIONS.md](DECISIONS.md) | Dated technical decisions and their rationale |
| [VIRTUAL_LAB_COMPLETION_SCORECARD.md](VIRTUAL_LAB_COMPLETION_SCORECARD.md) | Weighted evidence-based completion scoring and hard gates |
| [ROADMAP.md](ROADMAP.md) | Ordered development phases |
| [VALIDATION_MATRIX.md](VALIDATION_MATRIX.md) | What tests establish and do not establish |
| [VIRTUAL_LAB_ARCHITECTURE.md](VIRTUAL_LAB_ARCHITECTURE.md) | Dependencies and scientific gates |
| [FINAL_RESEARCH_ACCEPTANCE.md](FINAL_RESEARCH_ACCEPTANCE.md) | Mandatory completion and final-proof criteria |
| [EXPERIMENTAL_MEASUREMENT_PROTOCOL.md](EXPERIMENTAL_MEASUREMENT_PROTOCOL.md) | Single-magnet, transfer, multi-magnet and Halbach measurement protocol |
| [CLAIM_EVIDENCE_LEDGER_TEMPLATE.md](CLAIM_EVIDENCE_LEDGER_TEMPLATE.md) | Claim-to-evidence traceability template |
| [LEARNING_LOG_LOCAL_PLATFORM_TEST_ISOLATION_2026-11-28.md](LEARNING_LOG_LOCAL_PLATFORM_TEST_ISOLATION_2026-11-28.md) | Cross-platform local API test failure, isolation correction and verification |
| [LEARNING_LOG_EVALUATION_SPECIMEN_IDENTITY_2026-11-28.md](LEARNING_LOG_EVALUATION_SPECIMEN_IDENTITY_2026-11-28.md) | Specimen identity and calibration/held-out split integrity correction |
| [SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md](SECURITY_REVIEW_LOCAL_PLATFORM_2026-11-28.md) | Local HTTP threat model, dependency/static audit evidence and residual risks |\n| [AGENT_EXECUTION_CONTRACT.md](AGENT_EXECUTION_CONTRACT.md) | Rules for bounded agent-led development |
| [SELF_IMPROVEMENT_LOOP.md](SELF_IMPROVEMENT_LOOP.md) | Reproduce, diagnose, repair, test and learn cycle |
| [LEARNING_LOG_TEMPLATE.md](LEARNING_LOG_TEMPLATE.md) | Reusable failure and learning record |

## Scientific knowledge

- [FEM_BACKEND_PLAN.md](FEM_BACKEND_PLAN.md): Gmsh/GetDP design, execution boundary and required real-solver checks.
- [UNCERTAINTY_ENGINE.md](UNCERTAINTY_ENGINE.md): implemented uncertainty propagation and known covariance limitations.
- [NUMERICAL_STRESS_TESTS.md](NUMERICAL_STRESS_TESTS.md): numerical stress-test families and evidence limits.
- [SOLVER_CROSSCHECK.md](SOLVER_CROSSCHECK.md): comparisons between analytical and numerical cuboid formulations, including the executed volume-integral evidence.
- [LEARNING_LOG_FEM_REFINEMENT_2026-11-28.md](LEARNING_LOG_FEM_REFINEMENT_2026-11-28.md): four-level P2 FEM convergence result and independent volume-integral verification record.
- [MULTI_MAGNET_ENGINE.md](MULTI_MAGNET_ENGINE.md): multi-magnet field superposition and assumptions.
- [HALBACH_GEOMETRY.md](HALBACH_GEOMETRY.md): angle convention, geometry and field metrics.
- [OPTIMIZATION_ROBUSTNESS.md](OPTIMIZATION_ROBUSTNESS.md): optimization and tolerance robustness.
- [REPRODUCIBILITY_REPORTING.md](REPRODUCIBILITY_REPORTING.md): reports, manifests and provenance.

## Cumulative learning protocol

1. Preserve the original observation and exact reproducer.
2. Record code revision, environment, input hashes and command.
3. Classify the issue and test competing hypotheses.
4. Record a confirmed cause or explicitly mark it inconclusive.
5. Add a regression test and an adversarial neighbor case.
6. Independently verify the correction.
7. Update the relevant technical document and project state.
8. Link the learning record to the issue, test and commit.

Do not overwrite old records when later evidence changes a conclusion. Add a superseding record and explain what changed.

## Knowledge quality labels

- CONFIRMED: directly supported by reproducible test, source, solver output or measurement.
- SUPPORTED: multiple pieces of evidence support it, but material uncertainty remains.
- HYPOTHESIS: plausible explanation not yet discriminated experimentally or numerically.
- ASSUMPTION: chosen input or modeling premise, not independently established.
- UNKNOWN: insufficient evidence.
- SUPERSEDED: replaced by later evidence; preserve historical record and link replacement.

## Research claim ledger

For each important claim, maintain the exact claim, scope and operating domain, evidence label, source revision, input/configuration hashes, test/experiment record, uncertainty and shared assumptions, reviewer, date and superseding evidence.

## Review cadence

At the beginning of each development session, read this index, project state, roadmap, validation matrix and latest learning records. At the end, update only claims whose evidence actually changed.
- [Clean-install end-to-end reproducibility evidence](VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md): fresh virtual environment, installed CLI, Halbach preflight/evaluation and report-manifest workflow.
- [Local verification runbook](LOCAL_VERIFICATION_RUNBOOK.md)
- [Virtual-lab completion audit](VIRTUAL_LAB_COMPLETION_AUDIT_2026-11-28.md)

- [Real FEM zero-field failure learning record](LEARNING_LOG_FEM_ZERO_FIELD_2026-11-28.md): confirmed Gmsh physical-group selection defect, artifact evidence and regression fix.
- [FEM refinement and quadratic-element learning record](LEARNING_LOG_FEM_REFINEMENT_2026-11-28.md): failed mesh/analytic gates, P1 field limitations, Tetrahedron2 integration gap and case-local repair.

- [Independent volume-integral verification runner](../scripts/run_independent_volume_verification.py): reproducible numerical-method study.

- [Joint correlated uncertainty learning record](LEARNING_LOG_JOINT_UNCERTAINTY_2026-11-28.md): full covariance schema, implementation, synthetic end-to-end evidence and remaining physical-data limitations.
- [Joint uncertainty verification runner](../scripts/run_joint_uncertainty_verification.py): deterministic synthetic end-to-end verification of correlated propagation and Monte Carlo comparison.

- [Target-machine benchmark harness](../scripts/benchmark_target_machine.py): isolated pilot workloads, process-tree RSS sampling, branch/commit provenance and no-overwrite evidence policy. Hosted-runner results are not target-laptop results.
- [Clean-install end-to-end workflow](../.github/workflows/clean-install-e2e.yml): fresh package installation, CLI smoke, deterministic Halbach preflight/evaluation and report-manifest generation.


## 2026-12-18 integrated wind-energy research track

- [MITHALBACH_INTEGRATED_RESEARCH_ROADMAP_TR.md](MITHALBACH_INTEGRATED_RESEARCH_ROADMAP_TR.md): updated research scope, phase-by-phase work packages, evidence gates, design decisions and risks for the HAWT-CMG-PMSG-MPPT system.
- [MITHALBACH_FORMULA_REGISTRY_TR.md](MITHALBACH_FORMULA_REGISTRY_TR.md): Turkish formula registry for wind/BEM, MPPT, CMG kinematics, Maxwell stress, mechanics, PMSG, losses, annual energy and optimization, with assumptions and limits.

The wind-energy system is a planned research track. Existing finite-magnet virtual-laboratory capabilities and evidence classes remain separate; consult PROJECT_STATE.md and the CMG verification documents before making implementation or validation claims.
