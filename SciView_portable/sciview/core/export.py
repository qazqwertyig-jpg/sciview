from __future__ import annotations

import csv
from collections.abc import Iterable
from pathlib import Path

from matplotlib.figure import Figure

from .categories import category_label
from .models import Article

CSV_DELIMITER = ";"
CSV_ENCODING = "utf-8-sig"
CSV_HEADER = (
    "Название", "Авторы", "Дата публикации", "Год", "Основная категория", "Все категории", "Ссылка на arXiv",
    "Ссылка на PDF", "DOI", "Журнал",
)

def article_rows(articles: Iterable[Article]) -> list[list[str]]:
    return [
        [a.title, a.authors_text, a.published.strftime("%d.%m.%Y"), str(a.year),
         category_label(a.primary_category), ", ".join(a.categories), a.abs_url, a.pdf_url, a.doi, a.journal_ref]
        for a in articles
    ]

def export_articles_csv(articles: Iterable[Article], path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("w", encoding=CSV_ENCODING, newline="") as stream:
        writer = csv.writer(stream, delimiter=CSV_DELIMITER)
        writer.writerow(CSV_HEADER)
        writer.writerows(article_rows(articles))
    return destination

def png_path(path: str | Path) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    return destination if destination.suffix else destination.with_suffix(".png")

def export_figure_png(figure: Figure, path: str | Path, dpi: int = 200) -> Path:
    destination = png_path(path)
    figure.savefig(destination, format="png", dpi=dpi, facecolor=figure.get_facecolor(), bbox_inches="tight")
    return destination

def ensure_unique_path(path: str | Path) -> Path:
    original = candidate = Path(path)
    index = 1
    while candidate.exists():
        candidate = original.with_name(f"{original.stem}_{index}{original.suffix}")
        index += 1
    return candidate
