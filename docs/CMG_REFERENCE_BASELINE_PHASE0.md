# CMG Reference Baseline — Phase 0

**Status:** literature-anchored reference candidate; not the final MITHalbach design  
**Branch:** `virtual-lab-development`  
**Baseline source commit inspected:** `f082cac93ea30e209a60c379c1ed05bc73ba1e5d`  
**Primary literature:** Javanmardi & Rahideh (2024), *An analytical fast field solver for surface permanent magnet co-axial magnetic gears*, IET Electric Power Applications 18(8), 859–871. DOI: https://doi.org/10.1049/elp2.12438

## 1. Purpose and evidence boundary

This document freezes a common literature reference for subsequent model reconstruction and comparison. It does **not** declare this geometry to be the final MITHalbach design or claim that the repository solver reproduces the paper.

No physical experiment is available for this project. Therefore, evidence must be labelled as analytical derivation, numerical verification, cross-solver comparison, literature comparison, or sensitivity/uncertainty analysis. None of these is experimental validation.

The reference paper itself uses a 2-D magnetostatic analytical model and compares it with FEM. Its stated assumptions include homogeneous, isotropic, linear magnetic materials, neglected axial end effects, and a static field solution at a specified rotor position. It explicitly discusses saturation, eddy-current reaction, and 3-D end effects as limitations.

## 2. Literature geometry (source Table 3)

All dimensions below are radii, not diameters.

| Parameter | Symbol / interpretation | Value |
|---|---|---:|
| Shaft outer radius | r_b2 | 15 mm |
| Inner back-iron outer radius | r_b3 | 25 mm |
| Inner PM outer radius | r_b4 | 29 mm |
| Inner air-gap outer radius | r_b5 | 30 mm |
| Modulator tooth outer radius | r_b6 | 35 mm |
| Outer air-gap outer radius | r_b7 | 36 mm |
| Outer PM outer radius | r_b8 | 40 mm |
| Outer back-iron outer radius | r_b9 | 50 mm |
| Inner PM radial thickness | 29 - 25 | 4 mm |
| Inner air gap | 30 - 29 | 1 mm |
| Modulator radial depth | 35 - 30 | 5 mm |
| Outer air gap | 36 - 35 | 1 mm |
| Outer PM radial thickness | 40 - 36 | 4 mm |
| Modulator slot-span / tooth-pitch ratio | alpha_sl | 0.55 |
| Inner PM width / pole-pitch ratio | alpha_PM1 | 0.8 |
| Outer PM width / pole-pitch ratio | alpha_PM2 | 0.8 (repository case parameter; verify against full source table/figure before treating as source-confirmed) |

The source case has 4 inner rotor poles and 10 outer rotor poles. In pole-pair notation this is p_i = 2 and p_o = 5. The modulator has N_s = 7 teeth.

## 3. Kinematic and torque relations

For a stationary modulator and the selected working harmonic:

`N_s = p_i + p_o = 2 + 5 = 7`

The speed relation is:

`p_i * omega_i + p_o * omega_o = 0`

Therefore:

`omega_i / omega_o = -p_o / p_i = -5/2 = -2.5`

The ideal torque ratio follows from power conservation:

`T_i / T_o = -omega_o / omega_i = p_i / p_o = 2/5 = 0.4`

The negative speed sign denotes counter-rotation. Torque signs depend on the chosen positive-axis convention; report magnitudes separately from signed power.

The paper reports an inner/outer torque ratio of 56/140 = 0.4 for its idealized reference example. Its 2-D stress calculation is normalized per unit axial length. The repository runner's default 1 m active length is a normalization, not a source-specified machine length. Do not present the resulting absolute torque as a realizable finite-length device rating.

## 4. Material assumptions in the repository case

| Region | Current case assumption | Status |
|---|---:|---|
| Ferromagnetic regions | relative permeability 2000 | linear, isotropic approximation |
| PM recoil permeability | 1 | idealized |
| PM remanence | 1 T | benchmark assumption, not selected MITHalbach grade |
| Steel saturation | omitted | unresolved physical effect |
| Eddy currents | omitted | unresolved dynamic loss/effect |
| Axial end leakage | omitted | 2-D approximation |

These are benchmark inputs, not final material selections. Earlier N42SH and M270-35A mentions remain candidate materials only until their temperature-dependent data and geometry compatibility are sourced.

## 5. Magnetization and phase reconstruction gate

The current builder creates radial-alternating inner and outer PM sectors and uses zero rotor/modulator phase by default. The repository explicitly labels this as a scenario, not a confirmed reproduction of the paper's exact PM magnetization pattern.

Before using this benchmark as a paper-reproduction gate, reconstruct from the source figures/text:
- the exact magnetization direction of every PM segment;
- angular origin and sign convention;
- rotor and modulator reference phases;
- slot/tooth angular placement;
- all PM width ratios.

Until then, outputs are **scenario calculations**, not reproduction results.

## 6. Reference-candidate decision

Use 4-pole / 10-pole / 7-tooth (equivalently 2 / 5 pole-pair / 7-tooth) as the **literature anchor** because its geometry and reported torque ratio are documented and the repository already contains a corresponding 2-D solver path.

Do not yet select it as the final MITHalbach geometry. It is a reference for model reconstruction and solver checks only.

The previously discussed candidates 3/13/16, 3/14/17, and 4/23/27 are **unresolved notation candidates** until their first two values are explicitly identified as pole counts or pole-pair counts and checked against the selected harmonic and kinematic relation. No candidate is promoted based on the labels alone.

## 7. Immediate acceptance gates

1. Source reconstruction: every geometry and magnetization parameter is traceable to the paper or explicitly marked as an assumption.
2. Kinematics: pole-pair/modulator relation and signed speed ratio pass an independent derivation and unit tests.
3. Geometry: all radial intervals are positive, non-overlapping, and air-gap thicknesses are exactly represented.
4. Solver verification: field and stress outputs converge under radial/angular grid refinement and outer-boundary expansion.
5. Torque consistency: inner/outer torque magnitudes satisfy the ideal ratio within a declared numerical tolerance for the lossless stationary-modulator case.
6. Energy consistency: signed mechanical powers balance within numerical error in the ideal model.
7. Scope control: 2-D linear magnetostatic results are never described as 3-D, nonlinear, loss-inclusive, or experimentally validated.

## 8. Next work package

- Reconstruct and audit the exact paper case, including magnetization pattern and angular phases.
- Audit the 2-D polar solver equations, material-map construction, interface treatment, outer boundary condition, and stress integration.
- Run deterministic grid and outer-boundary convergence studies.
- Only after those gates pass, compare alternative pole-pair candidates under matched dimensions, magnet volume, materials, and operating conditions.
