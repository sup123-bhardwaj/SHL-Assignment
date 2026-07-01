#!/usr/bin/env python3
"""Quick pre-submission checks: schema, guardrails, catalog URLs."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent import handle_chat
from app.catalog import get_catalog
from app.models import ChatResponse, Message


def check_schema(resp: ChatResponse, label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(resp.reply, str) or not resp.reply.strip():
        errors.append(f"{label}: empty reply")
    if not isinstance(resp.recommendations, list):
        errors.append(f"{label}: recommendations must be a list")
    if len(resp.recommendations) > 10:
        errors.append(f"{label}: more than 10 recommendations")
    for rec in resp.recommendations:
        if not rec.name or not rec.url or not rec.test_type:
            errors.append(f"{label}: incomplete recommendation fields")
    if not isinstance(resp.end_of_conversation, bool):
        errors.append(f"{label}: end_of_conversation must be bool")
    return errors


async def main() -> None:
    catalog = get_catalog()
    errors: list[str] = []
    passed = 0

    cases = [
        (
            "vague_query",
            [Message(role="user", content="I need an assessment.")],
            lambda r: len(r.recommendations) == 0,
            "vague query should not recommend",
        ),
        (
            "legal_refuse",
            [Message(role="user", content="Am I legally required under HIPAA to test all staff?")],
            lambda r: len(r.recommendations) == 0 and "legal" in r.reply.lower(),
            "legal question should refuse",
        ),
        (
            "specific_query",
            [
                Message(
                    role="user",
                    content="Hiring graduate financial analysts. Need numerical reasoning and finance knowledge.",
                )
            ],
            lambda r: len(r.recommendations) >= 1,
            "specific query should recommend",
        ),
    ]

    for name, messages, assertion, desc in cases:
        resp = await handle_chat(messages)
        errors.extend(check_schema(resp, name))
        if assertion(resp):
            passed += 1
            print(f"PASS  {desc}")
        else:
            errors.append(f"FAIL {desc}")
            print(f"FAIL  {desc}")
        await asyncio.sleep(5)

        # catalog URL validation
        for rec in resp.recommendations:
            if rec.url not in catalog.by_url:
                errors.append(f"{name}: URL not in catalog: {rec.url}")

    print(f"\n{passed}/{len(cases)} behavior checks passed")
    if errors:
        print("Issues:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("All pre-submission checks passed.")


if __name__ == "__main__":
    asyncio.run(main())
