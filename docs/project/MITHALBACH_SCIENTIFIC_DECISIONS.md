# MITHALBACH Scientific Decisions

## SD-001 Evidence boundary
Software tests establish software behavior only. Numerical agreement, FEM, benchmarks and experiments remain separate evidence levels.

## SD-002 CMG kinematics
For the stationary-modulator 2/5/7 reference:
- `2 omega_i + 5 omega_o - 7 omega_m = 0`
- With `omega_m = 0`, `omega_i / omega_o = -2.5`
- The sign convention must be preserved explicitly.

## SD-003 CMG load-angle output
The 14-point load-angle sweep is a static screening study. It is not a validated time-domain torque-ripple result.

## SD-004 Magnetization-frame semantics
Schema-v2 separates `rotor_phase_rad` from `magnetization_pattern_phase_rad`. Optimized angle vectors are absolute local angles and must not reapply the pattern phase.

## SD-005 Prism recoil
The Newell volume-averaged operator is the constitutive interaction reference. Cell-centred surface quadrature is a diagnostic only. Mutual demagnetization and nonlinear material behavior remain limited.

## SD-006 Wind source
No live weather source is connected. Wind inputs remain user-defined/synthetic until a documented dataset is integrated.

## SD-007 Wind Cp domain
The user-supplied Cp(lambda) table is interpolated only within its tabulated lambda range. Out-of-range lambda is an input/model-domain error, not a value to clamp or extrapolate. Zero-speed torque is reported as undefined rather than fabricated.

## SD-008 PMSG dq and power balance
The dq operating-point module uses peak-valued balanced three-phase phase-equivalent currents and voltages, with the 3/2 power factor. The tested steady-state identity is electrical terminal power = converted mechanical power + modeled stator copper loss. This identity is not generator validation and excludes iron, magnet, thermal and converter losses.

## SD-009 Thermal explicit-Euler bound
The single-node linear thermal step requires positive thermal resistance and enforces dt <= 2 R_th C_th, the explicit-Euler linear stability boundary. Passing the bound does not validate the physical thermal network or parameters.

## SD-010 Public calculation boundary
The Vercel adapter exposes bounded, versioned POST contracts for finite-prism field maps and a single-ring Halbach comparison alongside health and the retained fixed preview. Requests are strict JSON with resource bounds and use the canonical Python engine. This is separate from the local queue API. No arbitrary Python, filesystem paths, shell, persistence or background jobs are exposed.

## SD-011 Halbach public workload bound
The public optimizer is restricted to 3–6 magnets, one coordinate-search pass, fixed 2 × 8 × 2 target/leakage quadrature and `1 + 2N` objective evaluations. The six-magnet case completed in 6.461 seconds locally in one measured run. This single local measurement does not establish a Vercel duration guarantee; function timeout is 15 seconds and cloud packaging/cold-start performance remains unverified. The search is a deterministic local heuristic, not a global optimum.

## SD-012 Public deployment gate
Do not expose calculation routes until the intended existing Vercel project, prior deployment history, Preview eligibility and plan/usage are verified and route-specific WAF rate limiting is configured. A first deployment may become Production. Do not deploy from this checkout until these conditions and user authorization are satisfied.
