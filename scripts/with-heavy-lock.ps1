param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Executable,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$ErrorActionPreference = "Stop"
# Candado dentro del clon (.cache/, ignorado por git). COURSE_HEAVY_LOCK lo comparte
# entre repos de la misma máquina y activa la espera de 4,000 MB de memoria libre.
$lockPath = if ($env:COURSE_HEAVY_LOCK) { $env:COURSE_HEAVY_LOCK } else {
    Join-Path (Split-Path -Parent $PSScriptRoot) ".cache/heavy.lock"
}
$minimumMb = if ($env:COURSE_HEAVY_LOCK) { 4000 } else { 0 }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $lockPath) | Out-Null
$staleMinutes = 30
$handle = $null

while ($null -eq $handle) {
    try {
        $handle = [System.IO.File]::Open(
            $lockPath,
            [System.IO.FileMode]::CreateNew,
            [System.IO.FileAccess]::Write,
            [System.IO.FileShare]::None
        )
    }
    catch [System.IO.IOException] {
        if (Test-Path -LiteralPath $lockPath) {
            $age = (Get-Date) - (Get-Item -LiteralPath $lockPath).LastWriteTime
            if ($age.TotalMinutes -gt $staleMinutes) {
                Remove-Item -LiteralPath $lockPath -Force
                continue
            }
        }
        Start-Sleep -Seconds 2
    }
}

$writer = [System.IO.StreamWriter]::new($handle, [System.Text.UTF8Encoding]::new($false))
$writer.WriteLine((@{
    course = "obs"
    pid = $PID
    command = $Executable
    acquired_at_utc = (Get-Date).ToUniversalTime().ToString("o")
} | ConvertTo-Json -Compress))
$writer.Flush()

try {
    if ($minimumMb -gt 0) {
        Add-Type -AssemblyName Microsoft.VisualBasic
        do {
            $computer = [Microsoft.VisualBasic.Devices.ComputerInfo]::new()
            $availableMb = [math]::Round($computer.AvailablePhysicalMemory / 1MB, 0)
            if ($availableMb -lt $minimumMb) { Start-Sleep -Seconds 15 }
        } while ($availableMb -lt $minimumMb)
    }

    & $Executable @CommandArgs
    $processExit = $LASTEXITCODE
}
finally {
    $writer.Dispose()
    if (Test-Path -LiteralPath $lockPath) {
        Remove-Item -LiteralPath $lockPath -Force
    }
}
exit $processExit

