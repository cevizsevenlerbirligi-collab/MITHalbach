# MITHALBACH Master Gap Register

Status vocabulary: S0 Not investigated, S1 Investigated/specified, S2 Formulated, S3 Implemented, S4 Software-tested, S5 Independently numerically verified, S6 Benchmark validated, S7 Experimentally validated, S8 Integrated/system validated.

| ID | Stage | Requirement | Status | Location | Evidence/limitation | Next action |
|---|---|---|---|---|---|---|
| REF-001 | 0 | Versioned master parameter registry | S1 | `docs/project/*`, `config/*`, benchmark JSON | Configuration is distributed, not a common typed registry | Define typed geometry/material registry |
| REF-002 | 0 | Consistent coordinate/sign conventions | S2 | Halbach and CMG modules | Separate 2D/3D conventions documented | Add cross-module validation |
| REF-003 | 0 | Reference turbine dimensions | S0 | None | No turbine geometry | Define missing parameters and sources |
| REF-004 | 0 | Reference PMSG dimensions/parameters | S0 | None | No generator model | Define source-backed reference |
| CMG-001 | 0/3 | 2/5/7 topology and 2.5 ratio | S2 | `gear_benchmarks.py`, data JSON | Kinematics documented; source magnetization unresolved | Preserve sign convention and phase ambiguity |
| FM-001 | 1 | Finite-prism analytic field | S5 | `prism_analytic.py`, volume/surface solvers | Numerically cross-checked; real-magnet assumption open | Add held-out measurements |
| FM-002 | 1 | Independent surface/volume solvers | S5 | `prism.py`, `prism_volume.py` | Separate numerical formulations exist | Preserve convergence evidence |
| FM-003 | 1 | Coordinate transformations | S4 | prism and multi-magnet modules | Unit tests cover rotations | Add integration-level frame audit |
| FM-004 | 1 | Per-magnet field contributions | S4 | `multimagnet.py` | Superposition implemented | Mark nonlinear non-applicability |
| FM-005 | 1 | Relative permeability/remanence | S4 | material modules | Linear and synthetic values supported | Add measured uncertainty and temperature |
| FM-006 | 1 | Volume-averaged recoil | S4 | `prism_demagnetization.py` | Software tested; independent comparison harness exists | Execute optional and real data comparisons |
| FM-007 | 1 | Nonlinear material behavior | S0 | None | Not modeled | Add only with source data |
| FM-008 | 1 | Temperature-dependent magnet properties | S1 | material catalog | Limited temperature coefficients exist | Integrate validated coefficients |
| CAL-001 | 1 | Calibration/identifiability | S4 | `workflow.py`, uncertainty modules | Software workflows exist | Add real data and covariance |
| CAL-002 | 1 | Held-out A validation | S0/S4 | workflow/tests | Synthetic/CLI workflows only | Obtain real measurements |
| CAL-003 | 1 | No-refit B transfer | S0/S4 | workflow/tests | Transfer boundary implemented | Obtain independent B measurements |
| CAL-004 | 1 | Sensor uncertainty | S1 | experimental protocol | Protocol exists; measured budget absent | Acquire instrumentation specifications |
| FEM-001 | 1/9 | Idealized cuboid FEM | S6 | FEM backend/docs/artifacts | Executed idealized axis-aligned case | Preserve and distinguish from gear FEM |
| FEM-002 | 1/9 | Rotated-cuboid FEM | S0 | FEM case only | Not implemented/validated | Develop and test external case |
| FEM-003 | 3 | CMG geometry FEM | S0 | None | 2D solver only | Add geometric FEM case after source ambiguity resolves |
| FEM-004 | 9 | Independent third-party FEM | S0 | None | No independent solver | Define benchmark and acceptance gates |
| HAL-001 | 2 | Magnet-specific angles | S4 | `halbach.py`, `optimization.py` | Implemented; angle metadata fixed | Add platform editor |
| HAL-002 | 2 | Linear/circular configurations | S4 | Halbach modules | Linear and ring geometry supported | Validate against real dimensions |
| HAL-003 | 2 | Manufacturing constraints | S1 | `design_constraints.py` | Geometric preflight exists | Add mechanics/material constraints |
| HAL-004 | 2 | Robust optimization | S4 | robustness functions/tests | Seeded Monte Carlo exists | Replace assumed distributions with measured data |
| HAL-005 | 2 | Global optimum verification | S1 | optimizer | Coordinate/DE heuristic only | Add matched-resolution independent verification |
| CMG-002 | 3 | 2D polar magnetic field | S4 | `polar_field_2d.py` | Linear isotropic magnetostatic solver | Add convergence campaign in repository |
| CMG-003 | 3 | Maxwell-stress torque | S4 | `polar_field_2d.py`, scripts | Stress routines implemented | Complete contour and grid convergence |
| CMG-004 | 3 | Static load-angle sweep | S3/S4 | `run_cmg_load_angle_sweep.py` | 14-point screening only | Reclassify and increase resolution for candidate study |
| CMG-005 | 3 | Torque ripple | S1 | torque metrics | Generic supplied-sample metric only | Generate synchronized position sweep |
| CMG-006 | 3 | Stationary-modulator power balance | S4 | torque/power script/tests | Normalized kinematic check | No efficiency claim |
| CMG-007 | 3 | Dynamic overload/slip | S0 | None | No dynamic model | Block until mechanical dynamics exist |
| CMG-008 | 3 | Shaft/bearing/structural dynamics | S0 | None | Missing geometry and models | Define design parameters |
| LOSS-001 | 4 | Loss registry | S4 | `loss_registry.py`, `test_loss_registry.py` | Implemented PMSG stator copper record and duplicate-safe component ledger; M270 remains W/kg data-only and other mechanisms explicit gaps; not integrated with thermal/system simulation | Connect only after converter/gear/bearing owners and equations are supported |
| LOSS-002 | 4 | PM eddy-current losses | S0 | None | No dynamic field model | Define source and method |
| LOSS-003 | 4 | Core hysteresis/eddy losses | S1 | steel material data | Tabulated steel data exists | Add loss model only with frequency basis |
| LOSS-004 | 4 | Mechanical bearing/windage losses | S0 | None | Missing parameters | Use documented equations only |
| LOSS-005 | 4 | Converter losses | S0 | None | Missing converter model | Defer until Stage 6 |
| THM-001 | 4 | Lumped thermal node | S4 | `thermal.py`, `test_thermal.py` | Steady and explicit-Euler single-node equations tested; dynamic step rejects zero resistance and dt > 2 R_th C_th; not thermally validated | Add network only after component loss/thermal parameters exist |
| THM-002 | 4 | Temperature feedback | S0 | None | No coupling | Add after thermal network |
| WIND-001 | 5 | Rotor reference geometry | S0 | Formula registry | No fixed dimensions | Define missing source-backed design |
| WIND-002 | 5 | Wind input profiles | S1 | local platform not connected | No live/dataset source | Add validated scenario/dataset import |
| WIND-003 | 5 | Cp model | S4 | `wind_turbine.py`, `test_wind_turbine.py` | User-supplied table interpolation tested and out-of-range lambda rejected; no source turbine map | Obtain validated turbine map |
| WIND-004 | 5 | BEM solver | S0 | None | No implementation | Implement after reference polars exist |
| WIND-005 | 5 | Aerodynamic benchmark/CFD | S0 | None | No evidence | Compare published benchmark |
| PMSG-001 | 6 | PMSG dq model | S4 | `pmsg.py`, `test_pmsg.py` | Linear dq voltage/torque/copper-loss unit; peak-current convention and algebraic steady-state power balance tested; generator not validated | Source a reference generator and add rectifier interface |
| PMSG-002 | 6 | Back-EMF/torque equations | S4 | `pmsg.py`, `test_pmsg.py` | Formulae and dq power identity are software-tested; reference generator parameters and validation remain absent | Source a reference generator and perform parameterized cross-checks |
| PMSG-003 | 6 | Rectifier/DC link | S0 | None | No implementation | Implement averaged conversion |
| PMSG-004 | 6 | DC/DC converter | S0 | None | No implementation | Implement duty-ratio averaged model |
| CTRL-001 | 7 | Optimal-torque MPPT | S3/S4 | `mppt.py`, `test_mppt.py` | Below-rated gain/reference implemented; not a closed-loop controller | Add time-domain controller and dynamic tracking tests |
| CTRL-002 | 7 | PI/control stability | S0 | None | No controller | Add reproducible time-domain tests |
| SYS-001 | 8 | Mechanical-electrical coupling | S0 | None | Independent modules absent | Define common interface |
| SYS-002 | 8 | Integrated energy balance | S0 | None | No coupled simulation | Implement staged power-flow scenario |
| SYS-003 | 8 | Integrated optimization | S0 | None | No system objective | Isolate design vs operating variables |
| UQ-001 | 1/8 | Uncertainty category separation | S2 | joint uncertainty modules | Numeric engine exists; physical distributions absent | Integrate source distributions |
| ML-001 | 9/advanced | Surrogate framework | S0 | None | No implementation | Use verified physics data only |
| CFD-001 | 5/advanced | CFD | S0 | None | No resource | Optional external benchmark only |
| QNT-001 | advanced | Quantum optimization | S0 | None | No hardware/dependency | Explicit simulator research only |
| EXP-001 | 9 | Magnet measurements | S1 | experimental protocol | Protocol exists; no measurements | Prepare equipment and data split |
| EXP-002 | 9 | CMG torque measurements | S0 | protocol gap | No data | Identify instrument and fixture |
| EXP-003 | 9 | Generator/thermal/wind measurements | S0 | None | No data | Define lower-cost protocol |
| API-001 | platform | Typed local and public calculation contracts | S4 | `local_platform.py`, `contracts.py`, `web_laboratory.py`, `api/v1/` | Versioned bounded field-map and single-ring Halbach POST contracts share the canonical engine; local contract remains separate | Maintain parity tests and contract docs |
| API-002 | platform | Job provenance | S2 | local platform SHA-256 | Jobs in memory, artifacts limited | Add immutable snapshot metadata |
| API-003 | platform | Bounded Vercel calculation functions | S4 | `api/`, `vercel.json`, `web_laboratory.py`, `test_vercel_laboratory.py` | Health and retained fixed preview plus strict field/Halbach POST handlers; no external deployment or WAF verification | Verify existing Vercel project/history and configure route rate limits before any public Preview |
| UI-001 | platform | Spatial field visualization | S3/S4 | `public/`, `api/v1/field.py`, `test_web_laboratory.py` | Browser submits real finite-prism requests, plots returned field magnitude and exposes B components, units and JSON export | Browser-rendered cross-device inspection and hosted parity |
| UI-002 | platform | Public homepage and scientific workspaces | S3/S4 | `public/index.html`, `public/app.js`, `public/styles.css` | Responsive homepage, field lab, bounded single-ring local optimizer and evidence/methods section; no fabricated live results | Verify deployment, accessibility and mobile behavior in browser |
| WEB-001 | platform | Safe public deployment | S1 | `MITHALBACH_DEPLOYMENT_GUIDE.md`, `MITHALBACH_EXTERNAL_VERIFICATION.md` | Vercel CLI is authenticated, but the available team lists no projects/deployments; no WAF policy, deployment, or public URL verified; first deployment may be Production | Owner identifies/grants access to the existing project and confirms Preview eligibility, usage limits and WAF policy |
| DOC-001 | 9 | Master control documents | S3/S4 | `docs/project/*` | Updated roadmap, gap/state/evidence records and web/API/security/deployment contracts; refresh with final test results | Keep status synchronized with verified evidence |
| VFY-001 | 1/9 | High-precision Newell verification | S5 | `test_newell_demagnetization.py` | Optional `mpmath` extra installed; 10 Newell tests passed, including two 70-digit/far-field checks | Retain numerical evidence boundary; no experimental validation |
