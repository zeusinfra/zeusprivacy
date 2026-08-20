param(
  [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ComposeFile = Join-Path $Root "infra\spiderfoot\docker-compose.yml"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
  throw "Docker Desktop não foi encontrado. Instale e inicie o Docker Desktop antes de continuar."
}

docker info | Out-Null
if ($LASTEXITCODE -ne 0) {
  throw "Docker Desktop não está pronto. Abra o aplicativo e aguarde o mecanismo iniciar."
}

$ComposeArgs = @("-f", $ComposeFile, "up", "-d")
if ($Rebuild) { $ComposeArgs += "--build" }

$ComposeStandalone = Get-Command docker-compose -ErrorAction SilentlyContinue
if ($ComposeStandalone) {
  & $ComposeStandalone.Source @ComposeArgs
} else {
  & docker compose @ComposeArgs
}
if ($LASTEXITCODE -ne 0) {
  throw "O SpiderFoot não foi iniciado. Consulte os logs do Docker antes de continuar."
}

Write-Host "SpiderFoot forense disponível somente em http://127.0.0.1:5001" -ForegroundColor Green
Write-Host "Política aplicada: revisão humana, allowlist e sem login/CAPTCHA/Tor." -ForegroundColor Cyan
