# SHL Assessment Recommender — Approach Document (draft)

## 1. Problem framing

The agent must move recruiters from vague hiring intent to a grounded shortlist of SHL Individual Test Solutions in ≤8 turns, without hallucinating products or URLs. The service is stateless: every `/chat` call receives the full message history.

## 2. Architecture

```
User messages → Guardrails (legal/off-topic/injection)
             → BM25 retrieval over catalog (name, description, keys, job levels)
             → LLM planner (Groq Llama 3.3 70B) with strict JSON output
             → Catalog validation (entity IDs → name/url/test_type)
             → ChatResponse
```

**Stack:** FastAPI, rank-bm25, Groq (primary) / Gemini (fallback), Render for deployment.

## 3. Retrieval design

- Preprocessed catalog JSON (377 products) with derived `test_type` from SHL key categories.
- BM25 index built at startup for low latency (<30s per turn).
- Domain-specific query boosting (e.g. contact-center → SVAR + simulations; finance graduate → numerical reasoning + accounting).
- Noise filtering to deprioritize irrelevant products (e.g. generic HR training content).
- Compare mode resolves product aliases (OPQ, GSA, DSI) to catalog entries.

## 4. Agent / prompt design

Single LLM call per turn with a system prompt defining five actions: `clarify`, `recommend`, `compare`, `refuse`, `confirm`.

Key rules encoded in the prompt:
- Do not recommend on vague first turns.
- Include OPQ32r by default for many hires unless user opts out.
- Refine updates the shortlist; do not restart.
- Compare answers must cite catalog descriptions only.
- Refuse legal/regulatory interpretation.

Post-processing validates every `recommendation_entity_id` against the catalog before returning URLs.

## 5. Evaluation approach

- `scripts/eval.py` replays the 10 public conversation traces and computes Recall@10 on final shortlists.
- Manual probes: vague-query clarification, legal refusal (C7), mid-conversation refine (C4/C8/C9), compare without hallucination (C3/C6).
- Iteration loop: adjust retrieval boosts and prompt rules when recall drops on specific personas.

## 6. What didn't work initially

- Raw BM25 on the full conversation pulled irrelevant items (e.g. "Interviewing and Hiring Concepts" for finance queries).
- Without an LLM, heuristic fallback cannot handle multi-turn refine/compare reliably.
- Catalog JSON contained control characters; required sanitization on load.

## 7. AI tools used

- Cursor / Claude for scaffolding, retrieval tuning, and documentation.
- Groq API for runtime agent orchestration.

## 8. Deployment

- Docker + Render web service.
- `GET /health` for cold-start readiness (≤2 min).
- Environment variables: `GROQ_API_KEY`, optional `GEMINI_API_KEY`.
