$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$stamp = Get-Date -Format "yyyy-MM-dd_HH-mm"
$destination = Join-Path $root "data\backups\backup_$stamp.zip"
$temp = Join-Path $env:TEMP "zeus_backup_$stamp"
New-Item -ItemType Directory -Force -Path $temp | Out-Null
foreach ($folder in @("database", "evidence", "screenshots", "reports", "exports", "cache", "logs")) {
  $source = Join-Path $root "data\$folder"
  if (Test-Path $source) { Copy-Item $source (Join-Path $temp $folder) -Recurse -Force }
}
foreach ($file in @(".env.example", "README.md")) {
  $source = Join-Path $root $file
  if (Test-Path $source) { Copy-Item $source (Join-Path $temp $file) -Force }
}
$manifest = [ordered]@{ created_at = (Get-Date).ToUniversalTime().ToString("o"); includes = @("database", "evidence", "screenshots", "reports", "exports", "cache", "logs", "configuration_without_secrets"); secrets_included = $false }
$manifest | ConvertTo-Json | Set-Content (Join-Path $temp "backup-manifest.json") -Encoding UTF8
Compress-Archive -Path "$temp\*" -DestinationPath $destination -Force
Remove-Item $temp -Recurse -Force
Write-Host "Backup criado: $destination" -ForegroundColor Green
