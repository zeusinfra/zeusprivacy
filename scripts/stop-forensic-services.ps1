$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ComposeFile = Join-Path $Root "infra\spiderfoot\docker-compose.yml"
docker compose -f $ComposeFile down
Write-Host "Serviços forenses interrompidos. O volume local de evidências foi preservado." -ForegroundColor Yellow
