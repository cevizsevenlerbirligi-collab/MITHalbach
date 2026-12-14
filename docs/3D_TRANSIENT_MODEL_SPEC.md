# MITHalbach 3D Space-Time Model Specification

Status: Draft / architecture baseline  
Target branch: virtual-lab-development  
Purpose: define a physically defensible path from 3D magnetostatic fields to a time-dependent, coupled magnetic-gear model.

## 1. Modeling objective

The target is not a visually convincing 3D animation. The target is a model that predicts measurable system quantities under declared operating conditions:

- magnetic flux density field B(x,y,z,t);
- electromagnetic torque on each rotor;
- torque ripple and transmitted mechanical power;
- induced current density and electromagnetic losses where modeled;
- rotor speed and angular position under load;
- temperature rise where thermal coupling is included;
- net electrical output after generator, converter and auxiliary losses.

A four-dimensional field representation means three spatial coordinates plus time. It does not, by itself, establish physical accuracy. Accuracy is assessed through verification, validation and uncertainty accounting.

## 2. Physical model hierarchy

Do not activate all coupled physics at once. Use the following fidelity ladder.

### Level A — 3D magnetostatic reference

Solve the nonlinear magnetostatic field for fixed rotor positions.

Core equations:

- curl(H) = J_free
- div(B) = 0
- B = B(H, T, material state)

Permanent magnets require a declared constitutive model, including remanent flux density, recoil permeability and magnetization direction. Ferromagnetic steel requires a documented nonlinear B-H curve. Do not substitute a constant relative permeability when the reference design enters saturation.

Outputs: B field, flux paths, air-gap harmonics, magnetic energy and static torque by a suitable stress-tensor or virtual-work calculation.

### Level B — 3D rotor-position sweep (quasi-static time reconstruction)

Solve Level A at a sequence of rotor angles. The sequence represents a prescribed motion trajectory, not a fully coupled transient electromagnetic solution.

For constant prescribed speed:

- theta(t) = theta_0 + omega * t
- evaluate field and torque at theta(t)

Use this level to obtain torque-angle curves, average torque, torque ripple and a first mechanical power estimate. State clearly that motion-induced eddy currents are not included unless a moving-conductor formulation is activated.

### Level C — 3D magneto-quasistatic transient

Where conductor motion and time-varying flux are relevant, include:

- curl(H) = J
- curl(E) = -dB/dt
- J = sigma * (E + v x B) in moving conducting regions, with formulation-specific potential and gauge treatment
- div(B) = 0

Use nonlinear B-H data where required. Include electrical conductivity for solid conductive regions and the actual lamination/insulation representation or a justified homogenized model.

Outputs: time-resolved B, J, eddy-current losses and electromagnetic torque.

Important solver gate: GetDP documents 3D transient magnetodynamic formulations and eddy-current analysis, but its classic moving-band rotor-motion implementation is documented as 2D-limited. Therefore, do not assume that a GetDP transient formulation automatically supplies a robust 3D rotating-machine motion model. First test a fixed-geometry transient benchmark; then separately qualify the chosen 3D motion strategy.

### Level D — coupled electromechanical dynamics

After Levels A-C pass their gates, couple electromagnetic torque to rotor mechanics:

- d(theta)/dt = omega
- J_rotor * d(omega)/dt = T_em - T_load - T_friction

Use a measured or justified load-torque model. Do not impose constant speed and simultaneously claim free mechanical response.

### Level E — thermal coupling

Only after electromagnetic losses are defensible, solve:

- rho_m * c_p * dT/dt = div(k * grad(T)) + q_loss

Include convection/boundary conditions appropriate to the actual enclosure and marine environment. Temperature-dependent magnet and steel properties must be included if the temperature range makes them material.

### Level F — full system and control

Couple turbine, magnetic gear, generator, converter and MPPT using consistent instantaneous or averaged power balances.

The turbine model must use a declared Cp(lambda, beta) or validated performance map. MPPT changes the operating point; it does not create energy or justify an assumed Cp increase without a turbine/control model.

## 3. Reference geometry and coordinate convention

Use the published 3/14/17 coaxial magnetic-gear reference as the initial benchmark, not as an already validated MITHalbach design.

- Inner rotor pole-pair count: 3
- Outer rotor pole-pair count: 14
- Modulator pole-piece count: 17
- Kinematic ratio: omega_inner / omega_outer = -14/3
- Initial reference active axial length: 16.57 mm
- Modulator axial length: 15.8 mm
- Outer rotor outer radius: 45 mm
- Inner and outer air gaps: 0.5 mm each

Published layer thicknesses and derived radii must be stored separately. Derived radii are conditional on the concentric radial-stack interpretation and must be checked against the source figure before being treated as geometry truth.

Coordinate convention:
- global Z is the common rotor axis;
- XY is the radial plane;
- each magnet has an explicitly defined local frame;
- each magnetization vector is stored in global coordinates after transformation;
- rotor angle, magnetization angle and geometric placement angle are distinct variables.

Do not infer pole polarity or magnetization pattern from the pole count alone. Confirm it from the source geometry and encode it explicitly.

## 4. Material data policy

Every material property must carry provenance and status:

- measured;
- manufacturer datasheet;
- published literature;
- fitted/calibrated;
- assumed for sensitivity analysis.

Required initial properties:
- NdFeB remanence and recoil permeability, with grade and temperature;
- steel nonlinear B-H curve;
- electrical conductivity of solid conductive parts;
- effective conductivity/loss model for laminated parts;
- density, heat capacity and thermal conductivity for later thermal work.

Never invent a B-H curve. If the exact source material curve is unavailable, use a clearly identified proxy curve and run sensitivity analysis across plausible alternatives. Do not call proxy-material results reference-paper reproduction.

## 5. Numerical verification gates

A result is not accepted merely because the solver converges.

1. Geometry integrity: no unintended overlaps, zero-thickness regions or disconnected air gaps.
2. Mesh quality: report element counts, minimum quality, local mesh sizes and refinement levels.
3. Mesh convergence: at least three systematically refined meshes for selected observables.
4. Domain convergence: vary outer air-domain size or use a justified open-boundary treatment.
5. Nonlinear convergence: record residuals, iteration counts and failed solves.
6. Torque cross-check: compare Maxwell stress tensor with virtual work/co-energy where applicable.
7. Energy balance: input power, stored-energy change, mechanical output and modeled losses must close within a declared numerical tolerance.
8. Time-step convergence: for transient runs, compare at least two smaller time steps for key observables.
9. Independent benchmark: reproduce a published or analytic benchmark before claiming gear-level predictive capability.

Thresholds must be declared before inspecting the final result.

## 6. Validation and uncertainty gates

Keep these evidence classes separate:

- code verification: equations and implementation are internally tested;
- numerical verification: mesh, domain and time-step convergence;
- benchmark validation: comparison against an independent published/analytic benchmark;
- experimental validation: comparison against measurements from a physical specimen.

For every reported result, archive:
- source revision and configuration hash;
- geometry and material provenance;
- solver version and settings;
- mesh/time-step data;
- convergence diagnostics;
- raw outputs and post-processing script;
- uncertainty or sensitivity range.

A simulation without experimental comparison must be labeled computational prediction, not experimentally validated performance.

## 7. Computational strategy for the available laptop

The target computer has approximately 8 GB RAM. Start with small, controlled problems:

1. single cuboid magnet 3D benchmark;
2. small steel-plus-magnet nonlinear benchmark;
3. simplified coaxial sector only if symmetry is mathematically valid;
4. full 360-degree gear at coarse mesh;
5. local refinement near air gaps and magnet edges;
6. rotor-position sweep with a small angular sample;
7. transient eddy-current benchmark before attempting a full rotating transient gear.

Record wall time, peak memory, element count and solver convergence. Stop rather than silently lowering resolution if memory pressure or solver instability occurs.

Optimization must use a reduced-order or surrogate model only after it is cross-checked against selected high-fidelity 3D FEM cases. Do not run a large population optimizer directly on an unqualified full 3D transient solver.

## 8. Immediate implementation sequence

### Milestone 1 — environment and solver qualification
- record Windows, CPU, RAM and available disk;
- check Gmsh and GetDP versions and executable paths;
- run a tiny 3D magnetostatic benchmark;
- run a nonlinear steel benchmark;
- run a fixed-geometry transient eddy-current benchmark;
- record resource use and convergence.

### Milestone 2 — reference geometry
- verify the source figure and pole directions;
- create named physical volumes for magnets, steel, air gaps and outer air;
- export and inspect the mesh;
- assert geometric dimensions programmatically.

### Milestone 3 — reference field and torque
- solve fixed rotor positions;
- compute B and torque;
- cross-check torque independently;
- compare against the published 2D/3D reference values with the correct dimensional and operating assumptions.

### Milestone 4 — time and motion
- begin with a prescribed-angle 3D quasi-static sweep;
- quantify torque ripple and time reconstruction;
- qualify a 3D moving-conductor method separately before adding eddy-current claims.

## 9. Explicit non-claims

Until the relevant gates pass, do not claim:
- full 3D rotating transient validation;
- experimentally validated torque or efficiency;
- measured MITHalbach improvement;
- exact thermal limits;
- exact annual energy yield;
- global optimality of magnet angles.

The project's scientific strength is the traceability of each claim to its equations, inputs, numerical checks and evidence class.
