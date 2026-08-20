$ErrorActionPreference = "Stop"
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "       ZEUS PRIVACY INTELLIGENCE" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$isWindows = [Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT
if (-not $isWindows) { throw "Este instalador foi projetado exclusivamente para Windows 11." }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw "Python 3.12+ não encontrado." }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js não encontrado." }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "npm não encontrado." }
Write-Host "[OK] Windows, Python, Node.js e npm detectados" -ForegroundColor Green

Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv\Scripts\python.exe")) { python -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm install
& ..\.venv\Scripts\playwright.exe install chromium
Set-Location ..
New-Item -ItemType Directory -Force -Path data\database,data\evidence,data\screenshots,data\reports,data\exports,data\backups,data\cache,data\logs | Out-Null
& .\.venv\Scripts\alembic.exe upgrade head
if ($LASTEXITCODE -ne 0) { throw "Falha ao executar as migrations do banco." }
& .\.venv\Scripts\python.exe scripts\seed_sources.py
if ($LASTEXITCODE -ne 0) { throw "Falha ao inicializar o catálogo de fontes." }
Write-Host "[OK] Banco SQLite e catálogo inicial de fontes preparados" -ForegroundColor Green
if (Test-Path "scripts\health-check.ps1") { & powershell -NoProfile -ExecutionPolicy Bypass -File scripts\health-check.ps1 }
Write-Host "`nInstalação concluída. Execute .\scripts\start.ps1 para iniciar." -ForegroundColor Green
