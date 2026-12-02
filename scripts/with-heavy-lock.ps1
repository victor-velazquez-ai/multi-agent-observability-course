param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Executable,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$ErrorActionPreference = "Stop"
$lockPath = "C:\Users\rotci\Documents\AI\_locks\heavy.lock"
$minimumMb = 4000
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
    Add-Type -AssemblyName Microsoft.VisualBasic
    do {
        $computer = [Microsoft.VisualBasic.Devices.ComputerInfo]::new()
        $availableMb = [math]::Round($computer.AvailablePhysicalMemory / 1MB, 0)
        if ($availableMb -lt $minimumMb) { Start-Sleep -Seconds 15 }
    } while ($availableMb -lt $minimumMb)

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

