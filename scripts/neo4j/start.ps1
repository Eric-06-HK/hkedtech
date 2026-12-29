param(
    [string]$JavaHome = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$env:NEO4J_HOME = Join-Path $root ".local\neo4j"
$neo4jBat = Join-Path $env:NEO4J_HOME "bin\neo4j.bat"

if (-not (Test-Path $neo4jBat)) {
    throw "Neo4j is not installed at $env:NEO4J_HOME. See scripts/neo4j/README.md."
}

if ($JavaHome) {
    $env:JAVA_HOME = $JavaHome
} else {
    # Neo4j 2026.09 needs Java 21. The JRE lives inside the project so nothing
    # depends on the C: drive or on Neo4j Desktop staying installed.
    $localJre = Join-Path $root ".local\jre21"
    if (Test-Path (Join-Path $localJre "bin\java.exe")) {
        $env:JAVA_HOME = $localJre
    }
}

if (-not $env:JAVA_HOME) {
    throw "JAVA_HOME is not set. Pass -JavaHome <path-to-jdk21>."
}

$listener = Get-NetTCPConnection -LocalPort 7687 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    Write-Host "Neo4j is already running (pid $($listener.OwningProcess))."
    Write-Host "  Browser: http://127.0.0.1:7474"
    exit 0
}

$logDir = Join-Path $env:NEO4J_HOME "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stdout = Join-Path $logDir "console.out"
$stderr = Join-Path $logDir "console.err"

Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "`"$neo4jBat`" console" `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr | Out-Null

for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    $listener = Get-NetTCPConnection -LocalPort 7687 -State Listen -ErrorAction SilentlyContinue
    if ($listener) {
        Write-Host ""
        Write-Host "Neo4j is running (pid $($listener.OwningProcess))."
        Write-Host "  Browser: http://127.0.0.1:7474"
        Write-Host "  Bolt:    bolt://127.0.0.1:7687 (no auth, local only)"
        Write-Host "  Home:    $env:NEO4J_HOME"
        exit 0
    }
}

throw "Neo4j did not open port 7687 within 60s. See $logDir\neo4j.log and console.err"
