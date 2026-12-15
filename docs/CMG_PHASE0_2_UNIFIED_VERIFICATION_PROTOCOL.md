# CMG Phase 0.2 — Unified verification protocol and execution record

**Branch:** `virtual-lab-development`  
**Reference case:** Javanmardi & Rahideh (2024), DOI: 10.1049/elp2.12438  
**Purpose:** Close G0–G7 as one coupled verification campaign. This document separates source facts, model assumptions, executable checks, and results that have actually been run.

## Executive decision

The 2024 paper is a suitable analytical benchmark for the *2D linear magnetostatic solver and its post-processing*, not a complete 3D magnetic-gear validation. It reports a 4-pole inner rotor, 10-pole outer rotor, 7 modulator teeth, finite ferromagnetic permeability, and comparison against linear/nonlinear FEM. It explicitly neglects axial end effects and eddy-current reaction in its analytical model.

The current repository builder intentionally generates a radial-alternating magnetization scenario. The accessible paper text and parameter table do not uniquely specify every individual PM magnetization vector, angular zero, and absolute modulator phase. Therefore this case must remain labelled **source-geometry / assumed-magnetization scenario** until the figure/model data uniquely settle those details. Do not use a solver match obtained by tuning unknown phases as proof of source reproduction.

## G0 — Source and magnetization reconstruction

1. Freeze the source coordinate convention: global Cartesian x-y angle, positive counter-clockwise; polar angle theta measured from +x.
2. Represent each PM segment by its own `(theta_center, angular_width, Mx, My)` or equivalent remanence vector. Do not encode polarity implicitly in prose.
3. Keep three separately named scenarios if the source remains ambiguous:
   - `radial_alternating_assumed`: each segment magnetized radially, with alternating polarity.
   - `parallel_alternating_assumed`: each segment magnetized in a fixed global direction with alternating sign.
   - `source_figure_reconstructed`: only after every segment direction and phase is transcribed from unambiguous source evidence.
4. Record the angular origin, rotor reference marks, modulator tooth centre, and phase offsets. A global rigid rotation must rotate both each segment position and its magnetization vector by the same angle.
5. Acceptance: source evidence for every vector and phase, plus unit tests for polarity sequence, vector magnitude, and rotation covariance. If the paper does not disclose a value, it stays an explicit free parameter, not a guessed source fact.

**Current status:** Not passed. Existing code uses radial-alternating vectors and zero phases as an explicit scenario, not a proven exact reproduction.

## G1 — Geometry-to-grid consistency

Use the Table 3 radii as radii (not diameters): 15, 25, 29, 30, 35, 36, 40, and 50 mm. Derived PM and air-gap interfaces must be generated from these source values. The current case has 4 mm inner PM, 1 mm inner gap, 5 mm modulator radial depth, 1 mm outer gap, and 4 mm outer PM.

Checks:
- Assert all radial interfaces are strictly ordered and all source-derived thicknesses are positive.
- Assert PM angular width = 0.8 pole pitch and slot span = 0.55 tooth pitch; tooth fill is therefore 0.45.
- For each grid, report the actual cell-centre count intersecting each 1 mm air gap and each PM layer. Do not infer resolution from nominal dr alone.
- Repeat with interface-aligned and deliberately offset grids to expose cell-mask aliasing. Quantify occupied area/volume error from sector discretization.
- Acceptance: no unintended overlap, no missing material layer, no remanence in the outer boundary buffer, and documented interface-resolution error.

## G2 — Radial/angular grid convergence

Run a two-dimensional refinement matrix, changing one resolution at a time before the combined refinement:
- Radial: dr = 0.50, 0.25, 0.125 mm (increase radial cells with fixed outer radius).
- Angular: Ntheta = 512, 1024, 2048 (even values).
- Combined confirmation: at least the two finest affordable radial/angular combinations.

For every run retain solver residual/iterations, peak |B|, inner/outer air-gap Br and Btheta harmonic coefficients, mean torque, force components, and runtime. Compare successive solutions using relative changes in each engineering quantity, not only the algebraic CG residual.

Suggested screening acceptance: <1% change in mean torque and principal air-gap harmonic amplitudes between the two finest grids; <2% change in force magnitude unless force is near zero (then use an absolute scale). These are project tolerances, not universal physical laws. Tighten them if the final design objective requires it.

## G3 — Outer-boundary sensitivity

Repeat the converged grid at outer air-boundary radii 80, 100, and 120 mm while keeping physical dr and angular resolution fixed. Increase radial cell count as radius increases. Confirm the outermost cell is remanence-free and that the Az=0 boundary remains in air.

Acceptance: changes in mean torque and principal gap-field harmonics below 1% from the two largest domains. If not, enlarge the domain or replace the boundary condition with a better open-boundary treatment. A small CG residual does not prove a distant boundary is harmless.

## G4 — Maxwell-stress contour invariance

Derive contours from geometry. For the current reference case, the inner gap is 29–30 mm and the outer gap is 35–36 mm. Evaluate multiple radii wholly inside each gap, for example 29.2/29.5/29.8 mm and 35.2/35.5/35.8 mm, with interpolation only between air cells.

For each contour calculate torque and force. Report the spread:
`spread = (max(value)-min(value))/max(abs(mean(value)), reference_floor)`.
Use an absolute floor for near-zero force components. Verify that every interpolation stencil is air (mu_r=1) with zero remanence. Do not average a contour that crosses PM or iron.

Acceptance: torque spread <1% and force-vector spread <2% on a converged grid, subject to the near-zero absolute-floor rule. Contour dependence larger than tolerance indicates field-gradient/interpolation/grid error or an invalid contour.

## G5 — Synchronous rotor kinematics

For a stationary modulator and the selected working harmonic, use pole-pair counts, not raw pole counts:
`p_i = 2`, `p_o = 5`, `N_s = p_i + p_o = 7`.

The synchronous relation is:
`p_i * theta_i + p_o * theta_o = C`
and
`p_i * omega_i + p_o * omega_o = 0`.

Thus `omega_i / omega_o = -p_o/p_i = -2.5` for this convention. Generate all rotor positions from one independent angle and one fixed phase constant. Do not sweep the two rotor angles independently when evaluating the gear's synchronous operating trajectory. Also retain a separate two-dimensional torque-position map only as a static characterization, not as an operating time history.

Acceptance: numerical residual of the kinematic constraint is near machine precision for every sample; angle wrap does not introduce discontinuities.

## G6 — Signed torque and mechanical power balance

Compute electromagnetic torque on each rotor with a consistent positive-z convention. The ideal lossless gear should satisfy opposite mechanical power transfer:
`P_i + P_o = T_i*omega_i + T_o*omega_o = 0`.

For the 2/5 reference case, the ideal torque magnitude ratio is `|T_i/T_o| = p_i/p_o = 0.4`, while the speed magnitude ratio is 2.5. These are not post-processing correction factors. Calculate the torques independently from the field solution, retain their signs, and report:
- mean signed torque on each rotor over one complete repeat period;
- torque ripple peak-to-peak and RMS;
- signed input/output mechanical power;
- normalized power residual `abs(P_i+P_o)/max(abs(P_i),abs(P_o),P_floor)`;
- sensitivity to mesh, contour, phase, and sampling density.

Acceptance: in the ideal magnetostatic model, normalized power residual <1% after numerical convergence. If it fails, investigate sign convention, stress contour, phase sampling, omitted reaction torque on the modulator, and discretization. Never force the output torques into the ideal ratio. For a moving modulator, include its torque and power term; the three-member power balance must close.

## G7 — Independent validation and scope

Compare like with like:
- published 2D analytical field/torque curves at matched geometry, material properties, rotor trajectory, and length convention;
- independent FEM with the same 2D linear assumptions first;
- nonlinear FEM only as a separate model-form comparison;
- 3D FEM/end-effect and transient eddy-current studies only as separate higher-fidelity extensions.

The paper's reported 56/140 torque example is a per-unit-axial-length 2D reference convention, not a finite machine rating. Its Table 3 does not specify active axial length. Never interpret the runner's default 1 m normalization as a source machine dimension.

Acceptance: report errors for field harmonics, torque waveform, mean torque and force; document any mismatched assumptions. PCG residual is solver convergence, not external physical validation.

## Coupled execution order

Run G0 first because an incorrect PM vector pattern contaminates every later comparison. Then G1 geometry checks. Once G1 passes, execute G2 and G3 as a shared matrix. Use the converged solution for G4. Then generate the synchronous trajectory for G5, and calculate signed torque/power for G6 on that same trajectory. Finally compare to published curves/FEM in G7. Archive the exact case JSON, code commit, command, environment, and machine-readable outputs for every run.

## Current implementation changes

- The case runner now derives the inner and outer Maxwell-stress contour radii from the geometry JSON instead of hard-coding 29.5 and 35.5 mm. The derived values remain the midpoints of the published 1 mm gaps for this benchmark.
- The source-pattern ambiguity remains explicitly declared.
- The runner currently solves one static rotor position; it does not yet perform the G2/G3 convergence matrix, G5 synchronous trajectory, or G6 power balance sweep.

## Execution ledger at this commit

| Gate | Status | Evidence |
|---|---|---|
| G0 source magnetization/phase | OPEN | Source figure/text does not uniquely establish all segment vectors and absolute phases; current pattern is an assumption. |
| G1 geometry/grid audit | PARTIAL | Geometry builder and non-overlap smoke test exist; interface-area and resolution convergence are not run. |
| G2 radial/angular convergence | NOT RUN | No refinement campaign output archived. |
| G3 outer-boundary sensitivity | NOT RUN | No domain-size campaign output archived. |
| G4 stress contour invariance | PARTIAL | Stress routines validate air/zero-remanence stencils; runner contours now derive from JSON; multi-radius invariance not run. |
| G5 synchronous trajectory | NOT RUN | Kinematic relation documented; runner still accepts independent static rotor angles. |
| G6 signed torque/power | NOT RUN | Torque postprocessor exists; no synchronous signed-power balance output. |
| G7 independent comparison | PARTIAL | Published paper provides FEM comparison data; no current repository run has reproduced the comparison. |

**Important:** No numerical campaign or test suite was executed by the changes recorded here. A commit is not a test result. Gates remain open until reproducible output artifacts are attached.
