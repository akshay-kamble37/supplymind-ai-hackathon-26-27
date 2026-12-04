param([switch]$EnableLocalModel,[switch]$EnableMcp,[switch]$UseLocalPostgres,[switch]$EnableWorker,[string]$DatabaseFile)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path '.venv\Scripts\python.exe')) { throw 'Run scripts\setup-local.ps1 first.' }
$env:APP_ENV='development'
$env:RENDER='false'
if ($DatabaseFile -and $UseLocalPostgres) { throw 'Choose either a local SQLite file or local PostgreSQL.' }
if ($UseLocalPostgres) {
    if (-not $env:SUPPLYMIND_LOCAL_DATABASE_URL) { throw 'Set SUPPLYMIND_LOCAL_DATABASE_URL securely to a dedicated local PostgreSQL database.' }
    # Validate without printing the URL or accepting a deployed database.
    & .\.venv\Scripts\python.exe -c "import os; from urllib.parse import urlsplit; u=urlsplit(os.environ['SUPPLYMIND_LOCAL_DATABASE_URL']); assert u.scheme in ('postgresql','postgresql+psycopg') and u.hostname in ('127.0.0.1','localhost','::1') and u.path=='/supplymind_local', 'Expected local PostgreSQL database supplymind_local'"
    if ($LASTEXITCODE -ne 0) { throw 'Invalid local PostgreSQL target.' }
    $env:DATABASE_URL=$env:SUPPLYMIND_LOCAL_DATABASE_URL
}
if ($EnableWorker -and -not $UseLocalPostgres) { throw 'Worker requires -UseLocalPostgres.' }
$env:ENABLE_LOCAL_MODEL=([bool]$EnableLocalModel).ToString().ToLowerInvariant()
$env:ENABLE_HOSTED_MCP=([bool]$EnableMcp).ToString().ToLowerInvariant()
$env:ENABLE_EMBEDDED_WORKER=([bool]$EnableWorker).ToString().ToLowerInvariant()
$env:MCP_ALLOWED_HOSTS='localhost:*,127.0.0.1:*'
$env:ENABLE_WORKFLOW_WORKER='false'
$env:ENABLE_ACCOUNT_EMAIL='false'
$env:REQUIRE_VERIFIED_EMAIL='false'
 # Select the existing local database, never silently create a replacement for an existing account.
if ($UseLocalPostgres) {
    & .\.venv\Scripts\python.exe -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed. Preserve the database and review the error; do not delete data.' }
} else {
    $arguments = @('-m','app.local_database')
    if ($DatabaseFile) { $arguments += @('--file',$DatabaseFile) }
    $selected = & .\.venv\Scripts\python.exe @arguments
    if ($LASTEXITCODE -ne 0 -or -not $selected) { throw 'Local database selection failed. Review the message above; do not delete either file.' }
    $env:DATABASE_URL = [string]$selected
    Write-Host ('Local SQLite file: ' + $env:DATABASE_URL.Substring(10))
}
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
if ($LASTEXITCODE -ne 0) { throw 'Backend exited with an error.' }
