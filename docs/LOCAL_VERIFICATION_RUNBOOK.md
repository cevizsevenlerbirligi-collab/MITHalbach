# Local Virtual-Lab Verification Runbook

**Purpose:** execute the software and the real Gmsh/GetDP backend on the target Windows machine.  
**Important:** this document is a procedure. No command below is evidence that execution has already occurred.

## 1. Record the exact environment

Run from the repository root in PowerShell:

```powershell
git status --short --branch
git rev-parse HEAD
py --version
py -0p
python --version
python -c "import sys, numpy; print(sys.executable); print('NumPy', numpy.__version__)"
Get-Command gmsh -ErrorAction SilentlyContinue | Format-List Source
Get-Command getdp -ErrorAction SilentlyContinue | Format-List Source
gmsh --version
getdp --version
```

If Gmsh or GetDP is not found, stop the FEM procedure and record the missing executable. Do not substitute a mock executable.

## 2. Clean Python environment and full unit suite

Use the CI reference Python version where available:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m unittest discover -s tests -v 2>&1 | Tee-Object -FilePath results\unit-tests.log
$LASTEXITCODE
mithalbach --help
```

If Python 3.12 is unavailable, record the exact Python and NumPy versions. Do not report the run as identical to CI.

## 3. Resource-plan baseline for the target laptop

The target laptop has previously been described as Windows 64-bit, Intel i5-1135G7 and 8 GB installed RAM. Treat those values as user-provided device context, not a fresh hardware probe.

```powershell
mithalbach resource-plan --solver analytic --points 10000 --magnets 16 --memory-budget-mb 256 --out results\resource-analytic-10k.json
mithalbach resource-plan --solver surface_quadrature --points 10000 --magnets 16 --order 16 --memory-budget-mb 128 --out results\resource-surface-10k.json
mithalbach resource-plan --solver volume_integral --points 100 --magnets 1 --order 12 --memory-budget-mb 128 --out results\resource-volume-100.json
```

These are estimates. Record actual wall time and peak process memory separately during pilot execution. Do not increase the workload until the previous pilot completes safely.

## 4. Generate a deliberately coarse single-cuboid FEM case

First confirm that the official GetDP scalar-potential library file required by the generated model is available. Copy the exact library file from the installed/selected GetDP template distribution into the case directory. Record its source revision and SHA-256 hash. Do not create a substitute library with guessed equations.

```powershell
New-Item -ItemType Directory -Force results\fem_coarse | Out-Null
mithalbach fem-case --case-dir results\fem_coarse --dimensions-m 0.01 0.01 0.01 --center-m 0 0 0 --remanence-T 1.45 0 0 --mu-r 1 --air-padding-m 0.05 0.05 0.05 --magnet-mesh-size-m 0.002 --air-mesh-size-m 0.01 --out results\fem_coarse\case-generation.json
```

The initial model is an axis-aligned 10 mm cuboid with a prescribed uniform remanence vector, unit relative permeability and finite air box. It is a numerical benchmark, not a model of a characterized real specimen.

Before running the solver, inspect `cuboid.geo` and `cuboid.pro`. Confirm physical groups, outer boundary, material law, source sign and library compatibility against the exact GetDP template version. If any of these cannot be confirmed, stop and preserve the generated files and error.

## 5. Define exact off-symmetry sample points

Create `results\fem_coarse\points.csv`:

```csv
measurement_id,x_m,y_m,z_m
P1,0.012,0.003,0.004
P2,0.016,-0.007,0.009
P3,-0.013,0.006,0.011
P4,0.008,0.014,-0.006
```

All points are in metres and must be strictly outside the 10 mm cube. Keep the exact same coordinates for every mesh level and analytic comparison.

Generate the exact-point sampling deck:

```powershell
mithalbach fem-sample-deck --case-dir results\fem_coarse --source-model-file cuboid.pro --points-csv results\fem_coarse\points.csv --out results\fem_coarse\sampling-manifest.json
```

## 6. Run the actual external solver

Only proceed if the real executable versions and official library have been confirmed:

```powershell
mithalbach fem-run --case-dir results\fem_coarse --geometry-file cuboid.geo --sampling-manifest results\fem_coarse\sampling-manifest.json --timeout-seconds 300 --max-mesh-size-mb 64 --out results\fem_coarse\fem-result.json
```

Expected artifacts include the generated mesh, Gmsh/GetDP stdout and stderr logs, the FEM run manifest, exact-point output files and parsed B-vector samples. Check that the recorded executable versions, mesh/deck/library hashes and output hashes are retained. A zero exit code alone is not a scientific pass.

If the command fails, preserve the entire case directory. Do not delete logs or modify tolerances until the failure is classified and reproduced.

## 7. Three-level mesh refinement

Create three separate case directories. Keep geometry, material, air-domain padding, sample coordinates, GetDP library and solver settings fixed. Change only the declared mesh-size controls.

Suggested pilot ladder:

| Level | Magnet mesh size | Air mesh size |
|---|---:|---:|
| Coarse | 2.0 mm | 10.0 mm |
| Medium | 1.0 mm | 5.0 mm |
| Fine | 0.5 mm | 2.5 mm |

These are starting pilot values, not guaranteed safe or convergent settings for an 8 GB machine. Record node count, element count, mesh file size, solve time and peak memory for each level. Stop if memory pressure or solver instability appears.

After collecting actual B vectors at identical points, construct the `fem-validate` JSON input using:
- at least three strictly decreasing characteristic mesh sizes;
- exact same point coordinates and order at every level;
- parsed Bx, By, Bz in tesla;
- analytic prism B vectors at those exact coordinates;
- relative permeability 1.0 for the current analytic benchmark;
- tolerances justified and frozen before inspecting the final comparison.

Then run:

```powershell
mithalbach fem-validate --input results\fem-mesh-levels.json --out results\fem-mesh-validation.json
```

A PASS means the supplied samples passed the declared adjacent-mesh and analytic-comparison criteria. It does not prove real-magnet accuracy or material-model correctness.

## 8. Air-domain / outer-boundary sensitivity

Repeat the finest affordable mesh with larger air padding while keeping magnet mesh size, material, source, sample points and solver settings fixed. Compare B vectors at identical coordinates. Report domain-size changes independently from mesh-refinement changes.

Do not combine mesh refinement and air-domain enlargement in one comparison because the cause of a field change would be ambiguous.

## 9. Evidence packet to return

Preserve and provide:
- exact Git commit and branch;
- Python and NumPy versions;
- Gmsh and GetDP versions and executable paths;
- official library source/revision/hash;
- complete unit-test log and exit code;
- generated `.geo` and `.pro` files;
- mesh files and element/node counts;
- stdout/stderr logs;
- FEM run manifests and parsed point outputs;
- three-level validation input/output;
- air-domain sensitivity input/output;
- wall time and peak-memory measurements;
- every failure, warning and rerun.

## 10. Evidence promotion rules

- Unit tests passing: `UNIT_TESTED`.
- Mock process tests passing: `SYNTHETICALLY_WORKFLOW_TESTED`.
- Actual Gmsh and GetDP solve with parsed output: `FEM_EXECUTED`.
- Declared mesh and domain sensitivity gates passing: `FEM_CONVERGED`.
- Comparison with a compatible analytical benchmark: numerical verification of that idealized benchmark only.
- Comparison with independent real Hall-probe data and uncertainty budget: required for experimental validation.

Never promote a result to a stronger label merely because a command completed.

## 11. Automated Linux real-solver smoke test

The repository now includes:
- `scripts/run_fem_smoke.py`: generates one modest axis-aligned cuboid, copies the installed GetDP scalar-potential template, runs Gmsh/GetDP, validates MSH4 physical-group membership, parses exact-point B vectors and writes a JSON evidence packet.
- `.github/workflows/real-fem-smoke.yml`: installs the distribution packages `gmsh` and `getdp`, executes the smoke script and uploads solver artifacts.

Run locally on Linux after installing the tools and the official GetDP template:

```bash
python -m pip install -e .
python scripts/run_fem_smoke.py --output artifacts/fem-smoke
```

This smoke workflow is separate from the ordinary unit suite. The unit suite deliberately uses fake executable scripts for process-runner tests and synthetic arrays for mesh-evaluator tests. Only the real-solver workflow can establish an actual external Gmsh/GetDP execution.

The first real attempt (#46160726209) exposed empty physical groups. A second defect assigned the Dirichlet group to magnet-air interfaces. Both were corrected. Successful real-solver smoke [#46161387207](https://github.com/[original repository owner]/MITHalbach/actions/runs/46161387207) confirms six exterior surfaces and three finite, non-zero B samples. Its evidence artifact records Gmsh 4.14.0, GetDP 3.5.0, mesh and library hashes. This promotes only the single-run gate to `FEM_EXECUTED`; it does not prove mesh convergence or analytic agreement.

For the next gate, run `python scripts/run_fem_refinement.py --output artifacts/fem-refinement`. This executes coarse/medium/fine/ultra-fine quadratic meshes at a fixed air-domain size, compares the finest FEM samples against the independent closed-form prism model, then repeats the finest mesh with a larger air domain. Acceptance thresholds are declared in the script before execution and are recorded in the evidence JSON. A failed gate must be repaired by improving the model/mesh/domain, not by relaxing thresholds after seeing the result.
