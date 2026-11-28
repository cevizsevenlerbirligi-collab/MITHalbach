# Halbach Optimization and Tolerance Robustness

## Angle optimizer

`optimize_angles` uses deterministic coordinate search. It starts from a caller-supplied angle vector and tests positive/negative changes to one magnetization angle at a time. The step is reduced after a sweep without improvement.

The scalar objective must be explicitly weighted:

[
S=w_f\log(\eta)-w_h H_{rel}
-w_d\frac{\Delta\theta_{mean}}{180^\circ}.
]

The weights are required from the user/research protocol. They encode a design preference, not a universal physical law. Different weights can select different geometries.

The method is derivative-free and local. A seeded multi-start wrapper can launch it from several perturbed initial angle vectors and retain the best result. This reduces dependence on a single starting point but still does not guarantee a global optimum. Results depend on the initial angle vector, step size, sweep limit, target/leakage volumes, solver and quadrature resolution.

## Pareto analysis

`pareto_front` filters candidate geometries using three objectives:
- maximize integrated focus ratio (eta);
- minimize target magnitude inhomogeneity (H_{rel});
- minimize target mean direction deviation.

It preserves non-dominated trade-offs rather than collapsing every design into one score.

## Monte Carlo tolerance study

`robustness_analysis` uses a fixed random seed and independent Gaussian perturbations for:
- magnetization azimuth error;
- full 3D mechanical orientation error (Rodrigues rotation-vector perturbation applied to body orientation and magnetization);
- magnet center position;
- each prism dimension (relative);
- magnetization magnitude (relative).

It reports valid/invalid sample counts and distributions (mean, standard deviation, 5th/50th/95th percentiles). Samples that create invalid geometry or solver failures are counted, not silently discarded.

## Important limitations

- Perturbation distributions are assumptions until measured manufacturing/assembly distributions are supplied.
- The separate angle error rotates magnetization around global Z; the mechanical orientation error rotates the full body and its magnetization using a 3D Rodrigues rotation.
- Center, dimension and magnetization perturbations are independent Gaussian draws by default. A full 3x3 positive-semidefinite position covariance can instead encode within-magnet x/y/z correlations; each magnet receives an independent draw from that same covariance.
- No mutual demagnetization, nonlinear material response, thermal effects or correlated fixture errors.
- Coordinate search is a local optimizer. Pareto filtering only evaluates supplied candidates.
- A high simulated score is not experimental validation.

## Recommended workflow

1. Declare target/leakage volumes and objective weights before optimization.
2. Start from the ideal dipole-order Halbach pattern and at least one alternative baseline.
3. Run a coarse low-resolution search, then re-evaluate shortlisted candidates at higher quadrature resolution.
4. Compare Pareto-nondominated candidates.
5. Run tolerance Monte Carlo with predeclared perturbation scales and seed.
6. Preserve all candidate configurations, scores, and settings in a reproducibility record.

## Multi-start search

Set `optimizer.n_starts`, `optimizer.seed` and `optimizer.initial_perturbation_sigma_rad` in the Halbach configuration to run seeded multi-start coordinate search. The first start is the configured baseline angle pattern; remaining starts are Gaussian perturbations wrapped to the interval [-π, π]. Each start runs the same declared coordinate-search settings. The best objective score is returned with per-start summaries and failures.

### Correlated position tolerance input

Supply `position_covariance_m2` in the robustness configuration to sample correlated x/y/z center offsets for each magnet. It must be symmetric positive semidefinite. Do not supply it together with nonzero `position_sigma_m`. Correlations between different magnets and cross-covariance between position, orientation, dimensions and magnetization remain unsupported.

## Robust angle optimization

The optional robust optimizer changes the search objective itself. For every candidate angle vector it runs a seeded tolerance Monte Carlo study and scores the lower-tail focus ratio and upper-tail homogeneity/direction penalties:

```
S_robust = w_f log(P05(eta))
           - w_h P95(Hrel)
           - w_d P95(direction_deviation) / 180
```

The same Monte Carlo seed and sample count are reused for every candidate (common random numbers), making candidate comparisons paired and less noisy. Candidates below `minimum_valid_fraction` are rejected. Required metric distributions must independently meet the same coverage threshold.

Enable it with `optimizer.robust_objective: true`. This requires a `robustness` block. The normal nominal optimizer remains the default when this flag is false. Robust optimization is computationally more expensive because every candidate requires a complete tolerance simulation.

Example:
```json
{
  "optimizer": {
    "robust_objective": true,
    "minimum_valid_fraction": 0.95,
    "n_starts": 3,
    "seed": 2026,
    "max_sweeps": 3
  },
  "robustness": {
    "sample_count": 1000,
    "seed": 2026,
    "angle_sigma_rad": 0.01,
    "position_sigma_m": 0.0001,
    "dimension_relative_sigma": 0.005,
    "magnetization_relative_sigma": 0.01,
    "orientation_sigma_rad": 0.003
  }
}
```

A few dozen samples are useful for software smoke tests only. Use at least hundreds, preferably thousands, for exploratory stability studies and perform a separate higher-sample re-evaluation of shortlisted candidates. The assumed distributions and scales must eventually come from measured manufacturing/assembly data. The lower-tail score is a declared engineering preference, not a universal physical law.

## Population-based angle search

Set `optimizer.method` to `differential_evolution` to use a seeded differential-evolution population search instead of coordinate descent. The implementation uses periodic angle wrapping and the DE/rand/1/bin mutation/crossover scheme. Configure `population_size`, `generations`, `mutation_factor`, `crossover_probability` and `seed`.

This is a broad global-search heuristic, not a proof of global optimality. Repeat with independent seeds and compare finalists. Use coarse region quadrature during broad search, then re-evaluate the finalists at higher spatial and solver resolution. Differential evolution currently supports the nominal objective; lower-tail robust-objective optimization uses the coordinate-search implementation. A conventional post-search robustness study can still be enabled through the `robustness` block.

## Joint cross-magnet / cross-variable tolerance covariance

For systems where assembly errors are correlated across magnets and physical variables, `robustness_analysis` accepts a full `joint_tolerance_covariance`. For N magnets its shape must be `(11N, 11N)`. The per-magnet variable order is:

1. center displacement x, y, z (metres);
2. relative dimension deviations x, y, z (dimensionless);
3. mechanical orientation rotation-vector x, y, z (radians);
4. magnetization azimuth deviation (radians);
5. relative magnetization-magnitude deviation (dimensionless).

Off-diagonal terms can represent correlations both within a magnet and across different magnets. The matrix must be finite, symmetric and positive semidefinite. When this full covariance is supplied, all scalar tolerance sigmas and `position_covariance_m2` must remain zero/omitted to avoid ambiguous double counting.

The covariance is an assumed joint Gaussian model. It must be estimated from actual assembly/manufacturing measurements before being treated as a realistic tolerance model. The current implementation does not infer a covariance matrix from data.
