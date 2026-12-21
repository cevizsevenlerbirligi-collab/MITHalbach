# Installation and Usage

## Requirements

- Python 3.10 or newer. Python 3.12 is the CI reference version.
- NumPy 1.26 or newer.
- Git (optional, recommended for cloning and revision tracking).

The core package has no paid API, cloud service or proprietary solver dependency.

## 1. Obtain the repository

Clone the repository or download the source from the development branch:

```bash
git clone https://github.com/[original repository owner]/MITHalbach.git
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

### Optional multi-resolution finalist verification

Add a `verification` block to the Halbach optimization configuration to re-evaluate the initial and optimized patterns at successively finer region quadrature levels. See [Optimization and robustness](OPTIMIZATION_ROBUSTNESS.md) for the JSON structure and interpretation. This is a numerical integration stability check, not physical validation.

### Run Halbach design preflight

Run geometry and evaluation-domain gates before expensive field evaluation or optimization:

~~~powershell
mithalbach halbach-validate --config config/halbach.example.json --regions config/regions.example.json --n-r 4 --n-phi 16 --n-z 4 --out results/design-preflight.json
~~~

The preflight rejects overlapping magnet volumes, duplicate ring IDs, overlapping target/leakage regions, and quadrature points inside or on magnet surfaces. It checks the actual quadrature points, not every point in the continuous cylindrical regions. It does not establish structural, thermal or material safety.

### Render a target-region field-gradient map

First run a Halbach evaluation with a finite-difference step:

~~~powershell
mithalbach halbach-evaluate --config config/halbach.example.json --regions config/regions.example.json --gradient-step-m 0.0001 --out results/halbach-gradient.json
~~~

Then render a 2D projection of the discrete target-region gradient samples:

~~~powershell
mithalbach plot-gradients --input results/halbach-gradient.json --out results/target-gradient.svg --plane xy --component frobenius_norm
~~~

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


## 9. Target-machine benchmark (optional, recommended)

Use the Python 3.12 reference runtime for the reproducible baseline. From the repository root in Windows PowerShell:

```powershell
python -m pip install -e ".[benchmark]"
python scripts/benchmark_target_machine.py --output results/target-machine-benchmark.json
```

The benchmark launches each workload in an isolated worker and records wall time, sampled process-tree RSS, machine/runtime details and output digests. It includes analytic, surface, volume, 16-magnet Halbach, region-metric and 1,000-sample joint-uncertainty workloads. The FEM smoke case runs only if both `gmsh` and `getdp` are on `PATH`; otherwise it is recorded as `SKIPPED_TOOLCHAIN_MISSING`, not passed. A nonzero/failed workload makes the benchmark command fail.

The report is a measurement, not an automatic performance pass. Compare it only against later runs on the same machine and software configuration. RSS sampling every 50 ms can miss short-lived peaks. Hosted CI results must never be presented as measurements of the target laptop. The script does not change requested numerical resolution or assign hardware-specific limits.
