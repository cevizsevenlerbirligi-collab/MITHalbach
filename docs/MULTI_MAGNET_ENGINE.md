# Multi-Magnet Physics Engine

## Purpose

The multi-magnet engine evaluates a system of finite rectangular prisms and sums their magnetic-field vectors at identical global observation points.

Each magnet is specified by:
- unique `magnet_id`;
- center in metres;
- full side lengths in metres;
- global uniform magnetization vector in A/m;
- optional proper rotation matrix from local to global coordinates.

## Geometry integrity

The engine uses an oriented-box separating-axis test to reject overlapping prism volumes. Face/edge touching is allowed within a scale-aware geometric tolerance. This is a geometric collision check, not a mechanical fixture or force calculation.

## Solver choices

- `analytic`: closed-form exterior prism field;
- `surface_quadrature`: six-face surface-charge integration;
- `volume_integral`: volume dipole-kernel integration.

All solvers are applied to every magnet at the same global points. The returned system field is the vector sum of per-magnet contributions.

## Physical scope

The engine assumes each magnet has a prescribed uniform magnetization. It does not solve for mutual demagnetization, recoil-line changes, nonlinear material response, temperature coupling, mechanical movement or contact forces. Those effects can make the actual magnetization state differ from the prescribed vectors.

The superposition principle applies to fields for fixed source magnetization distributions. It does not imply that the magnetization distributions remain unchanged when magnets are brought together.

## Example configuration

`config/arrays.example.json` is illustrative only and is not measured specimen data.

## Validation gates

- single-magnet output matches the existing prism solver;
- two-magnet output equals the sum of isolated vector fields;
- solver choices agree at declared exterior points;
- overlapping geometry is rejected and face touching is accepted;
- measured isolated/combined comparisons remain a separate experimental gate.
