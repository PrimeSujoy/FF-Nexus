#!/usr/bin/env bash
set -euo pipefail

echo "Setting up FF Nexus..."
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "Created .env from .env.example — customize secrets before production!"
fi

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt
pip install -r telegram-bot/requirements.txt
alembic upgrade head

cd frontend
npm install
npm run build
cd ..

echo "Setup complete."
echo "Run backend: .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000"
echo "Run frontend: cd frontend && npm run start"
