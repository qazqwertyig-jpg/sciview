from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date

MIN_YEAR = 1990
MAX_YEAR = 2026
DEFAULT_MAX_RESULTS = 50

@dataclass(frozen=True)
class Author:
    name: str
    affiliation: str = ""

@dataclass(frozen=True)
class Article:
    arxiv_id: str
    title: str
    authors: tuple[str, ...]
    published: date
    summary: str = ""
    pdf_url: str = ""
    abs_url: str = ""
    primary_category: str = ""
    categories: tuple[str, ...] = ()
    updated: date | None = None
    doi: str = ""
    journal_ref: str = ""

    @property
    def year(self) -> int:
        return self.published.year

    @property
    def authors_text(self) -> str:
        return ", ".join(self.authors)

    def to_dict(self) -> dict:
        return dict(
            vars(self), authors=list(self.authors), categories=list(self.categories),
            published=self.published.isoformat(), updated=self.updated.isoformat() if self.updated else None,
        )

    @classmethod
    def from_dict(cls, data: dict) -> Article:
        updated = data.get("updated")
        optional = ("summary", "pdf_url", "abs_url", "primary_category", "doi", "journal_ref")
        return cls(
            arxiv_id=data["arxiv_id"], title=data["title"],
            authors=tuple(data.get("authors") or ()), categories=tuple(data.get("categories") or ()),
            published=date.fromisoformat(data["published"]),
            updated=date.fromisoformat(updated) if updated else None,
            **{key: data[key] for key in optional if key in data},
        )

@dataclass(frozen=True)
class SearchQuery:
    keywords: str
    categories: tuple[str, ...] = ()
    year_from: int = MIN_YEAR
    year_to: int = MAX_YEAR
    max_results: int = DEFAULT_MAX_RESULTS
    sort_by: str = "relevance"

    def cache_key(self) -> str:
        data = dict(vars(self), keywords=" ".join(self.keywords.split()), categories=sorted(self.categories))
        payload = json.dumps(data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode()).hexdigest()

    def to_dict(self) -> dict:
        return dict(vars(self), categories=list(self.categories))

    @classmethod
    def from_dict(cls, data: dict) -> SearchQuery:
        return cls(
            keywords=data.get("keywords", ""), categories=tuple(data.get("categories") or ()),
            year_from=int(data.get("year_from", MIN_YEAR)), year_to=int(data.get("year_to", MAX_YEAR)),
            max_results=int(data.get("max_results", DEFAULT_MAX_RESULTS)),
            sort_by=data.get("sort_by", "relevance"),
        )

@dataclass
class SearchOutcome:
    articles: list[Article] = field(default_factory=list)
    from_cache: bool = False
    warning: str | None = None
    fetched_at: str | None = None
    total_results: int | None = None
