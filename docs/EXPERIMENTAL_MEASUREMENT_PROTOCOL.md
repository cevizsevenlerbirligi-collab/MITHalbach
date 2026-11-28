# MITHalbach Experimental Measurement Protocol

**Status:** Protocol specification. No laboratory measurement is implied by this document.
**Scope:** Single magnet A calibration/validation, independent magnet B transfer, isolated/combined multi-magnet measurements and selected Halbach validation.

## 1. Experimental objective

Produce traceable magnetic-field vector measurements with sufficient geometric, instrumental and repeatability metadata to evaluate a frozen finite-magnet field model. The experiment must distinguish model error from sensor uncertainty, probe registration, background field, specimen variation and fixture effects.

## 2. Before the measurement session

### 2.1 Specimen record
- Assign immutable specimen ID; do not reuse A/B labels for different physical magnets.
- Record manufacturer, grade, lot and nominal remanence only when supported by a label or datasheet.
- Measure all three dimensions at multiple locations; record instrument, resolution, calibration and uncertainty.
- Record visible defects, coating, chamfers, corrosion, damage and previous thermal/mechanical history if known.
- Establish magnetization direction using a documented procedure; do not infer it solely from a field map that will later be used to validate the model.
- Record temperature and storage/handling conditions.

### 2.2 Sensor and instrument record
- Record gaussmeter/teslameter manufacturer, model, serial number, probe type and axis configuration.
- Archive calibration certificate or manufacturer specification and its date.
- Record range, resolution, stated accuracy, zero stability and temperature coefficient when available.
- Identify the effective sensing point relative to the probe housing using a documented offset and uncertainty.
- Record probe-axis alignment and the transformation from probe frame to global frame.
- Confirm that expected fields remain within the instrument's linear operating range.
- Record warm-up, zeroing and calibration-check procedure.
- Never substitute display resolution for measurement uncertainty.

### 2.3 Coordinate system and fixture
- Define a right-handed global coordinate frame and publish its origin and axis directions.
- Define the magnet body frame and its transformation to the global frame.
- Define the probe effective sensing-point coordinates, not merely the outside surface of the probe.
- Measure fixture translations, rotations and repeatability.
- Prefer non-magnetic fixture materials and test for fixture-induced field distortion.
- Record all transformations, units and uncertainty sources.
- Check collision and minimum-clearance constraints before moving the probe.

## 3. Background and repeatability controls

1. Measure background field with the magnet removed while keeping probe, fixture, cables and nearby equipment in the same configuration.
2. Repeat background measurements before and after a measurement block to detect drift.
3. Record nearby magnetic objects, motors, current-carrying conductors, steel structures and moving equipment.
4. Repeat selected positions without moving the magnet to estimate short-term repeatability.
5. Repeat selected positions after removing and replacing the specimen to estimate repositioning variability.
6. Record failed readings and instrument overloads. Never delete them silently.
7. Do not subtract a single background vector from all readings unless the background is demonstrably stable and the method is documented.

## 4. Single-magnet spatial sampling design

### 4.1 Sampling coverage
- Define the intended model-validity region before collecting data.
- Include multiple distances from the magnet, not only a single plane or radius.
- Sample off-axis positions to expose directional and geometric errors.
- Include symmetry-related positions where practical.
- Avoid placing the effective sensing point on or inside the idealized magnet surface for an exterior-field model.
- Increase sampling density near regions with large predicted gradients, while accounting for probe volume averaging and positioning uncertainty.
- Include a subset of repeated points distributed across the measurement session.

### 4.2 Sampling plan freeze
Before looking at model residuals, archive the point plan, coordinate frame, intended splits, measurement order and acceptance criteria. If adaptive sampling is needed, record the trigger and ensure final test points remain untouched by fitting and model selection.

### 4.3 Split discipline
- Calibration, validation and test roles are assigned before fitting.
- Keep spatially adjacent or repeated readings grouped where random row splitting would create leakage.
- Do not use final test points for parameter fitting, optimizer tuning, threshold selection or feature selection.
- If a protocol change is required, version it and explain whether the affected observations remain eligible for their original split.

## 5. Measurement sequence

For each point:
1. Move to the planned effective sensing-point coordinate.
2. Allow the instrument and mechanical stage to settle according to a recorded stabilization rule.
3. Record Bx, By and Bz in tesla, timestamp, point ID, specimen ID, sensor state and actual stage coordinates.
4. Record repeated readings where required by the preregistered repeat plan.
5. Record temperature and any observed disturbance or movement.
6. Preserve raw instrument output before background correction or aggregation.

Store raw data separately from corrected/derived data. Every transformation must have a versioned procedure and output checksum.

## 6. Uncertainty budget

Build an uncertainty budget with separate entries for:
- sensor calibration and accuracy;
- resolution/quantization;
- repeatability and short-term noise;
- zero drift and background subtraction;
- probe sensing-point offset;
- probe-axis alignment;
- stage position and angular repeatability;
- magnet dimensions and edge/shape deviations;
- magnetization direction;
- specimen repositioning;
- temperature and environmental effects;
- probe spatial averaging or active volume where known.

For every term, record distribution, standard uncertainty, source, coverage factor if applicable, correlations and whether it is common-mode or point-specific. Avoid double counting. Correlated effects must be represented with covariance or a documented conservative bound. If the distribution is unknown, state the assumption and perform sensitivity analysis rather than presenting it as measured.

## 7. Data integrity and metadata

Each raw record must include at least:
- immutable measurement ID;
- specimen ID;
- timestamp with timezone or UTC convention;
- raw field components and units;
- planned and actual effective sensing-point coordinates;
- probe and instrument identity;
- coordinate-frame transformation/version;
- temperature;
- background measurement reference;
- split assignment and protocol version;
- status flags and operator notes.

Archive raw files read-only where possible and calculate SHA-256. Corrected data must be a separate derivative with a documented transformation and a link to the raw hash. Never replace raw values with rounded, filtered or background-subtracted values.

## 8. Magnet A calibration and held-out prediction

1. Verify A metadata and uncertainty budget before fitting.
2. Fit only the frozen calibration split.
3. Inspect identifiability, rank, singular values, condition number and parameter correlations.
4. Freeze parameter artifact, code revision, configuration and hashes.
5. Evaluate validation data without refitting.
6. Inspect vector residuals, component bias, spatial structure, distance dependence and uncertainty coverage.
7. Open the final test split only after model choice and acceptance thresholds are frozen.
8. Report all deviations and failed checks.

## 9. Magnet B no-refit transfer

1. Characterize B independently using the same metrology standard as A.
2. Do not calibrate B using the field data intended for transfer evaluation.
3. Select strict or shared transfer hypothesis before examining B residuals.
4. Apply the frozen A parameter artifact and documented B metadata only.
5. Evaluate B untouched observations and uncertainty-aware criteria.
6. Report negative transfer results without refitting to rescue the hypothesis.

## 10. Two-magnet superposition experiment

1. Characterize and measure magnet 1 alone.
2. Characterize and measure magnet 2 alone.
3. Record their relative positions, rotations, separation and uncertainties.
4. Register the same probe coordinates for the individual and combined configurations.
5. Measure both magnets together without changing the probe coordinate frame.
6. Predict the combined vector field by summing individual field predictions before examining combined-field residuals.
7. Compare vector components and uncertainty, not magnitude alone.
8. Investigate specimen-state changes, mutual demagnetization, fixture distortion, probe registration and background drift if discrepancies exceed the preregistered criterion.

## 11. Halbach assembly and validation

- Freeze the optimized geometry and predicted field map before assembly.
- Record each magnet's measured position and orientation after assembly.
- Record assembly tolerances, gaps, angular errors and fixture deformation.
- Register the probe coordinate system to the Halbach global frame.
- Measure background and repeatability controls in the assembled configuration.
- Acquire field data at predeclared target and leakage points, plus spatial diagnostic points.
- Evaluate target field, leakage, focus ratio, homogeneity, direction deviation and gradient using the same definitions as the simulation.
- Compare measured results with the frozen prediction and uncertainty budget.
- Preserve the actual assembled geometry; do not silently substitute nominal CAD geometry for measured placement.

## 12. Data rejection and deviations

Reject or flag a reading only under a predeclared rule, such as instrument overload, communication failure, documented stage collision or missing coordinate metadata. Preserve the raw record and rejection reason. A large model residual is not a valid reason to discard a point.

Any deviation from the protocol must include date/time, reason, affected records, impact on split eligibility and approval. Never silently repair a data file.

## 13. Required outputs after a session

1. Raw immutable data files and SHA-256 hashes.
2. Specimen and instrument records.
3. Coordinate frame and transformation records.
4. Background and repeatability records.
5. Uncertainty budget with covariance assumptions.
6. Point plan and split manifest.
7. Protocol deviations and rejected-reading log.
8. Operator notes and session summary.
9. A machine-readable derived dataset only after raw-data archival.
10. A Markdown experiment report linking all artifacts.

## 14. Safety and authorization

Follow laboratory rules for strong magnets, pinch hazards, electronic equipment and medical devices. Do not move heavy or brittle magnet assemblies without suitable fixtures and supervision. The protocol does not authorize access to a laboratory or use of instruments.

## 15. Acceptance boundary

A measurement session is not model validation by itself. Validation requires a frozen prediction, untouched observations, a justified uncertainty budget, preregistered criteria and traceable analysis. Physical Halbach validation requires the assembled configuration and measured geometry to be included.

**Current status:** Protocol drafted. No specimen measurement or laboratory execution is claimed.