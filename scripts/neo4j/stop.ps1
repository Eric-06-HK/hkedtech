$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$localJre = Join-Path $root ".local\jre21"
if (Test-Path (Join-Path $localJre "bin\java.exe")) {
    $env:JAVA_HOME = $localJre
}

$listener = Get-NetTCPConnection -LocalPort 7687 -State Listen -ErrorAction SilentlyContinue
if (-not $listener) {
    Write-Host "Neo4j is not running."
    exit 0
}

$pidToStop = $listener.OwningProcess
Write-Host "Stopping Neo4j (pid $pidToStop) ..."
Stop-Process -Id $pidToStop -ErrorAction Stop

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    if (-not (Get-NetTCPConnection -LocalPort 7687 -State Listen -ErrorAction SilentlyContinue)) {
        Write-Host "Stopped."
        exit 0
    }
}

Write-Host "Graceful stop timed out; forcing."
Stop-Process -Id $pidToStop -Force -ErrorAction SilentlyContinue
