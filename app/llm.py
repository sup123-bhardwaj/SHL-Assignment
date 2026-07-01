from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import httpx

from app.config import Settings


class LLMError(RuntimeError):
    pass


async def call_llm(settings: Settings, system: str, user: str) -> dict[str, Any]:
    provider = settings.llm_provider
    if provider == "auto":
        if settings.gemini_api_key:
            provider = "gemini"
        elif settings.groq_api_key:
            provider = "groq"
        else:
            provider = "none"

    if provider == "gemini":
        return await _call_gemini(settings, system, user)
    if provider == "groq":
        return await _call_groq(settings, system, user)
    raise LLMError("No LLM API key configured. Set GEMINI_API_KEY in .env")


async def _call_gemini(settings: Settings, system: str, user: str) -> dict[str, Any]:
    if not settings.gemini_api_key:
        raise LLMError("GEMINI_API_KEY is not set.")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    payload = {
        "contents": [{"parts": [{"text": f"{system}\n\n{user}"}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": settings.gemini_api_key,
    }
    async with httpx.AsyncClient(timeout=90.0) as client:
        for attempt in range(5):
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code in (429, 503):
                await asyncio.sleep(min(30.0, 2.0 * (2**attempt)))
                continue
            if resp.status_code in (401, 403):
                raise LLMError("Invalid GEMINI_API_KEY. Check your key in Google AI Studio.")
            resp.raise_for_status()
            data = resp.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            return _parse_json(content)
    raise LLMError("Gemini rate limit exceeded after retries. Wait a moment and try again.")


async def _call_groq(settings: Settings, system: str, user: str) -> dict[str, Any]:
    if not settings.groq_api_key:
        raise LLMError("GROQ_API_KEY is not set.")
    payload = {
        "model": settings.groq_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    return _parse_json(content)


def _parse_json(content: str) -> dict[str, Any]:
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if not match:
            raise LLMError("LLM did not return valid JSON.") from None
        return json.loads(match.group(0))
