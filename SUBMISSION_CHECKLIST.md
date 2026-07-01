# Submission Checklist — SHL AI Intern Assignment

## Required by SHL

| Item | Status | Notes |
|------|--------|-------|
| FastAPI `GET /health` | ✅ Done locally | Returns `{"status":"ok"}` |
| FastAPI `POST /chat` | ✅ Done locally | Correct JSON schema |
| Catalog-grounded recommendations | ✅ Done | All URLs validated against catalog |
| **Public deployed URL** | ❌ **NOT DONE** | **Required for submission** |
| Approach document (≤2 pages) | ⚠️ Draft ready | Edit `APPROACH.md` and export PDF |

## You CANNOT submit yet until:

1. **Deploy to a public host** (Render recommended — `render.yaml` included)
2. **Verify live endpoints** from the internet (not just localhost)
3. **Finalize approach doc** as PDF

---

## Deploy to Render (15 minutes)

1. Create a GitHub repo and push this project (do **not** push `.env`)
2. Go to https://render.com → New → Web Service → connect repo
3. Render will detect `render.yaml` automatically, OR set manually:
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variable: `GROQ_API_KEY` = your key
5. Optional: `GROQ_MODEL` = `llama-3.1-8b-instant` (better free-tier limits)
6. Deploy → copy URL e.g. `https://shl-assessment-recommender.onrender.com`

### Verify deployment

```bash
curl https://YOUR-URL.onrender.com/health
curl -X POST https://YOUR-URL.onrender.com/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"We need a solution for senior leadership."}]}'
```

---

## What to submit in the form

1. **API URL:** `https://YOUR-URL.onrender.com` (no trailing path)
2. **Approach PDF:** export from `APPROACH.md`

---

## Local verification (already passed)

- Schema: `reply`, `recommendations[]`, `end_of_conversation` ✅
- Vague query → empty recommendations ✅
- Specific query → catalog URLs only ✅
- 377 catalog products loaded ✅

## Eval note

Run eval **with server stopped** to avoid Groq rate limits:

```bash
lsof -ti:8001 | xargs kill -9
python scripts/eval.py --file C1.md --turn-delay 5
```

Full eval takes ~15 min with `--turn-delay 5 --conv-delay 10`.
