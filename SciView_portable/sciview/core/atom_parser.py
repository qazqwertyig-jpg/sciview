from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date

from .models import Article

ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"
OPENSEARCH_NS = "{http://a9.com/-/spec/opensearch/1.1/}"

_ID_RE = re.compile(r"/abs/(?P<id>.+?)(?:v\d+)?$")

class FeedParseError(ValueError):
    """Лента arXiv не может быть разобрана."""

def _text(entry: ET.Element, tag: str, ns: str = ATOM_NS) -> str:
    return " ".join(entry.findtext(ns + tag, "").split())

def _parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value[:10])
    except (TypeError, ValueError):
        return None

def _links(entry: ET.Element, raw_id: str) -> tuple[str, str]:
    abs_url = pdf_url = ""
    for link in entry.findall(ATOM_NS + "link"):
        href = link.get("href", "").strip()
        if link.get("title", "").lower() == "pdf" or "/pdf/" in href:
            pdf_url = pdf_url or href
        elif link.get("rel", "").lower() == "alternate" or "/abs/" in href:
            abs_url = abs_url or href
    return abs_url or raw_id, pdf_url

def _entry_article(entry: ET.Element) -> Article | None:
    raw_id = _text(entry, "id")
    match = _ID_RE.search(raw_id)
    arxiv_id = match["id"] if match else raw_id.rstrip("/").rsplit("/", 1)[-1]
    title = _text(entry, "title")
    published = _parse_date(_text(entry, "published"))
    if not arxiv_id or not title or published is None:
        return None

    abs_url, pdf_url = _links(entry, raw_id)
    names = (_text(author, "name") for author in entry.findall(ATOM_NS + "author"))
    categories = tuple(term for c in entry.findall(ATOM_NS + "category") if (term := c.get("term")))
    primary_node = entry.find(ARXIV_NS + "primary_category")
    primary = primary_node.get("term", "") if primary_node is not None else ""
    return Article(
        arxiv_id=arxiv_id, title=title, authors=tuple(filter(None, names)), published=published,
        summary=_text(entry, "summary"), pdf_url=pdf_url or f"https://arxiv.org/pdf/{arxiv_id}",
        abs_url=abs_url, primary_category=primary or (categories[0] if categories else ""),
        categories=categories, updated=_parse_date(_text(entry, "updated")),
        doi=_text(entry, "doi", ARXIV_NS), journal_ref=_text(entry, "journal_ref", ARXIV_NS),
    )

def parse_response(xml_text: str) -> tuple[list[Article], int | None]:
    if not xml_text or not xml_text.strip():
        raise FeedParseError("Получен пустой ответ от arXiv.org.")

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise FeedParseError(f"Некорректный XML-ответ arXiv.org: {exc}") from exc

    if root.tag != ATOM_NS + "feed":
        raise FeedParseError("Ответ arXiv.org не является Atom-лентой.")

    # Для разных версий одного arXiv ID сохраняем первую запись.
    articles = {}
    for article in filter(None, map(_entry_article, root.iterfind(ATOM_NS + "entry"))):
        articles.setdefault(article.arxiv_id, article)
    return list(articles.values()), _total_results(root)

def _total_results(root: ET.Element) -> int | None:
    try:
        return int(root.findtext(OPENSEARCH_NS + "totalResults", ""))
    except ValueError:
        return None

def parse_feed(xml_text: str) -> list[Article]:
    return parse_response(xml_text)[0]

def parse_total_results(xml_text: str) -> int | None:
    try:
        return _total_results(ET.fromstring(xml_text))
    except ET.ParseError:
        return None
