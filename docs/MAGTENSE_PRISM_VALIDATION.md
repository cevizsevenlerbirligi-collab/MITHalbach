# Independent prism-field comparison with MagTense

## Purpose

This optional validation harness compares the MITHalbach cell-centred finite-prism recoil result against MagTense's analytical rectangular-prism demagnetization-field implementation.

The two implementations use the same magnetostatic physics but different numerical constructions:

- MITHalbach constitutive solve: Newell's analytical receiver-cell volume-averaged tensor.
- MITHalbach point diagnostic: six-face magnetic surface-charge integration with Gauss-Legendre quadrature, evaluated at cell centres.
- MagTense point diagnostic: analytical point field from `get_H_field` with `tile_type=2`.
- MagTense volume-average reference: `get_demag_tensor` with `tile_type=8` and explicit `obs_size` equal to each receiving cell's dimensions.

This is an independent implementation cross-check, not a different physical model and not an experimental measurement. Pointwise and receiver-volume-averaged fields are different observables and are compared in separate report sections. Tensor and energy cross-checks use the receiver-volume-averaged definition; the cell-centre field comparison uses point-to-point values only.

## Install

Use Python 3.12 or newer. MagTense publishes Python wheels for Python 3.12, 3.13 and 3.14, including its compiled Fortran core.

```powershell
python -m pip install -e ".[magtense-validation,verification]"
```

MagTense is optional and is not part of the base MITHalbach runtime dependencies.

## Run

One-cell cubic self-demagnetization:

```powershell
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 10 10 10 --subdivisions 1 1 1 --quadrature-order 16 --output artifacts\magtense-validation\cube-1x1x1.json
```

Interacting 2×2×2 cubic cells:

```powershell
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 10 10 10 --subdivisions 2 2 2 --quadrature-order 16 --output artifacts\magtense-validation\cube-2x2x2.json
```

A non-cubic example within the 64-cell production cap:

```powershell
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 20 20 4 --subdivisions 4 4 2 --quadrature-order 16 --output artifacts\magtense-validation\thin-4x4x2.json
```

The output JSON uses schema version 3 and records the MagTense version, runtime provenance, fixed material fixture, cell geometry, separate pointwise and receiver-volume-averaged field comparisons, full tensor and energy cross-checks, easy-axis projection differences, and MITHalbach constitutive residual. It also includes the discrete recoil-system direct/iterative magnetization difference, linear-system residual, condition number, interaction-matrix reciprocity defect, exact self-factor error, and fixed-point spectral-radius diagnostics.

The script refuses to overwrite an existing output file. Use a new filename for each run.

## Comparison definition

Two distinct comparisons are reported:

1. **Point-to-point:** MITHalbach sums its finite-prism surface-charge field at each cell centre and removes the target cell's own \(+\mathbf M\) contribution from \(\mathbf B/\mu_0\). MagTense uses `get_H_field` with point-evaluated tiles. Both use identical prescribed cell magnetizations and coordinates.
2. **Volume-average-to-volume-average:** MITHalbach reconstructs \(\mathbf H_{avg}=\mathbf B_{internal}/\mu_0-\mathbf M\) from its Newell constitutive solve. MagTense uses `get_demag_tensor` with `tile_type=8` and `obs_size` set to each receiving cell's dimensions. Both use the same prescribed cell magnetizations.

The point-minus-volume-average diagnostic also uses the same prescribed magnetization on both sides. The independent MagTense recoil fixed-point solution is reported separately and is never mixed into this same-\(\mathbf M\) discretization comparison.

For a single cubic cell at its centre, the analytic self-demagnetizing reference is `H = -M/3`. The script reports separate absolute errors for both MITHalbach and MagTense against this reference, after subtracting the applied external field.

## Limits

- Current script covers a uniformly subdivided rectangular prism, common easy-axis recoil law, and cell-centred collocation.
- The selected N50 fixture uses (B_r=1.415\,T) and (mu_{rec}=1.05), a provisional selected midpoint, not a measured specimen.
- No hysteresis knee, irreversible demagnetization, thermal feedback, steel, rotor coupling, or Maxwell-stress torque is included.
- Agreement between the two field kernels does not prove mesh convergence of the piecewise-uniform magnetization representation.
- No FEM or experimental validation is claimed.
- The production cell-count hard cap remains 64. High-cell diagnostics are separate and must not be passed to the production API.

## Evidence status

The harness and CI workflow are implemented. Scientific comparison results remain pending until the optional dependency is installed and the workflow or local run produces JSON artifacts. Do not infer a pass from successful installation or script completion alone.


## Exact one-cell rectangular-prism self-field check

For a single uniformly magnetized rectangular cell evaluated at its centre, the
analytic diagonal demagnetizing factors are

\[
N_x=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{bc}{a\sqrt{a^2+b^2+c^2}}\right),
\quad
N_y=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{ac}{b\sqrt{a^2+b^2+c^2}}\right),
\quad
N_z=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{ab}{c\sqrt{a^2+b^2+c^2}}\right).
\]

They satisfy \(N_x+N_y+N_z=1\). With the current harness's local +z
magnetization, the expected self-demagnetizing field is
\(\mathbf H_d=-N_z\mathbf M\). The harness now reports all three factors
and compares both implementations against this exact centre reference for
every one-cell rectangular geometry, not only cubes. This remains a pointwise
kernel check, not a proof of multi-cell mesh convergence or continuous-domain
accuracy.


**Analytical reference:** F. L. Durhuus, A. R. Insinga and R. Bjørk, “Exact demagnetisation field for periodic one-dimensional array of rectangular prisms,” *Journal of Physics D: Applied Physics* 59 (2026) 485003, DOI: [10.1088/1361-6463/aec45e](https://doi.org/10.1088/1361-6463/aec45e), Eqs. (20)–(21). Evaluating their point demagnetization tensor at the prism centre gives the three factors above. This is a pointwise centre tensor, not Aharoni's magnetometric volume-average factor (1998).


## Per-source-cell field decomposition

The optional `--decompose-sources` mode computes the contribution of every
source cell at every target cell centre, independently in both implementations.
It excludes the applied external field from each source contribution and
reports (a) each source-target vector pair, (b) the sum-reconstruction residual
for each solver, and (c) source-resolved RMS and maximum component differences.
The mode makes up to one additional MagTense call per source cell and is
therefore opt-in. It is intended for small cases such as 2×2×2, not routine
large sweeps.

Example:

```powershell
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 10 10 10 --subdivisions 2 2 2 --quadrature-order 24 --decompose-sources --output artifacts\magtense-validation\cube-2x2x2-source-decomposition.json
```

A low total-field residual alone can hide cancellation between source-cell
errors. The per-source comparison exposes that failure mode. It remains a
prescribed-magnetization kernel comparison; it does not independently solve
MagTense's material fixed point.


## Solver-output contract checks

Before constructing MagTense tiles, the harness now validates the solver result as a strict numerical contract:

- exactly prod(subdivisions) finite cell centres;
- one finite positive three-component cell-dimension vector equal to dimensions_m / subdivisions;
- one finite normalized global easy-axis vector;
- one finite scalar magnetization value per cell;
- one finite three-component internal-induction vector per cell.

Malformed or inconsistent solver output is rejected before any MagTense object is created. Mocked regression tests cover wrong cell counts and cell-dimension/mesh mismatches. These are interface-integrity tests only; they do not establish field-kernel accuracy.

## Cell-dimension shape contract

The recoil solver returns one three-component cell-size vector because all
uniformly subdivided cells have the same dimensions. The comparison harness
expands that vector explicitly to an \(N_{cells}\times3\) array when
constructing the multi-tile MagTense object, and supplies a \(1\times3\)
size array for each single-source tile in source-decomposition mode. The
MITHalbach prism kernel receives the original three-component vector for
every source cell. Mocked regression coverage asserts these shapes; this
checks API plumbing only and does not replace a run against MagTense itself.


The explicit per-tile shape follows the upstream MagTense Tiles.size
setter, which stores geometry as an (n_tiles, 3) array and broadcasts a
single flat three-vector only when the setter receives that exact flat form.
The harness now avoids relying on that broadcast special case. See the
upstream implementation at
https://github.com/cmt-dtu-energy/MagTense/blob/a5cd4588d30714dfa14d736d7882d7178d4cd487/python/src/magtense/magstatics.py


## Fixed external observation grid for mesh-to-mesh comparison

Every comparison case now evaluates the discretized magnet's external field on
the same 162 physical observation points for a given full-prism geometry:
three-by-three samples on each of six planes at each of three offsets, each plane offset outward by
0.02, 0.10 and 0.25 times the largest full-prism dimension. The grid is constructed from the
full physical prism dimensions and is independent of cell subdivisions.

Both implementations evaluate the same prescribed cell magnetizations:

- MITHalbach sums the finite-prism field of every source cell and converts
  exterior induction to (H=B/\mu_0);
- MagTense evaluates the complete set of source tiles at the identical
  observation coordinates;
- the same uniform applied external field is added to both results.

The JSON artifact stores the coordinates, both vector fields, their vector
RMS difference, relative RMS difference when defined, and maximum absolute
component difference. Because every observation point lies outside the full
magnet, no interior (+M) term is involved.

For the controlled non-cubic mesh pair documented in the research roadmap,
run both cases with identical physical dimensions and quadrature order:

```powershell
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 20 10 5 --subdivisions 4 2 1 --quadrature-order 16 --output artifacts\magtense-validation\noncubic-4x2x1-q16.json
python scripts/validate_prism_recoil_against_magtense.py --dimensions-mm 20 10 5 --subdivisions 8 4 2 --quadrature-order 16 --output artifacts\magtense-validation\noncubic-8x4x2-q16.json
```

The two JSON files contain exactly the same observation coordinates. Compare
their MITHalbach external fields to assess discretization change, and compare
each against its MagTense field to assess kernel agreement. Do not use the
cell-centre field RMS as a substitute for this fixed-grid comparison. The
162-point, three-offset grid is a reproducible diagnostic, not a claim that
the chosen offsets or sampling density are sufficient for every application.


## Comparing two saved validation artifacts

The companion script `scripts/compare_prism_validation_artifacts.py`
compares two JSON artifacts without rerunning either solver. It rejects
mismatched physical dimensions, temperature, applied field, material fixture,
or fixed observation coordinates.

Mesh comparison requires identical quadrature order and different subdivision
counts. Quadrature comparison requires identical subdivisions and different
quadrature orders. Both report the change in the MITHalbach and MagTense
external fields separately, plus each artifact's cross-kernel disagreement.
The stored MITHalbach-minus-MagTense vector difference is checked against the
two stored field arrays before metrics are calculated.

After generating the coarse and fine cases above:

```powershell
python scripts/compare_prism_validation_artifacts.py --mode mesh artifacts\magtense-validation\noncubic-4x2x1-q16.json artifacts\magtense-validation\noncubic-8x4x2-q16.json --output artifacts\magtense-validation\noncubic-mesh-comparison-q16.json
```

For a quadrature study at the fine mesh, generate otherwise identical
(8\times4\times2) cases at orders 12, 16 and 24, then compare adjacent
orders with `--mode quadrature`.

The comparator intentionally emits diagnostic metrics rather than PASS/FAIL.
No universal tolerance is hard-coded; acceptance thresholds must be
pre-registered against the project's field/torque error budget. It also
requires byte-for-byte identical observation coordinates so that a comparison
cannot silently use different spatial samples.


## Cell-centred magnetization comparison across nested meshes

The artifact comparator also checks the cell magnetization, not only the
external field. In mesh mode it requires the fine subdivision count to be an
integer multiple of the coarse count on every axis. It maps each fine cell to
its containing coarse cell, averages the fine-child magnetization vectors by
cell volume, and compares that average with the coarse-cell vector.

For the planned (4\times2\times1) to (8\times4\times2) pair, each coarse
cell must map to exactly eight fine children. The report includes vector RMS
difference, maximum component difference, volume-weighted mean and RMS
magnetization, and minimum/maximum magnetization magnitudes on both levels.
It rejects incomplete grids, duplicate cell locations, inconsistent cell
centres, and non-nested subdivisions.

Quadrature mode instead requires identical mesh subdivisions and compares
the cell magnetization vectors at corresponding grid locations. This keeps
mesh refinement and surface-integration refinement as separate experiments.

The dedicated validation workflow now runs the comparator's unit tests and is
triggered by changes to the comparator or its tests. The tests have not yet
been observed running successfully because the repository's recent Actions
jobs have not exposed executed step records.


The artifact comparator also verifies that the declared observation-point count
matches the stored coordinate array and that every coordinate is strictly
outside the complete physical prism. This prevents an artifact from passing
the external-field comparison while silently including interior or on-surface
points, where the field convention and singularity handling differ.


## Explicit global prism centre in comparison artifacts

Each validation artifact now records `case.center_global_m` explicitly.
The artifact comparator uses that centre when validating cell-centre grids and
when checking that all observation points lie outside the full prism. It also
requires both artifacts to use the same global centre. This removes an
implicit origin-at-zero assumption from the comparison utility, even though
the current validation harness cases remain centred at the global origin.


## Per-offset-shell field diagnostics

Each external observation point now stores its offset-shell index and its
offset fraction relative to the largest physical prism dimension. The artifact
comparator validates those labels and reports field changes and
MITHalbach-versus-MagTense disagreement separately for the 0.02, 0.10 and
0.25 offset shells. This prevents an aggregate RMS over all 162 points from
concealing a poor near-field result behind better agreement at larger offsets.

The shell-specific values remain diagnostic. They do not imply that the three
offsets represent a universal application domain or that any tolerance has
been satisfied.


## Why external prism-field convergence is not yet a torque error budget

The fixed external observation grid validates a rectangular-prism field kernel
at selected points. It is not the magnetic-gear air-gap integration contour,
so its RMS field difference cannot be converted directly into a torque
uncertainty. In particular, an RMS over arbitrary observation points does not
bound the pointwise field error on the stress surface.

For a cylindrical air-gap surface of radius (R), with the usual
magnetostatic Maxwell stress tensor in air, the axial torque is

[
T_z=\frac{R^2}{\mu_0}\int_{z_1}^{z_2}\int_0^{2\pi}
B_r(R,\theta,z)B_\theta(R,\theta,z)\,d\theta\,dz.
]

If the field error on that same contour is
(delta B_r,delta B_\theta), the exact pointwise product difference is

[
(B_r+\delta B_r)(B_\theta+\delta B_\theta)-B_rB_\theta
=B_r\delta B_\theta+B_\theta\delta B_r+
\delta B_r\delta B_\theta.
]

Therefore a conservative absolute torque-error bound is

[
|\delta T_z|\leq\frac{R^2}{\mu_0}
\int\!\int
\left(
|B_r||\delta B_\theta|+
|B_\theta||\delta B_r|+
|\delta B_r\delta B_\theta|
\right)d\theta\,dz.
]

This bound requires pointwise or suitably conservative local error bounds on
the actual torque contour. A global RMS error on the present 162-point prism
grid is insufficient. Relative torque error is also ill-conditioned near
zero-torque operating points; absolute error and sign consistency must be
reported there.

Consequently C20 acceptance must remain split into two distinct gates:

1. **Prism-kernel gate:** independent point-field agreement and mesh/quadrature
   convergence on controlled prism geometries.
2. **Application transfer gate:** field convergence on the actual magnetic
   gear air-gap stress contour, followed by torque convergence using the
   Maxwell-stress integral and an independent co-energy comparison.

No application-derived torque tolerance is assigned here. It must be derived
from the allowed system-level power/torque uncertainty and the operating
envelope, not chosen as a convenient percentage.


The comparator also validates tangential sampling on every face: each face must
contain a complete, uniformly spaced Cartesian grid spanning both tangential
prism dimensions. Balanced point counts alone are not sufficient, because a
malformed artifact could duplicate tangential coordinates while retaining the
correct number of points. A regression test rejects such a malformed grid.


## Three-level non-cubic mesh sequence within the production cap

The validation workflow now includes a three-level nested mesh sequence for a
single 20 × 10 × 5 mm prism, keeping the cell aspect ratio fixed and never
exceeding the 64-cell production cap:

| Level | Subdivisions | Cell count | Cell dimensions |
|---|---:|---:|---:|
| Coarse | 1 × 1 × 1 | 1 | 20 × 10 × 5 mm |
| Medium | 2 × 2 × 2 | 8 | 10 × 5 × 2.5 mm |
| Fine | 4 × 4 × 4 | 64 | 5 × 2.5 × 1.25 mm |

All three cases use quadrature order 16. The workflow compares the two adjacent
pairs (1→8 and 8→64) on the identical 162-point external observation grid and
compares cell-centred magnetization by nested volume averaging. The one-cell
non-cubic case also exercises the exact rectangular-prism centre
demagnetization-factor check.

This sequence gives three mesh levels and a refinement trend without changing
the physical geometry or cell aspect ratio. It is still a diagnostic study:
three levels do not automatically establish asymptotic convergence, and
acceptance remains contingent on actual executed artifacts and pre-registered
error requirements.


## Non-cubic surface-quadrature sequence

The workflow also compares a fixed one-cell 20 × 10 × 5 mm prism at
quadrature orders 12, 16, and 24. The physical prism, material fixture,
temperature, external field, and cell mesh are held fixed. Adjacent comparisons
(12→16 and 16→24) are generated by the artifact comparator.

Using one cell isolates the source-prism surface quadrature from changes in
cell subdivision and avoids the much larger pairwise interaction workload of
a 64-cell, high-order study. This is a quadrature diagnostic, not a universal
claim that order 24 is sufficient for every geometry or observation location.


## Field convention and self-field accounting

The harness compares the internal/demagnetizing field **H** in A/m, not
induction **B** in tesla.

- MITHalbach's prism kernel returns **B**. At a point inside a source prism,
  it includes the (+\mu_0\mathbf M) induction term. The harness converts
  to **H** by dividing by (mu_0) and subtracting only the target cell's
  own (mathbf M). The target cell's demagnetizing contribution and every
  other source-cell contribution remain in the result.
- MagTense `get_H_field(tiles, points)` returns the demagnetizing **H**
  field in A/m in global coordinates. The harness uses tile type 2
  (point-evaluated prism), not type 8 (`avgPrism`, which averages over the
  receiving cell volume).
- The harness does not add a MagTense uniform-field tile (type 102). It adds
  the declared external **H** vector manually and exactly once to each
  implementation. Do not add a second applied-field source without removing
  this manual addition.

These details follow the upstream MagTense TechManual:
- [Calculations / H-field and applied field](https://cmt-dtu-energy.github.io/MagTense/calculations.html)
- [Geometry / prism tile types](https://cmt-dtu-energy.github.io/MagTense/geometry.html)
- [Demagnetization field](https://cmt-dtu-energy.github.io/MagTense/micromag_demag.html)

The one-cell analytic check assumes the current workflow's identity rotation
and global +z easy axis. If the workflow is extended to rotated prisms or
other easy-axis directions, rotate the analytical demagnetization tensor and
project the expected self-field onto the actual global easy axis before
accepting those cases.


## Reproducible MagTense reference version

The optional validation extra pins `magtense==3.0.1`. This release is
published on PyPI with Python 3.12, 3.13 and 3.14 wheels. Its PyPI publishing
attestation identifies the upstream source commit
`a5cd4588d30714dfa14d736d7882d7178d4cd487`, which is also the upstream
source revision previously inspected for the `Tiles.size` API contract.
This aligns the dependency version with the source revision used in the API
audit.

- PyPI release and provenance:
  https://pypi.org/project/magtense/3.0.1/
- Upstream source revision:
  https://github.com/cmt-dtu-energy/MagTense/tree/a5cd4588d30714dfa14d736d7882d7178d4cd487

The pin makes future installations reproducible at the package-version level.
It does not replace artifact-level environment capture: every JSON result
continues to record the installed MagTense version. Platform-specific wheel
hash locking is deferred until the CI execution environment is actually
available and the corresponding wheel can be verified in a successful run.


## Runtime provenance captured in each artifact

Each JSON report now records:
- Python version and implementation;
- operating-system/platform string;
- NumPy version;
- installed MITHalbach engine distribution version;
- installed MagTense distribution version.

This makes differences between numerical artifacts auditable when the
environment changes. The CI workflow separately asserts the pinned MagTense
version before running the harness. A version string is not a complete
environment lock: wheel hashes, compiler/runtime details and runner image
identity remain additional provenance that should be captured from a
successful execution.

## MagTense licensing note

PyPI identifies MagTense 3.0.1 as GPL-3.0-or-later. It is an optional,
separately installed validation reference and is not a base dependency of
MITHalbach. Before redistributing an environment or bundle that includes
MagTense, review the upstream license obligations; do not silently package
its wheel into a MITHalbach release.


## Closed-form one-cell recoil reference with an applied field

The one-cell case admits a stronger analytical check than the zero-field cube
special case. At the prism centre, the point-demagnetization tensor is
diagonal in the prism's local principal axes:

\[
\mathbf N_c=\operatorname{diag}(N_x,N_y,N_z).
\]

For a constrained local easy-axis unit vector \(\hat{\mathbf e}\), its
effective scalar factor is

\[
N_{\mathrm{eff}}=
\hat{\mathbf e}^{\mathsf T}\mathbf N_c\hat{\mathbf e}
= N_x e_x^2+N_y e_y^2+N_z e_z^2.
\]

Let \(\mathbf R\) rotate local vectors into the global frame and let
\(\mathbf H_{\mathrm{app}}\) be the global applied field. The scalar model
uses only its easy-axis projection:

\[
H_{\mathrm{app},\parallel}
=\mathbf H_{\mathrm{app}}\cdot
(\mathbf R\hat{\mathbf e}).
\]

With \(\chi_{\mathrm{rec}}=\mu_{\mathrm{rec}}-1\), the one-cell
self-consistent recoil equation is

\[
M=\frac{B_r}{\mu_0}
+\chi_{\mathrm{rec}}
\left(H_{\mathrm{app},\parallel}-N_{\mathrm{eff}}M\right).
\]

Solving algebraically gives the exact point-centre reference for this
one-cell, scalar, linear-recoil model:

\[
M=
\frac{B_r/\mu_0+
\chi_{\mathrm{rec}}H_{\mathrm{app},\parallel}}
{1+\chi_{\mathrm{rec}}N_{\mathrm{eff}}},
\qquad
H_{\parallel}=H_{\mathrm{app},\parallel}
-N_{\mathrm{eff}}M.
\]

The added regression suite checks all six permutations of a non-cubic prism's
side lengths, an arbitrarily oriented easy axis, a rotated body, and applied
fields containing both parallel and transverse components. Reversing the
parallel applied field is checked against the same closed form.

This is deliberately a constrained scalar model: transverse applied-field
components do not rotate the magnetization, and no vector recoil, anisotropy
energy minimization, hysteresis, or irreversible knee is represented. The
tests are authored and included in the dedicated workflow; they are not
reported as passed until a runner executes them and records the test steps.

## Point-collocation versus receiving-cell volume average

A source-level review identified an important modeling limitation: the recoil solver updates each cell's constitutive law using the field evaluated at the cell centre. That is a point-collocation scheme. It is not the same observable as the field averaged over the finite receiving-cell volume.

MagTense explicitly distinguishes tile type 2 (point-evaluated prism demagnetization tensor) from tile type 8 (receiving-cell volume-averaged prism tensor).

The harness now constructs both references for the same prescribed cell magnetization and reports the point-versus-volume-average difference separately. This measures the discretization/observable gap; it is not labelled a kernel error. The type-2 comparison remains the like-for-like check for the current MITHalbach point-collocation solver. The type-8 result is a finite-volume reference for deciding whether the constitutive update should be reformulated around cell-averaged fields.

The new output section is receiving_cell_average_comparison. It stores the volume-averaged field, the difference from the point-evaluated field, RMS difference, relative RMS difference, and an explicit interpretation label. Mocked harness tests assert that both tile types are constructed and receive identical prescribed magnetization vectors. These mocks do not verify the upstream type-8 runtime API; a successful MagTense run is still required.

## Energy terminology correction

The previous output called -mu0*Vcell/2 * M.T @ K_sym @ M a demagnetizing energy. That label was too strong for a point-collocation matrix. A physically consistent discrete magnetostatic energy requires interactions averaged over the receiving-cell volume, not merely point values at cell centres.

The solver output has therefore been corrected: old demagnetizing_energy_J and demagnetizing_energy_density_J_per_m3 fields are removed; new fields are named point_collocation_quadratic_proxy_J and point_collocation_quadratic_proxy_density_J_per_m3; the interpretation explicitly says NOT_PHYSICAL_DISCRETE_ENERGY.

This diagnostic proxy may still help compare algebraic behaviour across controlled runs, but it must not be used as stored magnetic energy, a torque potential, or a thermodynamic energy result. A proper energy calculation must be based on a volume-averaged symmetric interaction operator and independently checked against field integration or co-energy differentiation.

Software commits:
- b9dd207401e99ed89ab0266c390329a198bdf810: correct point-collocation energy terminology;
- 5f1f338a5c64264cef1e72a8837c19db5dcdf1e1: add MagTense volume-average reference;
- 34e10bbea193b2fa3b1014b3609b873a62adc1bb: revise analytic test to check proxy label;
- 08d5d68518de843ace52a6975fbd9b66c89d67c7: test point and volume-average harness setup.

C20 remains OPEN. The new reference has not yet been executed against the pinned MagTense runtime in this environment.
## Independent volume-averaged constitutive fixed point

The validation harness now goes beyond evaluating tile_type=8 at the magnetization obtained from the point-collocation solver. It also solves an independent finite-volume constitutive fixed point using MagTense's analytical receiving-cell volume-averaged field and the same selected scalar linear recoil law:

    M_i = Br(T)/mu0 + (mu_recoil - 1) * dot(H_app + H_demag_avg,i, easy_axis)

The iteration uses under-relaxation 0.5, a relative constitutive residual target of 1e-9, and a maximum of 500 iterations. It fails explicitly if it does not converge. After convergence, the final field is recomputed and the constitutive residual is independently evaluated.

The artifact records the volume-averaged magnetization vector, difference from the point-collocation MITHalbach magnetization, iteration count, full residual history, final residual, relaxation and convergence flag. This is a stronger independent discretization reference because it solves the same material law with a different, analytical finite-volume demagnetization operator.

Interpretation limits:
- This is an independent numerical discretization, not an experimental validation.
- It shares the provisional material fixture and scalar recoil law with MITHalbach; it is independent in the magnetostatic field operator, not in material provenance.
- It still constrains all cells to one common easy-axis direction and does not model transverse rotation, anisotropy energy minimization, hysteresis or irreversible demagnetization.
- The point-collocation and volume-averaged solutions are not expected to be identical at finite mesh resolution. Their difference is a discretization diagnostic; mesh refinement must establish whether it decreases.
- The MagTense tile_type=8 call and fixed-point loop have not yet been observed executing successfully in CI.

The harness mock tests now check that the volume-averaged fixed point converges under a deterministic fake field operator and that its final residual meets the declared threshold. These tests validate iteration bookkeeping only, not MagTense's implementation.
## Correct MagTense receiver-volume API and Newell cross-validation

A source-code audit of MagTense's Python wrapper and Fortran bridge found that get_H_field(tiles, points) does not expose the optional receiver-volume size. The correct path is:

1. Construct source tiles with tile_type=8 (avgPrism).
2. Call get_demag_tensor(tiles, points, obs_size=receiver_cell_sizes).
3. Contract the returned source-by-point 3x3 tensor with the prescribed source-cell magnetization vectors.

The harness has been corrected to pass one explicit obs_size row per receiver point. It validates the returned tensor shape (n_sources, n_receivers, 3, 3) and rejects non-finite output. The earlier implementation that called get_H_field directly on tile_type=8 without obs_size did not establish a receiver-volume average and is superseded.

The harness now also builds MITHalbach's Newell analytical volume-averaged tensor and compares every receiver/source 3x3 block with MagTense's returned tensor. MagTense's tensor maps M to H with its demagnetizing sign; the comparison converts that sign to the Newell convention H=-N M. It reports max component error, RMS Frobenius block error, relative RMS block error, Newell reciprocity, self traces and operator eigenvalue bounds.

MagTense API source audit:
- python/src/magtense/magstatics.py: get_demag_tensor accepts obs_size and forwards it to the Fortran getNFromTiles call.
- python/FortranToPythonIO.f90: getNFromTiles forwards Obs_size to getAvgFieldFromRPT for tile_type=8.
- source/DemagField/DemagFieldGetSolution.f90: getAvgFieldFromRPT selects getAvgN_prism_3D and forwards Obs_size.
- source/TileDemagTensor/TileRectangularPrismAvgTensor.f90: analytical receiving-volume average implementation, referencing Fukushima, Nakatani & Hayashi (2002), DOI 10.1109/20.650225.

New reference: Newell, Williams & Dunlop (1993), DOI 10.1029/93JB00694. The Newell formula is implemented in src/mithalbach/newell_demagnetization.py and uses the published 27-point second-difference form with f and g auxiliary functions. The far-field expansion is activated using r_switch=(5e15*h_max^4*V_source*V_receiver)^(1/10), with equal source and receiver cell volumes in the current mesh; near-field calculations use the analytical expression. The switch is tested against 70-digit references for cubes, moderate aspect ratios, 10:1 rods and thin plates.

The comparison is independent in implementation, but both MagTense and MITHalbach represent the same ideal uniformly magnetized cuboid physics. It is not an experimental validation.
## Independent energy cross-check

The harness now evaluates the discrete demagnetizing energy twice:

- Newell: E = (mu0/2) * Vcell * sum_ij M_i dot (N_ij @ M_j).
- MagTense: E = -(mu0/2) * Vcell * sum_i M_i dot H_demag_avg,i, where H_demag_avg is obtained from the independently returned MagTense volume-averaged tensor. Applied external field is excluded.

The JSON artifact reports both energies, absolute difference and relative difference. This is an independent implementation-level energy comparison, not an experimental measurement. The test harness also verifies that the MagTense energy is finite and positive for its deterministic cube fixture.
## Refinement artifact comparator now carries tensor and energy evidence

scripts/compare_prism_validation_artifacts.py now validates and includes each artifact's Newell-versus-MagTense block-tensor error and independent demagnetizing-energy difference. It checks that the reported relative tensor RMS is consistent with the absolute RMS and reference norm, and that energy absolute/relative differences are arithmetically consistent. Mesh and quadrature comparisons therefore report not only changes in cell magnetization and external fields, but also the independent analytical-kernel agreement and energy consistency at both refinement levels.

This remains diagnostic-only. No universal pass threshold is invented; tolerances must be tied to a downstream field/torque/power error budget.
## One-cell analytic checks distinguish point-centre and volume-average observables

The one-cell artifact now reports two different self-field references instead of comparing unlike quantities:

- MagTense tile_type=2 is compared with the exact point-centre rectangular-prism factors.
- MITHalbach's Newell solver is compared with the Newell self interaction block, which is the receiver-volume-averaged tensor.
- MagTense tile_type=8 with explicit obs_size is compared with the same prescribed-magnetization volume-average field.

For a non-cubic prism, point-centre factors and magnetometric volume-average factors are not interchangeable. The artifact stores them separately and reports separate absolute errors. This prevents a false validation failure or a false pass caused by comparing different observables.
## Validation artifact schema version 2

Validation JSON now includes artifact_schema_version=2. The comparator rejects unversioned or older artifacts because version 2 requires full Newell-versus-MagTense block-tensor and energy diagnostics. This avoids silently treating older point-collocation artifacts as if they contained the new volume-average evidence.
## Local Windows validation fallback

GitHub Actions has repeatedly failed before runner step creation (steps=null), including on windows-latest. A laptop-safe PowerShell runner is provided at scripts/run_c20_validation.ps1. It requires an activated Python 3.12+ virtual environment and never invokes WSL.

From the repository root in PowerShell:

    .\\.venv\\Scripts\\Activate.ps1
    .\\scripts\\run_c20_validation.ps1 -InstallDependencies

The default run executes the relevant unit suites, one-cell and 2x2x2 MagTense/Newell comparisons, and point-field quadrature diagnostics. To include the full 64-cell 4x4x4 mesh and source decomposition:

    .\\scripts\\run_c20_validation.ps1 -FullMesh

If dependencies are already installed in the active environment, omit -InstallDependencies. The script refuses to overwrite its output directory and writes JSON evidence plus run.log under artifacts/c20-validation-local. It does not declare C20 accepted; the JSON values still require scientific review.
## Mesh refinement now separates parent-average error from fine-cell heterogeneity

The mesh comparator maps every fine child to its coarse parent and compares the coarse magnetization vector with the volume average of that parent's fine children. It now also reports the RMS, maximum vector and maximum component deviation of individual fine children from their own parent average. This prevents a coarse/fine mean match from hiding strong local magnetization variation inside a coarse cell.
MagTense 3.0.1 publishes Python 3.12 Windows x86-64 wheels and its official installation guide supports Windows 11. Its upstream license is GPL-3.0-or-later. It remains an optional validation-only dependency and is not imported by the production solver. See docs/THIRD_PARTY_NOTICES.md before redistributing a combined environment.

## High-order point-field quadrature audit (2026-12-20)

A local numerical reproduction of the six-face surface-charge integral for a
20 x 10 x 5 mm prism with 2 x 2 x 2 equal cells showed that the earlier q12,
q16 and q24 values are not converged for cell-centre fields. For a prescribed
1.1 MA/m axial magnetization, the RMS difference between successive
cell-centre demagnetizing-field arrays was:

| Orders | RMS difference (A/m) |
|---|---:|
| 8 -> 12 | 13897.5972 |
| 12 -> 16 | 1939.46999 |
| 16 -> 24 | 305.373413 |
| 24 -> 32 | 5.83122084 |
| 32 -> 48 | 0.113412012 |
| 48 -> 64 | 0.0000412893 |
| 64 -> 96 | 0.0000000191 |

The same geometry's fixed external observation grid gave q48 -> q64 RMS
change 3.33e-7 A/m and q64 -> q96 change 2.89e-9 A/m. Thus q16 point-field
comparisons remain diagnostic-only and cannot be interpreted as converged
cell-centre kernel validation.

The artifact comparator previously compared quadrature variants only on the
fixed external observation grid and cell magnetization. It did not compare
the stored per-cell point fields, so it could miss near-neighbour quadrature
error. It now reports per-cell changes for both point-centre fields and both
receiver-volume-average fields. The latter should remain invariant because
the Newell constitutive operator does not use surface quadrature.

The Windows runner now adds a 2x2x2 q48 and q64 pair and compares their
per-cell point fields, MagTense point fields, Newell volume-average fields,
and external observation-grid fields. The q16 mesh-refinement pair remains
at identical quadrature order for like-for-like mesh diagnostics; its
pointwise fields are not acceptance evidence. C20 still requires a real
MagTense runtime run and review of all resulting JSON.


## Local terminal reproduction status (2026-12-20)

A separate terminal-side reproduction of the retrieved Newell and finite-prism
source formulas passed 13 targeted checks, including 70-digit mpmath switch
references, 64-cell tensor invariants, and q48-to-q64 point-field convergence.
The environment was Python 3.13.5 with NumPy 2.3.5 and mpmath 1.3.0; MagTense
was not installed and outbound DNS was unavailable. These results are not a
full repository test run, not a MagTense comparison, and not experimental
validation. The complete Windows PowerShell runner must still be executed in
the target Python 3.12 worktree.
