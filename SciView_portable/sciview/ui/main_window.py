from __future__ import annotations

from datetime import datetime
from functools import partial
from pathlib import Path

from PyQt5 import QtWidgets as W
from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QDesktopServices, QIcon

from ..core.arxiv_client import ArxivClient
from ..core.cache import Cache, default_cache_path
from ..core.export import export_articles_csv
from ..core.graph_model import build_coauthorship_graph
from ..core.models import Article, SearchQuery
from ..core.service import SearchService
from ..paths import icon_path
from .chart_view import ChartView
from .graph_view import GraphView
from .help_dialog import HelpDialog, show_about
from .results_model import configure_table_view
from .search_panel import SearchPanel
from .theme import vertical_layout
from .worker import SearchWorker

TAB_RESULTS, TAB_TRENDS, TAB_GRAPH = range(3)

class MainWindow(W.QMainWindow):
    def __init__(self, service_factory=None, cache_path=None, parent=None):
        super().__init__(parent)
        self._cache_path = Path(cache_path) if cache_path else default_cache_path()
        # Создаём клиент и кэш в рабочем потоке.
        self._service_factory = service_factory or (lambda: SearchService(ArxivClient(), Cache(cache_path)))
        self._worker = None
        self._busy = False
        self._last_query = None
        self._articles = []

        self.setWindowTitle("SciView — анализ научных публикаций")
        self.resize(1280, 800)
        self.setMinimumSize(1000, 640)
        if icon := icon_path():
            self.setWindowIcon(QIcon(str(icon)))

        self._build_ui()
        self._message = self.statusBar().showMessage
        self._build_actions()
        self._update_actions()
        self._message("Введите ключевые слова и нажмите «Найти статьи».")

    def _build_ui(self):
        central = W.QWidget()
        outer = W.QHBoxLayout(central, spacing=0)
        outer.setContentsMargins(0, 0, 0, 0)
        self.panel = SearchPanel()
        self.panel.searchRequested.connect(self._run_search)
        self.panel.cleared.connect(self._on_panel_cleared)
        scroll = W.QScrollArea(widgetResizable=True, horizontalScrollBarPolicy=Qt.ScrollBarAlwaysOff)
        scroll.setWidget(self.panel)
        scroll.setFixedWidth(348)
        scroll.setStyleSheet(
            "QScrollArea { background: #ffffff; border-right: 1px solid #d7dfea; }"
            "QLabel { background: transparent; }"
        )
        outer.addWidget(scroll)
        content = W.QWidget()
        layout = vertical_layout(content, (12, 12, 12, 8), 8)
        self.banner = W.QLabel(objectName="banner", wordWrap=True, visible=False)
        layout.addWidget(self.banner)

        self.tabs = W.QTabWidget(documentMode=True)
        self.table = W.QTableView(contextMenuPolicy=Qt.CustomContextMenu, doubleClicked=self._on_row_activated,
                                customContextMenuRequested=self._show_context_menu)
        configure_table_view(self.table)
        self._model = self.table.model()
        self._selection = self.table.selectionModel()
        self._selection.selectionChanged.connect(self._on_selection_changed)
        self.tabs.addTab(self.table, "Публикации")

        self.chart_view = ChartView()
        self.tabs.addTab(self.chart_view, "Тренды")
        self.tabs.addTab(self._build_graph_page(), "Соавторство")
        self.tabs.setTabToolTip(TAB_GRAPH, "Граф соавторства")
        layout.addWidget(self.tabs, 1)
        outer.addWidget(content, 1)
        self.setCentralWidget(central)

        self.progress = W.QProgressBar(minimum=0, maximum=0, textVisible=False, visible=False)
        self.progress.setFixedWidth(130)
        self.count_label = W.QLabel("Публикаций: 0")
        self.selection_label = W.QLabel("Выбрано: 0")
        for widget in (self.progress, self.count_label, self.selection_label):
            self.statusBar().addPermanentWidget(widget)

    def _build_graph_page(self) -> W.QWidget:
        page = W.QWidget()
        layout = vertical_layout(page, (8, 8, 8, 8), 6)
        self.graph_view = GraphView()
        self.graph_selected_button = W.QPushButton(
            "По выбранным статьям", clicked=partial(self._build_graph, True),
            toolTip="Построить граф по строкам, выделенным на вкладке «Публикации».",
        )
        self.graph_all_button = W.QPushButton(
            "По всем статьям", clicked=partial(self._build_graph, False),
            toolTip="Построить граф по всем результатам поиска.",
        )
        self.graph_reset_button = W.QPushButton("Сбросить масштаб", clicked=self.graph_view.reset_zoom)
        self.graph_save_button = W.QPushButton("Сохранить PNG")
        self.graph_info = W.QLabel("Узлов: 0 · Связей: 0", objectName="hintLabel")

        row = W.QHBoxLayout(spacing=6)
        row.addWidget(self.graph_selected_button)
        row.addWidget(self.graph_all_button)
        row.addStretch(1)
        row.addWidget(self.graph_info)
        row.addSpacing(8)
        row.addWidget(self.graph_reset_button)
        row.addWidget(self.graph_save_button)
        layout.addLayout(row)
        layout.addWidget(self.graph_view, 1)
        hint = ("Колесо мыши — масштабирование · перетаскивание — перемещение по графу · "
                "размер узла — число публикаций автора")
        layout.addWidget(W.QLabel(hint, objectName="hintLabel"))
        return page

    def _build_actions(self) -> None:
        def action(title, slot, shortcut="", icon=None, tip=""):
            command = W.QAction(title, self, triggered=slot, shortcut=shortcut, statusTip=tip)
            if icon is not None:
                command.setIcon(self.style().standardIcon(icon))
            return command

        csv = partial(self._save, "Сохранить результаты в CSV", "sciview_results.csv", None)
        chart = partial(self._save, "Сохранить график в PNG", "sciview_trends.png", self.chart_view)
        graph = partial(self._save, "Сохранить граф в PNG", "sciview_coauthorship.png", self.graph_view)
        self.action_export_csv = action("Сохранить таблицу в CSV…", csv, "Ctrl+S", W.QStyle.SP_DialogSaveButton)
        self.action_export_chart = action("Сохранить график в PNG…", chart, "Ctrl+Shift+T")
        self.action_export_graph = action("Сохранить граф в PNG…", graph, "Ctrl+Shift+G")
        self.graph_save_button.clicked.connect(self.action_export_graph.trigger)
        self.action_exit = action("Выход", self.close, "Ctrl+Q")

        self.action_focus = action("Ключевые слова", self.panel.focus_keywords, "Ctrl+F",
                                   tip="Перейти к полю ввода ключевых слов")
        self.action_refresh = action("Повторить поиск", self._on_refresh, "F5", W.QStyle.SP_BrowserReload,
                                     "Повторить запрос, минуя локальный кэш")
        self.action_clear = action("Очистить результаты", self.panel.reset, "Ctrl+Backspace")

        def tab(title, index):
            return action(title, lambda: self.tabs.setCurrentIndex(index), f"Ctrl+{index + 1}")

        self.action_tab_results = tab("Публикации", TAB_RESULTS)
        self.action_tab_trends = tab("Тренды", TAB_TRENDS)
        self.action_tab_graph = tab("Граф соавторства", TAB_GRAPH)
        self.action_help = action("Справка", lambda: HelpDialog(self).exec_(), "F1", W.QStyle.SP_MessageBoxQuestion)
        self.action_about = action("О программе", lambda: show_about(self, self._cache_path))

        exports = [self.action_export_csv, self.action_export_chart, self.action_export_graph]
        search = [self.action_focus, self.action_refresh]
        menu = self.menuBar().addMenu
        files = menu("Файл")
        files.addActions(exports)
        files.addSeparator()
        files.addAction(self.action_exit)
        menu("Поиск").addActions([*search, self.action_clear])
        menu("Вид").addActions([self.action_tab_results, self.action_tab_trends, self.action_tab_graph])
        menu("Справка").addActions([self.action_help, self.action_about])

        toolbar = W.QToolBar("Панель инструментов", movable=False, toolButtonStyle=Qt.ToolButtonTextBesideIcon)
        toolbar.addActions(search)
        toolbar.addSeparator()
        toolbar.addActions(exports)
        toolbar.addSeparator()
        toolbar.addAction(self.action_help)
        self.addToolBar(toolbar)

    def start_search(self, query: SearchQuery, force_refresh: bool = False) -> None:
        if not self._busy:
            self.panel.submit(query, force_refresh)

    def _run_search(self, query: SearchQuery, force_refresh: bool) -> None:
        if self._busy:
            return
        self._last_query = query
        self._set_busy(True)
        self._set_banner("")
        self._message("Запрос к arXiv.org…")

        worker = self._worker = SearchWorker(self._service_factory, query, force_refresh, self)
        worker.succeeded.connect(self._on_search_succeeded)
        worker.failed.connect(self._on_search_failed)
        worker.finished.connect(self._on_worker_finished)
        worker.start()

    def _on_search_succeeded(self, outcome):
        self._set_busy(False)
        self.load_articles(outcome.articles, outcome.total_results, outcome.from_cache,
                           outcome.warning, outcome.fetched_at)
        if outcome.articles:
            self.tabs.setCurrentIndex(TAB_RESULTS)

    def _on_search_failed(self, message: str, details: str) -> None:
        self._set_busy(False)
        self._message("Ошибка поиска.")
        box = W.QMessageBox(W.QMessageBox.Critical, "Ошибка поиска", message, parent=self)
        box.setInformativeText(
            "Проверьте подключение к Интернету и повторите запрос. "
            "Ранее загруженные результаты сохранены в таблице."
        )
        if details:
            box.setDetailedText(details)
        box.exec_()

    def _on_worker_finished(self) -> None:
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None

    def _on_refresh(self) -> None:
        query = self.panel.current_query()
        if not query.keywords.strip() and self._last_query is not None:
            query = self._last_query
        self.start_search(query, force_refresh=True)

    def _on_panel_cleared(self) -> None:
        self._last_query = None
        self._show_articles()
        self._set_banner("")
        self._message("Параметры поиска и результаты очищены.")

    def load_articles(
        self,
        articles: list[Article], total_results: int | None = None, from_cache: bool = False,
        warning: str | None = None, fetched_at: str | None = None,
    ) -> None:
        self._show_articles(articles)
        count = len(self._articles)
        if count:
            source = "локального кэша" if from_cache else "arXiv.org"
            total = f" из {total_results}" if total_results and total_results > count else ""
            stamp = f" · {_format_timestamp(fetched_at)}" if fetched_at else ""
            status = f"Загружено публикаций: {count}{total} · источник: {source}{stamp}"
        else:
            status = "Ничего не найдено."
            empty = ("По заданным параметрам публикации не найдены. "
                     "Измените ключевые слова, категории или диапазон лет.")
            warning = f"{warning} {empty}" if warning else empty
        self._set_banner(warning or "")
        self._message(status)

    def _show_articles(self, articles=None):
        self._articles = [] if articles is None else list(articles)
        self._model.set_articles(self._articles)
        self.chart_view.set_articles(self._articles)
        self._set_graph(None if articles is None else self._articles)
        self.count_label.setText(f"Публикаций: {len(self._articles)}")
        self._update_actions()

    def _set_graph(self, articles: list[Article] | None) -> None:
        graph = build_coauthorship_graph(articles) if articles is not None else None
        self.graph_view.set_graph(graph)
        edges = graph.number_of_edges() if graph else 0
        self.graph_info.setText(f"Узлов: {self.graph_view.node_count()} · Связей: {edges}")

    def _set_banner(self, text: str) -> None:
        self.banner.setText(text)
        self.banner.setVisible(bool(text))

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.panel.set_busy(busy)
        self.progress.setVisible(busy)
        self._update_actions()

    def _update_actions(self) -> None:
        idle = not self._busy
        has_graph = self.graph_view.node_count() > 0
        for widget in (self.action_export_csv, self.action_export_chart, self.graph_all_button):
            widget.setEnabled(idle and bool(self._articles))
        self.action_refresh.setEnabled(idle)
        self.action_clear.setEnabled(idle)
        for widget in (self.action_export_graph, self.graph_save_button):
            widget.setEnabled(idle and has_graph)
        self.graph_reset_button.setEnabled(has_graph)
        self._on_selection_changed()

    def selected_articles(self) -> list[Article]:
        rows = sorted(self._selection.selectedRows(), key=lambda index: index.row())
        return [index.data(Qt.UserRole) for index in rows]

    def _on_selection_changed(self, *_args) -> None:
        selected = len(self._selection.selectedRows())
        self.selection_label.setText(f"Выбрано: {selected}")
        self.graph_selected_button.setEnabled(selected > 0 and not self._busy)

    def _build_graph(self, selected):
        articles = self.selected_articles() if selected else self._articles
        if not articles and not selected:
            return self._no_articles()
        if not articles:
            W.QMessageBox.information(self, "Статьи не выбраны",
                                    "Выделите одну или несколько строк на вкладке «Публикации».")
            return
        self._set_graph(articles)
        message = (f"Граф построен по выбранным статьям: {len(articles)}." if selected
                   else "Граф построен по всем результатам поиска.")
        self._message(message)

    def _no_articles(self):
        W.QMessageBox.information(self, "Нет данных", "Сначала выполните поиск публикаций.")

    def _save(self, title, filename, view):
        if view is self.graph_view and not view.node_count():
            W.QMessageBox.information(self, "Нет данных", "Граф ещё не построен.")
            return
        if view is not self.graph_view and not self._articles:
            return self._no_articles()
        csv = view is None
        file_filter = "CSV-файлы (*.csv)" if csv else "PNG-изображения (*.png)"
        path, _ = W.QFileDialog.getSaveFileName(self, title, str(Path.home() / filename), file_filter)
        if not path:
            return
        if csv and not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            saved = export_articles_csv(self._model.articles(), path) if csv else view.save_png(path)
        except (OSError, ValueError) as error:
            W.QMessageBox.critical(self, "Ошибка сохранения", str(error))
            return
        prefix = f"Сохранено записей: {len(self._articles)} ·" if csv else "Сохранено:"
        self._message(f"{prefix} {saved}")

    def _open_url(self, url: str, label: str) -> None:
        if not url.startswith(("http://", "https://")):
            W.QMessageBox.warning(self, "Некорректная ссылка", f"Не удалось открыть {label}: {url}")
            return
        if not QDesktopServices.openUrl(QUrl(url)):
            W.QMessageBox.warning(self, "Не удалось открыть ссылку", f"Браузер не смог открыть {label}:\n{url}")

    def _on_row_activated(self, index) -> None:
        article = index.data(Qt.UserRole)
        if isinstance(article, Article):
            self._open_url(article.pdf_url, "PDF-файл")

    def _show_context_menu(self, position) -> None:
        article = self.table.indexAt(position).data(Qt.UserRole)
        if not isinstance(article, Article):
            return
        menu = W.QMenu(self)
        menu.addAction("Открыть PDF", lambda: self._open_url(article.pdf_url, "PDF-файл"))
        menu.addAction("Открыть страницу arXiv", lambda: self._open_url(article.abs_url, "страница статьи"))
        menu.addSeparator()
        menu.addAction(
            "Копировать ссылку на PDF", lambda: self._copy(article.pdf_url, "Ссылка на PDF скопирована.")
        )
        menu.addAction("Копировать название", lambda: self._copy(article.title, "Название скопировано."))
        menu.exec_(self.table.viewport().mapToGlobal(position))
        menu.deleteLater()

    def _copy(self, text: str, message: str) -> None:
        W.QApplication.clipboard().setText(text)
        self._message(message, 3000)

    def closeEvent(self, event):
        worker = self._worker
        if worker is None or not worker.isRunning():
            event.accept()
            return
        answer = W.QMessageBox.question(self, "Выполняется поиск",
            "Запрос к arXiv.org ещё не завершён. Закрыть программу?",
            W.QMessageBox.Yes | W.QMessageBox.No, W.QMessageBox.No)
        event.setAccepted(answer == W.QMessageBox.Yes)
        if event.isAccepted() and self._worker is worker:
            if not worker.wait(3000):
                worker.terminate()
                worker.wait(1000)
            self._worker = None

def _format_timestamp(value: str) -> str:
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return value
    return (moment.astimezone() if moment.tzinfo else moment).strftime("%d.%m.%Y %H:%M")
