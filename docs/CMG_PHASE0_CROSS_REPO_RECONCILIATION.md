# Phase 0.2 — Cross-repository reconciliation and execution status

**Date:** 2026-12-15  
**Engine branch:** `virtual-lab-development`  
**Engine head at report creation:** `14dbd4153422069bfe56477e66dd6d61bee084dc`  
**Research governance repository:** `[original repository owner]/MITHalbach-Research-Roadmap` (`main`)  
**Scope:** repository review and source-code inspection. No local numerical run or new CI run was performed as part of this report.

## 1. Repository roles discovered

The account's accessible repositories were reviewed. The two directly relevant repositories are:

- `MITHalbach`: executable engine, solvers, tests, CLI and virtual-lab implementation.
- `MITHalbach-Research-Roadmap`: research question, literature provenance, engineering decisions, metric register, open problems, topology screening and execution plan.

Keep these roles separate. The research-roadmap repository is the source of truth for scientific rationale and decisions; the engine repository is the source of truth for executable implementation and test evidence. Cross-link commits and configuration IDs when implementation changes.

Other reviewed repositories:
- `EIOP`: README only identifies an Energy Intelligence & Optimization Platform; no reusable physics/gear evidence was established.
- `MSTARTUP`, `MSTARTUP-archive`, `LUMA-Assistant`, `learn-python-code-`: unrelated application/software work. Their general software-engineering patterns may be useful, but they provide no evidence for magnetic-gear physics or energy conversion. Do not import their domain assumptions into MITHalbach.

## 2. Critical reconciliation with the research-roadmap repository

The research-roadmap repository contains more current and more detailed engineering work than was reflected in the initial short review of the engine repository. In particular:

- The 2025 Zhang et al. 3/14/17 geometry is a source-extracted compact benchmark candidate with radial/axial dimensions and a provisional layer reconstruction.
- The 2014 Zhang et al. 4/23/27 configuration is another literature screening candidate, but its geometry is incomplete.
- The 2024 Javanmardi & Rahideh 4-pole / 10-pole / 7-modulator case (2/5 pole-pair / 7 teeth) is a separate 2-D analytical benchmark candidate for the polar solver.
- A 2026 4:2:6 marine-current magnetic speed-increaser is direct prior art for integrating a magnetic speed-increasing gear into a marine-current turbine. MITHalbach novelty must not be claimed for that integration concept itself.
- The topology is not finally selected. The speed ratio must be derived from the turbine and generator operating envelopes before choosing the final pole-pair combination.

Therefore the 4/10/7 case documented in `CMG_REFERENCE_BASELINE_PHASE0.md` is only the solver's literature benchmark, not the final system reference topology. The 3/14/17 candidate must not be silently replaced by 4/10/7, and neither is a final MITHalbach design.

## 3. Important prior-art correction

Individually optimizing PM magnetization directions in coaxial magnetic gears is not, by itself, a novel contribution. Mafi et al. (2021) already investigate magnetization-angle variation in a coaxial PM gear. Published analytical Halbach CMG models and 3-D optimization workflows also exist.

Potential MITHalbach contribution must be tested more narrowly:
- arbitrary per-magnet magnetization vectors represented and optimized under explicit physical constraints;
- a computationally efficient reusable response-basis / quadratic-form method, with measured runtime and memory advantage against direct solves;
- simultaneous torque, ripple and unbalanced-force constraints over the correct synchronous rotor trajectory;
- robust performance under tolerances and across a turbine-generator operating envelope;
- net-system-level comparison under identical geometry, PM volume, material, speed/load and loss accounting.

Do not claim novelty or performance gains before a reproducible comparison supports them.

## 4. Current engine capability versus gear-level evidence

The research-roadmap audit records:
- 2-D polar finite-volume (A_z) solver;
- periodic modulator Sturm-Liouville angular basis and radial Cauchy-Euler basis;
- finite-prism magnet model;
- fixed-linear-material per-magnet response basis and quadratic Maxwell-stress forms;
- generic Maxwell-stress torque and radial-force post-processors;
- existing constrained optimization infrastructure.

These are implementation or mathematical/numerical verification assets. They do not yet establish a complete coaxial gear evaluator. The roadmap specifically identifies missing PM source projection/radial matching in the composite spectral solver, multi-position gear torque, virtual-work/co-energy agreement, independent FEM comparison, nonlinear material behavior, losses, thermal and system coupling.

The response-basis superposition result applies only to the tested fixed-linear-permeability model. It cannot be carried over unchanged to nonlinear steel saturation or changed geometry/material maps.

## 5. FAZ 0.2 acceptance matrix: evidence status

| Gate | Required evidence | Current status |
|---|---|---|
| G0 source magnetization and phase reconstruction | Source figure/text mapped to explicit segment vectors, coordinate frame and phases | OPEN; radial-alternating case is only a scenario until confirmed |
| G1 geometry-to-grid consistency | Radial/angular grid refinement and interface-resolution study | OPEN |
| G2 outer-boundary sensitivity | Increasing outer radius at comparable spatial resolution | OPEN |
| G3 field/stress convergence | (B_r,B_\theta), torque and force convergence; contour sensitivity | OPEN |
| G4 synchronous rotor trajectory | Rotor phase sweep satisfying gear kinematics at every sample | OPEN |
| G5 torque and power consistency | Inner/outer signed torque and mechanical power balance | OPEN |
| G6 contour radii from geometry | Computed contours strictly inside each air gap, not hard-coded | OPEN |
| G7 independent reference | Published curve/data and/or independent FEM comparison | OPEN |

Existing manufactured-solution, zero-remanence, rotation-covariance, interface-coefficient and operator-reuse tests remain useful and must be preserved. They do not close G0-G7.

## 6. Recommended execution order

1. Reconcile the Javanmardi source case magnetization pattern and coordinate phases. If the paper does not uniquely disclose the required details, preserve separate explicitly named scenarios and do not call either an exact reproduction.
2. Replace hard-coded geometry/contour constants in the runner with a single validated benchmark configuration. Derive contour radii from air-gap boundaries.
3. Implement a gear-trajectory sampler using the source-defined rotor convention and the stationary-modulator kinematic relation.
4. Add grid-refinement, outer-boundary and contour-shift runners that report field, torque and force metrics, not only algebraic residuals.
5. Add signed inner/outer torque and power-balance reports.
6. Compare against published source curves and prepare an independent FEM case. A same-code alternate formulation is not independent validation.
7. Only after the 4/10/7 benchmark gates are satisfied, screen 3/14/17 and 4/23/27 with consistent notation and geometry provenance; final topology selection still depends on turbine-generator speed/torque requirements.

## 7. Scientific wording

Use:
- "mathematically verified" only for a derivation or identity checked within stated assumptions;
- "numerically verified" only for a specified numerical test against an independent/manufactured reference;
- "benchmark compared" only when the same published quantities and assumptions are matched;
- "FEM converged" only after documented mesh/domain convergence;
- never "experimentally validated" in the current project.

The project objective is rigorous computational credibility, not a claim of theoretical perfection. All idealizations, model-form uncertainty and unverified material/resource inputs must remain visible.
