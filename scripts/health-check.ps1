$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health/deep" -TimeoutSec 5
if ($health.status -ne "ok") { throw "API local não respondeu com status ok." }
if (-not (Test-Path (Join-Path $root "data\database"))) { throw "Diretório de banco ausente." }
if (-not (Test-Path (Join-Path $root "data\evidence"))) { throw "Diretório de evidências ausente." }
if (-not (Test-Path (Join-Path $root "backend\app"))) { throw "Backend ausente." }
if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) { Write-Warning "Dependências do frontend ainda não instaladas." }
Write-Host "[OK] API: $($health.status)" -ForegroundColor Green
Write-Host "[OK] Banco: $($health.database) | Filesystem: $($health.filesystem) | Browser: $($health.browser)" -ForegroundColor Green
Write-Host "[INFO] HIBP: $($health.connectors.have_i_been_pwned) | IA local: $($health.ai)" -ForegroundColor Yellow
