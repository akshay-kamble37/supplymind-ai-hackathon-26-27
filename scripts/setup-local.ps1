$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
# Use Python 3.12 and Node.js 22, matching CI.
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Install Python 3.12 with the Windows Python launcher (py).' }
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { throw 'Install Node.js 22 LTS and restart PowerShell.' }
if (-not (Test-Path '.venv\Scripts\python.exe')) {
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
& .\.venv\Scripts\python.exe -c "import sys; assert sys.version_info[:2] == (3,12), 'Use Python 3.12; create a new virtual environment'"
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment must use Python 3.12.' }
& .\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
Push-Location frontend
try {
    & npm.cmd install --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
} finally { Pop-Location }
Write-Host 'Setup complete. Start backend and frontend in separate PowerShell windows.'
