$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$hostUv = "C:\Users\rotci\.local\bin\uv.exe"
$hostPython = "C:\Users\rotci\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\python.exe"
$env:UV_PYTHON = $hostPython
$env:UV_PYTHON_DOWNLOADS = "never"
$env:UV_CACHE_DIR = Join-Path $repo ".cache\uv"
$env:PYTHONUTF8 = "1"

Push-Location $repo
try {
    & $hostUv run --frozen python scripts/validate_artifacts.py
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
