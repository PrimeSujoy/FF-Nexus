# FF Nexus Windows Setup Script
$ErrorActionPreference = "Stop"

Write-Host "Setting up FF Nexus..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example — remember to customize secrets!" -ForegroundColor Yellow
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m pip install -r telegram-bot\requirements.txt
.\.venv\Scripts\alembic.exe upgrade head

Push-Location frontend
npm install
npm run build
Pop-Location

Write-Host "Setup complete. Start backend: .\.venv\Scripts\uvicorn.exe backend.main:app --port 8000" -ForegroundColor Green
Write-Host "Start frontend: cd frontend; npm run start" -ForegroundColor Green
