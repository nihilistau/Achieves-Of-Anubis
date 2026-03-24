# RaConstruct: One-Click Local Dev Startup
# ==========================================
# Run from project root: .\scripts\start.ps1
# Requires: Python venv, LM Studio running with `lms link` active

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "  RaConstruct - Scarab of Ra Backend Server   " -ForegroundColor Yellow
Write-Host "==============================================" -ForegroundColor Cyan

# 1. Activate virtual environment
$venvPath = Join-Path $PSScriptRoot "..\venv\Scripts\Activate.ps1"
if (Test-Path $venvPath) {
    & $venvPath
    Write-Host "[OK] Virtual environment activated." -ForegroundColor Green
} else {
    Write-Host "[WARN] venv not found at $venvPath. Using system Python." -ForegroundColor Yellow
}

# 2. Verify LM Studio is reachable
Write-Host "Checking Beast (LM Studio) link at http://127.0.0.1:1234/v1..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:1234/v1/models" -TimeoutSec 2 -ErrorAction Stop
    Write-Host "[OK] Beast is online." -ForegroundColor Green
} catch {
    Write-Host "[WARN] Beast not responding. Start LM Studio and run 'lms link' if using remote model." -ForegroundColor Yellow
    Write-Host "       Server will start in mock/fallback mode." -ForegroundColor Yellow
}

# 3. Start FastAPI backend
Write-Host ""
Write-Host "Starting backend on http://localhost:8000 ..." -ForegroundColor Cyan
Write-Host "Field Terminal: http://localhost:8000/mobile.html" -ForegroundColor Magenta
Write-Host "Command Center: http://localhost:8000" -ForegroundColor Magenta
Write-Host ""

$env:PYTHONPATH = Join-Path $PSScriptRoot "..\src"
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload --app-dir (Join-Path $PSScriptRoot "..\src")
