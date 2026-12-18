@echo off
REM JobScout Cockpit starten (Windows Doppelklick)
cd /d "%~dp0" || exit /b 1

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 jobscout_app.py %*
    exit /b %errorlevel%
)

where python >nul 2>&1
if %errorlevel%==0 (
    python jobscout_app.py %*
    exit /b %errorlevel%
)

echo Fehler: Python 3 wurde nicht gefunden (py -3 oder python).
pause
exit /b 1
