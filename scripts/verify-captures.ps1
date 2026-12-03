# Valida las 17 capturas comprometidas. Equivale a:
#   uv run --frozen python scripts/validate_artifacts.py
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$uv = if ($env:COURSE_UV) { $env:COURSE_UV } else { "uv" }
if ($env:COURSE_PYTHON) {
    $env:UV_PYTHON = $env:COURSE_PYTHON
    $env:UV_PYTHON_DOWNLOADS = "never"
}
$env:PYTHONUTF8 = "1"

Push-Location $repo
try {
    & $uv run --frozen python scripts/validate_artifacts.py
    $code = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $code
