from __future__ import annotations

import re
from typing import Iterable

from app.catalog import Catalog, CatalogItem
from app.guardrails import extract_compare_terms, is_compare_request
from app.models import Message
from app.catalog import tokenize


def build_retrieval_query(messages: list[Message]) -> str:
    parts: list[str] = []
    for msg in messages:
        parts.append(msg.content)
    return "\n".join(parts)


def retrieve_candidates(catalog: Catalog, messages: list[Message], top_k: int) -> list[CatalogItem]:
    query = build_retrieval_query(messages)
    results = catalog.search(query, top_k=top_k * 2)

    last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
    if is_compare_request(last_user):
        names = [item.name for item in catalog.items]
        for name in extract_compare_terms(last_user, names):
            item = catalog.find_by_name_fragment(name)
            if item and item not in results:
                results.insert(0, item)

    text = query.lower()
    boost_terms = _boost_terms_for_query(text)
    for term in boost_terms:
        for item in catalog.search(term, top_k=5):
            if item not in results:
                results.insert(0, item)

    results = _rerank_and_filter(results, text)
    return results[:top_k]


def _boost_terms_for_query(text: str) -> list[str]:
    boost_terms: list[str] = []
    if any(k in text for k in ("java", "spring", "sql", "aws", "docker", "angular")):
        boost_terms.extend(["core java", "spring", "sql", "aws", "docker", "verify interactive g+"])
    if any(k in text for k in ("graduate", "trainee", "final-year", "student")):
        boost_terms.extend(["graduate scenarios", "verify interactive g+", "opq32r", "numerical reasoning"])
    if any(k in text for k in ("contact centre", "contact center", "call center", "customer service")):
        boost_terms.extend(["contact center", "svar spoken english", "customer service", "call simulation"])
    if any(k in text for k in ("sales", "re-skill", "reskill", "audit")):
        boost_terms.extend(["global skills assessment", "opq mq sales", "sales transformation"])
    if any(k in text for k in ("safety", "plant", "industrial", "manufacturing")):
        boost_terms.extend(["dependability and safety", "safety and dependability", "workplace health and safety"])
    if any(k in text for k in ("leadership", "cxo", "director", "executive")):
        boost_terms.extend(["opq32r", "opq leadership", "opq universal competency"])
    if any(k in text for k in ("rust", "networking", "linux")):
        boost_terms.extend(["linux programming", "networking and implementation", "smart interview live coding"])
    if any(k in text for k in ("excel", "word", "admin")):
        boost_terms.extend(["ms excel", "ms word", "microsoft excel", "microsoft word", "opq32r"])
    if any(k in text for k in ("hipaa", "healthcare", "medical", "spanish", "bilingual")):
        boost_terms.extend(["hipaa", "medical terminology", "dependability and safety", "opq32r", "microsoft word"])
    if any(k in text for k in ("financial", "accounting", "numerical")):
        boost_terms.extend(
            [
                "numerical reasoning",
                "financial accounting",
                "basic statistics",
                "graduate scenarios",
                "opq32r",
            ]
        )
    return boost_terms


NOISE_PATTERNS = [
    "interviewing and hiring concepts",
    "verify g+ - ability test report",
    "verify g+ - candidate report",
    "verify - numerical ability",
]


def _is_noise_item(item: CatalogItem) -> bool:
    lower = item.name.lower()
    return any(noise in lower for noise in NOISE_PATTERNS)


def filter_noise_items(items: list[CatalogItem]) -> list[CatalogItem]:
    return [item for item in items if not _is_noise_item(item)]


def _rerank_and_filter(items: list[CatalogItem], query: str) -> list[CatalogItem]:
    q_tokens = set(tokenize(query))

    def score(item: CatalogItem) -> float:
        name_tokens = set(tokenize(item.name))
        overlap = len(q_tokens & name_tokens)
        penalty = 0.0
        lower_name = item.name.lower()
        for noise in NOISE_PATTERNS:
            if noise in lower_name:
                penalty += 5.0
        if "report" in lower_name and "report" not in query and "development" not in query:
            penalty += 0.5
        return overlap * 2 - penalty

    unique: list[CatalogItem] = []
    seen: set[str] = set()
    for item in items:
        if item.entity_id not in seen:
            seen.add(item.entity_id)
            unique.append(item)
    return sorted(unique, key=score, reverse=True)


def extract_prior_recommendation_urls(messages: list[Message]) -> list[str]:
    urls: list[str] = []
    for msg in messages:
        if msg.role != "assistant":
            continue
        for match in re.finditer(r"https://www\.shl\.com/products/product-catalog/view/[^\s)>\"]+", msg.content):
            url = match.group(0).rstrip("/") + "/"
            if url not in urls:
                urls.append(url)
    return urls


def prior_recommendations(catalog: Catalog, messages: list[Message]) -> list[CatalogItem]:
    items: list[CatalogItem] = []
    for url in extract_prior_recommendation_urls(messages):
        item = catalog.by_url.get(url) or catalog.by_url.get(url.rstrip("/"))
        if item and item not in items:
            items.append(item)
    return items


def conversation_turn_count(messages: list[Message]) -> int:
    return len(messages)


def has_enough_context_to_recommend(messages: list[Message]) -> bool:
    text = " ".join(m.content for m in messages if m.role == "user").lower()
    if len(text.split()) >= 25:
        return True
    signals = [
        "java",
        "spring",
        "sql",
        "aws",
        "docker",
        "graduate",
        "financial",
        "contact center",
        "contact centre",
        "sales",
        "safety",
        "plant",
        "excel",
        "word",
        "hipaa",
        "jd",
        "job description",
        "backend",
        "senior ic",
        "english us",
        "hybrid",
        "selection",
        "benchmark",
        "cxo",
        "director",
        "15 years",
        "simulation",
        "personality",
        "cognitive",
        "situational",
        "trainee",
        "rust",
        "networking",
        "re-skill",
        "audit",
    ]
    hits = sum(1 for s in signals if s in text)
    return hits >= 2


def is_initial_vague(messages: list[Message]) -> bool:
    if len(messages) != 1:
        return False
    text = messages[0].content.lower().strip()
    vague_starts = [
        "we need a solution",
        "i need an assessment",
        "help me",
        "recommend",
        "what should i use",
        "senior leadership",
    ]
    if any(text.startswith(v) for v in vague_starts):
        return True
    if len(text.split()) <= 8 and "hiring" not in text and "jd" not in text:
        return ("solution" in text or text.endswith("?")) and len(text) < 60
    return False


def format_catalog_context(items: Iterable[CatalogItem]) -> str:
    return "\n".join(item.to_context() for item in items)
