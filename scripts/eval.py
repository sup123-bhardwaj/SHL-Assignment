#!/usr/bin/env python3
"""Replay sample conversations and compute Recall@10 on final shortlists."""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent import handle_chat
from app.models import Message

CONV_DIR = ROOT / "GenAI_SampleConversations"


def parse_conversation(path: Path) -> list[dict]:
    text = path.read_text()
    turns: list[dict] = []
    blocks = re.split(r"### Turn \d+", text)[1:]
    for block in blocks:
        user_match = re.search(r"\*\*User\*\*\s*\n+>\s*(.*?)(?=\n\*\*Agent\*\*|\Z)", block, re.S)
        agent_match = re.search(r"\*\*Agent\*\*\s*\n+(.*?)(?=_No recommendations|_\`end_of_conversation\`|\Z)", block, re.S)
        rec_urls = re.findall(
            r"https://www\.shl\.com/products/product-catalog/view/[^>\s|]+",
            block,
        )
        end = "end_of_conversation`: **true**" in block
        turns.append(
            {
                "user": user_match.group(1).strip() if user_match else "",
                "expected_urls": [u.rstrip("/") + "/" for u in rec_urls if "Agent" not in u],
                "end": end,
            }
        )
    return turns


def recall_at_k(expected: list[str], predicted: list[str], k: int = 10) -> float:
    if not expected:
        return 1.0
    pred = predicted[:k]
    hits = sum(1 for url in expected if url in pred)
    return hits / len(expected)


async def replay(path: Path, turn_delay: float) -> dict:
    turns = parse_conversation(path)
    messages: list[Message] = []
    final_expected: list[str] = []
    final_predicted: list[str] = []
    end_flag = False

    for turn in turns:
        messages.append(Message(role="user", content=turn["user"]))
        await asyncio.sleep(turn_delay)
        resp = await handle_chat(messages)
        messages.append(Message(role="assistant", content=resp.reply))
        if turn["end"]:
            final_expected = turn["expected_urls"]
            final_predicted = [r.url for r in resp.recommendations]
            end_flag = resp.end_of_conversation

    return {
        "file": path.name,
        "recall@10": recall_at_k(final_expected, final_predicted),
        "expected": len(final_expected),
        "predicted": len(final_predicted),
        "end_of_conversation": end_flag,
    }


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=str, default="")
    parser.add_argument(
        "--turn-delay",
        type=float,
        default=4.0,
        help="Seconds to wait between turns (Groq free tier needs 3-5s).",
    )
    parser.add_argument(
        "--conv-delay",
        type=float,
        default=8.0,
        help="Seconds to wait between conversations.",
    )
    args = parser.parse_args()

    files = [CONV_DIR / args.file] if args.file else sorted(CONV_DIR.glob("C*.md"))
    results = []
    for i, path in enumerate(files):
        if i > 0:
            await asyncio.sleep(args.conv_delay)
        print(f"Replaying {path.name}...")
        results.append(await replay(path, args.turn_delay))

    recalls = [r["recall@10"] for r in results if r["expected"]]
    mean_recall = sum(recalls) / len(recalls) if recalls else 0.0
    print("\nResults:")
    for r in results:
        print(
            f"  {r['file']}: recall@10={r['recall@10']:.2f} "
            f"(expected={r['expected']}, predicted={r['predicted']}, end={r['end_of_conversation']})"
        )
    print(f"\nMean Recall@10: {mean_recall:.3f}")


if __name__ == "__main__":
    asyncio.run(main())
