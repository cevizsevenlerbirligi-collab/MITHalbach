# Installation and Usage

## Requirements

- Python 3.10 or newer. Python 3.12 is the CI reference version.
- NumPy 1.26 or newer.
- Git (optional, recommended for cloning and revision tracking).

The core package has no paid API, cloud service or proprietary solver dependency.

## 1. Obtain the repository

Clone the repository or download the source from the development branch:

```bash
git clone https://github.com/salihdursun127-fesdpr/MITHalbach.git
cd MITHalbach
git checkout virtual-lab-development
```

The repository is private; GitHub authentication is required for cloning if you do not already have access.

## 2. Create an isolated environment

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks activation, use the current-user execution policy permitted by your device policy, or invoke the environment interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Windows Command Prompt

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -e .
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

## 3. Verify installation

```bash
python -m unittest discover -s tests -v
mithalbach --help
```

The test suite uses synthetic inputs. A passing suite establishes software behavior, not physical validation of a magnet.

## 4. Measurement data

Start from `data/templates/measurements_template.csv`. Required columns identify the measurement, magnet, split, sensing-point coordinates and measured field vector.

Optional uncertainty groups:
- `sigma_bx_T,sigma_by_T,sigma_bz_T`: all three or none.
- `sigma_x_m,sigma_y_m,sigma_z_m`: all three or none.

Uncertainty values must be positive standard uncertainties. Do not fill empty template cells with zeros. Do not place synthetic data in `data/raw/`.

## 5. Core CLI workflows

### Calibrate a dipole or finite prism

```powershell
mithalbach fit --data data/raw/measurements.csv --magnet-config config/magnets.json --magnet-id A --model uniform_prism_exterior --out results/A-prism-parameters.json
```

For the far-field baseline, use `--model point_dipole`.

### Evaluate frozen parameters

```powershell
mithalbach evaluate --data data/raw/measurements.csv --params results/A-prism-parameters.json --magnet-id A --split validation --out results/A-validation.json --distance-bin-edges-m 0 0.02 0.04 0.08 0.16
```

Distance-bin edges are explicit in metres. If omitted, row-level residuals are still generated but no distance-bin summary is calculated.

### Transfer A parameters to B without refitting

```powershell
mithalbach transfer --data data/raw/measurements.csv --params results/A-prism-parameters.json --magnet-config config/magnets.json --target-magnet-id B --mode shared --split test --out results/B-transfer.json
```

Choose and document `strict` or `shared` before examining B test results.

### Compare two frozen models on held-out data

```powershell
mithalbach compare --data data/raw/measurements.csv --params-a results/A-dipole.json --params-b results/A-prism.json --magnet-id A --split validation --out results/A-model-comparison.json
```

### Render a coordinate-preserving residual map

~~~powershell
mithalbach plot-residuals --input results/A-validation.json --out results/A-residual-map.svg --plane xy --component norm
~~~

### Generate a research report and manifest

```powershell
mithalbach report --results results/A-validation.json results/B-transfer.json results/A-model-comparison.json --out results/research-report.md --manifest-out results/run-manifest.json --revision YOUR_GIT_COMMIT
```

## 6. Multi-magnet and Halbach CLI

Use the illustrative configurations only as software examples. Their dimensions and magnetization values are not measured specimen data.

~~~powershell
mithalbach array-field --config config/arrays.example.json --points-csv data/templates/points_template.csv --solver analytic --out results/array-field.json

mithalbach halbach-evaluate --config config/halbach.example.json --regions config/regions.example.json --solver analytic --n-r 4 --n-phi 16 --n-z 4 --gradient-step-m 0.0001 --out results/halbach-metrics.json

mithalbach halbach-optimize --config config/halbach.example.json --regions config/regions.example.json --solver analytic --out results/halbach-optimization.json
~~~

## 7. Python API for virtual magnet systems

The same geometry and optimization layers are also available as Python APIs. See:
- `docs/MULTI_MAGNET_ENGINE.md`
- `docs/HALBACH_GEOMETRY.md`
- `docs/OPTIMIZATION_ROBUSTNESS.md`

Example import:

```python
from mithalbach.halbach import generate_ring, evaluate_regions

magnets = generate_ring(
    ring_id="R1",
    count=8,
    radius_m=0.04,
    z_center_m=0.0,
    dimensions_m=[0.01, 0.01, 0.01],
    magnetization_magnitude_Am=8e5,
    magnetization_angles_rad=[0.0] * 8,
)
```

The example values are illustrative placeholders, not verified magnet properties.

## 8. Scientific evidence boundary

- Synthetic tests are not experimental results.
- Surface and volume solvers share a uniform-magnetization physical assumption.
- The volume-integral solver is a separate numerical formulation, not a third-party FEM validation.
- Prediction uncertainty is currently first-order and conditional on supplied covariance assumptions.
- Halbach optimization results depend on declared objective weights, regions, quadrature resolution and tolerances.
- No result should be called experimentally validated until compared with independent real measurements and their uncertainty budget.

## Field-gradient maps

When `halbach-evaluate` is run with `gradient_step_m`, the result now preserves each target quadrature point and its finite-difference gradient tensor summaries. `plot-gradients` renders the Frobenius norm or axial `dBz/dz` component on an xy/xz/yz projection. The map contains only evaluated quadrature points; it does not interpolate between them.

## Matched baseline comparison

Every Halbach optimization workflow now re-evaluates the initial angle pattern and the selected candidate using exactly the same magnet geometry, target/leakage regions, field solver and quadrature resolutions. The output is stored under `baseline_design_comparison`.

The comparison reports absolute and relative changes for integrated focus ratio, target mean magnitude, leakage mean magnitude, target magnitude inhomogeneity and target direction deviation. Preferred directions are stated per metric. A metric can be marked improved or not improved, but no aggregate claim is made that a candidate is universally superior. Objective weights and Pareto trade-offs remain explicit.

This is a deterministic model comparison, not an uncertainty-adjusted statistical test or experimental performance claim. Finalists should be re-evaluated at higher resolution and under the robustness model.

## Multi-resolution finalist verification

An optional top-level `verification` block in the Halbach optimization JSON can request a strictly increasing region-quadrature ladder:

~~~json
{
  "verification": {
    "resolution_ladder": [[4, 16, 4], [8, 32, 8], [12, 48, 12]],
    "relative_tolerance": 0.02
  }
}
~~~

After optimization, both the initial angle pattern and selected candidate are re-evaluated at every resolution using the same solver and quadrature order. Adjacent-level absolute and relative changes are reported for each design and metric. This reveals whether the reported metrics are sensitive to the region integration resolution.

The tolerance is a numerical stability threshold, not a measurement uncertainty or physical acceptance threshold. A stable quadrature result can still be physically wrong if the magnetization/material assumptions are wrong.
