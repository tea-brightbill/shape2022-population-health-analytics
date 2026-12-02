# Reproducibility Guide

## Scope

Standalone synthetic demonstration only. Original SHAPE respondent
records and private Power BI artifacts are not required.

## Validated environment

- Operating system: Windows
- Python: 3.13.17
- R: 4.3.3
- Locked Python package versions: 25
- Recorded R runtime and build package versions: 17

Dependency specifications:

- Direct Python dependencies: requirements-demo.txt
- Python package lock: requirements-demo-lock.txt
- R runtime and compilation inventory: requirements-demo-r.json

## Python environment setup

After obtaining the approved source distribution, use PowerShell
from its root directory.

Verify that Python resolves to version 3.13.17
before creating the virtual environment.

```powershell
python --version
$Environment = Join-Path ([System.IO.Path]::GetTempPath()) ('shape-python-' + [guid]::NewGuid().ToString('N'))
python -m venv $Environment
$Python = Join-Path $Environment 'Scripts/python.exe'
& $Python -m pip install -r 'requirements-demo-lock.txt'
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency validation failed.' }
```

## R environment setup

Install or obtain access to R 4.3.3 with the
package versions recorded in requirements-demo-r.json.

```powershell
$Rscript = Read-Host 'Enter the full Rscript executable path'
if (-not (Test-Path -LiteralPath $Rscript)) { throw 'Rscript not found.' }
& $Rscript --version
```

Verify the installed R package versions against the recorded
specification before claiming environment equivalence.

The dependency specification includes recursive Depends, Imports and LinkingTo dependencies. RcppArmadillo 14.0.2-1 is pinned for source compilation of survey 4.4-2.

Independent R environment provisioning and exact dependency restoration passed on [GitHub-hosted Windows](https://github.com/tea-brightbill/shape2022-population-health-analytics/actions/runs/46860293721).

For a fresh Windows R installation, install the matching Rtools 43 toolchain before restoring source packages. Prepare an isolated package library using PowerShell:

```powershell
$Library = Join-Path ([System.IO.Path]::GetTempPath()) ('shape-r-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $Library | Out-Null
$env:R_LIBS_USER = $Library
& $Python -B scripts/ci_validate.py --install-r --rscript $Rscript
if ($LASTEXITCODE -ne 0) { throw 'R restoration failed.' }
```

## Run the synthetic analytical pipeline

```powershell
$Output = Join-Path ([System.IO.Path]::GetTempPath()) ('shape-synthetic-' + [guid]::NewGuid().ToString('N'))
& $Python -B -m demo --seed 2026 --n 2000 --test-fraction 0.25 --rscript $Rscript --output-dir $Output
if ($LASTEXITCODE -ne 0) { throw 'Synthetic execution failed.' }
```

## Automated regression and analytical validation

Run the complete validation suite from the repository root:

```powershell
& $Python -B scripts/ci_validate.py --rscript $Rscript
if ($LASTEXITCODE -ne 0) { throw 'CI validation failed.' }
```

Expected results: 25 Python package versions, 17 R package versions, 84 regression tests, 48 analytical QA records, 17 artifact fingerprints and three predictive benchmark sets.

## Expected outputs

- 15 aggregate CSV files
- 2 synthetic analytical figures
- 1 execution manifest
- 18 total output files
- 48 passing analytical QA records

The execution manifest records SHA-256 fingerprints for the
17 aggregate artifacts.

## Accepted reproducibility evidence

- 51/51 byte-identical pairwise artifact comparisons
- 45/45 equivalent CSV comparisons
- 6/6 pixel-identical figure comparisons
- 12/12 identical analytical QA table comparisons

Three executions across two Python environments shared the
validated Windows R environment.

Subsequent GitHub-hosted Windows CI and fresh-clone validation both passed. The fresh-clone validation used a newly created Python environment and the existing validated local R installation. GitHub independently provisioned its R installation and packages.

Byte-identical local-to-hosted artifact equivalence and Linux/macOS reproduction have not been established.

## Scientific limitations

The synthetic demonstration uses simulated relationships,
artificial survey weights and illustrative missingness.

It is not a reconstruction of the original SHAPE population
and does not reproduce the private empirical findings.

Synthetic estimates do not support clinical, causal or
external validity claims.
