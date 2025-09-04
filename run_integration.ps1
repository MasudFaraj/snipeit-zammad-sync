# Snipe-IT to Zammad Integration PowerShell Runner
# This script runs the integration with better error handling and logging

param(
    [switch]$Test,
    [switch]$Verbose,
    [string]$LogLevel = "INFO"
)

# Set error action preference
$ErrorActionPreference = "Stop"

# Script configuration
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$IntegrationScript = Join-Path $ScriptDir "snipe_zammad_integration.py"
$TestScript = Join-Path $ScriptDir "test_integration_setup.py"
$ConfigFile = Join-Path $ScriptDir "integration.env"
$LogDir = Join-Path $ScriptDir "logs"

# Ensure logs directory exists
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

# Generate log file name
$LogDate = Get-Date -Format "yyyy-MM-dd"
$LogFile = Join-Path $LogDir "integration_$LogDate.log"

function Write-Log {
    param(
        [string]$Message,
        [string]$Level = "INFO"
    )
    
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $LogEntry = "[$Timestamp] [$Level] $Message"
    
    # Write to console with color coding
    switch ($Level) {
        "ERROR" { Write-Host $LogEntry -ForegroundColor Red }
        "WARN"  { Write-Host $LogEntry -ForegroundColor Yellow }
        "SUCCESS" { Write-Host $LogEntry -ForegroundColor Green }
        default { Write-Host $LogEntry }
    }
    
    # Write to log file
    Add-Content -Path $LogFile -Value $LogEntry
}

function Test-Prerequisites {
    Write-Log "Überprüfe Voraussetzungen..."
    
    # Check Python
    try {
        $PythonVersion = python --version 2>&1
        Write-Log "Python gefunden: $PythonVersion"
    }
    catch {
        Write-Log "FEHLER: Python ist nicht installiert oder nicht im PATH verfügbar." "ERROR"
        Write-Log "Bitte installieren Sie Python 3.6+ und fügen Sie es zum PATH hinzu." "ERROR"
        return $false
    }
    
    # Check integration.env
    if (-not (Test-Path $ConfigFile)) {
        Write-Log "FEHLER: integration.env Datei nicht gefunden!" "ERROR"
        Write-Log "Bitte kopieren Sie integration.env.example zu integration.env und konfigurieren Sie es." "ERROR"
        return $false
    }
    
    # Check integration script
    if (-not (Test-Path $IntegrationScript)) {
        Write-Log "FEHLER: Integration Script nicht gefunden: $IntegrationScript" "ERROR"
        return $false
    }
    
    Write-Log "Alle Voraussetzungen erfüllt." "SUCCESS"
    return $true
}

function Invoke-IntegrationTest {
    Write-Log "Führe Verbindungstest aus..."
    
    try {
        $TestResult = python $TestScript 2>&1
        Write-Log "Test-Output:"
        $TestResult | ForEach-Object { Write-Log "  $_" }
        
        if ($LASTEXITCODE -eq 0) {
            Write-Log "Verbindungstest erfolgreich!" "SUCCESS"
            return $true
        } else {
            Write-Log "Verbindungstest fehlgeschlagen (Exit-Code: $LASTEXITCODE)" "ERROR"
            return $false
        }
    }
    catch {
        Write-Log "Fehler beim Ausführen des Tests: $($_.Exception.Message)" "ERROR"
        return $false
    }
}

function Invoke-Integration {
    Write-Log "Starte Snipe-IT zu Zammad Integration..."
    
    try {
        $StartTime = Get-Date
        
        # Run integration with output capture
        $IntegrationOutput = python $IntegrationScript 2>&1
        $ExitCode = $LASTEXITCODE
        
        $EndTime = Get-Date
        $Duration = $EndTime - $StartTime
        
        # Log output
        Write-Log "Integration Output:"
        $IntegrationOutput | ForEach-Object { Write-Log "  $_" }
        
        Write-Log "Integration beendet nach $($Duration.TotalSeconds) Sekunden"
        
        if ($ExitCode -eq 0) {
            Write-Log "Integration erfolgreich abgeschlossen!" "SUCCESS"
            return $true
        } else {
            Write-Log "Integration mit Fehlern beendet (Exit-Code: $ExitCode)" "ERROR"
            return $false
        }
    }
    catch {
        Write-Log "Fehler beim Ausführen der Integration: $($_.Exception.Message)" "ERROR"
        return $false
    }
}

# Main execution
try {
    Write-Log "========================================" 
    Write-Log "Snipe-IT zu Zammad Integration"
    Write-Log "========================================"
    Write-Log "Startzeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    Write-Log "Arbeitsverzeichnis: $ScriptDir"
    Write-Log "Logdatei: $LogFile"
    Write-Log ""
    
    # Check prerequisites
    if (-not (Test-Prerequisites)) {
        exit 1
    }
    
    if ($Test) {
        # Run test only
        Write-Log "Test-Modus aktiviert"
        $TestSuccess = Invoke-IntegrationTest
        exit ($TestSuccess ? 0 : 1)
    } else {
        # Run full integration
        if ($Verbose) {
            Write-Log "Führe zunächst Verbindungstest aus..."
            $TestSuccess = Invoke-IntegrationTest
            
            if (-not $TestSuccess) {
                Write-Log "Verbindungstest fehlgeschlagen. Integration wird nicht ausgeführt." "ERROR"
                exit 1
            }
            Write-Log ""
        }
        
        $IntegrationSuccess = Invoke-Integration
        exit ($IntegrationSuccess ? 0 : 1)
    }
}
catch {
    Write-Log "Unerwarteter Fehler: $($_.Exception.Message)" "ERROR"
    Write-Log "Stack Trace: $($_.ScriptStackTrace)" "ERROR"
    exit 1
}
finally {
    Write-Log ""
    Write-Log "Endzeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    Write-Log "Logdatei: $LogFile"
}
