from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.config import get_settings

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class CatalogItem:
    entity_id: str
    name: str
    url: str
    test_type: str
    description: str
    keys: tuple[str, ...]
    job_levels: tuple[str, ...]
    languages: tuple[str, ...]
    duration: str

    def to_context(self) -> str:
        langs = ", ".join(self.languages[:6])
        if len(self.languages) > 6:
            langs += f" (+{len(self.languages) - 6} more)"
        levels = ", ".join(self.job_levels[:6])
        keys = ", ".join(self.keys)
        return (
            f"ID={self.entity_id} | Name={self.name} | test_type={self.test_type} | "
            f"keys={keys} | job_levels={levels} | duration={self.duration or '—'} | "
            f"languages={langs or '—'} | url={self.url} | description={self.description}"
        )


class Catalog:
    def __init__(self, path: Path):
        raw = path.read_bytes()
        clean = re.sub(rb"[\x00-\x1f]", b" ", raw)
        data = json.loads(clean)
        self.items: list[CatalogItem] = []
        self.by_id: dict[str, CatalogItem] = {}
        self.by_name_lower: dict[str, CatalogItem] = {}
        self.by_url: dict[str, CatalogItem] = {}

        for row in data:
            item = CatalogItem(
                entity_id=str(row["entity_id"]),
                name=row["name"],
                url=row["link"],
                test_type=row.get("test_type") or "K",
                description=(row.get("description") or "").strip(),
                keys=tuple(row.get("keys") or []),
                job_levels=tuple(row.get("job_levels") or []),
                languages=tuple(row.get("languages") or []),
                duration=(row.get("duration") or "").strip(),
            )
            self.items.append(item)
            self.by_id[item.entity_id] = item
            self.by_name_lower[item.name.lower()] = item
            self.by_url[item.url] = item

        corpus = [tokenize(self._item_text(item)) for item in self.items]
        self._bm25 = BM25Okapi(corpus)

    @staticmethod
    def _item_text(item: CatalogItem) -> str:
        return " ".join(
            [
                item.name,
                item.description,
                " ".join(item.keys),
                " ".join(item.job_levels),
                " ".join(item.languages),
            ]
        )

    def get(self, entity_id: str) -> CatalogItem | None:
        return self.by_id.get(entity_id)

    def find_by_name_fragment(self, fragment: str) -> CatalogItem | None:
        fragment = fragment.lower().strip()
        if fragment in self.by_name_lower:
            return self.by_name_lower[fragment]
        best: CatalogItem | None = None
        best_score = 0
        for item in self.items:
            name = item.name.lower()
            if fragment in name:
                score = len(fragment) / max(len(name), 1)
                if score > best_score:
                    best_score = score
                    best = item
        return best

    def search(self, query: str, top_k: int = 30) -> list[CatalogItem]:
        tokens = tokenize(query)
        if not tokens:
            return self.items[:top_k]
        scores = self._bm25.get_scores(tokens)
        ranked = sorted(
            zip(scores, self.items),
            key=lambda pair: pair[0],
            reverse=True,
        )
        return [item for score, item in ranked[:top_k] if score > 0] or [
            item for _, item in ranked[:top_k]
        ]

    def validate_recommendations(
        self, entity_ids: list[str]
    ) -> list[CatalogItem]:
        seen: set[str] = set()
        out: list[CatalogItem] = []
        for entity_id in entity_ids:
            item = self.by_id.get(entity_id)
            if item and item.entity_id not in seen:
                seen.add(item.entity_id)
                out.append(item)
        return out


_catalog: Catalog | None = None


def get_catalog() -> Catalog:
    global _catalog
    if _catalog is None:
        settings = get_settings()
        _catalog = Catalog(settings.catalog_path)
    return _catalog
