$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
if (-not (Test-Path ".venv\Scripts\python.exe")) { Write-Host "Execute scripts\install.ps1 primeiro." -ForegroundColor Yellow; exit 1 }
$logDir = "$root\data\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$backend = Start-Process -FilePath ".venv\Scripts\python.exe" -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000" -WorkingDirectory "$root\backend" -RedirectStandardOutput "$logDir\backend.out.log" -RedirectStandardError "$logDir\backend.err.log" -PassThru
$frontend = Start-Process -FilePath "npm.cmd" -ArgumentList "run dev" -WorkingDirectory "$root\frontend" -PassThru
Set-Content -Path "$root\data\logs\processes.json" -Value (@{ backend = $backend.Id; frontend = $frontend.Id; started_at = (Get-Date).ToString("o") } | ConvertTo-Json)
Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:5173"
Write-Host "ZEUS Privacy iniciado." -ForegroundColor Green
Write-Host "Backend: http://127.0.0.1:8000"
Write-Host "Frontend: http://127.0.0.1:5173"
