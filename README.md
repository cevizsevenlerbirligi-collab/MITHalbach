# MITHalbach
## Experimental calibration, transferability and Halbach application of permanent-magnet field models

**Project status:** research design and analysis-engine foundation. No experimental validation is claimed yet.

MITHalbach investigates whether a physically interpretable magnetic-field model calibrated on one real permanent magnet can predict independent measurements of that magnet and transfer to another magnet and multi-magnet arrangements **without refitting**. Variable-angle Halbach optimization is a downstream application, not a substitute for validating the field model.

## Primary research question

Can a low-parameter model of a finite permanent magnet, calibrated on magnet A, predict (i) held-out positions of A, (ii) a second magnet B without parameter refitting, and (iii) multi-magnet fields through vector superposition, with residuals compatible with the measurement system's uncertainty?

### Hypotheses

- **H1 (primary):** After calibration on A, a physically meaningful parameter set can predict independent positions of A and transfer to B without refitting, within a pre-registered, uncertainty-aware acceptance criterion.
- **H0:** The frozen model does not meet that criterion on independent measurements.
- **H2 (application):** Once the field model and superposition stage pass their validation gates, a variable-angle Halbach arrangement can improve a predeclared multi-objective trade-off (target field, target homogeneity, leakage field and tolerance robustness) against a clearly specified baseline under identical geometry and constraints.

H1 is the scientific backbone. H2 is conditional on the earlier gates. A failed hypothesis is a valid scientific result if the method and evidence are sound.

## Current scientific status

| Item | Current status | Meaning |
|---|---|---|
| Research question and staged protocol | Defined | Research design exists |
| Dipole equation and physical rationale | Defined | Analytical baseline, far-field approximation |
| Finite-size model | Formulation selected, implementation pending | Must be implemented and independently checked |
| A calibration / held-out validation | Not performed | No real measurement results |
| B no-refit transfer | Not performed | No transfer claim |
| Two-magnet superposition test | Not performed | No multi-magnet claim |
| Halbach optimization and experimental validation | Not performed | Preliminary geometry only |
| Measurement uncertainty budget | To be populated from actual instrument and fixture specifications | No assumed instrument precision |

## Dependency gates

1. **Gate 1, measurement and model definition:** coordinate frames, units, magnet geometry/orientation, sensor specifications, background-field procedure and model equations documented.
2. **Gate 2, A calibration:** fit parameters using only rows marked `calibration`; preserve raw data and fit provenance.
3. **Gate 3, A independent validation:** evaluate only pre-separated `validation` rows. No refitting on validation data.
4. **Gate 4, B transfer:** freeze A's fitted parameters; test B in strict and shared-physical-input modes. No B refit.
5. **Gate 5, two-magnet test:** measure magnet 1 alone, magnet 2 alone, then both together; compare measured combined vector field with the vector sum.
6. **Gate 6, Halbach application:** optimize only after previous gates pass; quantify uncertainty and tolerance robustness.

A gate is not passed merely because code executes. Each gate needs actual measurements, a documented protocol, predeclared acceptance rules and inspectable outputs.

## Physical model baseline

For a point dipole with moment vector \\(\\mathbf m\\), centered at \\(\\mathbf r_0\\), at an observation point \\(\\mathbf r\\):

\\[
\\mathbf B(\\mathbf r)=\\frac{\\mu_0}{4\\pi R^3}
\\left[3(\\mathbf m\\cdot\\hat{\\mathbf R})\\hat{\\mathbf R}-\\mathbf m\\right],
\\quad \\mathbf R=\\mathbf r-\\mathbf r_0.
\\]

The dipole is a baseline, especially at distances large relative to magnet dimensions. It is not assumed valid in the near field. The dimensionless ratio \\(L/R\\) and measured residuals should be used to describe its domain of validity; a rule such as `R > 3L` is only a rough planning heuristic, not a universal guarantee.

For a uniformly magnetized finite body, a volume representation is:

\\[
\\mathbf B(\\mathbf r)=\\frac{\\mu_0}{4\\pi}
\\int_{V'}\\frac{3[\\mathbf M(\\mathbf r')\\cdot\\hat{\\mathbf R}]\\hat{\\mathbf R}-\\mathbf M(\\mathbf r')}{R^3}\\,dV'.
\\]

Possible implementations include a verified rectangular-prism closed form, equivalent surface-charge integration, or converged numerical volume integration. Any numerical integration must include mesh-convergence tests and an independent cross-check. This repository's first executable model is the dipole baseline only; the finite-size solver is explicitly pending.

## Calibration and validation rules

- Raw measurements are immutable evidence. Processed data must be reproducible from raw data and recorded transformations.
- Split measurement locations before fitting. A row may have exactly one role: `calibration`, `validation` or `test`.
- Never report calibration fit error as independent predictive performance.
- Fit only on A calibration rows. Keep A validation and B test rows untouched until evaluation.
- Freeze the parameter file before B transfer. Do not update it using B measurements.
- Use vector components in a common coordinate frame. Do not add field magnitudes when applying superposition.
- Record instrument, probe, calibration status, repeat count, background field, temperature, coordinate transforms and geometry.
- Pre-register acceptance thresholds before inspecting final validation/transfer results. The software deliberately does not invent a universal pass threshold.

## Core metrics

For residual vectors \\(\\mathbf e_i=\\mathbf B_{pred,i}-\\mathbf B_{meas,i}\\):

- **Vector RMSE:** \\(\\sqrt{N^{-1}\\sum_i\\|\\mathbf e_i\\|^2}\\), tesla.
- **Component RMSE / MAE / bias:** reported separately for \\(B_x,B_y,B_z\\).
- **Vector MAE:** mean of \\(\\|\\mathbf e_i\\|\\).
- **Maximum component error:** detects worst component deviation.
- **NRMSE:** vector RMSE divided by the measured field-magnitude range; undefined if the range is zero.
- **Angular error:** angle between measured and predicted vectors, excluding points below a documented magnitude floor.
- **Uncertainty-normalized residual:** component residual divided by its stated standard uncertainty.
- **Reduced chi-square:** \\(\\chi^2_\\nu=\\sum(e_{ij}/\\sigma_{ij})^2/\\nu\\), only meaningful when uncertainty inputs and degrees of freedom are justified.
- **1σ / 2σ coverage:** fraction of components whose standardized residual magnitude is within 1 / 2. This is diagnostic, not a stand-alone proof of model adequacy.

For transfer, report A held-out error and B no-refit error side by side. Also report their difference and normalized/uncertainty-aware metrics. A raw error difference alone can mislead if field scales or uncertainties differ.

## Transfer protocols

1. **Strict moment transfer:** carry the calibrated moment magnitude from A unchanged; use B's independently measured orientation and center as geometric inputs. No parameter optimization on B.
2. **Shared-model physical-input transfer:** carry the calibrated effective magnetization \\(M_{eff}=|m_A|/V_A\\); multiply by B's independently measured volume and use B's independently measured orientation and center. No parameter optimization on B.

These answer different questions and must be reported separately. The first tests direct moment transfer; the second tests model transfer when independently measured physical inputs are supplied. If the actual material state differs, the shared-input assumption may fail and must be discussed, not silently corrected by fitting B.

## Multi-magnet superposition

Under the applicable linear-field assumptions:

\\[
\\mathbf B_{1+2}(\\mathbf r)=\\mathbf B_1(\\mathbf r)+\\mathbf B_2(\\mathbf r).
\\]

Measure each magnet alone and then both together in the same coordinate system and geometry. Define the interaction/consistency residual:

\\[
\\Delta\\mathbf B(\\mathbf r)=\\mathbf B_{meas,1+2}(\\mathbf r)-
[\\mathbf B_{meas,1}(\\mathbf r)+\\mathbf B_{meas,2}(\\mathbf r)].
\\]

A nonzero residual does not automatically falsify superposition. Investigate remanence/operating-point changes, fixture displacement, coordinate errors, sensor drift and model assumptions.

## Halbach preliminary design (not validated)

An earlier pre-design considered two coaxial parallel rings with 8 cubic magnets per ring (16 total), nominal cube dimensions 10×10×10 mm, ring radius about 40 mm and axial ring-center separation about 60 mm. Each magnet orientation \\(\\theta_i\\) is an optimization variable. These are planning values only, not a final or experimentally validated geometry. Nominal N52 \\(B_r\\approx1.45\\,T\\), volume \\(10^{-6}\\,m^3\\), and moment \\(m\\approx1.15\\,A\\cdot m^2\\) are theoretical estimates, not measured specimen properties.

Candidate Halbach metrics:
- target-region mean field \\(\\langle|B|\\rangle_t\\);
- leakage-region mean field \\(\\langle|B|\\rangle_l\\);
- focus ratio \\(\\eta=\\int_{V_t}|B|dV/\\int_{V_l}|B|dV\\), with both volumes explicitly defined;
- relative magnitude inhomogeneity \\(H_{rel}=\\sigma_{|B|,t}/\\langle|B|\\rangle_t\\);
- vector-direction variation, reported separately from magnitude homogeneity;
- field gradient, with numerical differentiation/noise sensitivity documented;
- sensitivity to angle, position and assembly tolerances.

Do not optimize a single ratio in isolation. Report absolute target field, leakage, homogeneity and robustness together. Use a Pareto analysis if objectives conflict. The target and leakage volumes, sampling grid, baseline arrangement and constraints must be fixed before optimization.

## Analysis engine (MAE) in this repository

The first implementation is a deliberately narrow, auditable foundation:
- CSV measurement ingestion with strict required columns and SI units;
- dipole design matrix and weighted/unweighted linear least-squares calibration of the moment vector;
- evaluation on a separately labeled split;
- strict and shared-input no-refit transfer;
- vector/component error, angle and uncertainty diagnostics;
- JSON output with model and provenance metadata;
- unit tests using generated synthetic data only.

It does **not** yet implement the finite-prism solver, raw instrument acquisition, uncertainty propagation by Monte Carlo, two-magnet workflow, Halbach optimizer, or an interactive dashboard. Those are future stages and must not be represented as complete.

## Repository layout

- `docs/`: research protocol, metrics, data dictionary and roadmap.
- `config/`: example magnet metadata (planning placeholders only).
- `src/mithalbach/`: analysis engine.
- `tests/`: deterministic unit tests using synthetic data.
- `data/templates/`: empty measurement template. Real raw data must be stored separately and never overwritten.
- `results/`: generated reports (not committed until backed by actual or clearly labeled synthetic data).

## Quick start

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

Fit A using calibration rows only:

```bash
python -m mithalbach.cli fit --data data/measurements.csv --magnet-config config/magnets.example.json --magnet-id A --out results/calibration_A.json
```

Evaluate A's held-out validation rows:

```bash
python -m mithalbach.cli evaluate --data data/measurements.csv --params results/calibration_A.json --magnet-id A --split validation --out results/A_validation.json
```

Transfer to B without refitting:

```bash
python -m mithalbach.cli transfer --data data/measurements.csv --params results/calibration_A.json --magnet-config config/magnets.example.json --target-magnet-id B --mode strict --split test --out results/B_strict_transfer.json
python -m mithalbach.cli transfer --data data/measurements.csv --params results/calibration_A.json --magnet-config config/magnets.example.json --target-magnet-id B --mode shared --split test --out results/B_shared_transfer.json
```

The example magnet configuration is a schema/template, not evidence about actual magnets. Replace its geometry and direction with independent measurements before using it scientifically.

## Evidence labels

Use only these labels in records and reports:
- `THEORETICAL`: derived from a stated physical model or literature value.
- `SIMULATED`: generated by code, with code/config/version recorded.
- `MEASURED`: obtained from an instrument with raw data and conditions preserved.
- `FITTED`: estimated from a declared calibration subset.
- `VALIDATED`: evaluated on untouched independent data under a predeclared protocol.
- `PLANNED`: intended but not performed.
- `UNKNOWN`: not yet established.

A fitted result is not automatically validated. A simulated result is not measured evidence.

## Research integrity and engineering rules

1. No fabricated measurements, results, instrument specifications or literature novelty claims.
2. No hidden refitting on validation or transfer data.
3. Keep raw data immutable; every derived file must point to its source and transformation.
4. SI units internally: metres, tesla, cubic metres, radians.
5. State assumptions and coordinate transforms explicitly.
6. Keep model complexity justified by independent predictive improvement, not calibration fit alone.
7. Record uncertainty and limitations; do not choose thresholds after seeing outcomes.
8. Failed tests and negative results remain in the research record.
9. A software test passing proves code behavior on its test case, not physical validity.
10. Advance to the next gate only when its evidence requirements are met.

## Provenance

The initial repository specification consolidates the MITHalbach research-scope and experimental-validation documents dated 7 and 22 November 2026 and prior project decisions. Those documents describe a research design, not completed experiments. Any later change to a hypothesis, metric, model or protocol must be recorded in the changelog with a reason.
