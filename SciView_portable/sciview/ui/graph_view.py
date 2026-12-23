from __future__ import annotations

import math
from html import escape
from pathlib import Path

import networkx as nx
from PyQt5.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen
from PyQt5.QtWidgets import QGraphicsScene, QGraphicsView, QWidget

from ..core.export import png_path

NODE_PALETTE = ("#8fb4f8", "#6f9cf2", "#4f86ea", "#2f6feb", "#1d4ed8")
EDGE_COLOR = QColor("#a9b8cc")
TEXT_COLOR = QColor("#243447")
MUTED_COLOR = QColor("#61718a")
MAX_LABEL_LENGTH = 30

class GraphView(QGraphicsView):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, dragMode=self.ScrollHandDrag, transformationAnchor=self.AnchorUnderMouse,
                         resizeAnchor=self.AnchorViewCenter, frameShape=self.NoFrame,
                         backgroundBrush=QBrush(Qt.white))
        self._auto_fit = False
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.setMinimumSize(320, 240)
        self.setToolTip("Колесо мыши — масштабирование, перетаскивание — перемещение по графу.")
        self.clear()

    @property
    def graph(self) -> nx.Graph | None:
        return self._graph

    def node_count(self) -> int:
        return len(self._graph) if self._graph else 0

    def set_graph(self, graph: nx.Graph | None) -> None:
        self._scene.clear()
        self._graph = graph
        self._auto_fit = True

        if not graph:
            self._show_empty_state()
            return

        raw = nx.spring_layout(graph, seed=42, scale=600.0, k=1.35 / math.sqrt(len(graph)), iterations=140)
        positions = {node: QPointF(float(x), float(y)) for node, (x, y) in raw.items()}
        self._draw_edges(graph, positions)
        self._draw_nodes(graph, positions)
        self._scene.setSceneRect(self._scene.itemsBoundingRect().adjusted(-70, -60, 70, 60))
        self.reset_zoom()

    def _draw_edges(self, graph, positions):
        weights = graph.edges(data="weight", default=1)
        max_weight = max((int(w) for _, _, w in weights), default=1)
        for first, second, w in weights:
            weight = int(w)
            pen = QPen(EDGE_COLOR, 1.0 + 2.4 * weight / max_weight, Qt.SolidLine, Qt.RoundCap)
            line = self._scene.addLine(QLineF(positions[first], positions[second]), pen)
            line.setOpacity(0.7)
            line.setZValue(-2)
            line.setToolTip(f"{first} — {second}: совместных работ: {weight}")

    def _draw_nodes(self, graph, positions):
        counts = graph.nodes(data="papers", default=1)
        max_papers = max(1, max(int(n) for _, n in counts))
        last_color = len(NODE_PALETTE) - 1

        for node, count in counts:
            papers = int(count)
            radius = 9.0 + 4.2 * math.sqrt(papers)
            point = positions[node]
            level = int(papers / max_papers * last_color)
            circle = self._scene.addEllipse(
                point.x() - radius, point.y() - radius, radius * 2, radius * 2,
                QPen(Qt.white, 2.0), QBrush(QColor(NODE_PALETTE[level])),
            )
            circle.setZValue(2)
            circle.setToolTip(
                f"<b>{escape(node, quote=False)}</b><br>Публикаций: {papers}<br>Соавторов: {graph.degree(node)}"
            )
            label = node if len(node) <= MAX_LABEL_LENGTH else node[: MAX_LABEL_LENGTH - 1] + "…"
            text = self._scene.addSimpleText(label, QFont("Segoe UI", 8))
            text.setBrush(QBrush(TEXT_COLOR))
            text.setZValue(3)
            text.setToolTip(node)
            text.setPos(point.x() - text.boundingRect().width() / 2, point.y() + radius + 2)

    def clear(self) -> None:
        self.set_graph(None)

    def reset_zoom(self) -> None:
        if not self._graph:
            return
        self._auto_fit = True
        rect = self._scene.sceneRect()
        if rect.isValid():
            self.fitInView(rect, Qt.KeepAspectRatio)

    def save_png(self, path: str | Path, width: int = 1920, height: int = 1080) -> Path:
        if not self._graph:
            raise ValueError("Граф не построен.")
        destination = png_path(path)
        image = QImage(width, height, QImage.Format_ARGB32)
        image.fill(Qt.white)
        painter = QPainter(image)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        target = QRectF(30, 30, width - 60, height - 60)
        self._scene.render(painter, target, self._scene.sceneRect(), Qt.KeepAspectRatio)
        painter.end()
        if not image.save(str(destination), "PNG"):
            raise OSError(f"Не удалось сохранить изображение в файл {destination}.")
        return destination

    def wheelEvent(self, event) -> None:
        if not self._graph:
            event.ignore()
            return
        factor = 1.18 if event.angleDelta().y() > 0 else 1 / 1.18
        if 0.08 < self.transform().m11() * factor < 12:
            self._auto_fit = False
            self.scale(factor, factor)
        event.accept()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._auto_fit:
            self.reset_zoom()

    def _show_empty_state(self) -> None:
        subtitle = ("Выполните поиск, чтобы построить связи между авторами.\n"
                    "Колесо мыши — масштаб, перетаскивание — перемещение.")
        for text, font, color, y in (
            ("Граф соавторства", QFont("Segoe UI", 15, QFont.DemiBold), TEXT_COLOR, -55),
            (subtitle, QFont("Segoe UI", 10), MUTED_COLOR, 0),
        ):
            item = self._scene.addText(text, font)
            item.setDefaultTextColor(color)
            item.setPos(-item.boundingRect().width() / 2, y)
        self._scene.setSceneRect(-420, -260, 840, 520)
