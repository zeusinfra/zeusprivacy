$root = Split-Path $PSScriptRoot -Parent
$state = Join-Path $root "data\logs\processes.json"
if (Test-Path $state) {
  $processes = Get-Content $state | ConvertFrom-Json
  foreach ($id in @($processes.backend, $processes.frontend)) { if ($id) { Stop-Process -Id ([int]$id) -Force -ErrorAction SilentlyContinue } }
  Remove-Item $state -Force -ErrorAction SilentlyContinue
}
Get-Process python,node -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$root*" } | Stop-Process -Force -ErrorAction SilentlyContinue
Write-Host "ZEUS Privacy encerrado." -ForegroundColor Green
