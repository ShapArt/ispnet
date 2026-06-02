$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"

function Run-Step($Label, $ScriptBlock) {
  Write-Host ""
  Write-Host "==> ${Label}" -ForegroundColor Cyan
  & $ScriptBlock
  if ($LASTEXITCODE -ne 0) {
    throw "Step failed: ${Label}"
  }
}

Set-Location $Root

Run-Step "Docker Compose build/up" {
  docker compose up -d --build
}

Run-Step "Apply database schema and seed" {
  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\apply_db.ps1
}

Run-Step "API smoke" {
  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_api.ps1
}

Run-Step "API route/RBAC smoke" {
  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_routes.ps1
}

Run-Step "Frontend route and asset smoke" {
  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_frontend.ps1
}

if (Test-Path $Python) {
  Run-Step "Backend compileall" {
    & $Python -m compileall backend\app backend\tests
  }

  Run-Step "Backend pytest" {
    Push-Location backend
    try {
      & $Python -m pytest tests
    } finally {
      Pop-Location
    }
  }
} else {
  Write-Host "WARN backend venv not found, using Docker image for compileall/pytest: $Python" -ForegroundColor Yellow

  Run-Step "Backend compileall (Docker)" {
    docker run --rm -v "${Root}:/work" -w /work/backend -e PYTHONPATH=/work/backend ispnet-backend python -m compileall -q app tests
  }

  Run-Step "Backend pytest (Docker)" {
    docker run --rm -v "${Root}:/work" -w /work/backend -e PYTHONPATH=/work/backend ispnet-backend pytest -q tests
  }
}

Write-Host ""
Write-Host "==> Docker logs quick scan" -ForegroundColor Cyan
$logs = docker compose logs --no-color --since 15m backend frontend
$bad = $logs | Select-String -Pattern "Traceback|Unhandled|ERROR| 500 |TypeError|ReferenceError"
if ($bad) {
  $bad | Select-Object -First 40 | ForEach-Object { Write-Host $_.Line -ForegroundColor Red }
  throw "Potential errors found in recent backend/frontend logs"
}
Write-Host "PASS recent logs do not contain common fatal patterns"

Write-Host ""
Write-Host "FULL CHECK OK" -ForegroundColor Green
