# SHL Assessment Recommender — Gemini Version

This is the **Gemini API** version of the project. The original Groq version is in `~/Desktop/SHL`.

Uses **Google Gemini** (`gemini-flash-latest`) instead of Groq to avoid Groq free-tier rate limits.

## Quick start

```bash
cd ~/Desktop/SHL-gemini
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # already configured if .env exists
./run.sh
```

Server runs on **http://127.0.0.1:8002** (port 8002 so it won't clash with the Groq version on 8001).

## Verify it works

```bash
# Health
curl http://127.0.0.1:8002/health

# Vague query (should clarify, no recommendations)
curl -X POST http://127.0.0.1:8002/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"I need an assessment."}]}'

# Specific query (should recommend)
curl -X POST http://127.0.0.1:8002/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hiring graduate financial analysts. Need numerical reasoning and finance knowledge."}]}'
```

## Run evaluation

```bash
lsof -ti:8002 | xargs kill -9   # stop server first
python scripts/eval.py --file C1.md --turn-delay 3
python scripts/eval.py --turn-delay 3 --conv-delay 5   # all 10 conversations
```

## Environment variables

| Variable | Value |
|----------|-------|
| `LLM_PROVIDER` | `gemini` |
| `GEMINI_API_KEY` | your Google API key |
| `GEMINI_MODEL` | `gemini-flash-latest` |

## Deploy (Render)

1. Push this folder to GitHub (do **not** commit `.env`)
2. Render → New Web Service → connect repo
3. Set `GEMINI_API_KEY` in environment variables
4. Deploy and submit the public URL

## Folder layout

```
~/Desktop/SHL          ← Groq version (port 8001)
~/Desktop/SHL-gemini   ← Gemini version (port 8002)  ← use this to submit
```

Deploy to Render with `GEMINI_API_KEY` set in environment variables (see `render.yaml`).
