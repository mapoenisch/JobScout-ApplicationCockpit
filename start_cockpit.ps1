# JobScout Cockpit starten (PowerShell)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 jobscout_app.py @args
    exit $LASTEXITCODE
}

if (Get-Command python -ErrorAction SilentlyContinue) {
    & python jobscout_app.py @args
    exit $LASTEXITCODE
}

Write-Error "Python 3 wurde nicht gefunden (py -3 oder python)."
exit 1
