from __future__ import annotations

from PyQt5 import QtWidgets as W
from PyQt5.QtCore import Qt, pyqtSignal

from ..core.categories import CATEGORY_GROUPS
from ..core.models import DEFAULT_MAX_RESULTS, MAX_YEAR, MIN_YEAR, SearchQuery
from ..core.validation import MAX_RESULTS_LIMIT, ValidationError, validate_query
from .theme import vertical_layout

HEADING_STYLE = "font-weight: 600;"

class SearchPanel(W.QWidget):
    searchRequested = pyqtSignal(object, bool)  # SearchQuery, force_refresh
    cleared = pyqtSignal()

    def __init__(self, parent: W.QWidget | None = None) -> None:
        super().__init__(parent)
        layout = vertical_layout(self, (14, 14, 14, 14), 10)
        add = layout.addWidget
        add(W.QLabel("SciView", objectName="brandTitle"))
        add(W.QLabel("Анализ метаданных научных публикаций arXiv.org", objectName="brandSubtitle", wordWrap=True))
        add(W.QLabel("Ключевые слова", styleSheet=HEADING_STYLE))
        self.keywords_edit = W.QLineEdit(
            placeholderText="например: graph neural networks", clearButtonEnabled=True,
            returnPressed=self._submit, textChanged=self.clear_error,
            toolTip="Поиск по названию, аннотации и авторам. Поддерживаются AND, OR и "
                    'фразы в кавычках, например "graph neural networks".',
        )
        self.error_label = W.QLabel(objectName="errorLabel", wordWrap=True, visible=False)
        add(self.keywords_edit)
        add(self.error_label)
        add(W.QLabel("Категории", styleSheet=HEADING_STYLE))
        self.categories_list = self._build_categories()
        add(self.categories_list)
        layout.addLayout(self._build_options())
        add(W.QLabel("Совет: уточняйте запрос категориями и годами — так результаты точнее.",
                   objectName="hintLabel", wordWrap=True))
        add(W.QFrame(frameShape=W.QFrame.HLine, styleSheet="color: #e2e8f0;"))
        self.search_button = W.QPushButton(
            "Найти статьи", objectName="primaryButton", default=True, clicked=self._submit,
            toolTip="Отправить запрос к arXiv.org (Enter)",
        )
        self.reset_button = W.QPushButton("Сбросить", toolTip="Очистить параметры поиска", clicked=self.reset)
        add(self.search_button)
        add(self.reset_button)
        layout.addStretch(1)

    def _build_categories(self):
        categories = W.QListWidget(
            maximumHeight=150, toolTip="Если категории не выбраны, поиск выполняется по всем разделам arXiv."
        )
        self._categories: dict[str, W.QListWidgetItem] = {}
        for group_name, items in CATEGORY_GROUPS:
            header = W.QListWidgetItem(group_name, categories)
            header.setFlags(Qt.NoItemFlags)
            header.setForeground(Qt.gray)
            for code, title in items:
                item = W.QListWidgetItem(f"{title}  ({code})", categories)
                item.setData(Qt.UserRole, code)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Unchecked)
                self._categories[code] = item
        return categories

    def _build_options(self):
        form = W.QFormLayout(labelAlignment=Qt.AlignLeft, formAlignment=Qt.AlignLeft | Qt.AlignTop,
                           horizontalSpacing=10, verticalSpacing=8)
        year_row = W.QHBoxLayout(spacing=6)
        self.year_from_spin = self._year_spin(MIN_YEAR)
        self.year_to_spin = self._year_spin(MAX_YEAR)
        year_row.addWidget(self.year_from_spin, 1)
        year_row.addWidget(W.QLabel("—", objectName="hintLabel"))
        year_row.addWidget(self.year_to_spin, 1)
        form.addRow("Годы:", year_row)

        self.results_spin = W.QSpinBox(
            minimum=10, maximum=MAX_RESULTS_LIMIT, singleStep=10, value=DEFAULT_MAX_RESULTS,
            toolTip=f"Максимальное число публикаций в ответе (до {MAX_RESULTS_LIMIT}).",
        )
        form.addRow("Результатов:", self.results_spin)

        self.sort_combo = W.QComboBox()
        self.sort_combo.addItem("По релевантности", "relevance")
        self.sort_combo.addItem("По дате публикации", "submitted_date")
        form.addRow("Сортировка:", self.sort_combo)
        return form

    def _year_spin(self, value):
        return W.QSpinBox(
            minimum=MIN_YEAR, maximum=MAX_YEAR, value=value, valueChanged=self.clear_error,
            toolTip=f"Допустимый диапазон: {MIN_YEAR}–{MAX_YEAR}",
        )

    def current_query(self) -> SearchQuery:
        return SearchQuery(
            keywords=self.keywords_edit.text(),
            categories=tuple(code for code, item in self._categories.items() if item.checkState() == Qt.Checked),
            year_from=self.year_from_spin.value(), year_to=self.year_to_spin.value(),
            max_results=self.results_spin.value(), sort_by=self.sort_combo.currentData(),
        )

    def set_query(self, query: SearchQuery) -> None:
        self.keywords_edit.setText(query.keywords)
        self.year_from_spin.setValue(query.year_from)
        self.year_to_spin.setValue(query.year_to)
        self.results_spin.setValue(query.max_results)
        index = self.sort_combo.findData(query.sort_by)
        if index >= 0:
            self.sort_combo.setCurrentIndex(index)
        for code, item in self._categories.items():
            item.setCheckState(Qt.Checked if code in query.categories else Qt.Unchecked)

    def focus_keywords(self) -> None:
        self.keywords_edit.setFocus()
        self.keywords_edit.selectAll()

    def set_busy(self, busy: bool) -> None:
        for widget in (
            self.keywords_edit, self.categories_list, self.year_from_spin, self.year_to_spin,
            self.results_spin, self.sort_combo, self.reset_button, self.search_button,
        ):
            widget.setEnabled(not busy)
        self.search_button.setText("Поиск…" if busy else "Найти статьи")

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.setVisible(True)

    def clear_error(self) -> None:
        self.error_label.clear()
        self.error_label.hide()

    def reset(self) -> None:
        self.set_query(SearchQuery(""))
        self.clear_error()
        self.cleared.emit()

    def _submit(self) -> None:
        self.submit(self.current_query())

    def submit(self, query: SearchQuery, force_refresh: bool = False) -> None:
        try:
            query = validate_query(query)
        except ValidationError as error:
            self.show_error(error.message)
            return
        self.clear_error()
        self.searchRequested.emit(query, force_refresh)
