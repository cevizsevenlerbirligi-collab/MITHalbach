# MITHalbach project state snapshot

**Snapshot date:** 2026-11-27  
**Evidence status:** research design + software prototype; no completed physical validation.

## Research identity
MITHalbach is a model-reliability and transferability study for permanent-magnet magnetic-field prediction, followed by multi-magnet and variable-angle Halbach application. It is not merely an angle optimizer or a visualization project.

## Core question
Can a low-parameter physically interpretable field model calibrated on a real magnet A predict independent locations of A and transfer to a second magnet B without parameter refitting, within the actual measurement system's uncertainty? After this is established, can single-magnet predictions be vector-superposed to predict multi-magnet measurements and support a robust Halbach design?

## Hypothesis hierarchy
- H1 primary: calibration on A plus frozen parameters yields acceptable independent A prediction and no-refit B transfer under a criterion declared before evaluation.
- H0: at least one required independent stage fails that criterion.
- H2 conditional application: after single-magnet and two-magnet gates pass, variable angles improve a declared multi-objective field-performance trade-off relative to a defined baseline, without unacceptable sensitivity to tolerances.

## Research sequence and status
| Gate | Required evidence | State on 2026-11-27 |
|---|---|---|
| 1. Measurement/model definition | Coordinate system, units, geometry, sensor and uncertainty specifications, background protocol, equations | Design defined; actual sensor/specimen inventory must be reconfirmed |
| 2. A calibration | Real A measurements, calibration-only fit, saved parameter provenance | Not performed |
| 3. A held-out validation | Untouched A validation points, residual maps and predeclared criterion | Not performed |
| 4. B transfer | Independently characterized B, frozen A parameters, strict/shared tests | Not performed |
| 5. Two-magnet superposition | Separate B1 and B2 measurements plus combined measurement at identical points | Not performed |
| 6. Halbach application | Final geometry, objective volumes, optimization, uncertainty/tolerance study and experimental check | Preliminary concept only |

## Physical and geometric design notes
- Permanent-magnet field depends on geometry, magnetization magnitude/direction, observation location, material state and coordinate registration.
- Dipole model is the first analytical baseline. It is expected to be most defensible in the far field; near-field validity must be established empirically and against a finite-size model.
- Finite-size field integral is part of the theoretical formulation, but no finite-prism solver is currently implemented in v0.1.
- Earlier Halbach pre-design: two parallel coaxial rings, 8 cubic magnets per ring, 16 total; cube edge 10 mm; ring radius approximately 40 mm; axial center separation approximately 60 mm; each magnet angle theta_i independently variable. All are planning values, not final measured dimensions.
- Earlier nominal material assumptions: N52, Br approximately 1.45 T, cube volume 1e-6 m^3 and dipole moment approximately 1.15 A m^2. These are theoretical planning estimates only. Real Br and moment have not been measured.

## Calibration parameterization in v0.1
The first engine estimates the three Cartesian components of the dipole moment vector by linear weighted least squares, assuming the magnet center is independently known and fixed. It does not fit the center, sensor alignment, background field or magnet geometry. This narrow parameterization reduces confounding but makes accurate independent center/coordinate characterization essential.

The fit uses the dipole model design matrix and optional component standard uncertainties. A rank-deficient design is rejected. The design-matrix condition number is reported as a diagnostic. This is a software starting point, not a claim that the dipole is the final physical model.

## Transfer semantics in v0.1
- Strict mode holds the fitted moment magnitude from A fixed and uses B's independently measured center and direction.
- Shared mode holds A's effective magnetization magnitude |m_A|/V_A fixed and scales it by B's independently measured volume; B's center and direction remain independent geometric inputs.
- Neither mode refits on B.
- Both tests require a consistent global coordinate frame and correctly measured B geometry/orientation. The transfer modes answer different questions and must not be merged.

## Metrics available in v0.1
- Vector RMSE, vector MAE, magnitude RMSE.
- Component RMSE, MAE and bias.
- Maximum absolute component error.
- NRMSE normalized by measured field-magnitude range (undefined for zero range).
- Mean and maximum angular error with a configurable field floor at the metric-function level.
- Standardized component residuals, reduced chi-square, 1σ and 2σ coverage when component standard uncertainties are provided.
- Calibration design-matrix rank and condition number.
- Two-magnet vector-sum residual metrics.
- Halbach target/leakage means, integrated focus ratio eta, target relative magnitude inhomogeneity Hrel and target mean direction deviation.
- Not yet implemented: correlated covariance, Monte Carlo propagation, uncertainty maps, gradient metric, tolerance Monte Carlo, full A/B paired comparison report, finite-size model comparison and optimizer.

## Experimental measurement principles
- Use a 3-axis sensor where possible; record sensor range, resolution, accuracy, calibration and effective sensing location.
- Measure and document background field under comparable conditions.
- Use a fixed global coordinate frame; record all sensor/magnet transformations.
- Repeat measurements at each point; preserve raw readings.
- Predefine calibration and validation locations; do not reuse fit points as validation.
- Record actual magnet dimensions, mass, orientation, temperature and fixture tolerances.
- Use SI units throughout.

## Research integrity
No "first in the world" claim is approved. No synthetic output may be called measured. No calibration fit may be called validation. No B parameter adjustment may be hidden inside a transfer test. A nonzero two-magnet residual is not automatically a failure of Maxwell's superposition principle; fixture error, specimen state and registration must be investigated. Halbach optimization is blocked until the preceding validation gates are supported.

## Current software release
MAE v0.1 is a local Python command-line prototype. It ingests a measurement CSV, fits a dipole moment from A calibration rows, evaluates held-out data and performs strict/shared B transfer without refitting. It also includes standalone vector superposition and Halbach region metric functions. Synthetic tests validate software behavior only. They do not validate the physical model.
