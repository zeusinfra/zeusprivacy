param([Parameter(Mandatory=$true)][string]$BackupFile)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path $BackupFile)) { throw "Arquivo de backup não encontrado: $BackupFile" }
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "stop.ps1")
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$current = Join-Path $root "data\database\zeus_privacy.db"
if (Test-Path $current) { Copy-Item $current "$current.before_restore_$stamp" }
$temp = Join-Path $root "data\backups\restore_$stamp"
New-Item -ItemType Directory -Force -Path $temp | Out-Null
Expand-Archive -LiteralPath $BackupFile -DestinationPath $temp -Force
$restored = Get-ChildItem -Path $temp -Filter "zeus_privacy.db" -Recurse | Select-Object -First 1
if (-not $restored) { throw "O backup não contém zeus_privacy.db." }
Copy-Item $restored.FullName $current -Force
Write-Host "[OK] Banco restaurado. Backup anterior preservado com sufixo before_restore_$stamp" -ForegroundColor Green
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "start.ps1")
