from __future__ import annotations

from PyQt5.QtCore import QAbstractTableModel, QModelIndex, Qt
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import QAbstractItemView, QHeaderView, QTableView

from ..core.categories import category_label
from ..core.models import Article

COLUMNS = ("Название", "Авторы", "Дата", "Категория", "PDF")
LINK_COLOR = QColor("#1d4ed8")
DATE_COLUMN = 2
LINK_COLUMN = 4
_ROOT = QModelIndex()

_CELLS = (
    lambda a: a.title, lambda a: a.authors_text, lambda a: a.published.strftime("%d.%m.%Y"),
    lambda a: category_label(a.primary_category), lambda a: a.pdf_url,
)

class ResultsTableModel(QAbstractTableModel):
    def __init__(self, articles: list[Article] | None = None, parent=None) -> None:
        super().__init__(parent)
        self._articles: list[Article] = list(articles or [])
        self._sort_options = {}

    def rowCount(self, parent: QModelIndex = _ROOT) -> int:
        return 0 if parent.isValid() else len(self._articles)

    def columnCount(self, parent: QModelIndex = _ROOT) -> int:
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return COLUMNS[section]
        if orientation == Qt.Horizontal and role == Qt.TextAlignmentRole:
            return int(Qt.AlignLeft | Qt.AlignVCenter)
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        article = self.article_at(index.row())
        if not index.isValid() or article is None:
            return None
        column = index.column()

        if role == Qt.DisplayRole:
            return _CELLS[column](article)
        if role == Qt.ToolTipRole:
            return self._tooltip(article)
        if role == Qt.TextAlignmentRole:
            alignment = Qt.AlignCenter if column == DATE_COLUMN else Qt.AlignLeft | Qt.AlignVCenter
            return int(alignment)
        if role == Qt.ForegroundRole and column == LINK_COLUMN:
            return LINK_COLOR
        if role == Qt.FontRole and column == LINK_COLUMN:
            font = QFont()
            font.setUnderline(True)
            return font
        if role == Qt.UserRole:
            return article
        return None

    def sort(self, column: int, order=Qt.AscendingOrder) -> None:
        if not 0 <= column < len(COLUMNS) or not self._articles:
            return

        def key(article):
            value = article.published if column == DATE_COLUMN else _CELLS[column](article).casefold()
            return value, article.arxiv_id

        self.layoutAboutToBeChanged.emit()
        self._sort_options = {"key": key, "reverse": order == Qt.DescendingOrder}
        self._articles.sort(**self._sort_options)
        self.layoutChanged.emit()

    def set_articles(self, articles: list[Article]) -> None:
        self.beginResetModel()
        self._articles = sorted(articles, **self._sort_options) if self._sort_options else list(articles)
        self.endResetModel()

    def articles(self) -> list[Article]:
        return list(self._articles)

    def article_at(self, row: int) -> Article | None:
        return self._articles[row] if 0 <= row < len(self._articles) else None

    def remove_all(self) -> None:
        self.set_articles([])

    @staticmethod
    def _tooltip(article: Article) -> str:
        summary = article.summary or "Аннотация отсутствует."
        if len(summary) > 700:
            summary = summary[:700].rstrip() + "…"
        return (
            f"{article.title}\n\n"
            f"Авторы: {article.authors_text}\n"
            f"Опубликовано: {_CELLS[DATE_COLUMN](article)}\n"
            f"Категории: {', '.join(article.categories) or '—'}\n\n"
            f"{summary}\n\n"
            "Двойной щелчок — открыть PDF."
        )

def configure_table_view(view: QTableView) -> None:
    view.setModel(ResultsTableModel())
    view.setAlternatingRowColors(True)
    view.setSelectionBehavior(QAbstractItemView.SelectRows)
    view.setSelectionMode(QAbstractItemView.ExtendedSelection)
    view.setEditTriggers(QAbstractItemView.NoEditTriggers)
    view.setSortingEnabled(True)
    view.setWordWrap(False)
    view.setShowGrid(False)
    view.verticalHeader().setVisible(False)
    view.verticalHeader().setDefaultSectionSize(32)
    view.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    view.setToolTip("Двойной щелчок по строке открывает PDF статьи.")

    header = view.horizontalHeader()
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(70)
    header.setSectionResizeMode(QHeaderView.Interactive)
    header.setSectionResizeMode(0, QHeaderView.Stretch)
    header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
    header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
    header.resizeSection(1, 240)
    header.resizeSection(4, 210)
