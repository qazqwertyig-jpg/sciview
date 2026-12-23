from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .arxiv_client import ArxivClient, ArxivError
from .cache import Cache, CacheError
from .models import SearchOutcome, SearchQuery

DEFAULT_CACHE_TTL = timedelta(hours=24)

@dataclass(eq=False)
class SearchService:
    client: ArxivClient
    cache: Cache
    cache_ttl: timedelta = DEFAULT_CACHE_TTL

    def search(self, query: SearchQuery, force_refresh: bool = False) -> SearchOutcome:
        if not force_refresh and (result := self._cached(query, self.cache_ttl)):
            return result
        try:
            response = self.client.fetch(query)
        except ArxivError as error:
            if stale := self._cached(query, error=error):
                return stale
            raise

        warning = None
        try:
            self.cache.save_search(query, response.articles, response.total_results)
        except CacheError as exc:
            warning = f"Не удалось сохранить результат в локальный кэш: {exc}"
        return SearchOutcome(
            articles=response.articles, from_cache=False,
            fetched_at=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            total_results=response.total_results, warning=warning,
        )

    def _cached(self, query, max_age=None, error=None) -> SearchOutcome | None:
        try:
            cached = self.cache.get_search(query, max_age=max_age)
        except CacheError:
            return None
        if cached is None:
            return None
        warning = None
        if error:
            age = _format_age(cached.fetched_at)
            warning = f"{error.message} Показаны сохранённые данные (кэш от {age})."
        return SearchOutcome(cached.articles, True, warning, cached.fetched_at.isoformat(), cached.total_results)

def _format_age(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    minutes = int((datetime.now(timezone.utc) - moment).total_seconds() // 60)
    if minutes < 1:
        return "только что"
    if minutes < 60:
        return f"{minutes} мин назад"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} ч назад"
    return f"{hours // 24} дн назад"
