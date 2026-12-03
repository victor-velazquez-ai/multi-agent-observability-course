# Ejecuta un script con las claves de su alcance (ver scripts/with_secrets.py).
# Lee el entorno del proceso, COURSE_SECRETS_DIR si está definida y `.env` en la raíz.
# Nunca imprime valores. Opcionales: COURSE_UV y COURSE_PYTHON.
param(
    [ValidateSet("openai", "vendors", "all")]
    [string]$Scope = "all",
    [string]$PythonScript = "scripts/capture_live.py"
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$uv = if ($env:COURSE_UV) { $env:COURSE_UV } else { "uv" }
if ($env:COURSE_PYTHON) {
    $env:UV_PYTHON = $env:COURSE_PYTHON
    $env:UV_PYTHON_DOWNLOADS = "never"
}

Push-Location $repo
try {
    & $uv run --frozen python scripts/with_secrets.py --scope $Scope $PythonScript
    $code = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $code
