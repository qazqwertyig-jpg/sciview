from __future__ import annotations

from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QWidget

from ..core.charts import build_trend_figure
from ..core.export import export_figure_png
from ..core.models import Article
from .theme import vertical_layout


class ChartView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._canvas = None
        self._layout = vertical_layout(self, (8, 8, 8, 8), 0)
        self.clear()

    def set_articles(self, articles: list[Article]) -> None:
        if self._canvas is not None:
            self._canvas.setParent(None)
            self._canvas.deleteLater()
        self._canvas = FigureCanvasQTAgg(build_trend_figure(articles))
        self._canvas.setMinimumSize(320, 240)
        self._layout.addWidget(self._canvas)
        self._canvas.draw_idle()

    def clear(self) -> None:
        self.set_articles([])

    @property
    def figure(self) -> Figure:
        return self._canvas.figure

    def save_png(self, path: str | Path) -> Path:
        return export_figure_png(self.figure, path)
