#!/bin/bash
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -f ".env" ]; then
  echo "Missing .env file. Copy .env.example to .env and add your GEMINI_API_KEY."
  exit 1
fi

echo "Starting SHL Assessment Recommender (Gemini) on http://127.0.0.1:8002"
echo "Health check: curl http://127.0.0.1:8002/health"
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8002 --reload
