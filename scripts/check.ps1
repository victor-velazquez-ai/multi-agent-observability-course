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
    & (Join-Path $PSScriptRoot "with-heavy-lock.ps1") $hostUv sync --frozen --offline
    if ($LASTEXITCODE -ne 0) { throw "uv sync --frozen --offline falló" }
    & $hostUv lock --check
    if ($LASTEXITCODE -ne 0) { throw "uv lock --check falló" }
    & $hostUv run --frozen ruff check .
    if ($LASTEXITCODE -ne 0) { throw "ruff falló" }
    & $hostUv run --frozen pytest -m "not live and not heavy"
    if ($LASTEXITCODE -ne 0) { throw "pytest falló" }
    & $hostUv run --frozen python scripts/check_repeated_sentences.py
    if ($LASTEXITCODE -ne 0) { throw "realismo de datos falló" }
    & $hostUv run --frozen python scripts/build_index.py
    if ($LASTEXITCODE -ne 0) { throw "build_index falló" }
    & $hostUv run --frozen python scripts/validate_artifacts.py
    if ($LASTEXITCODE -ne 0) { throw "validate_artifacts falló" }
}
finally {
    Pop-Location
}

