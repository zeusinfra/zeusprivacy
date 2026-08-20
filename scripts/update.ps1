$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
if (Test-Path ".venv\Scripts\python.exe") { & .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt }
Set-Location frontend
npm install
Write-Host "Dependências atualizadas. Revise o changelog antes de executar em produção." -ForegroundColor Green
