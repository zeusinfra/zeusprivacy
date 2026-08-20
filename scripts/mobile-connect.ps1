param(
  [ValidateSet("Connect", "Status", "Disconnect")]
  [string]$Action = "Connect",
  [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
if (-not (Get-Command adb -ErrorAction SilentlyContinue)) { throw "ADB não foi encontrado. Instale Android Platform Tools e adicione adb ao PATH." }

if ($Action -eq "Disconnect") { adb reverse --remove "tcp:$Port"; Write-Host "Encaminhamento removido."; exit 0 }

$device = (adb devices | Select-String "`tdevice$" | Select-Object -First 1)
if (-not $device) { throw "Nenhum telefone autorizado. Ative Depuração USB, reconecte o cabo e aceite a chave RSA no Android." }

if ($Action -eq "Connect") {
  try { Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$Port/api/health" -TimeoutSec 4 | Out-Null }
  catch { throw "O backend ZEUS não respondeu em 127.0.0.1:$Port. Execute .\scripts\start.ps1 antes de conectar o Android." }
  adb reverse "tcp:$Port" "tcp:$Port" | Out-Null
}

adb reverse --list
Write-Host "ZEUS Mobile conectado por USB/ADB. O backend continua restrito ao loopback do Windows." -ForegroundColor Green
