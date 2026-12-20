[CmdletBinding()]
param(
    [switch]$InstallDependencies,
    [switch]$FullMesh
)

$ErrorActionPreference = "Stop"

# Fail closed if invoked from the wrong clone/worktree or branch.
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ExpectedRepoRoot = (Join-Path $HOME "MITHalbach-agent")
if ($RepoRoot -ine $ExpectedRepoRoot) {
    throw "Wrong MITHalbach worktree. Expected '$ExpectedRepoRoot', got '$RepoRoot'."
}
$GitRoot = (& git -C $RepoRoot rev-parse --show-toplevel 2>$null)
if ($LASTEXITCODE -ne 0 -or (Resolve-Path $GitRoot.Trim()).Path -ine $RepoRoot) {
    throw "Script is not running inside the expected Git repository."
}
$Branch = (& git -C $RepoRoot branch --show-current).Trim()
if ($LASTEXITCODE -ne 0 -or $Branch -ne "virtual-lab-development") {
    throw "Refusing C20 validation on branch '$Branch'; expected virtual-lab-development."
}
$GitCommit = (& git -C $RepoRoot rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw "Could not read current Git commit." }
$RemoteCommit = (& git -C $RepoRoot rev-parse origin/virtual-lab-development 2>$null)
if ($LASTEXITCODE -ne 0) {
    throw "Remote-tracking branch is missing. Run 'git fetch origin' first."
}
$RemoteCommit = $RemoteCommit.Trim()
if ($GitCommit -ne $RemoteCommit) {
    throw "Local HEAD ($GitCommit) differs from origin/virtual-lab-development ($RemoteCommit). Pull the latest branch first."
}
$Dirty = (& git -C $RepoRoot status --porcelain)
if ($LASTEXITCODE -ne 0) { throw "Could not inspect Git working-tree state." }
if ($Dirty) {
    throw "Working tree is not clean. Commit or stash changes before producing reproducible C20 evidence."
}
Set-Location $RepoRoot
$Python = (Get-Command python -ErrorAction Stop).Source
$OutputDir = Join-Path $RepoRoot "artifacts/c20-validation-local"

function Invoke-PythonStep {
    param(
        [Parameter(Mandatory = $true)][string]$Label,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    Write-Host ""
    Write-Host "=== $Label ===" -ForegroundColor Cyan
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Step failed ($LASTEXITCODE): $Label"
    }
}

try {
    if (Test-Path $OutputDir) {
        throw "Output directory already exists. Rename or archive it before running: $OutputDir"
    }
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
    Start-Transcript -Path (Join-Path $OutputDir "run.log") | Out-Null

    Invoke-PythonStep "Check isolated Python 3.12+ environment" @(
        "-c",
        "import sys; assert sys.version_info >= (3,12), sys.version; assert sys.prefix != sys.base_prefix, 'Activate a virtual environment first'; print(sys.version); print(sys.executable)"
    )

    if ($InstallDependencies) {
        Invoke-PythonStep "Install project and pinned validation dependencies" @(
            "-m", "pip", "install", "-e", ".[magtense-validation,verification]"
        )
    }

    Invoke-PythonStep "Verify MagTense and arbitrary-precision dependencies" @(
        "-c",
        "from importlib.metadata import version; import mpmath; assert version('magtense') == '3.0.1', version('magtense'); print('magtense', version('magtense')); print('mpmath', mpmath.__version__)"
    )

    $TestFiles = @(
        "tests/test_material.py",
        "tests/test_prism.py",
        "tests/test_newell_demagnetization.py",
        "tests/test_prism_demagnetization.py",
        "tests/test_prism_recoil_analytic_reference.py",
        "tests/test_volume_averaged_demagnetization.py",
        "tests/test_magtense_validation_harness.py",
        "tests/test_compare_prism_validation_artifacts.py"
    )
    foreach ($TestFile in $TestFiles) {
        Invoke-PythonStep "Regression: $TestFile" @($TestFile, "-v")
    }

    $Base = Join-Path $OutputDir "noncubic-1x1x1-q16.json"
    $Q12 = Join-Path $OutputDir "noncubic-1x1x1-q12.json"
    $Q24 = Join-Path $OutputDir "noncubic-1x1x1-q24.json"
    $Mesh2 = Join-Path $OutputDir "noncubic-2x2x2-q16.json"
    $Mesh2Q48 = Join-Path $OutputDir "noncubic-2x2x2-q48.json"
    $Mesh2Q64 = Join-Path $OutputDir "noncubic-2x2x2-q64.json"

    Invoke-PythonStep "MagTense/Newell one-cell 20x10x5 mm" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "1", "1", "1",
        "--quadrature-order", "16",
        "--output", $Base
    )
    Invoke-PythonStep "Surface point-field diagnostic quadrature order 12" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "1", "1", "1",
        "--quadrature-order", "12",
        "--output", $Q12
    )
    Invoke-PythonStep "Surface point-field diagnostic quadrature order 24" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "1", "1", "1",
        "--quadrature-order", "24",
        "--output", $Q24
    )
    Invoke-PythonStep "Compare point-field quadrature 12 to 16" @(
        "scripts/compare_prism_validation_artifacts.py",
        "--mode", "quadrature",
        $Q12, $Base,
        "--output", (Join-Path $OutputDir "point-quadrature-q12-to-q16.json")
    )
    Invoke-PythonStep "Compare point-field quadrature 16 to 24" @(
        "scripts/compare_prism_validation_artifacts.py",
        "--mode", "quadrature",
        $Base, $Q24,
        "--output", (Join-Path $OutputDir "point-quadrature-q16-to-q24.json")
    )

    Invoke-PythonStep "MagTense/Newell 2x2x2 interacting cell mesh" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "2", "2", "2",
        "--quadrature-order", "16",
        "--output", $Mesh2
    )
    Invoke-PythonStep "MagTense/Newell 2x2x2 high-order point-field quadrature 48" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "2", "2", "2",
        "--quadrature-order", "48",
        "--output", $Mesh2Q48
    )
    Invoke-PythonStep "MagTense/Newell 2x2x2 high-order point-field quadrature 64" @(
        "scripts/validate_prism_recoil_against_magtense.py",
        "--dimensions-mm", "20", "10", "5",
        "--subdivisions", "2", "2", "2",
        "--quadrature-order", "64",
        "--output", $Mesh2Q64
    )
    Invoke-PythonStep "Compare adjacent-cell point fields and Newell invariance q48 to q64" @(
        "scripts/compare_prism_validation_artifacts.py",
        "--mode", "quadrature",
        $Mesh2Q48, $Mesh2Q64,
        "--output", (Join-Path $OutputDir "point-quadrature-2x2x2-q48-to-q64.json")
    )

    Invoke-PythonStep "Compare 1-cell to 8-cell mesh" @(
        "scripts/compare_prism_validation_artifacts.py",
        "--mode", "mesh",
        $Base, $Mesh2,
        "--output", (Join-Path $OutputDir "mesh-1-to-8.json")
    )

    if ($FullMesh) {
        $Mesh64 = Join-Path $OutputDir "noncubic-4x4x4-q16.json"
        Invoke-PythonStep "MagTense/Newell 4x4x4 maximum 64-cell mesh" @(
            "scripts/validate_prism_recoil_against_magtense.py",
            "--dimensions-mm", "20", "10", "5",
            "--subdivisions", "4", "4", "4",
            "--quadrature-order", "16",
            "--output", $Mesh64
        )
        Invoke-PythonStep "Compare 8-cell to 64-cell mesh" @(
            "scripts/compare_prism_validation_artifacts.py",
            "--mode", "mesh",
            $Mesh2, $Mesh64,
            "--output", (Join-Path $OutputDir "mesh-8-to-64.json")
        )
        Invoke-PythonStep "2x2x2 per-source decomposition" @(
            "scripts/validate_prism_recoil_against_magtense.py",
            "--dimensions-mm", "10", "10", "10",
            "--subdivisions", "2", "2", "2",
            "--quadrature-order", "24",
            "--decompose-sources",
            "--output", (Join-Path $OutputDir "cube-2x2x2-source-decomposition.json")
        )
    }

    # Record exact source identity and hashes so artifacts remain auditable
    # when copied away from the repository.
    $ArtifactHashes = [ordered]@{}
    Get-ChildItem -Path $OutputDir -Filter "*.json" -File |
        Sort-Object Name |
        ForEach-Object {
            $ArtifactHashes[$_.Name] = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        }
    $PythonVersion = (& $Python -c "import platform; print(platform.python_version())").Trim()
    $MagTenseVersion = (& $Python -c "from importlib.metadata import version; print(version('magtense'))").Trim()
    $ValidationProfile = if ($FullMesh) {
        "FULL_MESH_64_CELL"
    } else {
        "STANDARD_8_CELL"
    }
    $Manifest = [ordered]@{
        manifest_schema_version = 1
        generated_utc = [DateTime]::UtcNow.ToString("o")
        repository_root = $RepoRoot
        branch = $Branch
        commit = $GitCommit
        remote_tracking_commit = $RemoteCommit
        python_executable = $Python
        python_version = $PythonVersion
        magtense_version = $MagTenseVersion
        validation_profile = $ValidationProfile
        artifact_sha256 = $ArtifactHashes
    }
    $Manifest |
        ConvertTo-Json -Depth 8 |
        Set-Content -Path (Join-Path $OutputDir "manifest.json") -Encoding UTF8

    Write-Host ""
    Write-Host "C20 validation commands completed. Inspect every JSON artifact; this script does not declare C20 accepted." -ForegroundColor Green
    Write-Host "Artifacts: $OutputDir"
    Write-Host "Manifest: $(Join-Path $OutputDir 'manifest.json')"
    Stop-Transcript | Out-Null
    exit 0
}
catch {
    Write-Host "ERROR: $_" -ForegroundColor Red
    try { Stop-Transcript | Out-Null } catch {}
    exit 1
}
