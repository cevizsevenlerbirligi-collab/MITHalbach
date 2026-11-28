# Halbach Optimization and Robustness

## Scope

This document describes the implemented numerical search and tolerance-analysis layer. It does not claim a global optimum or experimentally validated performance.

Relevant implementation: `src/mithalbach/optimization.py`. Workflow integration: `src/mithalbach/workflow.py`. Tests: `tests/test_optimization.py` and `tests/test_virtual_workflows.py`.

## Design variables and metrics

The optimizer varies the magnetization angle of each magnet in the declared ring system. The evaluation uses the same geometry, target/leakage regions, field solver and quadrature settings for candidate designs.

Reported metrics include:
- integrated target-to-leakage focus ratio, eta;
- target mean field magnitude;
- leakage mean field magnitude;
- target relative magnitude inhomogeneity, Hrel;
- target mean direction deviation.

The weighted scalar score currently uses a weighted log focus ratio minus weighted homogeneity and normalized direction-deviation penalties. The weights are explicit inputs. This score is a preference model, not a law of physics. Always retain the individual metrics and Pareto alternatives.

## Implemented search methods

### Deterministic coordinate search

`optimize_angles` perturbs one angle at a time in positive and negative directions. It accepts a local improvement, reduces the step after a sweep with no improvement, and stops at the configured sweep/step limits.

This is a local derivative-free heuristic. Its result depends on the initial angle vector, step sizes, objective weights, region definitions, solver and quadrature resolution.

### Seeded multi-start coordinate search

`multi_start_optimize` runs coordinate search from the supplied initial vector and seeded perturbed starts. It reports successful and failed starts and selects the highest score among successful runs.

Multi-start reduces dependence on one initial point but does not prove global optimality. Report the number of starts, seed, failures, evaluation counts and spread of final metrics.

### Differential evolution

`differential_evolution_optimize` provides a population-based stochastic search with an explicit seed, population size and generation count. Treat it as a second search strategy, not as a certified global solver. Compare it against coordinate search under a matched field-evaluation budget.

### Pareto filtering

`pareto_front` retains candidates not dominated when maximizing eta and minimizing Hrel and direction deviation. A Pareto set exposes trade-offs; it does not select the application-preferred design automatically.

## Robustness analysis

`robustness_analysis` perturbs selected inputs and evaluates the resulting design distribution. Supported perturbation inputs include:
- magnetization-angle standard deviation;
- common per-axis position standard deviation or a full 3x3 position covariance;
- relative dimension standard deviation;
- magnetization magnitude relative standard deviation;
- orientation perturbation standard deviation;
- optional joint per-magnet covariance.

The joint covariance currently uses 11 perturbation coordinates per magnet: center offset (3), relative dimensions (3), orientation perturbation (3), in-plane magnetization-angle perturbation (1), and magnetization-magnitude perturbation (1).

The function checks covariance shape, symmetry and positive semidefiniteness, uses a fixed random seed when supplied, and records invalid samples. Output summaries include mean, standard deviation and empirical 5th/50th/95th percentiles.

**Critical limitation:** Gaussian distributions and covariance values are only assumptions unless estimated from actual assembly/metrology data. The Monte Carlo result is a conditional simulation, not a measured reliability probability.

## Robust objective

`optimize_robust_angles` can rank candidates using a lower-tail robustness objective based on repeated tolerance simulations. The user must define the tolerance model, sample count, seed, minimum valid fraction and field-evaluation resolution. A small sample count is useful for software tests, not for a stable tail-probability estimate.

## Matched baseline and resolution verification

The workflow re-evaluates the initial pattern and selected candidate using matched geometry, regions, solver and quadrature settings. It can also evaluate both designs over a strictly increasing region-quadrature ladder.

These checks answer two limited questions:
1. Did the selected candidate improve the declared metrics relative to the specified baseline under the same numerical setup?
2. Are those metrics sensitive to the chosen region-integration resolution?

They do not establish statistical significance, material-model correctness, or physical performance.

## Recommended reproducible procedure

1. Freeze magnet geometry, material assumptions, target/leakage regions and objective definitions.
2. Record a baseline design before optimization.
3. Declare objective weights, hard constraints, solver and initial quadrature resolution.
4. Run coordinate search and seeded multi-start.
5. Run differential evolution under a comparable field-evaluation budget.
6. Retain the Pareto set and report all objective components.
7. Re-evaluate finalists at a finer quadrature ladder.
8. Build tolerance covariance from measured assembly/metrology data where possible.
9. Run seeded robustness analysis and report requested, valid and invalid sample counts.
10. Archive configuration, seed, code revision, inputs, outputs and hashes.

## Not implemented or not established

- Certified global optimality.
- Formal uncertainty-adjusted statistical comparison of candidates.
- Empirically measured manufacturing/assembly tolerance distributions.
- Mechanical stress, fixture design, thermal behavior, irreversible demagnetization, nonlinear B-H response or anisotropy.
- Mutual demagnetization between magnets.
- Experimental confirmation that the optimized design achieves the predicted field.

Do not promote a candidate from simulated design to experimentally validated design without the measurement protocol and independent field-map evidence.
