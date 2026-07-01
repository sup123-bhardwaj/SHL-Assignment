# How to Run — Gemini Version

Your Groq project is unchanged at `~/Desktop/SHL`.  
This Gemini copy is at `~/Desktop/SHL-gemini` (port **8002**).

## Step 1 — Open Terminal

```bash
cd ~/Desktop/SHL-gemini
```

## Step 2 — Setup (first time only)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`.env` is already configured with your Gemini key.

## Step 3 — Start server

```bash
./run.sh
```

Wait for: `Uvicorn running on http://127.0.0.1:8002`

## Step 4 — Test (new Terminal tab)

```bash
curl http://127.0.0.1:8002/health
```

Expected: `{"status":"ok"}`

```bash
curl -X POST http://127.0.0.1:8002/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"I need an assessment."}]}'
```

Expected: `"recommendations": []` and a clarifying reply.

## Step 5 — Run eval (optional)

```bash
lsof -ti:8002 | xargs kill -9
source .venv/bin/activate
python scripts/eval.py --file C1.md --turn-delay 3
```

## Submit this version

Deploy `SHL-gemini` to Render with env var `GEMINI_API_KEY` (see `render.yaml`).

**Note:** Gemini responses can take 30–90 seconds. SHL's evaluator has a 30s per-call limit — if timeouts occur in production, try `GEMINI_MODEL=gemini-2.0-flash` in `.env` for faster responses.
