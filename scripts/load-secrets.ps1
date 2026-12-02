param(
    [ValidateSet("openai", "vendors", "all")]
    [string]$Scope = "all",
    [string]$PythonScript = "scripts/capture_live.py"
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$workspace = Join-Path (Split-Path -Parent $repo) "AI-academy-n-coach"
$local = Join-Path $workspace "local"
$hostUv = "C:\Users\rotci\.local\bin\uv.exe"
$hostPython = "C:\Users\rotci\AppData\Roaming\uv\python\cpython-3.12.12-windows-x86_64-none\python.exe"
$env:UV_PYTHON = $hostPython
$env:UV_PYTHON_DOWNLOADS = "never"
$env:UV_CACHE_DIR = Join-Path $repo ".cache\uv"

$langchainTracerVariables = @(
    "LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2",
    "LANGSMITH_OTEL_ENABLED", "LANGSMITH_OTEL_ONLY"
)
$langchainTracerVariables | ForEach-Object { [Environment]::SetEnvironmentVariable($_, $null, "Process") }

function Import-KeyFile([string]$path, [string]$singleName = "") {
    if (-not (Test-Path -LiteralPath $path)) { throw "Falta el archivo local requerido: $path" }
    $lines = @(Get-Content -LiteralPath $path)
    if ($singleName -and $lines.Count -eq 1 -and $lines[0] -notmatch '=') {
        [Environment]::SetEnvironmentVariable($singleName, $lines[0].Trim(), "Process")
        return
    }
    foreach ($line in $lines) {
        if (-not $line.Trim() -or $line.Trim().StartsWith("#")) { continue }
        $parts = $line.Split("=", 2)
        if ($parts.Count -ne 2) { throw "Línea inválida en archivo local de claves." }
        # El tracer propio de LangChain duplicaría cada llamada como span "ChatOpenAI".
        if ($parts[0].Trim() -in $langchainTracerVariables) { continue }
        [Environment]::SetEnvironmentVariable($parts[0].Trim(), $parts[1].Trim(), "Process")
    }
}

if ($Scope -in @("openai", "all")) {
    Import-KeyFile (Join-Path $local "openai-clave.txt") "OPENAI_API_KEY"
}
if ($Scope -in @("vendors", "all")) {
    Import-KeyFile (Join-Path $local "langfuse.txt")
    Import-KeyFile (Join-Path $local "langsmith.txt")
}

Push-Location $repo
try {
    & $hostUv run --frozen python $PythonScript
    exit $LASTEXITCODE
}
finally {
    Pop-Location
    @(
        "OPENAI_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY",
        "LANGSMITH_API_KEY", "LANGSMITH_WORKSPACE_ID"
    ) | ForEach-Object { [Environment]::SetEnvironmentVariable($_, $null, "Process") }
}

