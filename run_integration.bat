@echo off
REM Snipe-IT to Zammad Integration Runner
REM This batch file runs the integration script and logs the output

echo ========================================
echo Snipe-IT zu Zammad Integration
echo ========================================
echo Startzeit: %date% %time%
echo.

REM Change to the script directory
cd /d "%~dp0"

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo FEHLER: Python ist nicht installiert oder nicht im PATH verfügbar.
    echo Bitte installieren Sie Python 3.6+ und fügen Sie es zum PATH hinzu.
    pause
    exit /b 1
)

REM Check if integration.env exists
if not exist "integration.env" (
    echo FEHLER: integration.env Datei nicht gefunden!
    echo Bitte kopieren Sie integration.env.example zu integration.env und konfigurieren Sie es.
    pause
    exit /b 1
)

REM Set log file name with current date
set "logfile=logs\integration_%date:~-4,4%-%date:~-10,2%-%date:~-7,2%.log"

echo Führe Integration aus...
echo Logdatei: %logfile%
echo.

REM Run the Snipe-IT maintenance integration script and log output
echo [%date% %time%] Snipe-IT Maintenance Integration gestartet >> "%logfile%"
python snipe_maintenance_integration.py >> "%logfile%" 2>&1
set "exit_code=%errorlevel%"

echo [%date% %time%] Integration beendet mit Exit-Code: %exit_code% >> "%logfile%"

if %exit_code% equ 0 (
    echo ✓ Integration erfolgreich abgeschlossen!
) else (
    echo ✗ Integration mit Fehlern beendet (Exit-Code: %exit_code%)
)

echo.
echo Endzeit: %date% %time%
echo Logdatei: %logfile%
echo.

REM If running interactively, pause to show results
echo %cmdcmdline% | find /i "%~0" >nul
if not errorlevel 1 (
    echo Drücken Sie eine beliebige Taste zum Beenden...
    pause >nul
)
