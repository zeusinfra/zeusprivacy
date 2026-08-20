$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$answer = Read-Host "Isso apagará banco, relatórios, exports e logs. Digite RESET para continuar"
if ($answer -ne "RESET") { Write-Host "Operação cancelada."; exit 0 }
Remove-Item "$root\data\database\zeus_privacy.db" -Force -ErrorAction SilentlyContinue
Get-ChildItem "$root\data\reports","$root\data\exports","$root\data\logs" -File -ErrorAction SilentlyContinue | Remove-Item -Force
Write-Host "Dados locais resetados. O sistema iniciará vazio na próxima inicialização." -ForegroundColor Green
