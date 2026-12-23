from __future__ import annotations

from PyQt5 import QtWidgets as W
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QTextCursor

from .. import __version__
from ..core.cache import default_cache_path
from ..paths import help_html_path
from .theme import vertical_layout


class HelpDialog(W.QDialog):
    def __init__(self, parent: W.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Справка — SciView")
        self.resize(880, 700)
        self.setMinimumSize(620, 480)

        layout = vertical_layout(self, (14, 14, 14, 12), 8)
        row = W.QHBoxLayout(spacing=6)
        self.search_edit = W.QLineEdit(placeholderText="Поиск по справке…", clearButtonEnabled=True,
                                     returnPressed=self._find_next, textChanged=self._on_text_changed)
        self.search_button = W.QPushButton("Найти", default=True, clicked=self._find_next)
        self.status_label = W.QLabel(objectName="hintLabel")
        row.addWidget(self.search_edit, 1)
        row.addWidget(self.search_button)
        row.addWidget(self.status_label)
        layout.addLayout(row)

        self.browser = W.QTextBrowser(
            openExternalLinks=True, styleSheet="QTextBrowser { border: 1px solid #d7dfea; border-radius: 6px; }"
        )
        path = help_html_path()
        if path.exists():
            self.browser.setSource(QUrl.fromLocalFile(str(path)))
        else:
            self.browser.setHtml("<h2>Справка недоступна</h2><p>Файл help.html не найден в поставке.</p>")
        layout.addWidget(self.browser, 1)
        layout.addWidget(W.QPushButton("Закрыть", clicked=self.accept), 0, Qt.AlignRight)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_F and event.modifiers() & Qt.ControlModifier:
            self.search_edit.setFocus()
            self.search_edit.selectAll()
        elif event.key() == Qt.Key_Escape:
            self.accept()
        else:
            super().keyPressEvent(event)

    def _on_text_changed(self, text: str) -> None:
        if not text.strip():
            self.status_label.clear()

    def _find_next(self) -> None:
        text = self.search_edit.text().strip()
        if not text:
            self.status_label.setText("Введите текст для поиска")
            return
        cursor = self.browser.textCursor()
        if cursor.hasSelection() and cursor.selectedText().casefold() != text.casefold():
            self.browser.moveCursor(QTextCursor.Start)
        if self.browser.find(text):
            self.status_label.clear()
            return
        self.browser.moveCursor(QTextCursor.Start)
        self.status_label.setText("Поиск продолжен с начала" if self.browser.find(text) else "Не найдено")

def show_about(parent: W.QWidget | None, cache_path=None) -> None:
    path = cache_path or default_cache_path()
    W.QMessageBox.about(
        parent, "О программе SciView",
        f"""
        <h3>SciView {__version__}</h3>
        <p>Программная система анализа метаданных научных публикаций.</p>
        <p>Источник данных: открытый API <a href="https://arxiv.org">arXiv.org</a>.</p>
        <p>Технологии: Python 3, PyQt5, Requests, Matplotlib, NetworkX, SQLite.</p>
        <p>Локальный кэш: <code>{path}</code></p>
        <p style="color:#61718a;">Курсовая работа по дисциплине «Технология разработки
        программных систем». МГТУ им. Н.Э. Баумана, кафедра ИУ6, 2026.</p>
        """,
    )
