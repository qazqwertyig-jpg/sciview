from __future__ import annotations

import json
import os
import sqlite3
import sys
import threading
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import Article, SearchQuery

APP_DIR_NAME = "SciView"
DB_FILE_NAME = "cache.sqlite3"

CACHE_SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    arxiv_id TEXT PRIMARY KEY, title TEXT NOT NULL, authors TEXT NOT NULL, published TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '', pdf_url TEXT NOT NULL DEFAULT '', abs_url TEXT NOT NULL DEFAULT '',
    primary_category TEXT NOT NULL DEFAULT '', categories TEXT NOT NULL DEFAULT '[]', updated TEXT,
    doi TEXT NOT NULL DEFAULT '', journal_ref TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS searches (
    query_key TEXT PRIMARY KEY, query_json TEXT NOT NULL, created_at TEXT NOT NULL, total_results INTEGER
);
CREATE TABLE IF NOT EXISTS search_results (
    query_key TEXT NOT NULL REFERENCES searches(query_key) ON DELETE CASCADE,
    arxiv_id TEXT NOT NULL REFERENCES articles(arxiv_id) ON DELETE CASCADE,
    position INTEGER NOT NULL, PRIMARY KEY (query_key, arxiv_id)
);
CREATE INDEX IF NOT EXISTS idx_results_query ON search_results(query_key, position);
"""

def _upsert(table: str, columns: str) -> str:
    # Имена полей фиксированы, значения передаются отдельно от SQL.
    fields = columns.split()
    key, *rest = fields
    values = ", ".join(f":{name}" for name in fields)
    updates = ", ".join(f"{name}=excluded.{name}" for name in rest)
    return (f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({values}) "
            f"ON CONFLICT({key}) DO UPDATE SET {updates}")

ARTICLE_UPSERT = _upsert("articles", "arxiv_id title authors published summary pdf_url abs_url "
                                     "primary_category categories updated doi journal_ref")
SEARCH_UPSERT = _upsert("searches", "query_key query_json created_at total_results")
RESULT_INSERT = "INSERT INTO search_results (query_key, arxiv_id, position) VALUES (?, ?, ?)"
RESULT_SELECT = """SELECT a.* FROM search_results r JOIN articles a ON a.arxiv_id = r.arxiv_id
                   WHERE r.query_key = ? ORDER BY r.position"""
SEARCH_SELECT = "SELECT query_json, created_at, total_results FROM searches WHERE query_key = ?"

class CacheError(RuntimeError):
    """Ошибка работы с локальным кэшем."""

def default_cache_path() -> Path:
    override = os.environ.get("SCIVIEW_HOME")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / APP_DIR_NAME / DB_FILE_NAME

def _article_values(article: Article) -> dict:
    data = article.to_dict()
    for field in ("authors", "categories"):
        data[field] = json.dumps(data[field], ensure_ascii=False)
    return data

def _article_from_row(row: sqlite3.Row) -> Article | None:
    data = dict(row)
    try:
        for field in ("authors", "categories"):
            data[field] = json.loads(data.get(field) or "[]")
        return Article.from_dict(data)
    except (KeyError, TypeError, ValueError):
        return None

def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)

@dataclass
class CachedSearch:
    query: SearchQuery
    articles: list[Article]
    fetched_at: datetime
    total_results: int | None = None

    @property
    def age(self) -> timedelta:
        return datetime.now(timezone.utc) - self.fetched_at

class Cache:
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_cache_path()
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists() and not self._is_healthy():
            self._recover()
        with self._connect() as conn:
            conn.executescript(CACHE_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        try:
            conn = sqlite3.connect(str(self.path), timeout=10)
        except sqlite3.Error as exc:
            raise CacheError(f"Не удалось открыть локальный кэш: {exc}") from exc
        try:
            with closing(conn), conn:
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                yield conn
        except sqlite3.Error as exc:
            raise CacheError(f"Ошибка локального кэша: {exc}") from exc

    def _is_healthy(self) -> bool:
        with suppress(CacheError), self._connect() as conn:
            return conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        return False

    def _recover(self) -> None:
        backup = self.path.with_suffix(self.path.suffix + ".corrupt")
        try:
            self.path.replace(backup)
        except OSError as exc:
            raise CacheError(f"Локальный кэш повреждён, и его не удалось пересоздать: {exc}") from exc

    def save_search(
        self,
        query: SearchQuery, articles: Sequence[Article], total_results: int | None = None,
        fetched_at: datetime | None = None,
    ) -> None:
        moment = _aware(fetched_at or datetime.now(timezone.utc))
        key = query.cache_key()
        items = list(articles)
        search_row = {
            "query_key": key, "query_json": json.dumps(query.to_dict(), ensure_ascii=False),
            "created_at": moment.isoformat(), "total_results": total_results,
        }
        result_rows = [(key, item.arxiv_id, index) for index, item in enumerate(items)]
        with self._lock, self._connect() as conn:
            conn.executemany(ARTICLE_UPSERT, map(_article_values, items))
            conn.execute(SEARCH_UPSERT, search_row)
            conn.execute("DELETE FROM search_results WHERE query_key = ?", (key,))
            conn.executemany(RESULT_INSERT, result_rows)

    def get_search(self, query: SearchQuery, max_age: timedelta | None = None) -> CachedSearch | None:
        key = query.cache_key()
        with self._connect() as conn:
            found = conn.execute(SEARCH_SELECT, (key,)).fetchone()
            if found is None:
                return None
            try:
                fetched_at = _aware(datetime.fromisoformat(found["created_at"]))
            except (TypeError, ValueError):
                return None
            if max_age is not None and datetime.now(timezone.utc) - fetched_at > max_age:
                return None
            with suppress(TypeError, ValueError, AttributeError):
                query = SearchQuery.from_dict(json.loads(found["query_json"]))
            rows = conn.execute(RESULT_SELECT, (key,))
            articles = [a for row in rows if (a := _article_from_row(row))]
            return CachedSearch(query, articles, fetched_at, found["total_results"])

    def count_articles(self) -> int:
        with suppress(CacheError), self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        return 0

    def clear(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM searches")
            conn.execute("DELETE FROM articles")
