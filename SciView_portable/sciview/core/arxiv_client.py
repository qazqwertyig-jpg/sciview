from __future__ import annotations

import threading
import time
from contextlib import AbstractContextManager
from dataclasses import dataclass, field

import requests

from .atom_parser import FeedParseError, parse_feed, parse_response
from .models import Article, SearchQuery


class ArxivError(Exception):
    def __init__(self, message: str, details: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.details = details

class ArxivNetworkError(ArxivError):
    """Сетевая ошибка: нет соединения или сервер недоступен."""

class ArxivTimeoutError(ArxivNetworkError):
    """Превышено время ожидания ответа сервера."""

class ArxivHTTPError(ArxivError):
    def __init__(self, status_code: int, message: str, details: str = "") -> None:
        super().__init__(message, details)
        self.status_code = status_code

class ArxivParseError(ArxivError):
    """Ответ сервера не удалось разобрать."""

@dataclass
class ArxivResponse:
    articles: list[Article] = field(default_factory=list)
    total_results: int | None = None

def quote_phrase(value: str) -> str:
    return value.replace("\\", " ").replace('"', " ").strip()

def build_search_query(query: SearchQuery) -> str:
    keywords = " ".join(query.keywords.split())
    if not keywords:
        raise ValueError("Строка запроса не может быть пустой.")

    if '"' in keywords:
        parts = [f"all:{keywords}"]
    elif " AND " in keywords.upper() or " OR " in keywords.upper():
        parts = [f"all:({keywords})"]
    else:
        parts = [f"all:{quote_phrase(token)}" for token in keywords.split()[:10]]

    if query.categories:
        category_expr = " OR ".join(f"cat:{code}" for code in sorted(set(query.categories)))
        parts.append(f"({category_expr})")

    parts.append(f"submittedDate:[{query.year_from:04d}01010000 TO {query.year_to:04d}12312359]")
    return " AND ".join(parts)

class ArxivClient(AbstractContextManager):
    BASE_URL = "https://export.arxiv.org/api/query"
    USER_AGENT = "SciView/1.0 (course project; python-requests)"

    def __init__(
        self,
        base_url: str = BASE_URL, timeout: float = 20.0, retries: int = 2, backoff: float = 0.8,
        min_interval: float = 3.0, session: requests.Session | None = None,
    ) -> None:
        self.base_url, self.timeout = base_url, timeout
        self.retries = max(0, retries)
        self.backoff = max(0.0, backoff)
        self.min_interval = max(0.0, min_interval)
        self._session = session or requests.Session()
        self._owns_session = session is None
        self._last_request = 0.0
        self._lock = threading.Lock()

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_session:
            self._session.close()

    def _throttle(self) -> None:
        with self._lock:
            delay = self.min_interval - (time.monotonic() - self._last_request)
            if delay > 0:
                time.sleep(delay)
            self._last_request = time.monotonic()

    def _request(self, **params):
        # Одиночный запрос по ID выполняется без повторов и преобразования сетевых ошибок.
        by_id = "id_list" in params
        retries = 0 if by_id else self.retries
        for attempt in range(retries + 1):
            if attempt:
                time.sleep(self.backoff * 2 ** (attempt - 1))
            if not by_id:
                self._throttle()
            try:
                response = self._session.get(self.base_url, params=params, timeout=self.timeout,
                                             headers={"User-Agent": self.USER_AGENT})
            except requests.RequestException as exc:
                if by_id:
                    raise
                if attempt < retries:
                    continue
                if isinstance(exc, requests.Timeout):
                    raise ArxivTimeoutError(
                        f"Сервер arXiv.org не ответил за {self.timeout:g} с. "
                        "Проверьте подключение к сети и повторите поиск."
                    ) from exc
                raise ArxivNetworkError(
                    "Не удалось подключиться к arXiv.org. Проверьте подключение к Интернету или прокси-сервер.",
                    str(exc),
                ) from exc
            status = response.status_code
            if status < 400:
                return response.text
            if by_id or (status < 500 and status != 429):
                raise ArxivHTTPError(status, f"Запрос отклонён сервером arXiv.org (HTTP {status}).",
                                     "" if by_id else response.text[:300])
            if attempt == retries:
                raise ArxivHTTPError(status, f"Сервер arXiv.org временно недоступен (HTTP {status}).")

    def fetch(self, query: SearchQuery) -> ArxivResponse:
        text = self._request(
            search_query=build_search_query(query), start=0, max_results=query.max_results,
            sortBy="submittedDate" if query.sort_by == "submitted_date" else "relevance", sortOrder="descending",
        )
        try:
            return ArxivResponse(*parse_response(text))
        except FeedParseError as exc:
            raise ArxivParseError(str(exc)) from exc

    def fetch_by_id(self, arxiv_id: str) -> Article | None:
        articles = parse_feed(self._request(id_list=arxiv_id, max_results=1))
        return articles[0] if articles else None
