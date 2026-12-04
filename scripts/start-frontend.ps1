$ErrorActionPreference = 'Stop'
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) 'frontend')
if (-not (Test-Path 'node_modules\next')) { throw 'Run scripts\setup-local.ps1 first.' }
$env:SUPPLYMIND_BACKEND_URL='http://127.0.0.1:8000'
& npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
if ($LASTEXITCODE -ne 0) { throw 'Frontend exited with an error.' }
