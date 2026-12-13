$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        Write-Host 'Creating GuardianAI Python environment…'
        & py -3 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment. Install Python 3.10 or newer.' }
    }
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

    Write-Host 'Checking project dependencies…'
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet access and try again.' }

    if (-not (Test-Path -LiteralPath 'credentials.json')) {
        throw 'credentials.json is missing. Download an OAuth Desktop app JSON from Google Cloud Console, rename it credentials.json, and place it in this GuardianAI folder.'
    }

    Write-Host 'Opening Google sign-in so you can authorize GuardianAI to SEND email only…' -ForegroundColor Cyan
    & $python authorize_gmail.py
    if ($LASTEXITCODE -ne 0) { throw 'Google authorization did not complete. Read the message above, correct the setup, and run this script again.' }

    Write-Host 'Starting GuardianAI. SOS recipient is loaded from your private local recipient configuration.' -ForegroundColor Green
    Write-Host 'Open http://127.0.0.1:8000 in Chrome or Edge. Keep this window open.'
    & $python app.py
    if ($LASTEXITCODE -ne 0) { throw 'GuardianAI stopped with an error.' }
}
catch {
    Write-Host "`nSETUP ERROR: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    Write-Host "`nPress Enter to close this window." -ForegroundColor Yellow
    Read-Host | Out-Null
}
