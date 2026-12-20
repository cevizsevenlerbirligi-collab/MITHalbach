# Deterministic multi-start Halbach angle search

**Status:** IMPLEMENTED ON FEATURE PR / REGRESSION TESTS ADDED / RUNTIME OPEN  
**Code:** src/mithalbach/angle_multistart.py

## Method

The wrapper executes the single-start Armijo optimizer from:
1. the supplied magnet-angle configuration;
2. deterministic low-discrepancy Halton-sequence offsets spanning [-pi, pi) for each magnet's local transverse angle.

The first d prime numbers define the Halton bases for a d-magnet system. No random seed or nondeterministic sampling is used. The lowest final objective is returned, with deterministic tie-breaking by start index. Per-start objective, iteration and stop diagnostics are retained.

## Regression

Tests compare repeated runs for deterministic results, verify that the selected objective is the minimum across the attempted starts, verify each local run is non-increasing, and reject invalid start counts.

## Limitations

- Multi-start improves basin exploration; it does not prove global optimality.
- Search cost scales approximately with n_starts times the single-start cost.
- No physical bounds, Halbach symmetry constraints, manufacturing tolerances or torque objective are included.
- All results inherit the prescribed-uniform-magnetization field model and its omissions.
- No design recommendation should be made until exact-head tests pass and torque-based optimization is implemented.
