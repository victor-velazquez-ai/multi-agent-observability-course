# Comprobación offline para Windows. Equivale a: uv run --frozen python scripts/check.py
# Usa `uv` del PATH. Opcionales: COURSE_UV (otro binario de uv) y COURSE_PYTHON
# (intérprete fijo; desactiva las descargas de Python de uv).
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
    & (Join-Path $PSScriptRoot "with-heavy-lock.ps1") $uv sync --frozen
    if ($LASTEXITCODE -ne 0) { throw "uv sync --frozen falló" }
    & $uv run --frozen python scripts/check.py
    if ($LASTEXITCODE -ne 0) { throw "scripts/check.py falló" }
}
catch {
    Write-Host $_ -ForegroundColor Red
    exit 1
}
finally {
    Pop-Location
}
exit 0
