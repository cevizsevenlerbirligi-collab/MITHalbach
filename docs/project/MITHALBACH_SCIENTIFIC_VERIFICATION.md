# MITHALBACH Scientific Verification Status

Status date: 2026-12-20  
Evidence rule: software tests, mathematical checks, independent numerical comparisons, benchmarks and experiments are separate evidence classes.

## Current module boundaries

| Stage | Implemented capability | Evidence and limits |
|---|---|---|
| 0 Reference design | `system_reference.py` records proposed components, interfaces and missing inputs | Architecture schema only; turbine/PMSG dimensions and operating values remain null. It is not a canonical, buildable machine geometry. |
| 1 Field model | Finite-prism solvers, superposition and per-magnet contributions | Existing analytic/numerical checks are not magnet measurements. New interaction report assumes prescribed uniform magnetization and linear superposition. |
| 2 Halbach optimization | Variable-angle and heuristic search modules exist | No certificate of global optimality, measured assembly tolerances, or experimental comparison. |
| 3 Mechanical/torque | CMG kinematics, polar solver and selected torque screening tools exist | Not a complete 3D gear, load, structural, transient or efficiency model. Reference pole/phase ambiguity remains. |
| 4 Loss/thermal | `loss_registry.py` records PMSG copper loss ownership, M270 data-only status and unsupported mechanisms; `thermal.py` has steady and single-node explicit-Euler equations | No coupled loss/thermal system, component thermal network, temperature feedback or thermal validation. Dynamic steps reject zero resistance and steps above `2 R_th C_th`. |
| 5 Wind | Analytical available wind power, tip-speed ratio and user-supplied Cp-table interpolation | No source-backed turbine map, blade geometry, BEM, startup/cut-in behavior or aerodynamic benchmark. Cp-table extrapolation is rejected. |
| 6 PMSG | Linear dq speed, back-EMF, torque and stator copper-loss equations | Peak-valued balanced three-phase dq convention is documented. Unit tests check steady-state power balance. No parameter source, generator test or core-loss model. |
| 7 MPPT | Below-rated optimal-torque reference equations | Not a closed-loop controller; no converter, constraints, stability or transient response. |
| 8 Integrated system | No coupled HAWT-shaft-CMG-PMSG-converter-load simulation | No system energy balance or efficiency claim. |
| 9 Final verification | Existing reporting and benchmark artifacts | Evidence is case-specific; no independent full-system or experimental validation. |

## Public web laboratory evidence boundary

The browser field workspace invokes the existing finite-prism field engine through a bounded API contract; the browser does not implement a separate magnetic model. The Halbach workspace invokes the existing ring generator and metric evaluator with one deterministic coordinate-search pass and fixed regions. Both are implemented; their request validation, local engine parity and handler behavior are classified as software-tested only after the current test report confirms the fresh suite. Neither web result is independently or experimentally validated. Cloud packaging, rate limiting, cold starts, external access and public result parity remain unverified. A public URL is not available.

The public optimizer is a local heuristic with fixed resolution and bounded evaluations. It is not a global optimum, does not impose manufacturing or mechanical constraints, and must not be presented as an optimized complete magnetic gear.

## Evidence-category ledger

| Result or component | Evidence category | Boundary |
|---|---|---|
| Finite-prism analytical field implementation | IMPLEMENTED; TESTED; NUMERICALLY_VERIFIED | Existing independent analytical/numerical formulation checks; no physical magnet measurements |
| Public field API and browser workspace | IMPLEMENTED; TESTED | Uses canonical engine; parity tests are local software checks, not independent model validation |
| Variable-angle Halbach modules and public bounded search | IMPLEMENTED; TESTED | Heuristic, fixed-resolution comparison; no global-optimum proof or physical assembly validation |
| Wind, PMSG dq, MPPT reference and single-node thermal formula modules | IMPLEMENTED; TESTED | Formula units only; no complete subsystem or experimental validation |
| Idealized axis-aligned FEM case | NUMERICALLY_VERIFIED | Limited case-specific solver evidence; not a magnetic gear model or experimental result |
| Four preserved generated evidence artifacts | NOT_YET_REVIEWED | Hash/provenance checks do not constitute scientific review |
| Complete integrated wind-to-load system | Not implemented | No system simulation, system validation or energy-efficiency claim |
| Physical MITHalbach machine/device | No EXPERIMENTALLY_VALIDATED result | No experimental measurements were supplied or performed |

No claim of INDEPENDENTLY_VALIDATED or EXPERIMENTALLY_VALIDATED is made for the public web calculations.

## Loss definitions

`loss_registry.py` provides:

- `pmsg_stator_copper`: implemented formula `P_cu = 3/2 R_s (i_d^2 + i_q^2)`, with constant stator resistance and peak-valued balanced dq currents.
- `m270_specific_core_loss`: sample-specific tabulated W/kg data only; it is not converted into generator watts.
- PMSG iron, permanent-magnet eddy, gear core, bearing friction, windage and power-electronic losses: `NOT_IMPLEMENTED`, never silently substituted with zero.

The ledger rejects duplicate `(loss_id, component_id)` ownership and only aggregates implemented total-watt records. It is not yet a shared coupled-system loss interface.

## Numerical and experimental status

The new PMSG power residual is checked against its algebraic steady-state identity. The thermal stability limit is an explicit-Euler numerical bound, not a physical thermal validation. These are unit-level checks, not independent measurements. No experimental data, uncertainty budget or device-level validation was added.

The four generated artifacts under `artifacts/` remain unreviewed. Recomputed runner, solver, builder and case hashes match every declared source hash. The air-gap artifact's stored input object reproduces its `input_sha256`. The CMG axis-separated artifact omits its input payload, so that input digest cannot be recomputed; the geometry audit and independent torque cross-check contain no input digest. Hash agreement verifies file identity/provenance only, not the numerical conclusion or physical system.
