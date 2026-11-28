# FEM mesh-refinement and cuboid benchmark gate

## Purpose

The `evaluate_mesh_refinement` function evaluates GetDP point samples from at least three strictly refined mesh levels and compares the finest result with the analytic cuboid solution at identical global coordinates. It is a post-processing gate, not an FEM runner.

## Inputs and gates

Each coarse-to-fine level contains a unique name, a strictly decreasing representative mesh size, exact global sample coordinates in metres, and parsed Bx, By, Bz values in tesla. Every level must use the same coordinates in the same order.

1. Mesh convergence: each point must satisfy ||B_fine-B_previous|| <= absolute_tolerance + relative_mesh_limit * ||B_fine||.
2. Analytic benchmark: each point must satisfy ||B_FEM_finest-B_analytic|| <= absolute_tolerance + relative_analytic_limit * ||B_analytic||.

Absolute tolerance protects near-zero reference fields. Component and vector error summaries are reported for every adjacent refinement pair and the final analytic comparison.

Thresholds are mandatory inputs. Declare and justify them before examining results. The evaluator does not choose convenient thresholds after seeing outputs.

## Limits

- Three levels are a minimum, not proof of asymptotic convergence.
- Mesh refinement does not test finite-air-domain or outer-boundary sensitivity.
- Agreement with the analytic model verifies an idealized shared cuboid benchmark, not uniform magnetization in a real specimen.
- Hall-probe validation remains a separate evidence gate.

## Laptop policy

Start with one cube and a small exact-point sample set. Increase mesh density one level at a time. Record node/element counts, solve time and peak memory outside this evaluator. Stop on memory pressure or solver instability. Never lower requested resolution silently.


## CLI

The post-processing gate is available as:

~~~powershell
mithalbach fem-validate --input results/fem-mesh-levels.json --out results/fem-benchmark-check.json
~~~

The JSON input uses the same keys as the Python API: `mesh_levels`, `analytic_B_T`, `max_mesh_change_relative`, `max_analytic_relative_error`, and `absolute_tolerance_T`. An optional `coordinate_tolerance_m` defaults to 1e-10 m.
