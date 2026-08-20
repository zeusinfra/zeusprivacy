$projectRoot = Split-Path $PSScriptRoot -Parent
$tempRoot = Join-Path $env:TEMP ("zeus-tests-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
Copy-Item -Path (Join-Path $projectRoot "backend") -Destination (Join-Path $tempRoot "backend") -Recurse -Force
try {
    Push-Location (Join-Path $tempRoot "backend")
    & (Join-Path $projectRoot ".venv\Scripts\python.exe") -m pytest -q
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
    Remove-Item -Path $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}
