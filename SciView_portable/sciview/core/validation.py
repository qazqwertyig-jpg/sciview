from dataclasses import replace

from .categories import CATEGORIES
from .models import MAX_YEAR, MIN_YEAR, SearchQuery

MAX_KEYWORDS_LENGTH = 300
MAX_RESULTS_LIMIT = 200
ALLOWED_SORT = ("relevance", "submitted_date")

class ValidationError(ValueError):
    def __init__(self, message: str, field: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.field = field

def validate_query(query: SearchQuery) -> SearchQuery:
    keywords = " ".join(query.keywords.split())
    if not keywords:
        raise ValidationError("Введите ключевые слова для поиска публикаций.", "keywords")
    if len(keywords) > MAX_KEYWORDS_LENGTH:
        raise ValidationError(
            f"Строка запроса слишком длинная (максимум {MAX_KEYWORDS_LENGTH} символов).", "keywords"
        )
    if len(keywords) < 2 and not keywords.isalnum():
        raise ValidationError("Строка запроса должна содержать буквы или цифры.", "keywords")

    if not isinstance(query.year_from, int) or not isinstance(query.year_to, int):
        raise ValidationError("Год должен быть целым числом.", "year")
    for value, label, field in ((query.year_from, "Начальный", "year_from"),
                                (query.year_to, "Конечный", "year_to")):
        if not MIN_YEAR <= value <= MAX_YEAR:
            raise ValidationError(f"{label} год должен находиться в диапазоне {MIN_YEAR}–{MAX_YEAR}.", field)
    if query.year_from > query.year_to:
        raise ValidationError("Начальный год не может быть больше конечного.", "year_from")
    if not isinstance(query.max_results, int) or not 1 <= query.max_results <= MAX_RESULTS_LIMIT:
        raise ValidationError(f"Количество результатов должно быть от 1 до {MAX_RESULTS_LIMIT}.", "max_results")
    unknown = [code for code in query.categories if code not in CATEGORIES]
    if unknown:
        raise ValidationError("Неизвестные категории: " + ", ".join(unknown), "categories")
    if query.sort_by not in ALLOWED_SORT:
        raise ValidationError("Некорректный режим сортировки.", "sort_by")
    return replace(query, keywords=keywords, categories=tuple(sorted(set(query.categories))))
